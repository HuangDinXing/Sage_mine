"""add reviewer_mode to user_configs

Revision ID: c4d5e6f7a8b9
Revises: a9b8c7d6e5f4
Create Date: 2026-07-02 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4d5e6f7a8b9'
down_revision: Union[str, None] = 'a9b8c7d6e5f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'user_configs',
        sa.Column(
            'reviewer_mode',
            sa.String(10),
            nullable=False,
            server_default='stable',
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('user_configs', 'reviewer_mode')
