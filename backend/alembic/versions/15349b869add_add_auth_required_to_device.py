"""add auth_required to device

Revision ID: 15349b869add
Revises: bccd5e9e839f
Create Date: 2026-10-18 21:59:24.036954

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "15349b869add"
down_revision: Union[str, Sequence[str], None] = "bccd5e9e839f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "device",
        sa.Column(
            "auth_required", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("device", "auth_required")
