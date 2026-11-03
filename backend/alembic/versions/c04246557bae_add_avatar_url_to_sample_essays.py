"""add avatar_url to sample_essays

Revision ID: c04246557bae
Revises: acfb58c72f70
Create Date: 2026-10-26

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c04246557bae"
down_revision: str | None = "acfb58c72f70"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "sample_essays",
        sa.Column("avatar_url", sa.String(length=512), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("sample_essays", "avatar_url")