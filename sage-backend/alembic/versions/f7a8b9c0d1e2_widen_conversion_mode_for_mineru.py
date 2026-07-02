"""widen conversion_mode for mineru modes

Revision ID: f7a8b9c0d1e2
Revises: d1e2f3a4b5c6
Create Date: 2026-07-02 00:00:00.000000

The new MinerU conversion modes ("mineru-pipeline", "mineru-vlm") exceed the
original String(10); widen the column to String(20).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f7a8b9c0d1e2'
down_revision: Union[str, None] = 'd1e2f3a4b5c6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        'user_configs',
        'conversion_mode',
        existing_type=sa.String(10),
        type_=sa.String(20),
        existing_nullable=False,
        existing_server_default='marker',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'user_configs',
        'conversion_mode',
        existing_type=sa.String(20),
        type_=sa.String(10),
        existing_nullable=False,
        existing_server_default='marker',
    )
