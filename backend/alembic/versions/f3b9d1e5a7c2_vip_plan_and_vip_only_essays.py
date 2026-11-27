"""VIP plan: allowed plan values and sample_essays.vip_only

Revision ID: f3b9d1e5a7c2
Revises: e7a2c4f6b8d0
Create Date: 2026-11-27

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f3b9d1e5a7c2"
down_revision: str | None = "e7a2c4f6b8d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_users_subscription_plan",
        "users",
        "subscription_plan IN ('free', 'premium', 'vip')",
    )
    op.add_column(
        "sample_essays",
        sa.Column("vip_only", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_sample_essays_vip_only", "sample_essays", ["vip_only"])


def downgrade() -> None:
    op.drop_index("ix_sample_essays_vip_only", table_name="sample_essays")
    op.drop_column("sample_essays", "vip_only")
    op.drop_constraint("ck_users_subscription_plan", "users", type_="check")
