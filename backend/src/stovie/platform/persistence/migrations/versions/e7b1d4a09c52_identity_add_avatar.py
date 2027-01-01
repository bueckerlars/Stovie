"""identity: profile picture

Revision ID: e7b1d4a09c52
Revises: d5c8a2f4b613
Create Date: 2027-01-01 16:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "e7b1d4a09c52"
down_revision = "d5c8a2f4b613"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_key", sa.String(length=35), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "avatar_key")
