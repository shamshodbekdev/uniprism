"""add bot_blocked_at to users

Revision ID: a3f5c7e9b1d2
Revises: c9e2a4b6d8f0
Create Date: 2026-11-08

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a3f5c7e9b1d2"
down_revision: str | None = "c9e2a4b6d8f0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("bot_blocked_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "bot_blocked_at")
