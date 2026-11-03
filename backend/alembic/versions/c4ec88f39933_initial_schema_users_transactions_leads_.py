"""initial schema: users, transactions, leads, essay_audits

Revision ID: c4ec88f39933
Revises:
Create Date: 2026-10-05 14:44:17.642866

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'c4ec88f39933'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ============================================================
    # users
    # ============================================================
    op.create_table(
        'users',
        sa.Column('telegram_id', sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column('username', sa.String(length=64), nullable=True),
        sa.Column('full_name', sa.String(length=128), nullable=True),
        sa.Column('phone_number', sa.String(length=32), nullable=True),
        sa.Column('language_code', sa.String(length=8), nullable=True),
        sa.Column('coin_balance', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('streak_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('referred_by', sa.BigInteger(), nullable=True),
        sa.Column('rating_average', sa.Float(), nullable=False, server_default='0'),
        sa.Column('rating_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('telegram_id'),
    )
    op.create_index('ix_users_username', 'users', ['username'])
    op.create_index('ix_users_referred_by', 'users', ['referred_by'])

    # ============================================================
    # coin_transactions
    # ============================================================
    op.create_table(
        'coin_transactions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('telegram_id', sa.BigInteger(), nullable=False),
        sa.Column('amount', sa.Integer(), nullable=False),
        sa.Column('reason', sa.String(length=64), nullable=False),
        sa.Column('external_id', sa.String(length=128), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['telegram_id'], ['users.telegram_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_coin_transactions_telegram_id', 'coin_transactions', ['telegram_id'])
    op.create_index('ix_coin_transactions_reason', 'coin_transactions', ['reason'])

    # ============================================================
    # leads
    # ============================================================
    op.create_table(
        'leads',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('telegram_id', sa.BigInteger(), nullable=False),
        sa.Column('full_name', sa.String(length=128), nullable=True),
        sa.Column('phone', sa.String(length=32), nullable=True),
        sa.Column('interest_type', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='NEW'),
        sa.Column('source', sa.String(length=64), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['telegram_id'], ['users.telegram_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_leads_telegram_id', 'leads', ['telegram_id'])
    op.create_index('ix_leads_interest_type', 'leads', ['interest_type'])
    op.create_index('ix_leads_status', 'leads', ['status'])

    # ============================================================
    # essay_audits
    # ============================================================
    op.create_table(
        'essay_audits',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('telegram_id', sa.BigInteger(), nullable=False),
        sa.Column('essay_text', sa.Text(), nullable=False),
        sa.Column('prompt_type', sa.String(length=32), nullable=False, server_default='common_app'),
        sa.Column('overall_score', sa.Integer(), nullable=False),
        sa.Column('hook_score', sa.Integer(), nullable=False),
        sa.Column('show_dont_tell_score', sa.Integer(), nullable=False),
        sa.Column('cliche_score', sa.Integer(), nullable=False),
        sa.Column('reflection_score', sa.Integer(), nullable=False),
        sa.Column('critical_flaws', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default='[]'),
        sa.Column('actionable_tips', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default='[]'),
        sa.Column('strengths', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default='[]'),
        sa.Column('model_used', sa.String(length=64), nullable=True),
        sa.Column('tokens_used', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['telegram_id'], ['users.telegram_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_essay_audits_telegram_id', 'essay_audits', ['telegram_id'])


def downgrade() -> None:
    op.drop_index('ix_essay_audits_telegram_id', table_name='essay_audits')
    op.drop_table('essay_audits')

    op.drop_index('ix_leads_status', table_name='leads')
    op.drop_index('ix_leads_interest_type', table_name='leads')
    op.drop_index('ix_leads_telegram_id', table_name='leads')
    op.drop_table('leads')

    op.drop_index('ix_coin_transactions_reason', table_name='coin_transactions')
    op.drop_index('ix_coin_transactions_telegram_id', table_name='coin_transactions')
    op.drop_table('coin_transactions')

    op.drop_index('ix_users_referred_by', table_name='users')
    op.drop_index('ix_users_username', table_name='users')
    op.drop_table('users')