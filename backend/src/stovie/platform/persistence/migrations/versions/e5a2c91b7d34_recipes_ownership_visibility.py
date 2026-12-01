"""recipes: ownership, visibility and per-user state

Revision ID: e5a2c91b7d34
Revises: 478c79b3e099
Create Date: 2026-12-01 18:00:00.000000

`recipes.created_by` (owner) is backfilled from version 1; `visibility` is private. Favourite and last
viewed move from `recipes` to `recipe_user_state` (kept for the owner). Share links lose `permission`.
"""

import sqlalchemy as sa
from alembic import op

revision = "e5a2c91b7d34"
down_revision = "478c79b3e099"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "recipe_user_state",
        sa.Column("recipe_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("is_favorite", sa.Boolean(), nullable=False),
        sa.Column("last_viewed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["recipe_id"],
            ["recipes.id"],
            name=op.f("fk_recipe_user_state_recipe_id_recipes"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("recipe_id", "user_id", name=op.f("pk_recipe_user_state")),
    )
    # Plain ALTERs, no batch: SQLite would rebuild `recipes`, and with foreign keys on, dropping the old
    # table cascades into versions, images and shares. Hence `created_by` stays nullable in the database.
    op.add_column("recipes", sa.Column("created_by", sa.Uuid(), nullable=True))
    op.add_column(
        "recipes", sa.Column("visibility", sa.String(length=16), server_default="private", nullable=False)
    )
    op.execute(
        "UPDATE recipes SET created_by = (SELECT v.created_by FROM recipe_versions v "
        "WHERE v.recipe_id = recipes.id ORDER BY v.version_no LIMIT 1)"
    )
    op.execute(
        "INSERT INTO recipe_user_state (recipe_id, user_id, is_favorite, last_viewed_at) "
        "SELECT id, created_by, is_favorite, last_viewed_at FROM recipes "
        "WHERE created_by IS NOT NULL AND (is_favorite OR last_viewed_at IS NOT NULL)"
    )
    op.execute("ALTER TABLE recipes DROP COLUMN is_favorite")
    op.execute("ALTER TABLE recipes DROP COLUMN last_viewed_at")
    op.create_index("ix_recipes_created_by_visibility", "recipes", ["created_by", "visibility"])
    with op.batch_alter_table("recipe_shares", schema=None) as batch_op:
        batch_op.drop_column("permission")


def downgrade() -> None:
    with op.batch_alter_table("recipe_shares", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("permission", sa.String(length=16), server_default="view", nullable=False)
        )
    op.drop_index("ix_recipes_created_by_visibility", table_name="recipes")
    op.add_column(
        "recipes", sa.Column("is_favorite", sa.Boolean(), server_default=sa.false(), nullable=False)
    )
    op.add_column("recipes", sa.Column("last_viewed_at", sa.DateTime(), nullable=True))
    op.execute(
        "UPDATE recipes SET is_favorite = COALESCE((SELECT s.is_favorite FROM recipe_user_state s "
        "WHERE s.recipe_id = recipes.id AND s.user_id = recipes.created_by), 0), "
        "last_viewed_at = (SELECT s.last_viewed_at FROM recipe_user_state s "
        "WHERE s.recipe_id = recipes.id AND s.user_id = recipes.created_by)"
    )
    op.execute("ALTER TABLE recipes DROP COLUMN visibility")
    op.execute("ALTER TABLE recipes DROP COLUMN created_by")
    op.drop_table("recipe_user_state")
