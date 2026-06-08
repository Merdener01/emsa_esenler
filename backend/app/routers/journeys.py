"""
Journey routes — start, tree, diagnostic submission.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import NodeProgress, NodeState, TemplateNode, User, UserBadge
from app.services.gate import apply_diagnostic_test_out, evaluate_gate
from app.services.unlock import initialize_journey

router = APIRouter()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class NodeSummary(BaseModel):
    node_id: str
    parent_id: str | None
    type: str
    title: str
    title_en: str
    position: int
    gate: str
    subtopic: str | None
    badge_reward: str | None
    required_badge: str | None
    state: str
    has_badge_to_unlock: bool = False


class StartResponse(BaseModel):
    journey_key: str
    nodes: list[NodeSummary]


class DiagnosticAnswer(BaseModel):
    question_id: str
    chosen_key: str


class DiagnosticSubmitRequest(BaseModel):
    pseudonym: str
    responses: list[DiagnosticAnswer]


class DiagnosticSubmitResponse(BaseModel):
    skipped_nodes: list[str]
    available_nodes: list[str]
    recommended_start: str | None


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/{journey_key}/diagnostic/questions")
async def get_diagnostic_questions(
    journey_key: str,
    db: AsyncSession = Depends(get_db),
):
    """Return diagnostic questions stored in the diagnostic node's config."""
    result = await db.execute(
        select(TemplateNode).where(
            TemplateNode.journey_key == journey_key,
            TemplateNode.type == "diagnostic",
        )
    )
    diag_node = result.scalar_one_or_none()
    if not diag_node:
        raise HTTPException(status_code=404, detail="Diagnostic node not found")

    questions = diag_node.config.get("questions", [])
    return {"node_id": str(diag_node.id), "questions": questions}


@router.post("/{journey_key}/start", response_model=StartResponse)
async def start_journey(
    journey_key: str,
    pseudonym: str,
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(db, pseudonym)
    journey_nodes = await _load_journey_nodes(db, journey_key)
    if not journey_nodes:
        raise HTTPException(status_code=404, detail="Journey not found")

    await initialize_journey(db, user, journey_key)
    await db.commit()

    return StartResponse(
        journey_key=journey_key,
        nodes=await _build_tree(db, user, journey_nodes),
    )


@router.get("/{journey_key}/tree", response_model=list[NodeSummary])
async def get_tree(
    journey_key: str,
    pseudonym: str,
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(db, pseudonym)
    journey_nodes = await _load_journey_nodes(db, journey_key)
    if not journey_nodes:
        raise HTTPException(status_code=404, detail="Journey not found")
    return await _build_tree(db, user, journey_nodes)


@router.post("/{journey_key}/diagnostic/submit", response_model=DiagnosticSubmitResponse)
async def submit_diagnostic(
    journey_key: str,
    body: DiagnosticSubmitRequest,
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(db, body.pseudonym)

    # Find diagnostic node for this journey
    result = await db.execute(
        select(TemplateNode).where(
            TemplateNode.journey_key == journey_key,
            TemplateNode.type == "diagnostic",
        )
    )
    diag_node = result.scalar_one_or_none()
    if not diag_node:
        raise HTTPException(status_code=404, detail="Diagnostic node not found")

    # Diagnostic questions live in the node's config JSONB, not in the questions table
    config_questions: list[dict] = diag_node.config.get("questions", [])
    config_q_map = {q["id"]: q for q in config_questions}

    # Identify mastered subtopics from correct answers
    mastered: list[str] = []
    for resp in body.responses:
        q = config_q_map.get(resp.question_id)
        if q:
            correct_key = next((o["key"] for o in q["options"] if o.get("correct")), None)
            if resp.chosen_key == correct_key and q.get("subtopic"):
                mastered.append(q["subtopic"])

    # Mark the diagnostic node as passed
    await evaluate_gate(db, user, diag_node, [], {})

    # Apply test-out
    skipped = await apply_diagnostic_test_out(db, user, list(set(mastered)), journey_key)

    await db.commit()

    # Find recommended start: first available video node not skipped
    all_nodes = await _load_journey_nodes(db, journey_key)
    progress_map = await _load_progress_map(db, user, all_nodes)

    available = [
        str(n.id)
        for n in all_nodes
        if progress_map.get(str(n.id), NodeState.locked) == NodeState.available
    ]
    recommended = available[0] if available else None

    return DiagnosticSubmitResponse(
        skipped_nodes=skipped,
        available_nodes=available,
        recommended_start=recommended,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_user(db: AsyncSession, pseudonym: str) -> User:
    result = await db.execute(select(User).where(User.pseudonym == pseudonym))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found — call /users/login first")
    return user


async def _load_journey_nodes(db: AsyncSession, journey_key: str) -> list[TemplateNode]:
    result = await db.execute(
        select(TemplateNode)
        .where(TemplateNode.journey_key == journey_key)
        .order_by(TemplateNode.position)
    )
    return result.scalars().all()


async def _load_progress_map(
    db: AsyncSession, user: User, nodes: list[TemplateNode]
) -> dict[str, NodeState]:
    node_ids = [n.id for n in nodes]
    result = await db.execute(
        select(NodeProgress).where(
            NodeProgress.user_id == user.id,
            NodeProgress.node_id.in_(node_ids),
        )
    )
    return {str(p.node_id): p.state for p in result.scalars().all()}


async def _build_tree(
    db: AsyncSession, user: User, nodes: list[TemplateNode]
) -> list[NodeSummary]:
    progress_map = await _load_progress_map(db, user, nodes)
    badge_result = await db.execute(
        select(UserBadge).where(UserBadge.user_id == user.id)
    )
    owned_badges = {b.badge for b in badge_result.scalars().all()}

    summaries: list[NodeSummary] = []
    for n in nodes:
        state = progress_map.get(str(n.id), NodeState.locked)
        has_badge_to_unlock = (
            n.required_badge is not None and n.required_badge not in owned_badges
        )
        summaries.append(
            NodeSummary(
                node_id=str(n.id),
                parent_id=str(n.parent_id) if n.parent_id else None,
                type=n.type.value,
                title=n.title,
                title_en=n.title_en,
                position=n.position,
                gate=n.gate.value,
                subtopic=n.subtopic,
                badge_reward=n.badge_reward,
                required_badge=n.required_badge,
                state=state.value,
                has_badge_to_unlock=has_badge_to_unlock,
            )
        )
    return summaries
