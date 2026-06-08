"""
Gate evaluation service.
Evaluates whether a user has passed a node's gate and applies side-effects.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Attempt,
    ContentItem,
    GateRule,
    NodeProgress,
    NodeState,
    Question,
    TemplateNode,
    User,
    UserBadge,
)


@dataclass
class FeedbackItem:
    question_id: str
    correct: bool
    message: str
    video_jump_to_sec: int | None = None


@dataclass
class GateResult:
    passed: bool
    score: int
    total: int
    badge: str | None = None
    unlocked_nodes: list[str] = field(default_factory=list)
    feedback: list[FeedbackItem] = field(default_factory=list)
    reason: str | None = None  # e.g. 'locked_badge'


async def evaluate_gate(
    db: AsyncSession,
    user: User,
    node: TemplateNode,
    answers: list[dict],  # [{question_id, chosen_key}]
    question_map: dict[str, Question],  # question_id → Question
) -> GateResult:
    """
    Core gate evaluation. Returns GateResult with side-effects applied on pass.
    """
    gate = node.gate

    if gate == GateRule.completion:
        result = await _handle_pass(db, user, node, score=1, total=1)
        return result

    if gate == GateRule.diagnostic_complete:
        result = await _handle_pass(db, user, node, score=1, total=1)
        return result

    if gate == GateRule.badge_required:
        has_badge = await _user_has_badge(db, user.id, node.required_badge)
        if not has_badge:
            return GateResult(passed=False, score=0, total=0, reason="locked_badge")
        # treat as completion after badge check
        result = await _handle_pass(db, user, node, score=1, total=1)
        return result

    if gate == GateRule.quiz_2of3:
        return await _evaluate_quiz(db, user, node, answers, question_map)

    return GateResult(passed=False, score=0, total=0, reason="unknown_gate")


async def _evaluate_quiz(
    db: AsyncSession,
    user: User,
    node: TemplateNode,
    answers: list[dict],
    question_map: dict[str, Question],
) -> GateResult:
    total = len(answers)
    score = 0
    feedback: list[FeedbackItem] = []
    missed_subtopics: list[str] = []
    answered_question_ids: list[str] = []

    for ans in answers:
        q_id = str(ans["question_id"])
        chosen_key = ans.get("chosen_key", "")
        answered_question_ids.append(q_id)

        question = question_map.get(q_id)
        if question is None:
            continue

        correct_key = next(
            (opt["key"] for opt in question.options if opt.get("correct")), None
        )
        is_correct = chosen_key == correct_key

        if is_correct:
            score += 1
        else:
            video_sec = None
            if question.transcript_ref:
                video_sec = question.transcript_ref.get("start_sec")
            feedback.append(
                FeedbackItem(
                    question_id=q_id,
                    correct=False,
                    message=_build_feedback_message(question, correct_key),
                    video_jump_to_sec=video_sec,
                )
            )
            if question.subtopic:
                missed_subtopics.append(question.subtopic)

        # Update per-question stats
        await db.execute(
            update(Question)
            .where(Question.id == question.id)
            .values(
                attempts=Question.attempts + 1,
                correct_count=Question.correct_count + (1 if is_correct else 0),
            )
        )

    passed = score >= 2  # 2/3 rule

    # Build correct-flag map from per-answer tracking above
    correct_by_qid: dict[str, bool] = {}
    for ans in answers:
        q_id = str(ans["question_id"])
        q = question_map.get(q_id)
        if q:
            correct_key = next((o["key"] for o in q.options if o.get("correct")), None)
            correct_by_qid[q_id] = ans.get("chosen_key") == correct_key
        else:
            correct_by_qid[q_id] = False

    # Record attempt
    progress = await _get_progress(db, user.id, node.id)
    attempt = Attempt(
        user_id=user.id,
        node_id=node.id,
        content_id=progress.content_id if progress else None,
        question_ids=answered_question_ids,
        answers=[
            {
                "question_id": str(ans["question_id"]),
                "chosen_key": ans.get("chosen_key", ""),
                "correct": correct_by_qid.get(str(ans["question_id"]), False),
            }
            for ans in answers
        ],
        score=score,
        passed=passed,
        missed_subtopics=list(set(missed_subtopics)),
    )
    db.add(attempt)

    # Update attempt count on progress
    if progress:
        progress.attempt_count += 1
        if passed and (progress.best_score is None or score > progress.best_score):
            progress.best_score = score

    # Update content pass_rate counters
    if progress and progress.content_id:
        await db.execute(
            update(ContentItem)
            .where(ContentItem.id == progress.content_id)
            .values(
                attempts=ContentItem.attempts + 1,
                passes=ContentItem.passes + (1 if passed else 0),
            )
        )

    if not passed:
        await db.commit()
        return GateResult(passed=False, score=score, total=total, feedback=feedback)

    result = await _handle_pass(db, user, node, score=score, total=total)
    result.feedback = [FeedbackItem(q_id, True, "") for q_id in answered_question_ids if q_id not in [f.question_id for f in feedback]]
    await db.commit()
    return result


async def _handle_pass(
    db: AsyncSession, user: User, node: TemplateNode, score: int, total: int
) -> GateResult:
    """Mark node as passed, award badge, trigger unlock."""
    now = datetime.now(timezone.utc)
    progress = await _get_or_create_progress(db, user.id, node.id)
    progress.state = NodeState.passed
    progress.completed_at = now

    badge: str | None = None
    if node.badge_reward:
        badge = node.badge_reward
        await _award_badge(db, user.id, badge)
        progress.badge_earned = badge

    await db.flush()

    from app.services.unlock import unlock_propagation

    unlocked = await unlock_propagation(db, user, node)

    if badge:
        await _cascade_badge(db, user, badge)

    return GateResult(passed=True, score=score, total=total, badge=badge, unlocked_nodes=unlocked)


async def apply_diagnostic_test_out(
    db: AsyncSession,
    user: User,
    mastered_subtopics: list[str],
    journey_key: str,
) -> list[str]:
    """Mark nodes as skipped for subtopics the user demonstrated mastery on."""
    from app.services.unlock import unlock_propagation

    skipped: list[str] = []
    result = await db.execute(
        select(TemplateNode).where(
            TemplateNode.journey_key == journey_key,
            TemplateNode.subtopic.in_(mastered_subtopics),
        )
    )
    nodes = result.scalars().all()

    for n in nodes:
        progress = await _get_or_create_progress(db, user.id, n.id)
        if progress.state not in (NodeState.passed, NodeState.skipped):
            now = datetime.now(timezone.utc)
            progress.state = NodeState.skipped
            progress.completed_at = now
            skipped.append(str(n.id))
            if n.badge_reward:
                await _award_badge(db, user.id, n.badge_reward)
            await db.flush()
            await unlock_propagation(db, user, n)

    return skipped


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_feedback_message(question: Question, correct_key: str | None) -> str:
    correct_opt = next((o for o in question.options if o.get("key") == correct_key), None)
    if correct_opt:
        return f"Doğru cevap: {correct_opt['text']}"
    return "Bu soruyu tekrar inceleyin."


async def _user_has_badge(db: AsyncSession, user_id: uuid.UUID, badge: str | None) -> bool:
    if not badge:
        return True
    result = await db.execute(
        select(UserBadge).where(UserBadge.user_id == user_id, UserBadge.badge == badge)
    )
    return result.scalar_one_or_none() is not None


async def _award_badge(db: AsyncSession, user_id: uuid.UUID, badge: str) -> None:
    existing = await db.execute(
        select(UserBadge).where(UserBadge.user_id == user_id, UserBadge.badge == badge)
    )
    if existing.scalar_one_or_none() is None:
        db.add(UserBadge(user_id=user_id, badge=badge))


async def _cascade_badge(db: AsyncSession, user: User, badge: str) -> None:
    """Open badge-gated nodes whose parents are already passed."""
    from app.services.unlock import _set_available

    result = await db.execute(
        select(TemplateNode).where(TemplateNode.required_badge == badge)
    )
    candidates = result.scalars().all()
    for node in candidates:
        if node.parent_id is None:
            await _set_available(db, user.id, node)
            continue
        parent_progress = await _get_progress(db, user.id, node.parent_id)
        if parent_progress and parent_progress.state in (NodeState.passed, NodeState.skipped):
            await _set_available(db, user.id, node)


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
    progress = await _get_progress(db, user_id, node_id)
    if progress is None:
        progress = NodeProgress(user_id=user_id, node_id=node_id)
        db.add(progress)
        await db.flush()
    return progress
