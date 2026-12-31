"""Recipe use cases. Authorization lives here (ADR-0017): a recipe is readable by its owner, and by every
logged-in user when public; only the owner changes it. See `access.py`."""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from decimal import Decimal
from typing import Any
from uuid import UUID

from stovie.modules.ingredients import api as ingredients
from stovie.modules.recipes.application.access import Actor, owned, readable
from stovie.modules.recipes.application.dto import (
    ExportFormat,
    IngredientInput,
    ListItem,
    RecipeDraft,
    RecipeLines,
    RecipeQuery,
    ScaledLine,
    VersionDetail,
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
    MAX_STEP_IMAGES,
    Content,
    IngredientLine,
    Recipe,
    RecipeImage,
    RecipeVersion,
    RecipeView,
    StepIngredients,
    Visibility,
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
_CONTENT_KEYS = {
    "description",
    "servings",
    "prep_min",
    "cook_min",
    "ingredients",
    "steps",
    "step_ingredients",
    "note",
}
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


def _clean_steps(
    steps: Sequence[str],
    images: Sequence[UUID | None] = (),
    picks: Sequence[StepIngredients | None] = (),
) -> tuple[tuple[str, ...], tuple[UUID | None, ...], tuple[StepIngredients | None, ...]]:
    """Drops empty steps together with their image and ingredient slots."""
    if images and len(images) != len(steps):
        raise ValidationFailed(
            "Schritte und Schrittbilder passen nicht zusammen.", code="invalid_step_images"
        )
    if picks and len(picks) != len(steps):
        raise ValidationFailed(
            "Schritte und Zutatenauswahl passen nicht zusammen.", code="invalid_step_ingredients"
        )
    kept = [
        (text.strip(), images[n] if images else None, picks[n] if picks else None)
        for n, text in enumerate(steps)
        if text.strip()
    ]
    ids = tuple(i for _, i, _ in kept)
    chosen = tuple(c for _, _, c in kept)
    return (
        tuple(t for t, _, _ in kept),
        ids if any(ids) else (),
        chosen if any(chosen) else (),
    )


def _clean_picks(
    picks: Sequence[StepIngredients | None], ingredient_lines: Sequence[IngredientLine]
) -> tuple[StepIngredients | None, ...]:
    """Checks the picks against the ingredients; an empty pick means automatic."""
    groups = {i.group for i in ingredient_lines}
    out: list[StepIngredients | None] = []
    for pick in picks:
        if pick is None or not (pick.lines or pick.groups):
            out.append(None)
            continue
        names = tuple(dict.fromkeys(g.strip() for g in pick.groups))
        if any(not 0 <= n < len(ingredient_lines) for n in pick.lines) or any(g not in groups for g in names):
            raise ValidationFailed(
                "Die Zutatenauswahl passt nicht zu den Zutaten.", code="invalid_step_ingredients"
            )
        out.append(StepIngredients(tuple(sorted(set(pick.lines))), names))
    return tuple(out) if any(out) else ()


def _content(d: RecipeDraft, known_tags: list[str]) -> Content:
    lines = tuple(to_line(i) for i in d.ingredients)
    steps, _, picks = _clean_steps(d.steps, picks=d.step_ingredients)
    return Content(
        title=clean_title(d.title),
        tags=tuple(clean_tags(list(d.tags), known_tags)),
        source_url=clean_source_url(d.source_url),
        source_text=(d.source_text or "").strip() or None,
        description=d.description,
        servings=d.servings,
        prep_min=d.prep_min,
        cook_min=d.cook_min,
        ingredients=lines,
        steps=steps,
        step_ingredients=_clean_picks(picks, lines),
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
        match: Callable[[Iterable[str], UUID], Mapping[str, UUID | None]] = ingredients.match_names,
    ) -> None:
        self._uow, self._blobs, self._images = uow, blobs, images
        self._names, self._clock, self._ids, self._match = names, clock, ids, match

    # --- writes -----------------------------------------------------------------------------------

    def create(self, draft: RecipeDraft, by: UUID, step_images: Sequence[RecipeImage | None] = ()) -> UUID:
        """`step_images` (one per step, used by duplicate) are copied into the new recipe."""
        now = self._clock.now()
        recipe_id, version_id = self._ids.new_id(), self._ids.new_id()
        content = self._linked(_content(draft, self.tag_names(by)), by)
        copies = [
            None
            if i is None
            else replace(
                i,
                id=self._ids.new_id(),
                recipe_id=recipe_id,
                blob_path=self._blobs.put(self._blobs.get(i.blob_path)),
            )
            for i in step_images
        ]
        if any(copies):
            content = replace(content, step_images=tuple(None if c is None else c.id for c in copies))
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
            created_by=by,
            visibility=draft.visibility,
        )
        with self._uow() as uow:
            uow.recipes.add(RecipeView(recipe, version))
            for image in filter(None, copies):
                uow.recipes.add_image(image)
            uow.collect(RecipeCreated(recipe_id=recipe_id, version_id=version_id))
            uow.commit()
        return recipe_id

    def update(self, recipe_id: UUID, changes: dict[str, Any], actor: Actor) -> RecipeView:
        """PATCH: replaces the given fields and always writes a new version. Owner only."""
        summary, by = changes.get("change_summary"), actor.id
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)
            r = view.recipe
            content = {k: changes[k] for k in _CONTENT_KEYS if k in changes}
            if "title" in changes:
                content["title"] = clean_title(changes["title"] or "")
            if "tags" in changes:
                tag_names = [name for name, _ in uow.recipes.tag_counts(by)]
                content["tags"] = tuple(clean_tags(changes["tags"] or [], tag_names))
            if "source_url" in changes:
                content["source_url"] = clean_source_url(changes["source_url"])
            if "source_text" in changes:
                content["source_text"] = (changes["source_text"] or "").strip() or None
            if "ingredients" in content:
                content["ingredients"] = tuple(to_line(i) for i in content["ingredients"] or [])
            content.pop("step_ingredients", None)
            if {"steps", "ingredients", "step_images", "step_ingredients"} & changes.keys():
                old = view.version.content
                steps = (content.get("steps") or []) if "steps" in content else list(old.steps)
                lines = content.get("ingredients", old.ingredients)
                same_steps = _clean_steps(steps)[0] == old.steps
                images = changes.get("step_images")
                if images is None:  # not sent: keep them only while the steps stay the same
                    images = old.step_images if same_steps else ()
                known = {i.id for i in view.step_files}
                if any(i is not None and i not in known for i in images):
                    raise ValidationFailed("Unbekanntes Schrittbild.", code="invalid_step_images")
                picks = changes.get("step_ingredients")
                if picks is None:  # positions only stay right while steps and ingredients do
                    same = same_steps and [(i.name, i.group) for i in lines] == [
                        (i.name, i.group) for i in old.ingredients
                    ]
                    picks = old.step_ingredients if same else ()
                content["steps"], content["step_images"], picks = _clean_steps(steps, images, picks)
                content["step_ingredients"] = _clean_picks(picks, lines)
            version = self._new_version(uow, view, apply_changes(view.version.content, content), summary, by)
            uow.collect(
                RecipeVersionCreated(recipe_id=r.id, version_id=version.id, version_no=version.version_no)
            )
            uow.commit()
            return self._named(replace(view, version=version))

    def restore(self, recipe_id: UUID, version_id: UUID, actor: Actor) -> RecipeView:
        """Copies an old version into a new one; history is never rewritten. Owner only."""
        by = actor.id
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)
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
            return self._named(replace(view, version=version))

    def _linked(self, content: Content, owner: UUID) -> Content:
        """Sets every line's catalogue id from its name. The typed text stays."""
        ids = self._match([i.name for i in content.ingredients], owner)
        lines = tuple(replace(i, ingredient_id=ids[i.name]) for i in content.ingredients)
        return replace(content, ingredients=lines)

    def _new_version(
        self, uow: RecipesUow, view: RecipeView, content: Content, summary: str | None, by: UUID
    ) -> RecipeVersion:
        content = self._linked(content, by)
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

    def duplicate(self, recipe_id: UUID, actor: Actor) -> UUID:
        """A private copy owned by the actor; the owner's private note stays behind."""
        with self._uow() as uow:
            src = readable(uow, recipe_id, actor)
        r, by = src.recipe, actor.id
        keep = _CONTENT_KEYS if r.created_by == by else _CONTENT_KEYS - {"note"}
        new_id = self.create(
            RecipeDraft(
                title=f"{r.title} (Kopie)"[:200],
                tags=r.tags,
                source_url=r.source_url,
                source_text=r.source_text,
                origin=r.origin,
                change_summary=f"Kopie von „{r.title}“"[:300],
                ingredients=[
                    IngredientInput(**{k: v for k, v in asdict(i).items() if k != "ingredient_id"})
                    for i in src.version.content.ingredients
                ],
                **{k: getattr(src.version.content, k) for k in keep if k != "ingredients"},
            ),
            by,
            src.step_images(),
        )
        for img in src.images:
            self._store_image(new_id, self._blobs.get(img.blob_path), img.mime, img.width, img.height)
        return new_id

    def set_favorite(self, recipe_id: UUID, favorite: bool, actor: Actor) -> None:
        """Per user: favouriting someone else's public recipe changes nothing for its owner."""
        with self._uow() as uow:
            readable(uow, recipe_id, actor)
            uow.recipes.set_favorite(recipe_id, actor.id, favorite)
            uow.commit()

    def set_visibility(self, recipe_id: UUID, visibility: Visibility, actor: Actor) -> RecipeView:
        """Owner only. Not a content change, so no new version."""
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)
            view.recipe.visibility = visibility
            uow.recipes.update_recipe(view)
            uow.commit()
            return self._named(view)

    def delete(self, recipe_id: UUID, actor: Actor) -> None:
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)
            view.recipe.deleted_at = self._clock.now()
            uow.recipes.update_recipe(view)
            uow.collect(RecipeDeleted(recipe_id=recipe_id))
            uow.commit()

    # --- images -----------------------------------------------------------------------------------

    def process_image(self, data: bytes) -> bytes:
        return self._images.process(data).data

    def add_image(self, recipe_id: UUID, data: bytes, actor: Actor) -> RecipeImage:
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)  # before anything about the payload is revealed
            if len(data) > MAX_IMAGE_BYTES:
                raise ValidationFailed("Das Bild ist größer als 15 MB.", code="image_too_large")
            if len(view.images) >= MAX_IMAGES:
                raise ValidationFailed(f"Maximal {MAX_IMAGES} Bilder pro Rezept.", code="too_many_images")
        p = self._images.process(data)
        return self._store_image(recipe_id, p.data, p.mime, p.width, p.height)

    def add_step_image(self, recipe_id: UUID, data: bytes, actor: Actor) -> RecipeImage:
        """Stored unattached; a PATCH with `step_images` puts it on a step. Never deleted, because old
        versions point at it.
        shortcut: replaced images stay on disk, add a cleanup once storage matters."""
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)
            if len(data) > MAX_IMAGE_BYTES:
                raise ValidationFailed("Das Bild ist größer als 15 MB.", code="image_too_large")
            if len(view.step_files) >= MAX_STEP_IMAGES:
                raise ValidationFailed("Zu viele Schrittbilder für dieses Rezept.", code="too_many_images")
        p = self._images.process(data)
        return self._store_image(recipe_id, p.data, p.mime, p.width, p.height, is_step=True)

    def _store_image(
        self, recipe_id: UUID, data: bytes, mime: str, width: int, height: int, *, is_step: bool = False
    ) -> RecipeImage:
        key = self._blobs.put(data)
        try:
            with self._uow() as uow:
                view = self._get(uow, recipe_id)
                image = RecipeImage(
                    self._ids.new_id(),
                    recipe_id,
                    key,
                    mime,
                    width,
                    height,
                    len(view.step_files if is_step else view.images),
                    is_step,
                )
                uow.recipes.add_image(image)
                uow.commit()
        except Exception:
            self._blobs.delete(key)
            raise
        return image

    def delete_image(self, recipe_id: UUID, image_id: UUID, actor: Actor) -> None:
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)
            image = next((i for i in view.images if i.id == image_id), None)
            if image is None:
                raise NotFoundError()
            uow.recipes.delete_image(image_id)
            rest = [replace(i, position=n) for n, i in enumerate(x for x in view.images if x.id != image_id)]
            uow.recipes.save_image_order(rest)
            uow.commit()
        self._blobs.delete(image.blob_path)

    def reorder_images(self, recipe_id: UUID, order: list[UUID], actor: Actor) -> list[RecipeImage]:
        with self._uow() as uow:
            images = reordered(owned(uow, recipe_id, actor).images, order)
            uow.recipes.save_image_order(images)
            uow.commit()
        return images

    def media(self, image_id: UUID, actor: Actor) -> tuple[bytes, str]:
        with self._uow() as uow:
            image = uow.recipes.get_image(image_id)
            if image is None:
                raise NotFoundError()
            readable(uow, image.recipe_id, actor)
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

    def _named(self, view: RecipeView) -> RecipeView:
        name = self._names.display_names({view.recipe.created_by}).get(view.recipe.created_by)
        return replace(view, owner_name=name)

    def get(self, recipe_id: UUID, actor: Actor, *, mark_viewed: bool = False) -> RecipeView:
        with self._uow() as uow:
            view = readable(uow, recipe_id, actor)
            if mark_viewed:
                now = view.recipe.last_viewed_at = self._clock.now()
                uow.recipes.mark_viewed(recipe_id, actor.id, now)
                uow.commit()
            return self._named(view)

    def scaled(self, view: RecipeView, servings: int) -> list[ScaledLine]:
        base = view.version.content.servings
        if not base:
            raise ValidationFailed("Das Rezept hat keine Portionsangabe.", code="servings_unknown")
        factor = Decimal(servings) / Decimal(base)
        return [scale_line(i, factor) for i in view.version.content.ingredients]

    def version(self, recipe_id: UUID, version_id: UUID, actor: Actor) -> VersionDetail:
        """One version with its content. Owner only, like the list."""
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)
            v = uow.recipes.get_version(recipe_id, version_id)
        if v is None:
            raise NotFoundError()
        name = self._names.display_names({v.created_by}).get(v.created_by)
        info = VersionInfo(
            v.id, v.version_no, v.created_at, v.created_by, name, v.change_summary,
            v.id == view.recipe.current_version_id, v.content.title,
        )  # fmt: skip
        return VersionDetail(info, v.content)

    def versions(self, recipe_id: UUID, actor: Actor) -> list[VersionInfo]:
        """History is the owner's: readers see only the current version."""
        with self._uow() as uow:
            view = owned(uow, recipe_id, actor)
            versions = uow.recipes.versions(recipe_id)
        names = self._names.display_names({v.created_by for v in versions})
        return [
            VersionInfo(
                v.id, v.version_no, v.created_at, v.created_by, names.get(v.created_by), v.change_summary,
                v.id == view.recipe.current_version_id, v.content.title,
            )
            for v in versions
        ]  # fmt: skip

    @staticmethod
    def _spelled(uow: RecipesUow, query: RecipeQuery, actor: Actor) -> RecipeQuery:
        """The tag filter is exact, tags are stored in one spelling."""
        if not query.tags:
            return query
        known = [name for name, _ in uow.recipes.tag_counts(actor.id)]
        return replace(query, tags=clean_tags(list(query.tags), known))

    def search(
        self, query: RecipeQuery, limit: int, after: tuple[str, UUID] | None, actor: Actor
    ) -> list[ListItem]:
        with self._uow() as uow:
            rows = uow.recipes.search(self._spelled(uow, query, actor), actor.id, limit + 1, after)
        names = self._names.display_names({r.created_by for r in rows})
        return [replace(r, created_by_name=names.get(r.created_by)) for r in rows]

    def tag_names(self, user_id: UUID) -> list[str]:
        """The tag registry: every tag on a recipe the user may read, most used first."""
        with self._uow() as uow:
            return [name for name, _ in uow.recipes.tag_counts(user_id)]

    def tags(self, actor: Actor) -> list[tuple[str, int]]:
        with self._uow() as uow:
            return uow.recipes.tag_counts(actor.id)

    def find_by_source_url(self, url: str, actor: Actor) -> UUID | None:
        with self._uow() as uow:
            return uow.recipes.find_by_source_url(url, actor.id)

    # --- catalogue links (ADR-0025) ---------------------------------------------------------------

    def ingredient_index(self, query: RecipeQuery, actor: Actor) -> list[RecipeLines]:
        """All recipes `search` would list, with their current lines."""
        with self._uow() as uow:
            return uow.recipes.lines_for(self._spelled(uow, query, actor), actor.id)

    def ingredient_names(self, actor: Actor) -> dict[str, int]:
        """The names in the actor's own recipes, with their number of lines."""
        with self._uow() as uow:
            return uow.recipes.ingredient_names(actor.id).get(actor.id, {})

    def unlinked_names(self) -> dict[UUID, list[str]]:
        """Per user: names in their own recipes without a catalogue food. For background jobs only."""
        with self._uow() as uow:
            return {
                user: list(names) for user, names in uow.recipes.ingredient_names(None, unlinked=True).items()
            }

    def link_unlinked(self, owner: UUID | None = None) -> int:
        """Links lines without a food whose name matches by now; how many. For background jobs only."""
        with self._uow() as uow:
            pending = uow.recipes.ingredient_names(owner, unlinked=True)
        changed = 0
        for user, names in pending.items():
            ids = self._match(names, user)
            with self._uow() as uow:
                for name, ingredient_id in ids.items():
                    if ingredient_id:
                        changed += uow.recipes.link_ingredients(user, [name], ingredient_id, unlinked=True)
                uow.commit()
        return changed

    def relink_name(self, name: str, actor: Actor) -> int:
        """After a correction: every line of the actor that spells this name, linked or not."""
        wanted = ingredients.normalise(name)
        with self._uow() as uow:
            names = uow.recipes.ingredient_names(actor.id).get(actor.id, {})
            same = [n for n in names if ingredients.normalise(n) == wanted]
            changed = uow.recipes.link_ingredients(actor.id, same, self._match([name], actor.id)[name])
            uow.commit()
        return changed

    # --- export -----------------------------------------------------------------------------------

    def export_one(self, recipe_id: UUID, fmt: ExportFormat, actor: Actor) -> ExportFile:
        view = self.get(recipe_id, actor)
        if view.recipe.created_by != actor.id:  # the note is the owner's
            view = replace(
                view, version=replace(view.version, content=replace(view.version.content, note=None))
            )
        name = slug(view.recipe.title)
        if fmt is ExportFormat.MD:
            return ExportFile(to_markdown(view).encode(), "text/markdown; charset=utf-8", f"{name}.md")
        data = json.dumps(to_jsonld(view), ensure_ascii=False, indent=2).encode()
        return ExportFile(data, "application/ld+json", f"{name}.jsonld")

    def export_all(self, actor: Actor) -> ExportFile:
        """The actor's OWN recipes as one ZIP in memory: recipes/*.jsonld, images/<recipe>/<n>.<ext>,
        manifest.json (homelab scale)."""
        with self._uow() as uow:
            views = [v for i in uow.recipes.owned_ids(actor.id) if (v := uow.recipes.get(i, actor.id))]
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
                step_paths: list[str | None] = []
                for n, step_img in enumerate(v.step_images(), 1):
                    step_path: str | None = None
                    if step_img is not None:
                        try:
                            data = self._blobs.get(step_img.blob_path)
                            step_path = f"images/{rid}/step-{n}.{_IMAGE_EXT.get(step_img.mime, 'bin')}"
                            z.writestr(step_path, data)
                        except KeyError:
                            pass
                    step_paths.append(step_path)
                file = f"recipes/{slug(v.recipe.title)}-{rid[:8]}.jsonld"
                # recipe files sit one level down, so image urls are relative to them
                z.writestr(
                    file,
                    json.dumps(
                        to_jsonld(v, [f"../{p}" for p in paths], [p and f"../{p}" for p in step_paths]),
                        ensure_ascii=False,
                        indent=2,
                    ),
                )
                entries.append(
                    {
                        "id": rid,
                        "title": v.recipe.title,
                        "file": file,
                        "images": paths + [p for p in step_paths if p],
                    }
                )
            manifest = {
                "stovie_export_version": EXPORT_VERSION,
                "exported_at": self._clock.now().isoformat(),
                "recipes": entries,
            }
            z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        return ExportFile(buf.getvalue(), "application/zip", "stovie-export.zip")
