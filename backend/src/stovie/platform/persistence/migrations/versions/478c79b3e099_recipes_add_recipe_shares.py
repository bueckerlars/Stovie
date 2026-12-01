"""recipes: add recipe_shares

Revision ID: 478c79b3e099
Revises: c3f1a7d94e20
Create Date: 2026-12-01 15:27:46.316492
"""

import sqlalchemy as sa
from alembic import op

revision = "478c79b3e099"
down_revision = "c3f1a7d94e20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "recipe_shares",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("recipe_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("permission", sa.String(length=16), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["recipe_id"], ["recipes.id"], name=op.f("fk_recipe_shares_recipe_id_recipes"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recipe_shares")),
        sa.UniqueConstraint("slug", name=op.f("uq_recipe_shares_slug")),
    )
    with op.batch_alter_table("recipe_shares", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_recipe_shares_recipe_id"), ["recipe_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("recipe_shares", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_recipe_shares_recipe_id"))

    op.drop_table("recipe_shares")
