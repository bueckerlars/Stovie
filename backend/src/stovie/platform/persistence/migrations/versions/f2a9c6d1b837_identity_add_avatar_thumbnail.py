"""identity: thumbnail of the profile picture

Revision ID: f2a9c6d1b837
Revises: e7b1d4a09c52
Create Date: 2027-01-01 17:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "f2a9c6d1b837"
down_revision = "e7b1d4a09c52"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_thumb_key", sa.String(length=35), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "avatar_thumb_key")
