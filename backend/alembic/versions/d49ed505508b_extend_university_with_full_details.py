"""extend university with full details"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "d49ed505508b"  # haqiqiy revision ID
down_revision: str | None = "30fb8b17e164"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("universities", sa.Column("founded", sa.Integer(), nullable=True))
    op.add_column("universities", sa.Column("type", sa.String(64), nullable=True))
    op.add_column("universities", sa.Column("fields", sa.Text(), nullable=True))
    op.add_column("universities", sa.Column("famous_for", sa.Text(), nullable=True))
    op.add_column("universities", sa.Column("admission_requirements", sa.Text(), nullable=True))
    op.add_column("universities", sa.Column("language_requirements", sa.Text(), nullable=True))
    op.add_column("universities", sa.Column("tuition", sa.Text(), nullable=True))
    op.add_column("universities", sa.Column("financial_aid", sa.Text(), nullable=True))
    op.add_column("universities", sa.Column("international_opportunities", sa.Text(), nullable=True))
    op.add_column("universities", sa.Column("additional", sa.Text(), nullable=True))
    op.add_column(
        "universities",
        sa.Column("images", postgresql.JSONB(), server_default="[]", nullable=False),
    )


def downgrade() -> None:
    for col in [
        "founded", "type", "fields", "famous_for", "admission_requirements",
        "language_requirements", "tuition", "financial_aid",
        "international_opportunities", "additional", "images",
    ]:
        op.drop_column("universities", col)