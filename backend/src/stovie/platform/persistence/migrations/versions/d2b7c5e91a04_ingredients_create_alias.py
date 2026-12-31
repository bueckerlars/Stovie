"""ingredients: create alias

Revision ID: d2b7c5e91a04
Revises: ffc203f9372b
Create Date: 2026-12-31 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "d2b7c5e91a04"
down_revision = "ffc203f9372b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ingredient_alias",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=400), nullable=False),
        sa.Column("ingredient_id", sa.Uuid(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "name", name=op.f("pk_ingredient_alias")),
    )


def downgrade() -> None:
    op.drop_table("ingredient_alias")
