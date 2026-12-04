"""recipes: tags start with a capital letter

Revision ID: a1c4e8f20b57
Revises: 7f3d2a9c41b8
Create Date: 2026-12-04 20:00:00.000000
"""

import json

import sqlalchemy as sa
from alembic import op

revision = "a1c4e8f20b57"
down_revision = "7f3d2a9c41b8"
branch_labels = None
depends_on = None


def _capitalised(tags: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for t in tags:
        seen.setdefault(t.casefold(), t[:1].upper() + t[1:])
    return list(seen.values())


def upgrade() -> None:
    db = op.get_bind()
    for name in ("recipes", "recipe_versions"):
        table = sa.table(name, sa.column("id"), sa.column("tags", sa.String))
        for row_id, raw in db.execute(sa.select(table.c.id, table.c.tags)).fetchall():
            tags = json.loads(raw) if raw else None
            if tags and (new := _capitalised(tags)) != tags:
                db.execute(table.update().where(table.c.id == row_id).values(tags=json.dumps(new)))


def downgrade() -> None:
    pass  # the old spelling is not kept
