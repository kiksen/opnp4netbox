"""drop device.pnp_profile_name (derived from deviceinfo["this_profile"])

Revision ID: e1a9c4d7f203
Revises: d8f3b6a21e90
Create Date: 2026-10-28 11:00:00.000000

"""

import json
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e1a9c4d7f203"
down_revision: Union[str, Sequence[str], None] = "d8f3b6a21e90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # keep the known profile: move it into deviceinfo before the column is dropped
    conn = op.get_bind()
    device = sa.table(
        "device",
        sa.column("id", sa.Integer),
        sa.column("pnp_profile_name", sa.String),
        sa.column("deviceinfo", sa.JSON),
    )
    rows = conn.execute(
        sa.select(device.c.id, device.c.pnp_profile_name, device.c.deviceinfo).where(
            device.c.pnp_profile_name.is_not(None)
        )
    ).fetchall()
    for row_id, name, info in rows:
        if isinstance(info, str):
            info = json.loads(info)
        info = dict(info or {})
        info.setdefault("this_profile", name)
        conn.execute(
            device.update().where(device.c.id == row_id).values(deviceinfo=info)
        )

    with op.batch_alter_table("device") as batch_op:
        batch_op.drop_column("pnp_profile_name")


def downgrade() -> None:
    """Downgrade schema (column comes back empty)."""
    with op.batch_alter_table("device") as batch_op:
        batch_op.add_column(
            sa.Column("pnp_profile_name", sa.String(length=25), nullable=True)
        )
