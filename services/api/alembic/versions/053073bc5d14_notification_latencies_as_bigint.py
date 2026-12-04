"""notification latencies as bigint (Phase 7 fix)

Widens notifications.delivery_latency_ms and push_latency_ms from INTEGER to BIGINT. An
INTEGER holds at most 24.8 days of milliseconds; a push held up longer (worker down) made the
push step fail instead of recording it. Widening keeps every existing value.

Revision ID: 053073bc5d14
Revises: 3404ca79b944
Create Date: 2026-11-26 00:24:41.087046

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '053073bc5d14'
down_revision: Union[str, Sequence[str], None] = '3404ca79b944'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column('notifications', 'delivery_latency_ms',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=True)
    op.alter_column('notifications', 'push_latency_ms',
               existing_type=sa.INTEGER(),
               type_=sa.BigInteger(),
               existing_nullable=True)


def downgrade() -> None:
    op.alter_column('notifications', 'push_latency_ms',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=True)
    op.alter_column('notifications', 'delivery_latency_ms',
               existing_type=sa.BigInteger(),
               type_=sa.INTEGER(),
               existing_nullable=True)
