"""platform: worker heartbeat

Revision ID: ffc203f9372b
Revises: bba8d4856e0f
Create Date: 2026-12-14 20:11:13.483889
"""

import sqlalchemy as sa
from alembic import op

revision = "ffc203f9372b"
down_revision = "bba8d4856e0f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "worker_heartbeat",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("beat_at", sa.DateTime(), nullable=False),
        sa.Column("queued", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_worker_heartbeat")),
    )


def downgrade() -> None:
    op.drop_table("worker_heartbeat")
