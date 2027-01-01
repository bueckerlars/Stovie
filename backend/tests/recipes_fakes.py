"""In-memory fakes for the recipes ports (application-layer tests)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from uuid import UUID

from stovie.modules.recipes.application.dto import ListItem, RecipeLines, RecipeQuery
from stovie.modules.recipes.application.use_cases import RecipeService
from stovie.modules.recipes.domain.model import RecipeImage, RecipeVersion, RecipeView
from stovie.platform.kernel.errors import ValidationFailed
from stovie.platform.kernel.events import Event
from stovie.platform.kernel.ids import SystemClock, Uuid7Generator
from stovie.platform.storage.images import ProcessedImage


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

    def _lines(self, owner):  # type: ignore[no-untyped-def]
        for v in self.recipes.values():
            if not v.recipe.deleted_at and owner in (None, v.recipe.created_by):
                version = self.versions_[v.recipe.current_version_id]
                for i in version.content.ingredients:
                    yield v.recipe, version, i

    def lines_for(self, query, viewer):  # type: ignore[no-untyped-def]
        """Filters are the SQL adapter's; this returns what the viewer may read."""
        found: dict[UUID, RecipeLines] = {}
        for r, version, line in self._lines(None):
            if r.readable_by(viewer):
                c = version.content
                item = ListItem(
                    r.id, r.title, c.description, c.servings, c.prep_min, c.cook_min, r.tags, r.is_favorite,
                    r.created_at, None, "", r.created_by, r.visibility,
                )  # fmt: skip
                found.setdefault(r.id, RecipeLines(item, version.id, [])).lines.append(line)
        return list(found.values())

    def ingredient_names(self, owner, *, unlinked=False):  # type: ignore[no-untyped-def]
        names: dict[UUID, dict[str, int]] = {}
        for r, _, line in self._lines(owner):
            if not (unlinked and line.ingredient_id):
                mine = names.setdefault(r.created_by, {})
                mine[line.name] = mine.get(line.name, 0) + 1
        return names

    def link_ingredients(self, owner, names, ingredient_id, *, unlinked=False):  # type: ignore[no-untyped-def]
        changed = 0
        for _, version, line in list(self._lines(owner)):
            if line.name in names and not (unlinked and line.ingredient_id):
                old = self.versions_[version.id]
                lines = tuple(
                    replace(i, ingredient_id=ingredient_id) if i == line else i
                    for i in old.content.ingredients
                )
                self.versions_[version.id] = replace(old, content=replace(old.content, ingredients=lines))
                changed += 1
        return changed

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
        self.foods: dict[str, UUID] = {}  # the catalogue: name to id
        self.service = RecipeService(
            lambda: FakeUow(self.repo, self.events),
            self.blobs,
            FakeProcessor(),
            FakeNames(),
            SystemClock(),
            Uuid7Generator(),
            match=self.match,
        )

    def match(self, names, owner):  # type: ignore[no-untyped-def]
        return {n: self.foods.get(n) for n in names}


__all__ = ["World", "replace"]
