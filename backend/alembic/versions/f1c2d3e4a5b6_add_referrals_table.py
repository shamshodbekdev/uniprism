"""add referrals table

Revision ID: f1c2d3e4a5b6
Revises: e3b9f1a2c4d6
Create Date: 2026-11-03

Additive only: creates `referrals` and backfills it from any existing
users.referred_by values (rows that already have a REFERRAL coin transaction
are imported as completed, everything else as pending).
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f1c2d3e4a5b6"
down_revision: str | None = "e3b9f1a2c4d6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "referrals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("inviter_id", sa.BigInteger(), nullable=False),
        sa.Column("invitee_id", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("reward_amount", sa.Integer(), server_default="0", nullable=False),
        sa.Column("source", sa.String(length=16), server_default="webapp", nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(["inviter_id"], ["users.telegram_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["invitee_id"], ["users.telegram_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invitee_id", name="referrals_invitee_id_key"),
        sa.CheckConstraint("inviter_id <> invitee_id", name="ck_referrals_not_self"),
        sa.CheckConstraint("status IN ('pending', 'completed')", name="ck_referrals_status"),
        sa.CheckConstraint("reward_amount >= 0", name="ck_referrals_reward_non_negative"),
    )
    op.create_index(
        "ix_referrals_inviter_created", "referrals", ["inviter_id", "created_at"]
    )
    op.create_index(
        "ix_referrals_inviter_status_completed",
        "referrals",
        ["inviter_id", "status", "completed_at"],
    )

    # Backfill legacy bindings (users.referred_by) so history is not lost.
    op.execute(
        """
        INSERT INTO referrals
            (inviter_id, invitee_id, status, reward_amount, source, completed_at, created_at)
        SELECT
            u.referred_by,
            u.telegram_id,
            CASE WHEN t.id IS NOT NULL THEN 'completed' ELSE 'pending' END,
            COALESCE(t.amount, 0),
            'webapp',
            t.created_at,
            u.created_at
        FROM users u
        JOIN users inviter ON inviter.telegram_id = u.referred_by
        LEFT JOIN LATERAL (
            SELECT ct.id, ct.amount, ct.created_at
            FROM coin_transactions ct
            WHERE ct.reason = 'REFERRAL'
              AND ct.telegram_id = u.referred_by
              AND ct.external_id = 'ref_' || u.telegram_id::text
            ORDER BY ct.id
            LIMIT 1
        ) t ON TRUE
        WHERE u.referred_by IS NOT NULL
          AND u.referred_by <> u.telegram_id
        ON CONFLICT (invitee_id) DO NOTHING
        """
    )


def downgrade() -> None:
    op.drop_index("ix_referrals_inviter_status_completed", table_name="referrals")
    op.drop_index("ix_referrals_inviter_created", table_name="referrals")
    op.drop_table("referrals")
