"""add idle_since to device

Revision ID: b7e3d9c1a542
Revises: a9c1e5b7d482
Create Date: 2026-11-21 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e3d9c1a542"
down_revision: Union[str, Sequence[str], None] = "a9c1e5b7d482"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "device",
        sa.Column("idle_since", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("device", "idle_since")
