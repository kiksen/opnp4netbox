"""add sid to device

Revision ID: d4b9f2a6e183
Revises: b7e3d9c1a542
Create Date: 2026-11-30 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d4b9f2a6e183"
down_revision: Union[str, Sequence[str], None] = "b7e3d9c1a542"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("device", sa.Column("sid", sa.String(64), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("device", "sid")
