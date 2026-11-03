"""add sample_essays table

Revision ID: acfb58c72f70
Revises: 
Create Date: 2026-10-26

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "acfb58c72f70"
down_revision: str | None = "b25964affad6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sample_essays",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("author_name", sa.String(length=128), nullable=False),
        sa.Column("university", sa.String(length=128), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("analysis", sa.Text(), nullable=False),
        sa.Column("tags", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("ai_strengths", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("word_count", sa.Integer(), nullable=False),
        sa.Column("view_count", sa.Integer(), nullable=False),
        sa.Column("is_published", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sample_essays_title", "sample_essays", ["title"])
    op.create_index("ix_sample_essays_university", "sample_essays", ["university"])
    op.create_index("ix_sample_essays_category", "sample_essays", ["category"])
    op.create_index("ix_sample_essays_is_published", "sample_essays", ["is_published"])


def downgrade() -> None:
    op.drop_index("ix_sample_essays_is_published", table_name="sample_essays")
    op.drop_index("ix_sample_essays_category", table_name="sample_essays")
    op.drop_index("ix_sample_essays_university", table_name="sample_essays")
    op.drop_index("ix_sample_essays_title", table_name="sample_essays")
    op.drop_table("sample_essays")