"""recipes: optional image per step

Revision ID: f7b3d0a9c215
Revises: e5a2c91b7d34
Create Date: 2026-12-03 12:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "f7b3d0a9c215"
down_revision = "e5a2c91b7d34"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("recipe_versions", sa.Column("step_images", sa.JSON(), nullable=True))
    op.add_column("recipe_images", sa.Column("is_step", sa.Boolean(), server_default="0", nullable=False))


def downgrade() -> None:
    op.drop_column("recipe_images", "is_step")
    op.drop_column("recipe_versions", "step_images")
