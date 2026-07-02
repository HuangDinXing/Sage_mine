"""align conversion_mode server_default with model default

Revision ID: a9b8c7d6e5f4
Revises: f7a8b9c0d1e2
Create Date: 2026-07-02 00:00:00.000000

The model's Python-side default moved to "mineru-pipeline" but the DB
server_default stayed at "marker"; only raw SQL inserts that omit the column
see it, but keep the two in sync so they can't drift apart silently.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a9b8c7d6e5f4'
down_revision: Union[str, None] = 'f7a8b9c0d1e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        'user_configs',
        'conversion_mode',
        existing_type=sa.String(20),
        existing_nullable=False,
        server_default='mineru-pipeline',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'user_configs',
        'conversion_mode',
        existing_type=sa.String(20),
        existing_nullable=False,
        server_default='marker',
    )
