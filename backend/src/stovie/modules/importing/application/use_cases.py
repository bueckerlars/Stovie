"""Link import: fetch, extract, parse ingredients, hint duplicates; save with image adoption."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from uuid import UUID

import structlog

from stovie.modules.identity.api import Actor
from stovie.modules.importing.application.ports import (
    MAX_IMPORT_IMAGES,
    MAX_TEXT_CHARS,
    Extracted,
    FetchedPage,
    GenerateRequest,
    ImportFailed,
    ModelExtractor,
    NoRecipeFound,
    PageFetcher,
    RecipeExtractor,
)
from stovie.modules.importing.domain.page_text import page_text
from stovie.modules.importing.domain.urls import normalise_url
from stovie.modules.ingredients import api as ingredients
from stovie.modules.recipes import api as recipes
from stovie.modules.recipes.api import IngredientInput, RecipeDraft
from stovie.platform.kernel.errors import NotFoundError, ValidationFailed

log = structlog.get_logger()
MAX_IMAGE_BYTES = 15 * 1024 * 1024
_ORIGINS = ("import_text", "import_image", "import_pdf", "ai_generated")


@dataclass(frozen=True)
class ImportPreview:
    draft: RecipeDraft
    image_url: str | None
    duplicate_of: UUID | None
    used_ai: bool = False


def prepare_images(files: list[bytes]) -> list[bytes]:
    """Validated, rotated, shrunk and stripped of EXIF before anything is kept or sent. WebP pages."""
    if not 1 <= len(files) <= MAX_IMPORT_IMAGES:
        raise ValidationFailed(f"Bitte 1 bis {MAX_IMPORT_IMAGES} Bilder auswählen.")
    if any(len(f) > MAX_IMAGE_BYTES for f in files):
        raise ValidationFailed("Ein Bild ist größer als 15 MB.", code="image_too_large")
    return [recipes.process_image(f) for f in files]


@dataclass(frozen=True)
class SaveResult:
    id: UUID
    image_error: str | None = None


class ImportService:
    def __init__(self, fetcher: PageFetcher, extractor: RecipeExtractor) -> None:
        self._fetcher = fetcher
        self._extractor = extractor
        self.model_extractor: ModelExtractor | None = None  # set by the module that provides one

    def preview(
        self, url: str, actor: Actor, *, before_ai: Callable[[], None] | None = None
    ) -> ImportPreview:
        """With `before_ai`, a configured model reads pages without structured data (not for MCP). It is
        called right before the model and may raise."""
        page = self._fetcher.fetch_html(url)
        used_ai = False
        try:
            found: Extracted = self._extractor.extract(page)
        except NoRecipeFound:
            if not (before_ai and self.model_extractor):
                raise
            before_ai()
            found, used_ai = Extracted(self._read_with_ai(page, actor), None), True
        source = normalise_url(url)
        draft = replace(self._parsed(found.draft, actor), source_url=source, origin="import_url")
        return ImportPreview(draft, found.image_url, recipes.find_by_source_url(source, actor), used_ai)

    def preview_text(self, text: str, actor: Actor) -> ImportPreview:
        if not self.model_extractor:
            raise NotFoundError()
        draft = self._parsed(self.model_extractor.extract(text, actor.id, recipes.tag_names(actor)), actor)
        return ImportPreview(replace(draft, origin="import_text"), None, None, used_ai=True)

    def preview_images(self, images: list[bytes], actor: Actor) -> ImportPreview:
        """`images` come from `prepare_images`."""
        if not self.model_extractor:
            raise NotFoundError()
        draft = self._parsed(
            self.model_extractor.extract_images(images, actor.id, recipes.tag_names(actor)), actor
        )
        return ImportPreview(replace(draft, origin="import_image"), None, None, used_ai=True)

    def preview_generated(self, request: GenerateRequest, actor: Actor) -> ImportPreview:
        if not self.model_extractor:
            raise NotFoundError()
        draft = self._parsed(
            self.model_extractor.generate(request, actor.id, recipes.tag_names(actor)), actor
        )
        if old := request.refine:  # the model never sees these; the user wrote them
            draft = replace(draft, note=old.note, source_url=old.source_url, source_text=old.source_text)
        return ImportPreview(replace(draft, origin="ai_generated"), None, None, used_ai=True)

    def _read_with_ai(self, page: FetchedPage, actor: Actor) -> RecipeDraft:
        assert self.model_extractor  # noqa: S101 - checked by the caller
        try:
            text = page_text(page.html)[:MAX_TEXT_CHARS]
            return self.model_extractor.extract(text, actor.id, recipes.tag_names(actor))
        except NoRecipeFound:
            raise NoRecipeFound from None  # the message about the page, not about "this text"

    def _parsed(self, draft: RecipeDraft, actor: Actor) -> RecipeDraft:
        lines: list[IngredientInput] = []
        for i in draft.ingredients:
            if i.name:  # already in parts (AI): only tidy up, parsing again would duplicate details
                names = ingredients.split_listing(i.name) if i.quantity is None else [i.name]
                unit = ingredients.canonical_unit(i.unit) if i.unit else None
                lines += [
                    replace(i, name=n, unit=unit, raw_text=i.raw_text if len(names) == 1 else n)
                    for n in names
                ]
            else:
                for p in ingredients.parse_lines(ingredients.split_listing(i.raw_text)):
                    parts = (p.raw_text, p.quantity, p.quantity_max, p.unit, p.name, p.note)
                    lines.append(IngredientInput(*parts, i.group))
        return replace(draft, ingredients=lines[:200], tags=recipes.canonical_tags(list(draft.tags), actor))

    def save(self, draft: RecipeDraft, image_url: str | None, actor: Actor) -> SaveResult:
        origin = draft.origin if draft.origin in _ORIGINS else "import_url"
        recipe_id = recipes.create_recipe(replace(draft, origin=origin), actor)
        if not image_url:
            return SaveResult(recipe_id)
        try:
            data = self._fetcher.fetch_image(image_url, MAX_IMAGE_BYTES)
            recipes.add_image_from_bytes(recipe_id, data, actor)
        except ImportFailed as e:
            log.warning("import_image_failed", code=e.code)
            return SaveResult(recipe_id, e.code)
        except Exception as e:
            log.warning("import_image_failed", error=type(e).__name__)
            return SaveResult(recipe_id, getattr(e, "code", "image_invalid"))
        return SaveResult(recipe_id)
