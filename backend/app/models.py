import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    ARRAY,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
import enum as py_enum


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class NodeType(str, py_enum.Enum):
    diagnostic = "diagnostic"
    video = "video"
    stage = "stage"
    sales_module = "sales_module"


class GateRule(str, py_enum.Enum):
    quiz_2of3 = "quiz_2of3"
    completion = "completion"
    badge_required = "badge_required"
    diagnostic_complete = "diagnostic_complete"


class NodeState(str, py_enum.Enum):
    locked = "locked"
    available = "available"
    in_progress = "in_progress"
    passed = "passed"
    skipped = "skipped"


class ContentStatus(str, py_enum.Enum):
    candidate = "candidate"
    verified = "verified"
    active = "active"
    retired = "retired"


# ---------------------------------------------------------------------------
# Users (pseudonymous — KVKK)
# ---------------------------------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pseudonym: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    lang: Mapped[str] = mapped_column(Text, nullable=False, default="tr")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    progress: Mapped[list["NodeProgress"]] = relationship(back_populates="user")
    badges: Mapped[list["UserBadge"]] = relationship(back_populates="user")
    attempts: Mapped[list["Attempt"]] = relationship(back_populates="user")


# ---------------------------------------------------------------------------
# Template Nodes — shared journey tree (adjacency list)
# ---------------------------------------------------------------------------

class TemplateNode(Base):
    __tablename__ = "template_nodes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    journey_key: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    layer: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("template_nodes.id", ondelete="CASCADE"), nullable=True, index=True
    )
    type: Mapped[NodeType] = mapped_column(Enum(NodeType, name="node_type", create_type=False), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    title_en: Mapped[str] = mapped_column(Text, nullable=False, default="")
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    gate: Mapped[GateRule] = mapped_column(Enum(GateRule, name="gate_rule", create_type=False), nullable=False)
    badge_reward: Mapped[str | None] = mapped_column(Text, nullable=True)
    required_badge: Mapped[str | None] = mapped_column(Text, nullable=True)
    subtopic: Mapped[str | None] = mapped_column(Text, nullable=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    parent: Mapped["TemplateNode | None"] = relationship(
        "TemplateNode", remote_side="TemplateNode.id", back_populates="children"
    )
    children: Mapped[list["TemplateNode"]] = relationship(
        "TemplateNode", back_populates="parent", order_by="TemplateNode.position"
    )
    progress_records: Mapped[list["NodeProgress"]] = relationship(back_populates="node")


# ---------------------------------------------------------------------------
# Content Items — golden library videos
# ---------------------------------------------------------------------------

class ContentItem(Base):
    __tablename__ = "content_items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    youtube_id: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    subtopic: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    duration_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    has_captions: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_live_ok: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[ContentStatus] = mapped_column(Enum(ContentStatus, name="content_status", create_type=False), nullable=False, default=ContentStatus.candidate)
    pass_rate: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    passes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    transcript: Mapped["Transcript | None"] = relationship(back_populates="content", uselist=False)
    questions: Mapped[list["Question"]] = relationship(back_populates="content")


# ---------------------------------------------------------------------------
# Transcripts
# ---------------------------------------------------------------------------

class Transcript(Base):
    __tablename__ = "transcripts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    language: Mapped[str] = mapped_column(Text, nullable=False, default="tr")
    # [{start_sec, end_sec, text}]
    segments: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    content: Mapped["ContentItem"] = relationship(back_populates="transcript")


# ---------------------------------------------------------------------------
# Questions — golden library pool
# ---------------------------------------------------------------------------

class Question(Base):
    __tablename__ = "questions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subtopic: Mapped[str | None] = mapped_column(Text, nullable=True, index=True)
    difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    # [{key, text, correct}]
    options: Mapped[list[dict]] = mapped_column(JSONB, nullable=False)
    # {start_sec, end_sec}
    transcript_ref: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[ContentStatus] = mapped_column(Enum(ContentStatus, name="content_status", create_type=False), nullable=False, default=ContentStatus.active)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pass_rate: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    content: Mapped["ContentItem"] = relationship(back_populates="questions")


# ---------------------------------------------------------------------------
# Node Progress — per-user state
# ---------------------------------------------------------------------------

class NodeProgress(Base):
    __tablename__ = "node_progress"
    __table_args__ = (UniqueConstraint("user_id", "node_id", name="uq_progress_user_node"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("template_nodes.id", ondelete="CASCADE"), nullable=False
    )
    content_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_items.id"), nullable=True
    )
    state: Mapped[NodeState] = mapped_column(Enum(NodeState, name="node_state", create_type=False), nullable=False, default=NodeState.locked)
    best_score: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    badge_earned: Mapped[str | None] = mapped_column(Text, nullable=True)
    personalization: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    unlocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="progress")
    node: Mapped["TemplateNode"] = relationship(back_populates="progress_records")
    content: Mapped["ContentItem | None"] = relationship()


# ---------------------------------------------------------------------------
# Attempts — immutable audit log
# ---------------------------------------------------------------------------

class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("template_nodes.id"), nullable=False
    )
    content_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_items.id"), nullable=True
    )
    question_ids: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    # [{question_id, chosen_key, correct}]
    answers: Mapped[list[dict]] = mapped_column(JSONB, nullable=False)
    score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    missed_subtopics: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship(back_populates="attempts")


# ---------------------------------------------------------------------------
# User Badges
# ---------------------------------------------------------------------------

class UserBadge(Base):
    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_id", "badge", name="uq_user_badge"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    badge: Mapped[str] = mapped_column(Text, primary_key=True)
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship(back_populates="badges")


# ---------------------------------------------------------------------------
# Waitlist — pre-registration for upcoming career journeys
# ---------------------------------------------------------------------------

class Waitlist(Base):
    __tablename__ = "waitlist"
    __table_args__ = (UniqueConstraint("email", "career_key", name="uq_waitlist_email_career"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    career_key: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
