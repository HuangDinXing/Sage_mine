"""set conversion_mode server_default to marker

Revision ID: d1e2f3a4b5c6
Revises: 867002c5fe21
Create Date: 2026-05-29 00:00:00.000000

Aligns the DB column default with the model default (changed to "marker").
ORM inserts already carry the model default, so this only affects raw
SQL inserts that omit the column; it keeps the schema consistent.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1e2f3a4b5c6'
down_revision: Union[str, None] = '867002c5fe21'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        'user_configs',
        'conversion_mode',
        existing_type=sa.String(10),
        server_default='marker',
        existing_nullable=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'user_configs',
        'conversion_mode',
        existing_type=sa.String(10),
        server_default='docling',
        existing_nullable=False,
    )
