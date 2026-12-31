"""importing: create tables

Revision ID: bba8d4856e0f
Revises: b8d4e1f6a370
Create Date: 2026-12-14 20:07:48.786712
"""

import sqlalchemy as sa
from alembic import op

revision = "bba8d4856e0f"
down_revision = "b8d4e1f6a370"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_job",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_type", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("error", sa.JSON(), nullable=True),
        sa.Column("draft_json", sa.JSON(), nullable=True),
        sa.Column("recipe_id", sa.Uuid(), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("used_ai", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_import_job")),
    )
    with op.batch_alter_table("import_job", schema=None) as batch_op:
        batch_op.create_index(
            "ix_import_job_created_by_created_at", ["created_by", "created_at"], unique=False
        )
        batch_op.create_index("ix_import_job_status_created_at", ["status", "created_at"], unique=False)

    op.create_table(
        "source_asset",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("import_job_id", sa.Uuid(), nullable=False),
        sa.Column("recipe_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=True),
        sa.Column("blob_path", sa.String(length=64), nullable=True),
        sa.Column("mime", sa.String(length=64), nullable=True),
        sa.Column("page_no", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["import_job_id"],
            ["import_job.id"],
            name=op.f("fk_source_asset_import_job_id_import_job"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_source_asset")),
    )
    with op.batch_alter_table("source_asset", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_source_asset_import_job_id"), ["import_job_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_source_asset_recipe_id"), ["recipe_id"], unique=False)


def downgrade() -> None:
    op.drop_table("source_asset")
    op.drop_table("import_job")
