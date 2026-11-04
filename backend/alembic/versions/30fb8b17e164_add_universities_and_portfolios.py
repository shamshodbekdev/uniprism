"""add universities and portfolios

Revision ID: 30fb8b17e164
Revises: a10291e59d0d
Create Date: 2026-10-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "30fb8b17e164"
down_revision: str | None = "a10291e59d0d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "universities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("qs_rank", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("country", sa.String(64), nullable=False),
        sa.Column("city", sa.String(128), nullable=True),
        sa.Column("website", sa.String(512), nullable=True),
        sa.Column("logo_url", sa.String(512), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
    )
    op.create_index("ix_universities_qs_rank", "universities", ["qs_rank"])
    op.create_index("ix_universities_name", "universities", ["name"])
    op.create_index("ix_universities_country", "universities", ["country"])

    op.create_table(
        "portfolios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "university_id",
            sa.Integer(),
            sa.ForeignKey("universities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("student_name", sa.String(128), nullable=False),
        sa.Column("avatar_url", sa.String(512), nullable=True),
        sa.Column("major", sa.String(128), nullable=False),
        sa.Column("degree_level", sa.String(16), nullable=False),
        sa.Column("graduation_year", sa.Integer(), nullable=True),
        sa.Column("gpa", sa.Float(), nullable=True),
        sa.Column("sat_total", sa.Integer(), nullable=True),
        sa.Column("ielts", sa.Float(), nullable=True),
        sa.Column("toefl", sa.Integer(), nullable=True),
        sa.Column("extracurriculars", postgresql.JSONB(), server_default="[]"),
        sa.Column("awards", postgresql.JSONB(), server_default="[]"),
        sa.Column("essay_excerpt", sa.Text(), nullable=True),
        sa.Column("advice", sa.Text(), nullable=True),
        sa.Column("scholarship_name", sa.String(255), nullable=True),
        sa.Column("scholarship_amount", sa.Integer(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
    )
    op.create_index("ix_portfolios_university_id", "portfolios", ["university_id"])


def downgrade() -> None:
    op.drop_index("ix_portfolios_university_id", table_name="portfolios")
    op.drop_table("portfolios")
    op.drop_index("ix_universities_country", table_name="universities")
    op.drop_index("ix_universities_name", table_name="universities")
    op.drop_index("ix_universities_qs_rank", table_name="universities")
    op.drop_table("universities")