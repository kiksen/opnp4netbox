"""drop work and work_role (permissions now come from constants.FLOWS)

Revision ID: 9c4e5a1f7b20
Revises: 7d2c41e9a0b3
Create Date: 2026-10-24 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9c4e5a1f7b20"
down_revision: Union[str, Sequence[str], None] = "7d2c41e9a0b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_table("work_role")
    op.drop_table("work")


def downgrade() -> None:
    """Downgrade schema (tables come back empty)."""
    op.create_table(
        "work",
        sa.Column("id", sa.Integer(), nullable=False),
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
        ),
        sa.Column("description", sa.String(length=75), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("work"),
    )
    op.create_table(
        "work_role",
        sa.Column("work_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["role.id"],
        ),
        sa.ForeignKeyConstraint(
            ["work_id"],
            ["work.id"],
        ),
        sa.PrimaryKeyConstraint("work_id", "role_id"),
    )
