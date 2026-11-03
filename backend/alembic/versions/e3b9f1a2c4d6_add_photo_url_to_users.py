"""add photo_url to users

Revision ID: e3b9f1a2c4d6
Revises: d7a1c3e5f9b2
Create Date: 2026-11-03

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e3b9f1a2c4d6"
down_revision: str | None = "d7a1c3e5f9b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("photo_url", sa.String(length=512), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "photo_url")
