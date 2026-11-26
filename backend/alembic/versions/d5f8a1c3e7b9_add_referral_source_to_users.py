"""add referral_source to users

Revision ID: d5f8a1c3e7b9
Revises: c8e4f2a6b9d1
Create Date: 2026-11-26

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d5f8a1c3e7b9"
down_revision: str | None = "c8e4f2a6b9d1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("referral_source", sa.String(16), nullable=True))
    op.create_index("ix_users_referral_source", "users", ["referral_source"])


def downgrade() -> None:
    op.drop_index("ix_users_referral_source", table_name="users")
    op.drop_column("users", "referral_source")
