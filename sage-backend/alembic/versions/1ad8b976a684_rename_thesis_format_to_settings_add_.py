"""rename_thesis_format_to_settings_add_metadata_table

Revision ID: 1ad8b976a684
Revises: a1b2c3d4e5f6
Create Date: 2026-03-07 03:47:21.451176

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import models.db

# revision identifiers, used by Alembic.
revision: str = '1ad8b976a684'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Create thesis_metadata table
    op.create_table('thesis_metadata',
        sa.Column('id', models.db.GUID(length=36), nullable=False),
        sa.Column('thesis_id', models.db.GUID(length=36), nullable=False),
        sa.Column('advisor', sa.String(), nullable=True),
        sa.Column('doi', sa.String(), nullable=True),
        sa.Column('defense_year', sa.String(), nullable=True),
        sa.Column('defense_month', sa.String(), nullable=True),
        sa.Column('defense_day', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['thesis_id'], ['theses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('thesis_id'),
    )

    # 2. Rename thesis_format -> thesis_settings (preserves data)
    op.rename_table('thesis_format', 'thesis_settings')

    # 3. Remove old columns from thesis_settings
    op.drop_column('thesis_settings', 'figure_caption_prefix')
    op.drop_column('thesis_settings', 'table_caption_prefix')
    op.drop_column('thesis_settings', 'equation_prefix')
    op.drop_column('thesis_settings', 'thesis_meta')

    # 4. Add language column to thesis_settings
    op.add_column('thesis_settings', sa.Column('language', sa.String(length=10), nullable=False, server_default='zh-TW'))

    # 5. Add abstract and acknowledgement to theses
    op.add_column('theses', sa.Column('abstract', sa.Text(), nullable=True))
    op.add_column('theses', sa.Column('acknowledgement', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # 1. Remove abstract and acknowledgement from theses
    op.drop_column('theses', 'acknowledgement')
    op.drop_column('theses', 'abstract')

    # 2. Remove language, re-add old columns to thesis_settings
    op.drop_column('thesis_settings', 'language')
    op.add_column('thesis_settings', sa.Column('figure_caption_prefix', sa.VARCHAR(), nullable=False, server_default='Figure'))
    op.add_column('thesis_settings', sa.Column('table_caption_prefix', sa.VARCHAR(), nullable=False, server_default='Table'))
    op.add_column('thesis_settings', sa.Column('equation_prefix', sa.VARCHAR(), nullable=False, server_default='Equation'))
    op.add_column('thesis_settings', sa.Column('thesis_meta', sa.JSON(), nullable=True))

    # 3. Rename back
    op.rename_table('thesis_settings', 'thesis_format')

    # 4. Drop thesis_metadata
    op.drop_table('thesis_metadata')
