"""add_waitlist_table

Revision ID: a46c434d4eae
Revises: 0001
Create Date: 2026-06-07 19:38:57.251283

"""
from alembic import op
import sqlalchemy as sa


revision = 'a46c434d4eae'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'waitlist',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('email', sa.Text(), nullable=False),
        sa.Column('career_key', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email', 'career_key', name='uq_waitlist_email_career'),
    )
    op.create_index('ix_waitlist_career_key', 'waitlist', ['career_key'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_waitlist_career_key', table_name='waitlist')
    op.drop_table('waitlist')
