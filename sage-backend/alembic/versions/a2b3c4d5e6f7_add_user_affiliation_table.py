"""add_user_affiliation_table

Revision ID: a2b3c4d5e6f7
Revises: 1ad8b976a684
Create Date: 2026-03-08 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

import models.db
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a2b3c4d5e6f7'
down_revision: Union[str, None] = '1ad8b976a684'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'affiliations',
        sa.Column('id', models.db.GUID(length=36), nullable=False),
        sa.Column('user_id', models.db.GUID(length=36), nullable=False),
        sa.Column('institution', sa.String(), nullable=False),
        sa.Column('college', sa.String(), nullable=False),
        sa.Column('department', sa.String(), nullable=False),
        sa.Column('student_id', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
    )
    op.create_index(op.f('ix_affiliations_user_id'), 'affiliations', ['user_id'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_affiliations_user_id'), table_name='affiliations')
    op.drop_table('affiliations')
