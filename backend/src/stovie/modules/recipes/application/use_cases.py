"""Recipe use cases. Everything is household-shared, so being authenticated is the only authorization
(the router has already required an actor); `by` is stored as the editor."""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, replace
from decimal import Decimal
from typing import Any
from uuid import UUID

from stovie.modules.ingredients import api as ingredients
from stovie.modules.recipes.application.dto import (
    ExportFormat,
    IngredientInput,
    ListItem,
    RecipeDraft,
    RecipeQuery,
    ScaledLine,
    VersionInfo,
)
from stovie.modules.recipes.application.export import (
    EXPORT_VERSION,
    slug,
    to_jsonld,
    to_markdown,
)
from stovie.modules.recipes.application.formatting import scale_line
from stovie.modules.recipes.application.ports import ImageProcessor, RecipesUow, UserNames
from stovie.modules.recipes.domain.model import (
    MAX_IMAGES,
    Content,
    IngredientLine,
    Recipe,
    RecipeImage,
    RecipeVersion,
    RecipeView,
    apply_changes,
    clean_tags,
    clean_title,
    next_version,
    reordered,
)
from stovie.modules.recipes.events import RecipeCreated, RecipeDeleted, RecipeRestored, RecipeVersionCreated
from stovie.platform.kernel.errors import NotFoundError, ValidationFailed
from stovie.platform.kernel.ids import Clock, IdGenerator
from stovie.platform.storage.blob import BlobStorage

MAX_IMAGE_BYTES = 15 * 1024 * 1024
_CONTENT_KEYS = {"description", "servings", "prep_min", "cook_min", "ingredients", "steps", "note"}
_IMAGE_EXT = {"image/webp": "webp", "image/jpeg": "jpg", "image/png": "png"}


def clean_source_url(url: str | None) -> str | None:
    url = (url or "").strip() or None
    if url and not url.lower().startswith(("http://", "https://")):
        raise ValidationFailed("Die Quelle muss ein http- oder https-Link sein.", code="invalid_source_url")
    return url


def to_line(i: IngredientInput) -> IngredientLine:
    raw, name = i.raw_text.strip(), i.name.strip()
    group = (i.group or "").strip() or None
    if name:
        return IngredientLine(raw or name, name, i.quantity, i.quantity_max, i.unit, i.note, group)
    if not raw:
        raise ValidationFailed("Eine Zutat braucht einen Text.", code="ingredient_empty")
    p = ingredients.parse_line(raw)
    return IngredientLine(p.raw_text, p.name or raw, p.quantity, p.quantity_max, p.unit, p.note, group)


def _clean_steps(steps: Sequence[str]) -> tuple[str, ...]:
    return tuple(s.strip() for s in steps if s.strip())


def _content(d: RecipeDraft) -> Content:
    return Content(
        title=clean_title(d.title),
        tags=tuple(clean_tags(list(d.tags))),
        source_url=clean_source_url(d.source_url),
        source_text=(d.source_text or "").strip() or None,
        description=d.description,
        servings=d.servings,
        prep_min=d.prep_min,
        cook_min=d.cook_min,
        ingredients=tuple(to_line(i) for i in d.ingredients),
        steps=_clean_steps(d.steps),
        note=d.note,
    )


@dataclass
class ExportFile:
    data: bytes
    media_type: str
    filename: str


