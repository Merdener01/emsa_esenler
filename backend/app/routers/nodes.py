"""
Node routes — detail, start, submit, retry, complete.
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import (
    ContentItem,
    NodeProgress,
    NodeState,
    NodeType,
    Question,
    TemplateNode,
    User,
)
from app.services.gate import evaluate_gate

router = APIRouter()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class ContentOut(BaseModel):
    youtube_id: str
    title: str
    duration_sec: int | None = None


class QuestionOption(BaseModel):
    key: str
    text: str


class QuestionOut(BaseModel):
    id: str
    prompt: str
    difficulty: int
    options: list[QuestionOption]
    transcript_ref: dict[str, Any] | None = None


class NodeDetailOut(BaseModel):
    node_id: str
    type: str
    title: str
    title_en: str
    state: str
    gate: str
    attempt_count: int
    content: ContentOut | None = None
    questions: list[QuestionOut] = []


class StartNodeResponse(BaseModel):
    node_id: str
    state: str
    content: ContentOut | None = None
    questions: list[QuestionOut] = []


class AnswerIn(BaseModel):
    question_id: str
    chosen_key: str


class SubmitRequest(BaseModel):
    pseudonym: str
    answers: list[AnswerIn]


class FeedbackOut(BaseModel):
    question_id: str
    correct: bool
    message: str
    video_jump_to_sec: int | None = None


class SubmitResponse(BaseModel):
    passed: bool
    score: int
    total: int
    badge: str | None = None
    unlocked_nodes: list[str] = []
    feedback: list[FeedbackOut] = []
    reason: str | None = None


class CompleteRequest(BaseModel):
    pseudonym: str


class RetryResponse(BaseModel):
    questions: list[QuestionOut]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/{node_id}", response_model=NodeDetailOut)
async def get_node(node_id: str, pseudonym: str, db: AsyncSession = Depends(get_db)):
    user = await _get_user(db, pseudonym)
    node = await _get_node(db, node_id)
    progress = await _get_progress(db, user.id, node.id)

    content, questions = await _load_content_and_questions(db, progress)

    return NodeDetailOut(
        node_id=str(node.id),
        type=node.type.value,
        title=node.title,
        title_en=node.title_en,
        state=progress.state.value if progress else NodeState.locked.value,
        gate=node.gate.value,
        attempt_count=progress.attempt_count if progress else 0,
        content=content,
        questions=questions,
    )


@router.post("/{node_id}/start", response_model=StartNodeResponse)
async def start_node(
    node_id: str,
    body: CompleteRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(db, body.pseudonym)
    node = await _get_node(db, node_id)
    progress = await _get_or_create_progress(db, user.id, node.id)

    if progress.state == NodeState.locked:
        raise HTTPException(status_code=403, detail="Node is locked")

    if progress.state == NodeState.available:
        progress.state = NodeState.in_progress

    # Trigger content pipeline in background if not yet assigned
    if node.type == NodeType.video and progress.content_id is None:
        if node.subtopic:
            background_tasks.add_task(
                _assign_content_background,
                node_id=str(node.id),
                subtopic=node.subtopic,
                user_id=str(user.id),
            )

    await db.commit()

    content, questions = await _load_content_and_questions(db, progress)
    return StartNodeResponse(
        node_id=str(node.id),
        state=progress.state.value,
        content=content,
        questions=questions,
    )


@router.post("/{node_id}/submit", response_model=SubmitResponse)
async def submit_node(
    node_id: str, body: SubmitRequest, db: AsyncSession = Depends(get_db)
):
    user = await _get_user(db, body.pseudonym)
    node = await _get_node(db, node_id)
    progress = await _get_progress(db, user.id, node.id)

    if not progress or progress.state not in (NodeState.in_progress, NodeState.available):
        raise HTTPException(status_code=400, detail="Node not in progress")

    # Load questions
    q_ids = [a.question_id for a in body.answers]
    q_result = await db.execute(
        select(Question).where(Question.id.in_(q_ids))
    )
    question_map = {str(q.id): q for q in q_result.scalars().all()}

    answers = [{"question_id": a.question_id, "chosen_key": a.chosen_key} for a in body.answers]
    result = await evaluate_gate(db, user, node, answers, question_map)

    # Auto-retire check after every submission
    if progress and progress.content_id:
        from app.services.content_pipeline import check_and_retire
        await check_and_retire(db, progress.content_id)

    await db.commit()

    return SubmitResponse(
        passed=result.passed,
        score=result.score,
        total=result.total,
        badge=result.badge,
        unlocked_nodes=result.unlocked_nodes,
        feedback=[
            FeedbackOut(
                question_id=f.question_id,
                correct=f.correct,
                message=f.message,
                video_jump_to_sec=f.video_jump_to_sec,
            )
            for f in result.feedback
        ],
        reason=result.reason,
    )


@router.post("/{node_id}/complete", response_model=SubmitResponse)
async def complete_node(
    node_id: str, body: CompleteRequest, db: AsyncSession = Depends(get_db)
):
    """For stage/completion-gated nodes."""
    user = await _get_user(db, body.pseudonym)
    node = await _get_node(db, node_id)

    result = await evaluate_gate(db, user, node, [], {})
    await db.commit()

    return SubmitResponse(
        passed=result.passed,
        score=result.score,
        total=result.total,
        badge=result.badge,
        unlocked_nodes=result.unlocked_nodes,
    )


@router.post("/{node_id}/retry", response_model=RetryResponse)
async def retry_node(
    node_id: str, body: CompleteRequest, db: AsyncSession = Depends(get_db)
):
    """Return NEW questions for a failed attempt, focused on missed subtopics."""
    user = await _get_user(db, body.pseudonym)
    node = await _get_node(db, node_id)
    progress = await _get_progress(db, user.id, node.id)

    if not progress or not progress.content_id:
        raise HTTPException(status_code=400, detail="No content assigned yet")

    # Find missed subtopics from last attempt
    from app.models import Attempt
    last_attempt_result = await db.execute(
        select(Attempt)
        .where(Attempt.user_id == user.id, Attempt.node_id == node.id)
        .order_by(Attempt.created_at.desc())
        .limit(1)
    )
    last_attempt = last_attempt_result.scalar_one_or_none()

    # Get previously served question ids to avoid repeats
    prev_q_ids = last_attempt.question_ids if last_attempt else []

    # Select new questions: same content, prefer missed subtopics, exclude prev
    q_query = (
        select(Question)
        .where(
            Question.content_id == progress.content_id,
            Question.status == "active",
            Question.id.not_in(prev_q_ids) if prev_q_ids else True,
        )
        .order_by(Question.difficulty)
        .limit(3)
    )
    q_result = await db.execute(q_query)
    questions = q_result.scalars().all()

    # Fallback: if not enough fresh questions, allow repeats
    if len(questions) < 3:
        q_result2 = await db.execute(
            select(Question)
            .where(
                Question.content_id == progress.content_id,
                Question.status == "active",
            )
            .order_by(Question.difficulty)
            .limit(3)
        )
        questions = q_result2.scalars().all()

    return RetryResponse(questions=_format_questions(questions))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_user(db: AsyncSession, pseudonym: str) -> User:
    result = await db.execute(select(User).where(User.pseudonym == pseudonym))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


async def _get_node(db: AsyncSession, node_id: str) -> TemplateNode:
    result = await db.execute(
        select(TemplateNode).where(TemplateNode.id == node_id)
    )
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return node


async def _get_progress(
    db: AsyncSession, user_id: uuid.UUID, node_id: uuid.UUID
) -> NodeProgress | None:
    result = await db.execute(
        select(NodeProgress).where(
            NodeProgress.user_id == user_id, NodeProgress.node_id == node_id
        )
    )
    return result.scalar_one_or_none()


async def _get_or_create_progress(
    db: AsyncSession, user_id: uuid.UUID, node_id: uuid.UUID
) -> NodeProgress:
    p = await _get_progress(db, user_id, node_id)
    if p is None:
        p = NodeProgress(user_id=user_id, node_id=node_id, state=NodeState.locked)
        db.add(p)
        await db.flush()
    return p


async def _load_content_and_questions(
    db: AsyncSession, progress: NodeProgress | None
) -> tuple[ContentOut | None, list[QuestionOut]]:
    if not progress or not progress.content_id:
        return None, []

    c_result = await db.execute(
        select(ContentItem).where(ContentItem.id == progress.content_id)
    )
    content = c_result.scalar_one_or_none()
    if not content:
        return None, []

    q_result = await db.execute(
        select(Question)
        .where(Question.content_id == content.id, Question.status == "active")
        .limit(3)
    )
    questions = q_result.scalars().all()

    return (
        ContentOut(
            youtube_id=content.youtube_id,
            title=content.title,
            duration_sec=content.duration_sec,
        ),
        _format_questions(questions),
    )


def _format_questions(questions: list[Question]) -> list[QuestionOut]:
    result = []
    for q in questions:
        options = [
            QuestionOption(key=o["key"], text=o["text"])
            for o in q.options
            # Never send "correct" field to client
        ]
        result.append(
            QuestionOut(
                id=str(q.id),
                prompt=q.prompt,
                difficulty=q.difficulty,
                options=options,
                transcript_ref=q.transcript_ref,
            )
        )
    return result


async def _assign_content_background(node_id: str, subtopic: str, user_id: str) -> None:
    """Background task: run content pipeline for a node."""
    from app.database import AsyncSessionLocal
    from app.services.content_pipeline import assign_content

    async with AsyncSessionLocal() as db:
        await assign_content(db, node_id=uuid.UUID(node_id), subtopic=subtopic, user_id=uuid.UUID(user_id))
        await db.commit()
