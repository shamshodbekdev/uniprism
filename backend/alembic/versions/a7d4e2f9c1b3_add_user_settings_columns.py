"""add user settings columns

Revision ID: a7d4e2f9c1b3
Revises: f1c2d3e4a5b6
Create Date: 2026-11-03

Additive only: notification preferences + a flag that keeps a user-chosen
full_name from being overwritten by Telegram on the next login.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a7d4e2f9c1b3"
down_revision: str | None = "f1c2d3e4a5b6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("full_name_customized", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "users", sa.Column("notify_push", sa.Boolean(), server_default=sa.true(), nullable=False)
    )
    op.add_column(
        "users",
        sa.Column("notify_deadlines", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    op.add_column(
        "users", sa.Column("notify_email", sa.Boolean(), server_default=sa.false(), nullable=False)
    )
    # Lookup used to stop a deleted-and-recreated account from paying out a
    # second referral reward.
    op.create_index(
        "ix_coin_transactions_referral_external_id",
        "coin_transactions",
        ["external_id"],
        postgresql_where=sa.text("reason = 'REFERRAL'"),
    )


def downgrade() -> None:
    op.drop_index("ix_coin_transactions_referral_external_id", table_name="coin_transactions")
    op.drop_column("users", "notify_email")
    op.drop_column("users", "notify_deadlines")
    op.drop_column("users", "notify_push")
    op.drop_column("users", "full_name_customized")
