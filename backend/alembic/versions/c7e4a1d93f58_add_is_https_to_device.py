"""add is_https to device

Revision ID: c7e4a1d93f58
Revises: b5d2e7a91c34
Create Date: 2026-10-26 14:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c7e4a1d93f58"
down_revision: Union[str, Sequence[str], None] = "b5d2e7a91c34"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "device",
        sa.Column("is_https", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("device", "is_https")
