"""shopping: create connection

Revision ID: c91e5b3f7a26
Revises: b8f04d27c3e9
Create Date: 2026-12-31 15:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "c91e5b3f7a26"
down_revision = "b8f04d27c3e9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "shopping_connection",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("secret_encrypted", sa.Text(), nullable=False),
        sa.Column("list_id", sa.String(length=64), nullable=False),
        sa.Column("list_name", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_shopping_connection")),
    )


def downgrade() -> None:
    op.drop_table("shopping_connection")
