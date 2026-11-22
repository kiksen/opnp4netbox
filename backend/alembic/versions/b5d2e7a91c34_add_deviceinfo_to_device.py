"""add deviceinfo to device

Revision ID: b5d2e7a91c34
Revises: a3f1c8d52e47
Create Date: 2026-10-26 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b5d2e7a91c34"
down_revision: Union[str, Sequence[str], None] = "a3f1c8d52e47"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("device", sa.Column("deviceinfo", sa.JSON(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("device", "deviceinfo")
