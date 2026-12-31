"""Ports of the ingredients application layer."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from types import TracebackType
from typing import Protocol, Self
from uuid import UUID


class Source(StrEnum):
    """Where a mapping came from."""

    CATALOG = "catalog"
    MODEL = "model"
    USER = "user"


@dataclass(frozen=True, slots=True)
class Alias:
    """What one user's name means. No `ingredient_id`: known to be in no catalogue entry."""

    ingredient_id: UUID | None
    source: Source  # MODEL or USER


class AliasRepository(Protocol):
    """Aliases are private: every call is for one user."""

    def for_user(self, user_id: UUID) -> dict[str, Alias]: ...  # by normalised name
    def add_missing(self, user_id: UUID, aliases: Mapping[str, Alias], at: datetime) -> None:
        """Keeps the aliases that exist already."""

    def put(self, user_id: UUID, name: str, alias: Alias, at: datetime) -> None: ...  # replaces


class IngredientsUow(Protocol):
    @property
    def aliases(self) -> AliasRepository: ...

    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def __enter__(self) -> Self: ...
    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None: ...
