"""add flow_run and flow_entry, device.flow_run_id

Revision ID: 7d2c41e9a0b3
Revises: 15349b869add
Create Date: 2026-10-23 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7d2c41e9a0b3"
down_revision: Union[str, Sequence[str], None] = "15349b869add"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "flow_run",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "flow_entry",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("flow_run_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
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
                "SHOW_STACK",
                name="pnpwork",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "PENDING",
                "RUNNING",
                "FINISHED",
                "FAILED",
                "CANCELLED",
                name="flowstatus",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("parameters", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["flow_run_id"], ["flow_run.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_flow_entry_flow_run_id"), "flow_entry", ["flow_run_id"], unique=False
    )

    # batch: SQLite can't add a foreign key with plain ALTER TABLE
    with op.batch_alter_table("device") as batch_op:
        batch_op.add_column(sa.Column("flow_run_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_device_flow_run_id",
            "flow_run",
            ["flow_run_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("device") as batch_op:
        batch_op.drop_constraint("fk_device_flow_run_id", type_="foreignkey")
        batch_op.drop_column("flow_run_id")
    op.drop_index(op.f("ix_flow_entry_flow_run_id"), table_name="flow_entry")
    op.drop_table("flow_entry")
    op.drop_table("flow_run")
