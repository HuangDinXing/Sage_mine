"""add_conversion_mode_to_user_configs

Revision ID: a1b2c3d4e5f6
Revises: 2760054c3456
Create Date: 2026-03-03 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '2760054c3456'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'user_configs',
        sa.Column(
            'conversion_mode',
            sa.String(10),
            nullable=False,
            server_default='docling',
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('user_configs', 'conversion_mode')
