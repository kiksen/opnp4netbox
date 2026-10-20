"""drop flow kind, is_default is enough

Revision ID: b3d5f7a9c1e2
Revises: 9e2b4c6d8f10
Create Date: 2026-10-20 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b3d5f7a9c1e2'
down_revision: Union[str, Sequence[str], None] = '9e2b4c6d8f10'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _drop_column(table: str, column: str) -> None:
    """
    sqlite >= 3.35 drops columns natively, batch mode would recreate the table
    (and cascade-delete the rows of the child tables).
    """
    if op.get_bind().dialect.name == 'sqlite':
        op.execute(f'ALTER TABLE {table} DROP COLUMN {column}')
    else:
        op.drop_column(table, column)


def _kind() -> sa.Enum:
    return sa.Enum(
        'ZERO_DAY', 'N_DAY', 'SINGLE', 'CUSTOM', 'DAY0',
        name='flowkind', native_enum=False, length=8,
    )


def upgrade() -> None:
    """Upgrade schema."""
    _drop_column('flow_run', 'kind')
    _drop_column('flow_template', 'kind')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        'flow_template',
        sa.Column('kind', _kind(), nullable=False, server_default='CUSTOM'),
    )
    op.add_column(
        'flow_run', sa.Column('kind', _kind(), nullable=False, server_default='CUSTOM')
    )
    op.execute("UPDATE flow_template SET kind = 'DAY0' WHERE is_default")
    op.execute("UPDATE flow_template SET kind = 'SINGLE' WHERE NOT is_default")
