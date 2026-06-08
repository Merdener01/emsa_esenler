"""
Unlock propagation service.
When a node is passed/skipped, open its children if all preconditions met.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import NodeProgress, NodeState, TemplateNode, User, UserBadge


async def unlock_propagation(
    db: AsyncSession, user: User, passed_node: TemplateNode
) -> list[str]:
    """
    Scan direct children of passed_node and open any that are now eligible.
    Returns list of newly unlocked node_ids (str).
    """
    result = await db.execute(
        select(TemplateNode)
        .where(TemplateNode.parent_id == passed_node.id)
        .order_by(TemplateNode.position)
    )
    children = result.scalars().all()

    newly_unlocked: list[str] = []

    for child in children:
        # Ensure progress row exists
        progress = await _get_or_create_progress(db, user.id, child.id)

        # Don't downgrade already-passed or in-progress nodes
        if progress.state in (NodeState.passed, NodeState.skipped, NodeState.in_progress):
            continue

        # Check badge gate
        if child.required_badge:
            has_badge = await _user_has_badge(db, user.id, child.required_badge)
            if not has_badge:
                # Visible but badge-locked — leave as locked
                continue

        # All conditions met → make available
        await _set_available(db, user.id, child, progress)
        newly_unlocked.append(str(child.id))

    return newly_unlocked


async def initialize_journey(
    db: AsyncSession, user: User, journey_key: str
) -> list[str]:
    """
    Called when a user starts a journey for the first time.
    Makes root nodes (parent_id IS NULL) available.
    Returns list of newly available node_ids.
    """
    result = await db.execute(
        select(TemplateNode).where(
            TemplateNode.journey_key == journey_key,
            TemplateNode.parent_id.is_(None),
        ).order_by(TemplateNode.position)
    )
    roots = result.scalars().all()

    available: list[str] = []
    for root in roots:
        progress = await _get_or_create_progress(db, user.id, root.id)
        if progress.state == NodeState.locked:
            await _set_available(db, user.id, root, progress)
            available.append(str(root.id))

    return available


async def _set_available(
    db: AsyncSession,
    user_id: uuid.UUID,
    node: TemplateNode,
    progress: NodeProgress | None = None,
) -> None:
    if progress is None:
        progress = await _get_or_create_progress(db, user_id, node.id)
    if progress.state == NodeState.locked:
        progress.state = NodeState.available
        progress.unlocked_at = datetime.now(timezone.utc)


async def _get_or_create_progress(
    db: AsyncSession, user_id: uuid.UUID, node_id: uuid.UUID
) -> NodeProgress:
    result = await db.execute(
        select(NodeProgress).where(
            NodeProgress.user_id == user_id, NodeProgress.node_id == node_id
        )
    )
    progress = result.scalar_one_or_none()
    if progress is None:
        progress = NodeProgress(user_id=user_id, node_id=node_id, state=NodeState.locked)
        db.add(progress)
        await db.flush()
    return progress


async def _user_has_badge(db: AsyncSession, user_id: uuid.UUID, badge: str) -> bool:
    result = await db.execute(
        select(UserBadge).where(UserBadge.user_id == user_id, UserBadge.badge == badge)
    )
    return result.scalar_one_or_none() is not None
