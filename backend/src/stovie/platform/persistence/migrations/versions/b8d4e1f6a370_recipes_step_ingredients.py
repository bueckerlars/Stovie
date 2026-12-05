"""recipes: optional hand-picked ingredients per step

Revision ID: b8d4e1f6a370
Revises: a1c4e8f20b57
Create Date: 2026-12-05 12:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "b8d4e1f6a370"
down_revision = "a1c4e8f20b57"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("recipe_versions", sa.Column("step_ingredients", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("recipe_versions", "step_ingredients")
