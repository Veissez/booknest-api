"""Add the missing status column for the isolated stage-9 exercise."""

import sqlalchemy as sa
from alembic import op

revision = "0002_status"
down_revision = "0001_books"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "books",
        sa.Column("status", sa.String(20), nullable=False, server_default="new"),
    )


def downgrade() -> None:
    op.drop_column("books", "status")
