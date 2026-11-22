"""drop device.work, work_status and work_parameters (derived from the flow)

Revision ID: a3f1c8d52e47
Revises: 9c4e5a1f7b20
Create Date: 2026-10-24 14:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a3f1c8d52e47"
down_revision: Union[str, Sequence[str], None] = "9c4e5a1f7b20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("device") as batch_op:
        batch_op.drop_column("work_parameters")
        batch_op.drop_column("work_status")
        batch_op.drop_column("work")


def downgrade() -> None:
    """Downgrade schema (devices come back idle: BACKOFF / WAITING)."""
    with op.batch_alter_table("device") as batch_op:
        batch_op.add_column(
            sa.Column(
                "work",
                sa.Enum(
                    "DEVICEINFO",
                    "IMAGE",
                    "NETBOX_CONFIG",
                    "DEFAULT_CONFIG",
                    "BACKOFF",
                    "BYE",
                    "EXEC",
                    "RELOAD",
                    "TERMINATE",
                    "FILETRANSFER",
                    "TOPOLOGY",
                    "WRITE_MEM",
                    "WRITE_ERASE",
                    "GET_RUNNING",
                    "TOKEN_AUTH",
                    "DEVICE_AUTH",
                    "CERT_INSTALL",
                    "CERT_REMOVE",
                    "SH_STACK",
                    "SH_TRUSTPOINTS",
                    name="pnpwork",
                    native_enum=False,
                ),
                nullable=False,
                server_default="BACKOFF",
            )
        )
        batch_op.add_column(
            sa.Column(
                "work_status",
                sa.Enum("WAITING", "WORKING", name="pnpworkstatus", native_enum=False),
                nullable=False,
                server_default="WAITING",
            )
        )
        batch_op.add_column(sa.Column("work_parameters", sa.JSON(), nullable=True))
