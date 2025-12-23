"""add_language_to_user_configs

Revision ID: 2a7c4f9b35d1
Revises: 129fe1fa03e5
Create Date: 2025-12-23 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '2a7c4f9b35d1'
down_revision = '129fe1fa03e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add language column with default 'en' (compatible with sqlite and postgres)
    op.add_column(
        'user_configs',
        sa.Column('language', sa.String(length=10), nullable=False, server_default='en'),
    )
    # Remove server default so that future inserts use SQLAlchemy default
    with op.get_context().autocommit_block():
        op.alter_column('user_configs', 'language', server_default=None)


def downgrade() -> None:
    op.drop_column('user_configs', 'language')
