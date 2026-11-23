"""widen flow_entry.work

The column was created as VARCHAR(14), the length of the longest PnpWork name at
that time. Longer names like INSTALL_REMOVE_INACTIVE do not fit (MySQL: "Data too
long for column 'work'"). The model sets length=50 now, so new works need no
migration.

Revision ID: c3a8f5d17b94
Revises: b7e3d9c1a542
Create Date: 2026-11-22 16:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c3a8f5d17b94"
down_revision: Union[str, Sequence[str], None] = "b7e3d9c1a542"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # batch: SQLite can't alter a column with plain ALTER TABLE
    with op.batch_alter_table("flow_entry") as batch_op:
        batch_op.alter_column(
            "work",
            existing_type=sa.String(length=14),
            type_=sa.String(length=50),
            existing_nullable=False,
        )


def downgrade() -> None:
    """Downgrade schema."""
    # fails if an entry holds a name longer than 14 characters
    with op.batch_alter_table("flow_entry") as batch_op:
        batch_op.alter_column(
            "work",
            existing_type=sa.String(length=50),
            type_=sa.String(length=14),
            existing_nullable=False,
        )
