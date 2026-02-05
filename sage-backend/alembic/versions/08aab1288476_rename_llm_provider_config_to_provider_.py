"""rename llm_provider_config to provider_config

Revision ID: 08aab1288476
Revises: f02da8738421
Create Date: 2026-01-20 09:09:34.698917

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '08aab1288476'
down_revision: Union[str, None] = 'f02da8738421'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Rename column in PostgreSQL
    op.alter_column('user_configs', 'llm_provider_config',
                    new_column_name='provider_config')


def downgrade() -> None:
    """Downgrade schema."""
    # Revert column name
    op.alter_column('user_configs', 'provider_config',
                    new_column_name='llm_provider_config')
