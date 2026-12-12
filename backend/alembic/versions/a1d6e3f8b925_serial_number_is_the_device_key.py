"""serial_number is the key of a device, udi is informational only

The VID inside the UDI changes during the lifetime of a device (V06 -> F0 after an
image install) and created a second device row for the same switch. Duplicates
(same serial number) are merged: the most recently seen device is kept.

Revision ID: a1d6e3f8b925
Revises: d4b9f2a6e183
Create Date: 2026-12-12 10:00:00.000000

"""

import re
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1d6e3f8b925"
down_revision: Union[str, Sequence[str], None] = "d4b9f2a6e183"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# copy of constants.RE_UDI (a migration must not change with the code)
RE_SERIAL = re.compile(r"PID:\w+(?:-\w+)*,VID:[\w\.]*,SN:(\w+)")

UQ_NAME = "uq_device_udi"


def _udi_unique_name(conn) -> str | None:
    """Name of the unique constraint on device.udi (None on SQLite, it is unnamed)."""
    for uq in sa.inspect(conn).get_unique_constraints("device"):
        if uq["column_names"] == ["udi"]:
            return uq["name"]
    return None


def upgrade() -> None:
    """Upgrade schema."""
    conn = op.get_bind()
    device = sa.table(
        "device",
        sa.column("id", sa.Integer),
        sa.column("udi", sa.String),
        sa.column("serial_number", sa.String),
        sa.column("last_seen", sa.DateTime),
        sa.column("flow_run_id", sa.Integer),
    )
    child_tables = [
        sa.table(name, sa.column("device_id", sa.Integer))
        for name in ("device_log", "exec_result")
    ]
    flow_run = sa.table("flow_run", sa.column("id", sa.Integer))
    flow_entry = sa.table("flow_entry", sa.column("flow_run_id", sa.Integer))

    rows = conn.execute(
        sa.select(
            device.c.id,
            device.c.udi,
            device.c.serial_number,
            device.c.flow_run_id,
        ).order_by(device.c.last_seen.desc(), device.c.id.desc())
    ).fetchall()

    # newest first: the first row of a serial number stays, older ones are removed
    kept: set[str] = set()
    for row_id, udi, serial, flow_run_id in rows:
        if not serial:
            match = RE_SERIAL.match(udi or "")
            serial = match.group(1) if match else f"UNKNOWN-{row_id}"
        if serial in kept:
            for table in child_tables:
                conn.execute(table.delete().where(table.c.device_id == row_id))
            conn.execute(device.delete().where(device.c.id == row_id))
            if flow_run_id is not None:
                conn.execute(
                    flow_entry.delete().where(flow_entry.c.flow_run_id == flow_run_id)
                )
                conn.execute(flow_run.delete().where(flow_run.c.id == flow_run_id))
            continue
        kept.add(serial)
        conn.execute(
            device.update().where(device.c.id == row_id).values(serial_number=serial)
        )

    udi_uq = _udi_unique_name(conn)
    # SQLite: the constraint is unnamed, a naming convention names it while reflecting
    with op.batch_alter_table(
        "device",
        naming_convention={"uq": "uq_%(table_name)s_%(column_0_name)s"},
    ) as batch_op:
        batch_op.drop_constraint(udi_uq or UQ_NAME, type_="unique")
        batch_op.alter_column(
            "serial_number", existing_type=sa.String(length=50), nullable=False
        )
        batch_op.create_index("ix_device_serial_number", ["serial_number"], unique=True)


def downgrade() -> None:
    """Downgrade schema (duplicate UDIs cannot be restored, so udi must still be unique)."""
    with op.batch_alter_table("device") as batch_op:
        batch_op.drop_index("ix_device_serial_number")
        batch_op.alter_column(
            "serial_number", existing_type=sa.String(length=50), nullable=True
        )
        batch_op.create_unique_constraint(UQ_NAME, ["udi"])
