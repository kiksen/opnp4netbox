"""drop device.software_version and last_work_response_urn/str (software_version is derived from deviceinfo)

Revision ID: d8f3b6a21e90
Revises: c7e4a1d93f58
Create Date: 2026-10-28 10:00:00.000000

"""

import json
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d8f3b6a21e90"
down_revision: Union[str, Sequence[str], None] = "c7e4a1d93f58"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # keep the known version: move it into deviceinfo before the column is dropped
    conn = op.get_bind()
    device = sa.table(
        "device",
        sa.column("id", sa.Integer),
        sa.column("software_version", sa.String),
        sa.column("deviceinfo", sa.JSON),
    )
    rows = conn.execute(
        sa.select(device.c.id, device.c.software_version, device.c.deviceinfo).where(
            device.c.software_version.is_not(None)
        )
    ).fetchall()
    for row_id, version, info in rows:
        if isinstance(info, str):
            info = json.loads(info)
        info = dict(info or {})
        info.setdefault("software_version", version)
        conn.execute(
            device.update().where(device.c.id == row_id).values(deviceinfo=info)
        )

    with op.batch_alter_table("device") as batch_op:
        batch_op.drop_column("last_work_response_str")
        batch_op.drop_column("last_work_response_urn")
        batch_op.drop_column("software_version")


def downgrade() -> None:
    """Downgrade schema (columns come back empty)."""
    with op.batch_alter_table("device") as batch_op:
        batch_op.add_column(
            sa.Column("software_version", sa.String(length=25), nullable=True)
        )
        batch_op.add_column(
            sa.Column("last_work_response_urn", sa.String(length=255), nullable=True)
        )
        batch_op.add_column(
            sa.Column("last_work_response_str", sa.String(length=512), nullable=True)
        )
