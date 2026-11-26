"""add subscription_plan and subscription_expires_at to users

Revision ID: e7a2c4f6b8d0
Revises: d5f8a1c3e7b9
Create Date: 2026-11-26

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e7a2c4f6b8d0"
down_revision: str | None = "d5f8a1c3e7b9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("subscription_plan", sa.String(16), nullable=False, server_default="free"),
    )
    op.add_column(
        "users", sa.Column("subscription_expires_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_index("ix_users_subscription_expires_at", "users", ["subscription_expires_at"])


def downgrade() -> None:
    op.drop_index("ix_users_subscription_expires_at", table_name="users")
    op.drop_column("users", "subscription_expires_at")
    op.drop_column("users", "subscription_plan")
