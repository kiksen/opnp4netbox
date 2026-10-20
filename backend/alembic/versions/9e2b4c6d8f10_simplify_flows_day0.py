"""simplify flows: day0 only, no lifecycle / claim

Revision ID: 9e2b4c6d8f10
Revises: 7c1f3a9d2e4b
Create Date: 2026-10-20 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9e2b4c6d8f10'
down_revision: Union[str, Sequence[str], None] = '7c1f3a9d2e4b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

LIFECYCLE_STATES = (
    'NEW', 'ONBOARDING', 'ZERO_DAY_DONE', 'DEPLOYING', 'PROVISIONED', 'ERROR'
)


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
    # onboarding / deploy templates are replaced by day0 (seed_defaults),
    # the runs keep their copy of the steps
    op.execute(
        "UPDATE flow_run SET template_id = NULL WHERE template_id IN "
        "(SELECT id FROM flow_template WHERE kind IN ('ZERO_DAY', 'N_DAY'))"
    )
    op.execute("DELETE FROM flow_template WHERE kind IN ('ZERO_DAY', 'N_DAY')")
    op.execute("UPDATE flow_run SET kind = 'DAY0' WHERE kind = 'ZERO_DAY'")
    op.execute("UPDATE flow_run SET kind = 'CUSTOM' WHERE kind = 'N_DAY'")

    # no batch mode: on sqlite it would recreate the tables and
    # ON DELETE CASCADE would delete all device logs / exec results / flow runs
    _drop_column('flow_run', 'state_on_success')
    _drop_column('flow_template', 'state_on_success')
    _drop_column('flow_template', 'state_on_start')
    _drop_column('device', 'prepared_in_netbox')
    _drop_column('device', 'lifecycle_state')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        'device',
        sa.Column('lifecycle_state', _lifecycle(), nullable=False, server_default='NEW'),
    )
    op.add_column(
        'device',
        sa.Column(
            'prepared_in_netbox', sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )
    op.add_column('flow_template', sa.Column('state_on_start', _lifecycle(), nullable=True))
    op.add_column('flow_template', sa.Column('state_on_success', _lifecycle(), nullable=True))
    op.add_column('flow_run', sa.Column('state_on_success', _lifecycle(), nullable=True))

    op.execute("UPDATE flow_run SET kind = 'ZERO_DAY' WHERE kind = 'DAY0'")
    op.execute("DELETE FROM flow_template WHERE kind = 'DAY0'")
