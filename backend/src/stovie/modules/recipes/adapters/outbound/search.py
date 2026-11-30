"""FTS5 helpers. The table is created by the migration; queries are built here with bound parameters."""

from __future__ import annotations

from sqlalchemy import Column, MetaData, String, Table

# Separate MetaData: the virtual table is not managed by Alembic autogenerate.
fts = Table(
    "recipe_fts",
    MetaData(),
    Column("recipe_id", String),
    Column("title", String),
    Column("ingredients", String),
    Column("steps", String),
    Column("tags", String),
)

MAX_TOKENS = 10
MAX_TOKEN_LEN = 64


def match_expression(q: str) -> str | None:
    """Every token becomes a quoted phrase (inner quotes doubled), so users cannot inject FTS operators.
    The last token also matches as a prefix. Tokens without a letter or digit are dropped (they match
    nothing). Returns None when nothing searchable is left. The result is always bound as a parameter."""
    tokens = [t.replace("\x00", "")[:MAX_TOKEN_LEN] for t in q.split()]
    tokens = [t for t in tokens if any(c.isalnum() for c in t)][:MAX_TOKENS]
    if not tokens:
        return None
    phrases = ['"' + t.replace('"', '""') + '"' for t in tokens]
    phrases[-1] += "*"
    return " ".join(phrases)
