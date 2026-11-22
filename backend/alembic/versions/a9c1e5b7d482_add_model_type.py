"""add model_type table (firmware filename / target version per model)

Revision ID: a9c1e5b7d482
Revises: f2b7d9e03a16
Create Date: 2026-10-29 14:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a9c1e5b7d482"
down_revision: Union[str, Sequence[str], None] = "f2b7d9e03a16"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "model_type",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("firmware_filename", sa.String(length=255), nullable=False),
        sa.Column("firmware_version", sa.String(length=50), nullable=False),
        sa.Column("platform", sa.String(length=25), nullable=False),
        sa.Column("flash", sa.String(length=25), nullable=False),
        sa.Column("in_netbox", sa.Boolean(), nullable=False),
        sa.Column("error", sa.Text(), nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    # known models, so the first sync picks them up
    op.execute(
        "INSERT INTO model_type (name, firmware_filename, firmware_version, platform, flash, in_netbox, error) "
        "SELECT DISTINCT model_type, '', '', '', '', 0, '' FROM device WHERE model_type IS NOT NULL"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("model_type")
