"""add last_attempt_at to quiz_attempts

Revision ID: a10291e59d0d
Revises: 94f050080eae
Create Date: 2026-10-29 22:19:05.993768

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a10291e59d0d"
down_revision: str | None = "94f050080eae"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "quiz_attempts",
        sa.Column(
            "last_attempt_at",
            sa.DateTime(),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("quiz_attempts", "last_attempt_at")