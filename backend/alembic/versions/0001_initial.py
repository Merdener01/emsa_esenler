"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-06-07

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enums
    node_type = postgresql.ENUM(
        "diagnostic", "video", "stage", "sales_module", name="node_type", create_type=False
    )
    gate_rule = postgresql.ENUM(
        "quiz_2of3", "completion", "badge_required", "diagnostic_complete",
        name="gate_rule", create_type=False,
    )
    node_state = postgresql.ENUM(
        "locked", "available", "in_progress", "passed", "skipped",
        name="node_state", create_type=False,
    )
    content_status = postgresql.ENUM(
        "candidate", "verified", "active", "retired", name="content_status", create_type=False
    )

    op.execute("CREATE TYPE node_type AS ENUM ('diagnostic','video','stage','sales_module')")
    op.execute("CREATE TYPE gate_rule AS ENUM ('quiz_2of3','completion','badge_required','diagnostic_complete')")
    op.execute("CREATE TYPE node_state AS ENUM ('locked','available','in_progress','passed','skipped')")
    op.execute("CREATE TYPE content_status AS ENUM ('candidate','verified','active','retired')")

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("pseudonym", sa.Text, unique=True, nullable=False),
        sa.Column("lang", sa.Text, nullable=False, server_default="tr"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "template_nodes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("journey_key", sa.Text, nullable=False, index=True),
        sa.Column("layer", sa.SmallInteger, nullable=False, server_default="2"),
        sa.Column("parent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("template_nodes.id", ondelete="CASCADE"), nullable=True),
        sa.Column("type", node_type, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("title_en", sa.Text, nullable=False, server_default=""),
        sa.Column("position", sa.Integer, nullable=False, server_default="0"),
        sa.Column("gate", gate_rule, nullable=False),
        sa.Column("badge_reward", sa.Text, nullable=True),
        sa.Column("required_badge", sa.Text, nullable=True),
        sa.Column("subtopic", sa.Text, nullable=True),
        sa.Column("config", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_tnodes_journey", "template_nodes", ["journey_key"])
    op.create_index("idx_tnodes_parent", "template_nodes", ["parent_id"])

    op.create_table(
        "content_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("youtube_id", sa.Text, unique=True, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("subtopic", sa.Text, nullable=False),
        sa.Column("duration_sec", sa.Integer, nullable=True),
        sa.Column("has_captions", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("is_live_ok", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("status", content_status, nullable=False, server_default="candidate"),
        sa.Column("pass_rate", sa.Numeric(4, 3), nullable=True),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("passes", sa.Integer, nullable=False, server_default="0"),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("meta", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_content_subtopic", "content_items", ["subtopic", "status"])

    op.create_table(
        "transcripts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("content_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_items.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("language", sa.Text, nullable=False, server_default="tr"),
        sa.Column("segments", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("full_text", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("content_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subtopic", sa.Text, nullable=True),
        sa.Column("difficulty", sa.SmallInteger, nullable=False, server_default="2"),
        sa.Column("prompt", sa.Text, nullable=False),
        sa.Column("options", postgresql.JSONB, nullable=False),
        sa.Column("transcript_ref", postgresql.JSONB, nullable=True),
        sa.Column("status", content_status, nullable=False, server_default="active"),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("correct_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("pass_rate", sa.Numeric(4, 3), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_questions_content", "questions", ["content_id", "status"])
    op.create_index("idx_questions_subtopic", "questions", ["subtopic", "difficulty", "status"])

    op.create_table(
        "node_progress",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("node_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("template_nodes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_items.id"), nullable=True),
        sa.Column("state", node_state, nullable=False, server_default="locked"),
        sa.Column("best_score", sa.SmallInteger, nullable=True),
        sa.Column("attempt_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("badge_earned", sa.Text, nullable=True),
        sa.Column("personalization", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("unlocked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "node_id", name="uq_progress_user_node"),
    )
    op.create_index("idx_progress_user", "node_progress", ["user_id", "state"])

    op.create_table(
        "attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("node_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("template_nodes.id"), nullable=False),
        sa.Column("content_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("content_items.id"), nullable=True),
        sa.Column("question_ids", postgresql.ARRAY(sa.Text), nullable=False),
        sa.Column("answers", postgresql.JSONB, nullable=False),
        sa.Column("score", sa.SmallInteger, nullable=False),
        sa.Column("passed", sa.Boolean, nullable=False),
        sa.Column("missed_subtopics", postgresql.ARRAY(sa.Text), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_attempts_user_node", "attempts", ["user_id", "node_id"])

    op.create_table(
        "user_badges",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("badge", sa.Text, primary_key=True),
        sa.Column("awarded_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "badge", name="uq_user_badge"),
    )


def downgrade() -> None:
    op.drop_table("user_badges")
    op.drop_table("attempts")
    op.drop_table("node_progress")
    op.drop_table("questions")
    op.drop_table("transcripts")
    op.drop_table("content_items")
    op.drop_table("template_nodes")
    op.drop_table("users")
    op.execute("DROP TYPE IF EXISTS content_status")
    op.execute("DROP TYPE IF EXISTS node_state")
    op.execute("DROP TYPE IF EXISTS gate_rule")
    op.execute("DROP TYPE IF EXISTS node_type")
