"""merge universities branch and user-settings branch

Revision ID: b8e1f0c2d3a4
Revises: a7d4e2f9c1b3, d49ed505508b
Create Date: 2026-11-04
"""

from collections.abc import Sequence

revision: str = "b8e1f0c2d3a4"
down_revision: tuple[str, ...] = ("a7d4e2f9c1b3", "d49ed505508b")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
