"""In-memory fakes for the recipes ports (application-layer tests)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from uuid import UUID

from stovie.modules.recipes.application.dto import ListItem, ProcessedImage, RecipeQuery
from stovie.modules.recipes.application.use_cases import RecipeService
from stovie.modules.recipes.domain.model import RecipeImage, RecipeVersion, RecipeView
from stovie.platform.kernel.errors import ValidationFailed
from stovie.platform.kernel.events import Event
from stovie.platform.kernel.ids import SystemClock, Uuid7Generator


class FakeRepo:
    def __init__(self) -> None:
        self.recipes: dict[UUID, RecipeView] = {}
        self.versions_: dict[UUID, RecipeVersion] = {}
        self.images: dict[UUID, RecipeImage] = {}

    def add(self, view: RecipeView) -> None:
        self.recipes[view.recipe.id] = view
        self.add_version(view.version)

    def get(self, recipe_id: UUID, viewer: UUID | None = None) -> RecipeView | None:
        v = self.recipes.get(recipe_id)
        if v is None or v.recipe.deleted_at:
            return None
        imgs = sorted((i for i in self.images.values() if i.recipe_id == recipe_id), key=lambda i: i.position)
        return RecipeView(
            v.recipe,
            self.versions_[v.recipe.current_version_id],
            [i for i in imgs if not i.is_step],
            step_files=[i for i in imgs if i.is_step],
        )

    def update_recipe(self, view: RecipeView) -> None:
        self.recipes[view.recipe.id] = view

    def add_version(self, version: RecipeVersion) -> None:
        self.versions_[version.id] = version

    def get_version(self, recipe_id: UUID, version_id: UUID) -> RecipeVersion | None:
        v = self.versions_.get(version_id)
        return v if v and v.recipe_id == recipe_id else None

    def versions(self, recipe_id: UUID) -> list[RecipeVersion]:
        return sorted(
            (v for v in self.versions_.values() if v.recipe_id == recipe_id), key=lambda v: -v.version_no
        )

    def add_image(self, image: RecipeImage) -> None:
        self.images[image.id] = image

    def delete_image(self, image_id: UUID) -> None:
        self.images.pop(image_id, None)

    def save_image_order(self, images: list[RecipeImage]) -> None:
        for i in images:
            self.images[i.id] = i

    def get_image(self, image_id: UUID) -> RecipeImage | None:
        return self.images.get(image_id)

    def set_favorite(self, recipe_id: UUID, user_id: UUID, favorite: bool) -> None:
        self.recipes[recipe_id].recipe.is_favorite = favorite

    def mark_viewed(self, recipe_id: UUID, user_id: UUID, at: datetime) -> None:
        self.recipes[recipe_id].recipe.last_viewed_at = at

    def find_by_source_url(self, url: str, viewer: UUID) -> UUID | None:
        return next(
            (
                r
                for r, v in self.recipes.items()
                if v.recipe.source_url == url and v.recipe.readable_by(viewer)
            ),
            None,
        )

    def search(
        self, query: RecipeQuery, viewer: UUID, limit: int, after: tuple[str, UUID] | None
    ) -> list[ListItem]:
        return []

    def tag_counts(self, viewer: UUID) -> list[tuple[str, int]]:
        return []

    def owned_ids(self, owner: UUID) -> list[UUID]:
        return [i for i, v in self.recipes.items() if v.recipe.created_by == owner]


class FakeUow:
    def __init__(self, repo: FakeRepo, events: list[Event]) -> None:
        self.recipes = repo
        self._pending: list[Event] = []
        self._events = events

    def collect(self, event: Event) -> None:
        self._pending.append(event)

    def commit(self) -> None:
        self._events.extend(self._pending)
        self._pending = []

    def rollback(self) -> None:
        self._pending = []

    def __enter__(self) -> FakeUow:
        return self

    def __exit__(self, *exc: object) -> None:
        if exc[0]:
            self.rollback()


class FakeBlobs:
    def __init__(self) -> None:
        self.data: dict[str, bytes] = {}

    def put(self, data: bytes) -> str:
        key = f"{len(self.data):02x}/{len(self.data):032x}"
        self.data[key] = data
        return key

    def get(self, key: str) -> bytes:
        return self.data[key]

    def delete(self, key: str) -> None:
        self.data.pop(key, None)


class FakeProcessor:
    def process(self, data: bytes) -> ProcessedImage:
        if data == b"bad":
            raise ValidationFailed("nein", code="image_invalid")
        return ProcessedImage(data, "image/webp", 10, 10)


class FakeNames:
    def display_names(self, user_ids):  # type: ignore[no-untyped-def]
        return dict.fromkeys(user_ids, "Anna")


class World:
    def __init__(self) -> None:
        self.repo, self.events, self.blobs = FakeRepo(), [], FakeBlobs()
        self.service = RecipeService(
            lambda: FakeUow(self.repo, self.events),
            self.blobs,
            FakeProcessor(),
            FakeNames(),
            SystemClock(),
            Uuid7Generator(),
        )


__all__ = ["World", "replace"]
