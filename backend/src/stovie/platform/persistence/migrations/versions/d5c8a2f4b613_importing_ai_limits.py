"""importing: monthly AI limit per user

Revision ID: d5c8a2f4b613
Revises: a6d3f19c8e52
Create Date: 2027-01-01 12:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "d5c8a2f4b613"
down_revision = "a6d3f19c8e52"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_ai_limit",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("monthly_limit", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_import_ai_limit")),
    )


def downgrade() -> None:
    op.drop_table("import_ai_limit")
