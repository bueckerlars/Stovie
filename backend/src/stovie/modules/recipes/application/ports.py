"""Ports of the recipes application layer."""

from __future__ import annotations

from collections.abc import Collection
from datetime import datetime
from types import TracebackType
from typing import Protocol, Self
from uuid import UUID

from stovie.modules.recipes.application.dto import (
    ListItem,
    RecipeLines,
    RecipeQuery,
    Sort,
)
from stovie.modules.recipes.domain.model import RecipeImage, RecipeShare, RecipeVersion, RecipeView
from stovie.platform.kernel.events import Event
from stovie.platform.storage.images import ProcessedImage


class RecipeRepository(Protocol):
    """Soft-deleted recipes do not exist for any method here."""

    def add(self, view: RecipeView) -> None: ...  # recipe + its first version
    # Access is not checked here (see `access.py`). `viewer` fills the per-user flags.
    def get(self, recipe_id: UUID, viewer: UUID | None = None) -> RecipeView | None: ...
    def update_recipe(self, view: RecipeView) -> None: ...  # recipe columns only, not the per-user flags
    def set_favorite(self, recipe_id: UUID, user_id: UUID, favorite: bool) -> None: ...
    def mark_viewed(self, recipe_id: UUID, user_id: UUID, at: datetime) -> None: ...
    def add_version(self, version: RecipeVersion) -> None: ...
    def get_version(self, recipe_id: UUID, version_id: UUID) -> RecipeVersion | None: ...
    def versions(self, recipe_id: UUID) -> list[RecipeVersion]: ...  # newest first
    def add_image(self, image: RecipeImage) -> None: ...
    def delete_image(self, image_id: UUID) -> None: ...
    def save_image_order(self, images: list[RecipeImage]) -> None: ...
    def get_image(self, image_id: UUID) -> RecipeImage | None: ...
    def find_by_source_url(self, url: str, viewer: UUID) -> UUID | None: ...  # only recipes `viewer` may read
    def search(
        self, query: RecipeQuery, viewer: UUID, limit: int, after: tuple[str, UUID] | None
    ) -> list[ListItem]: ...  # only recipes `viewer` may read; `limit` rows, cursor is (sort_key, id)
    def tag_counts(self, viewer: UUID) -> list[tuple[str, int]]: ...  # over recipes `viewer` may read
    def owned_ids(self, owner: UUID) -> list[UUID]: ...
    def lines_for(self, query: RecipeQuery, viewer: UUID) -> list[RecipeLines]:
        """Every hit of `search` with the lines of its current version, in their order."""

    def ingredient_names(self, owner: UUID | None, *, unlinked: bool = False) -> dict[UUID, dict[str, int]]:
        """Per owner: the names in current versions as typed, with their number of lines.
        `unlinked`: only lines without a catalogue id."""

    def link_ingredients(
        self, owner: UUID, names: Collection[str], ingredient_id: UUID | None, *, unlinked: bool = False
    ) -> int:
        """Sets the id on the lines with these names in the owner's current versions; how many changed."""


class ShareRepository(Protocol):
    def add(self, share: RecipeShare) -> None: ...
    def update(self, share: RecipeShare) -> None: ...
    def get(self, recipe_id: UUID, share_id: UUID) -> RecipeShare | None: ...
    def by_slug(self, slug: str) -> RecipeShare | None: ...  # any state, revoked included
    def for_recipe(self, recipe_id: UUID) -> list[RecipeShare]: ...  # newest first


class RecipesUow(Protocol):
    @property
    def recipes(self) -> RecipeRepository: ...

    @property
    def shares(self) -> ShareRepository: ...

    def collect(self, event: Event) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def __enter__(self) -> Self: ...
    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None: ...


class ImageProcessor(Protocol):
    def process(self, data: bytes) -> ProcessedImage: ...  # raises ValidationFailed (German message)


class UserNames(Protocol):
    def display_names(self, user_ids: Collection[UUID]) -> dict[UUID, str]: ...


__all__ = ["ImageProcessor", "RecipeRepository", "RecipesUow", "Sort", "UserNames"]
