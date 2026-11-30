"""Cursor paging, same shape everywhere: `{"items": [...], "next_cursor": str | null}`."""

from __future__ import annotations

import base64
import json
from collections.abc import Callable, Sequence
from typing import Annotated, Any

from fastapi import Query
from pydantic import BaseModel

from stovie.platform.kernel.errors import ValidationFailed

MAX_LIMIT = 100


class Page[T](BaseModel):
    items: list[T]
    next_cursor: str | None = None


def encode_cursor(values: dict[str, Any]) -> str:
    raw = json.dumps(values, separators=(",", ":"), sort_keys=True).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str | None) -> dict[str, Any] | None:
    """Returns the key values or None for the first page. Cursors are opaque, never trusted as SQL."""
    if not cursor:
        return None
    try:
        data = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
    except ValueError as exc:
        raise ValidationFailed("Invalid cursor", code="invalid_cursor") from exc
    if not isinstance(data, dict):
        raise ValidationFailed("Invalid cursor", code="invalid_cursor")
    return data


class PageParams(BaseModel):
    limit: int = 20
    cursor: str | None = None


def page_params(
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 20,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
) -> PageParams:
    """FastAPI dependency: `params: Annotated[PageParams, Depends(page_params)]`."""
    return PageParams(limit=limit, cursor=cursor)


def make_page[T](rows: Sequence[T], limit: int, cursor_of: Callable[[T], dict[str, Any]]) -> Page[T]:
    """Pass `limit + 1` rows from the query; the extra row only signals that another page exists."""
    items = list(rows[:limit])
    next_cursor = encode_cursor(cursor_of(items[-1])) if len(rows) > limit else None
    return Page(items=items, next_cursor=next_cursor)
