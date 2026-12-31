"""discovery: create substitution

Revision ID: e4a91c70b6d2
Revises: d2b7c5e91a04
Create Date: 2026-12-31 12:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "e4a91c70b6d2"
down_revision = "d2b7c5e91a04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "discovery_substitution",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("questions_json", sa.JSON(), nullable=False),
        sa.Column("answers_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_discovery_substitution")),
    )
    op.create_index(
        "ix_discovery_substitution_user_id_created_at", "discovery_substitution", ["user_id", "created_at"]
    )
    op.create_index(
        "ix_discovery_substitution_status_created_at", "discovery_substitution", ["status", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("discovery_substitution")
