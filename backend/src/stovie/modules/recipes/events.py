"""Events published by recipes (IDs only). The search index is the first subscriber."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from stovie.platform.kernel.events import Event


@dataclass(frozen=True, kw_only=True)
class RecipeCreated(Event):
    recipe_id: UUID
    version_id: UUID


@dataclass(frozen=True, kw_only=True)
class RecipeVersionCreated(Event):
    recipe_id: UUID
    version_id: UUID
    version_no: int


@dataclass(frozen=True, kw_only=True)
class RecipeDeleted(Event):
    recipe_id: UUID


@dataclass(frozen=True, kw_only=True)
class RecipeRestored(Event):
    """An old version was restored; `version_id` is the new version created from it."""

    recipe_id: UUID
    version_id: UUID
    restored_from_version_id: UUID
