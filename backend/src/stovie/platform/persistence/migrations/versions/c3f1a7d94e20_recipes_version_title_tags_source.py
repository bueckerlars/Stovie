"""recipes: version title tags source

Revision ID: c3f1a7d94e20
Revises: b195276d2d27
Create Date: 2026-11-30 23:10:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "c3f1a7d94e20"
down_revision = "b195276d2d27"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("recipe_versions", schema=None) as batch_op:
        batch_op.add_column(sa.Column("title", sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column("tags", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("source_url", sa.String(length=2048), nullable=True))
        batch_op.add_column(sa.Column("source_text", sa.Text(), nullable=True))
    # Old versions never recorded these, so every one starts from its recipe's current values.
    op.execute(
        "UPDATE recipe_versions SET "
        "title = (SELECT title FROM recipes WHERE recipes.id = recipe_versions.recipe_id), "
        "tags = (SELECT tags FROM recipes WHERE recipes.id = recipe_versions.recipe_id), "
        "source_url = (SELECT source_url FROM recipes WHERE recipes.id = recipe_versions.recipe_id), "
        "source_text = (SELECT source_text FROM recipes WHERE recipes.id = recipe_versions.recipe_id)"
    )


def downgrade() -> None:
    with op.batch_alter_table("recipe_versions", schema=None) as batch_op:
        batch_op.drop_column("source_text")
        batch_op.drop_column("source_url")
        batch_op.drop_column("tags")
        batch_op.drop_column("title")
