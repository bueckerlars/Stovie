"""importing: AI use per user, and which draft a job replaces

Revision ID: b8f04d27c3e9
Revises: e4a91c70b6d2
Create Date: 2026-12-31 14:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "b8f04d27c3e9"
down_revision = "e4a91c70b6d2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_ai_use",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_import_ai_use")),
    )
    op.create_index("ix_import_ai_use_user_id_used_at", "import_ai_use", ["user_id", "used_at"])
    op.add_column("import_job", sa.Column("replaces", sa.Uuid(), nullable=True))


def downgrade() -> None:
    op.drop_column("import_job", "replaces")
    op.drop_table("import_ai_use")
