"""unispeak: mode, voice and scores on speaking_sessions

Revision ID: c8e4f2a6b9d1
Revises: b5d2e8f4a1c7
Create Date: 2026-11-22

Additive only. Existing rows get a mode from their old persona id and keep
their transcript; they have no score until the user asks for feedback.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "c8e4f2a6b9d1"
down_revision: str | None = "b5d2e8f4a1c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "speaking_sessions",
        sa.Column("mode", sa.String(length=16), server_default="admissions", nullable=False),
    )
    op.add_column("speaking_sessions", sa.Column("voice", sa.String(length=8), nullable=True))
    op.add_column(
        "speaking_sessions",
        sa.Column("evaluation", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column("speaking_sessions", sa.Column("score", sa.Float(), nullable=True))
    op.add_column(
        "speaking_sessions", sa.Column("score_label", sa.String(length=16), nullable=True)
    )
    op.add_column(
        "speaking_sessions",
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=True),
    )
    # First-release persona ids -> UniSpeak scenario keys.
    op.execute(
        "UPDATE speaking_sessions SET mode = 'ielts', persona = 'ielts_full' "
        "WHERE persona = 'ielts_examiner'"
    )
    op.execute(
        "UPDATE speaking_sessions SET persona = 'admissions_friendly' "
        "WHERE persona = 'friendly_officer'"
    )
    op.execute(
        "UPDATE speaking_sessions SET persona = 'admissions_tough' WHERE persona = 'tough_tutor'"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE speaking_sessions SET persona = 'ielts_examiner' WHERE persona LIKE 'ielts_%'"
    )
    op.execute(
        "UPDATE speaking_sessions SET persona = 'friendly_officer' "
        "WHERE persona = 'admissions_friendly'"
    )
    op.execute(
        "UPDATE speaking_sessions SET persona = 'tough_tutor' WHERE persona = 'admissions_tough'"
    )
    for column in ("evaluated_at", "score_label", "score", "evaluation", "voice", "mode"):
        op.drop_column("speaking_sessions", column)
