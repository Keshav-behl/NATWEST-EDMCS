"""node types and properties

Revision ID: 86aaec4012c3
Revises: c32c8a835d5e
Create Date: 2026-08-08 14:54:08.835223

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '86aaec4012c3'
down_revision: Union[str, Sequence[str], None] = 'c32c8a835d5e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('node_types',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('dimension_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['dimension_id'], ['dimensions.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('properties',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('node_type_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('data_type', sa.String(), nullable=False),
    sa.Column('required', sa.Boolean(), nullable=False),
    sa.Column('unique_in_dimension', sa.Boolean(), nullable=False),
    sa.Column('regex', sa.String(), nullable=True),
    sa.Column('allowed_values', sa.JSON(), nullable=True),
    sa.ForeignKeyConstraint(['node_type_id'], ['node_types.id'], ),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('properties')
    op.drop_table('node_types')
