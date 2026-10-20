"""add flow_template, flow_run, device lifecycle_state / prepared_in_netbox

Revision ID: 7c1f3a9d2e4b
Revises: 15349b869add
Create Date: 2026-10-20 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c1f3a9d2e4b'
down_revision: Union[str, Sequence[str], None] = '15349b869add'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

LIFECYCLE_STATES = (
    'NEW', 'ONBOARDING', 'ZERO_DAY_DONE', 'DEPLOYING', 'PROVISIONED', 'ERROR'
)
FLOW_KINDS = ('ZERO_DAY', 'N_DAY', 'SINGLE', 'CUSTOM')


def _lifecycle() -> sa.Enum:
    return sa.Enum(*LIFECYCLE_STATES, name='lifecyclestate', native_enum=False)


def _drop_column(table: str, column: str) -> None:
    """
    sqlite >= 3.35 drops columns natively, batch mode would recreate the table
    (and cascade-delete the rows of the child tables).
    """
    if op.get_bind().dialect.name == 'sqlite':
        op.execute(f'ALTER TABLE {table} DROP COLUMN {column}')
    else:
        op.drop_column(table, column)


def upgrade() -> None:
    """Upgrade schema."""
    # no batch mode: on sqlite it would recreate the device table and
    # ON DELETE CASCADE would delete all device logs / exec results
    op.add_column(
        'device',
        sa.Column(
            'lifecycle_state',
            _lifecycle(),
            nullable=False,
            server_default='NEW',
        ),
    )
    op.add_column(
        'device',
        sa.Column(
            'prepared_in_netbox',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.create_table(
        'flow_template',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=75), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column(
            'kind', sa.Enum(*FLOW_KINDS, name='flowkind', native_enum=False), nullable=False
        ),
        sa.Column('is_default', sa.Boolean(), nullable=False),
        sa.Column('state_on_start', _lifecycle(), nullable=True),
        sa.Column('state_on_success', _lifecycle(), nullable=True),
        sa.Column('steps', sa.JSON(), nullable=False),
        sa.Column('created', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
    )

    op.create_table(
        'flow_run',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('device_id', sa.Integer(), nullable=False),
        sa.Column('template_id', sa.Integer(), nullable=True),
        sa.Column('name', sa.String(length=75), nullable=False),
        sa.Column(
            'kind', sa.Enum(*FLOW_KINDS, name='flowkind', native_enum=False), nullable=False
        ),
        sa.Column('state_on_success', _lifecycle(), nullable=True),
        sa.Column('steps', sa.JSON(), nullable=False),
        sa.Column('current_index', sa.Integer(), nullable=False),
        sa.Column(
            'status',
            sa.Enum(
                'RUNNING', 'DONE', 'FAILED', 'ABORTED',
                name='flowrunstatus', native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column('started_by', sa.String(length=100), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['device_id'], ['device.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(
            ['template_id'], ['flow_template.id'], ondelete='SET NULL'
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_flow_run_device_id', 'flow_run', ['device_id'])
    op.create_index('ix_flow_run_status', 'flow_run', ['status'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_flow_run_status', table_name='flow_run')
    op.drop_index('ix_flow_run_device_id', table_name='flow_run')
    op.drop_table('flow_run')
    op.drop_table('flow_template')
    _drop_column('device', 'prepared_in_netbox')
    _drop_column('device', 'lifecycle_state')
