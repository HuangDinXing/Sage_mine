"""merge_heads

Revision ID: 129fe1fa03e5
Revises: 83e75fdbb0ea, b95e5926b1a8
Create Date: 2025-11-21 13:16:05.636249

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '129fe1fa03e5'
down_revision: Union[str, None] = ('83e75fdbb0ea', 'b95e5926b1a8')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