class RecipeService:
    def __init__(
        self,
        uow: Callable[[], RecipesUow],
        blobs: BlobStorage,
        images: ImageProcessor,
        names: UserNames,
        clock: Clock,
        ids: IdGenerator,
    ) -> None:
        self._uow, self._blobs, self._images = uow, blobs, images
        self._names, self._clock, self._ids = names, clock, ids

    # --- writes -----------------------------------------------------------------------------------

    def create(self, draft: RecipeDraft, by: UUID) -> UUID:
        now = self._clock.now()
        recipe_id, version_id = self._ids.new_id(), self._ids.new_id()
        content = _content(draft)
        version = next_version(
            None,
            version_id=version_id,
            recipe_id=recipe_id,
            content=content,
            change_summary=draft.change_summary,
            created_by=by,
            now=now,
        )
        recipe = Recipe(
            id=recipe_id,
            title=version.content.title,
            tags=list(version.content.tags),
            source_url=version.content.source_url,
            source_text=version.content.source_text,
            origin=draft.origin,
            is_favorite=False,
            current_version_id=version_id,
            created_at=now,
        )
        with self._uow() as uow:
            uow.recipes.add(RecipeView(recipe, version))
            uow.collect(RecipeCreated(recipe_id=recipe_id, version_id=version_id))
            uow.commit()
        return recipe_id

    def update(self, recipe_id: UUID, changes: dict[str, Any], by: UUID) -> RecipeView:
        """PATCH: replaces the given fields and always writes a new version."""
        summary = changes.get("change_summary")
        with self._uow() as uow:
            view = self._get(uow, recipe_id)
            r = view.recipe
            content = {k: changes[k] for k in _CONTENT_KEYS if k in changes}
            if "title" in changes:
                content["title"] = clean_title(changes["title"] or "")
            if "tags" in changes:
                content["tags"] = tuple(clean_tags(changes["tags"] or []))
            if "source_url" in changes:
                content["source_url"] = clean_source_url(changes["source_url"])
            if "source_text" in changes:
                content["source_text"] = (changes["source_text"] or "").strip() or None
            if "ingredients" in content:
                content["ingredients"] = tuple(to_line(i) for i in content["ingredients"] or [])
            if "steps" in content:
                content["steps"] = _clean_steps(content["steps"] or [])
            version = self._new_version(uow, view, apply_changes(view.version.content, content), summary, by)
            uow.collect(
                RecipeVersionCreated(recipe_id=r.id, version_id=version.id, version_no=version.version_no)
            )
            uow.commit()
            return RecipeView(r, version, view.images)

    def restore(self, recipe_id: UUID, version_id: UUID, by: UUID) -> RecipeView:
        """Copies an old version into a new one; history is never rewritten."""
        with self._uow() as uow:
            view = self._get(uow, recipe_id)
            old = uow.recipes.get_version(recipe_id, version_id)
            if old is None:
                raise NotFoundError()
            summary = f"Fassung {old.version_no} wiederhergestellt"
            version = self._new_version(uow, view, old.content, summary, by)
            uow.collect(
                RecipeVersionCreated(
                    recipe_id=recipe_id, version_id=version.id, version_no=version.version_no
                )
            )
            uow.collect(
                RecipeRestored(recipe_id=recipe_id, version_id=version.id, restored_from_version_id=old.id)
            )
            uow.commit()
            return RecipeView(view.recipe, version, view.images)

    def _new_version(
        self, uow: RecipesUow, view: RecipeView, content: Content, summary: str | None, by: UUID
    ) -> RecipeVersion:
        version = next_version(
            view.version,
            version_id=self._ids.new_id(),
            recipe_id=view.recipe.id,
            content=content,
            change_summary=summary,
            created_by=by,
            now=self._clock.now(),
        )
        r = view.recipe
        r.current_version_id = version.id
        r.title, r.tags = content.title, list(content.tags)  # denormalised copy of the current version
        r.source_url, r.source_text = content.source_url, content.source_text
        uow.recipes.add_version(version)
        uow.recipes.update_recipe(view)
        return version

    def duplicate(self, recipe_id: UUID, by: UUID) -> UUID:
        with self._uow() as uow:
            src = self._get(uow, recipe_id)
        r = src.recipe
        new_id = self.create(
            RecipeDraft(
                title=f"{r.title} (Kopie)"[:200],
                tags=r.tags,
                source_url=r.source_url,
                source_text=r.source_text,
                origin=r.origin,
                change_summary=f"Kopie von „{r.title}“"[:300],
                ingredients=[IngredientInput(**asdict(i)) for i in src.version.content.ingredients],
                **{k: getattr(src.version.content, k) for k in _CONTENT_KEYS if k != "ingredients"},
            ),
            by,
        )
        for img in src.images:
            self._store_image(new_id, self._blobs.get(img.blob_path), img.mime, img.width, img.height)
        return new_id

    def set_favorite(self, recipe_id: UUID, favorite: bool) -> None:
        with self._uow() as uow:
            view = self._get(uow, recipe_id)
            view.recipe.is_favorite = favorite
            uow.recipes.update_recipe(view)
            uow.commit()

    def delete(self, recipe_id: UUID) -> None:
        with self._uow() as uow:
            view = self._get(uow, recipe_id)
            view.recipe.deleted_at = self._clock.now()
            uow.recipes.update_recipe(view)
            uow.collect(RecipeDeleted(recipe_id=recipe_id))
            uow.commit()

    # --- images -----------------------------------------------------------------------------------

    def add_image(self, recipe_id: UUID, data: bytes) -> RecipeImage:
        if len(data) > MAX_IMAGE_BYTES:
            raise ValidationFailed("Das Bild ist größer als 15 MB.", code="image_too_large")
        with self._uow() as uow:
            if len(self._get(uow, recipe_id).images) >= MAX_IMAGES:
                raise ValidationFailed(f"Maximal {MAX_IMAGES} Bilder pro Rezept.", code="too_many_images")
        p = self._images.process(data)
        return self._store_image(recipe_id, p.data, p.mime, p.width, p.height)

    def _store_image(self, recipe_id: UUID, data: bytes, mime: str, width: int, height: int) -> RecipeImage:
        key = self._blobs.put(data)
        try:
            with self._uow() as uow:
                view = self._get(uow, recipe_id)
                image = RecipeImage(self._ids.new_id(), recipe_id, key, mime, width, height, len(view.images))
                uow.recipes.add_image(image)
                uow.commit()
        except Exception:
            self._blobs.delete(key)
            raise
        return image

    def delete_image(self, recipe_id: UUID, image_id: UUID) -> None:
        with self._uow() as uow:
            view = self._get(uow, recipe_id)
            image = next((i for i in view.images if i.id == image_id), None)
            if image is None:
                raise NotFoundError()
            uow.recipes.delete_image(image_id)
            rest = [replace(i, position=n) for n, i in enumerate(x for x in view.images if x.id != image_id)]
            uow.recipes.save_image_order(rest)
            uow.commit()
        self._blobs.delete(image.blob_path)

    def reorder_images(self, recipe_id: UUID, order: list[UUID]) -> list[RecipeImage]:
        with self._uow() as uow:
            images = reordered(self._get(uow, recipe_id).images, order)
            uow.recipes.save_image_order(images)
            uow.commit()
        return images

    def media(self, image_id: UUID) -> tuple[bytes, str]:
        with self._uow() as uow:
            image = uow.recipes.get_image(image_id)
        if image is None:
            raise NotFoundError()
        try:
            return self._blobs.get(image.blob_path), image.mime
        except KeyError:
            raise NotFoundError() from None

    # --- reads ------------------------------------------------------------------------------------

    def _get(self, uow: RecipesUow, recipe_id: UUID) -> RecipeView:
        view = uow.recipes.get(recipe_id)
        if view is None:
            raise NotFoundError()
        return view

    def get(self, recipe_id: UUID, *, mark_viewed: bool = False) -> RecipeView:
        with self._uow() as uow:
            view = self._get(uow, recipe_id)
            if mark_viewed:
                view.recipe.last_viewed_at = self._clock.now()
                uow.recipes.update_recipe(view)
                uow.commit()
            return view

    def scaled(self, view: RecipeView, servings: int) -> list[ScaledLine]:
        base = view.version.content.servings
        if not base:
            raise ValidationFailed("Das Rezept hat keine Portionsangabe.", code="servings_unknown")
        factor = Decimal(servings) / Decimal(base)
        return [scale_line(i, factor) for i in view.version.content.ingredients]

    def versions(self, recipe_id: UUID) -> list[VersionInfo]:
        with self._uow() as uow:
            view = self._get(uow, recipe_id)
            versions = uow.recipes.versions(recipe_id)
        names = self._names.display_names({v.created_by for v in versions})
        return [
            VersionInfo(
                v.id, v.version_no, v.created_at, v.created_by, names.get(v.created_by), v.change_summary,
                v.id == view.recipe.current_version_id, v.content.title,
            )
            for v in versions
        ]  # fmt: skip

    def search(self, query: RecipeQuery, limit: int, after: tuple[str, UUID] | None) -> list[ListItem]:
        with self._uow() as uow:
            return uow.recipes.search(query, limit + 1, after)

    def tags(self) -> list[tuple[str, int]]:
        with self._uow() as uow:
            return uow.recipes.tag_counts()

    def find_by_source_url(self, url: str) -> UUID | None:
        with self._uow() as uow:
            return uow.recipes.find_by_source_url(url)

    # --- export -----------------------------------------------------------------------------------

    def export_one(self, recipe_id: UUID, fmt: ExportFormat) -> ExportFile:
        view = self.get(recipe_id)
        name = slug(view.recipe.title)
        if fmt is ExportFormat.MD:
            return ExportFile(to_markdown(view).encode(), "text/markdown; charset=utf-8", f"{name}.md")
        data = json.dumps(to_jsonld(view), ensure_ascii=False, indent=2).encode()
        return ExportFile(data, "application/ld+json", f"{name}.jsonld")

    def export_all(self) -> ExportFile:
        """One ZIP in memory: recipes/*.jsonld, images/<recipe>/<n>.<ext>, manifest.json (homelab scale)."""
        with self._uow() as uow:
            views = [v for i in uow.recipes.all_ids() if (v := uow.recipes.get(i))]
        buf = io.BytesIO()
        entries = []
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for v in views:
                rid = str(v.recipe.id)
                paths = []
                for n, img in enumerate(v.images, 1):
                    try:
                        data = self._blobs.get(img.blob_path)
                    except KeyError:
                        continue
                    path = f"images/{rid}/{n}.{_IMAGE_EXT.get(img.mime, 'bin')}"
                    z.writestr(path, data)
                    paths.append(path)
                file = f"recipes/{slug(v.recipe.title)}-{rid[:8]}.jsonld"
                # recipe files sit one level down, so image urls are relative to them
                z.writestr(
                    file, json.dumps(to_jsonld(v, [f"../{p}" for p in paths]), ensure_ascii=False, indent=2)
                )
                entries.append({"id": rid, "title": v.recipe.title, "file": file, "images": paths})
            manifest = {
                "stovie_export_version": EXPORT_VERSION,
                "exported_at": self._clock.now().isoformat(),
                "recipes": entries,
            }
            z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        return ExportFile(buf.getvalue(), "application/zip", "stovie-export.zip")
