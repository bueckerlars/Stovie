"""Link import: fetch, extract, parse ingredients, hint duplicates; save with image adoption."""

from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import UUID

import structlog

from stovie.modules.identity.api import Actor
from stovie.modules.importing.application.ports import (
    Extracted,
    ImportFailed,
    PageFetcher,
    RecipeExtractor,
    TextExtractor,
)
from stovie.modules.importing.domain.urls import normalise_url
from stovie.modules.ingredients import api as ingredients
from stovie.modules.recipes import api as recipes
from stovie.modules.recipes.api import IngredientInput, RecipeDraft

log = structlog.get_logger()
MAX_IMAGE_BYTES = 15 * 1024 * 1024


@dataclass(frozen=True)
class ImportPreview:
    draft: RecipeDraft
    image_url: str | None
    duplicate_of: UUID | None


@dataclass(frozen=True)
class SaveResult:
    id: UUID
    image_error: str | None = None


class ImportService:
    def __init__(self, fetcher: PageFetcher, extractor: RecipeExtractor) -> None:
        self._fetcher = fetcher
        self._extractor = extractor
        self.text_extractor: TextExtractor | None = None  # set by the module that provides one

    def preview(self, url: str, actor: Actor) -> ImportPreview:
        page = self._fetcher.fetch_html(url)
        found: Extracted = self._extractor.extract(page)
        parsed = ingredients.parse_lines([i.raw_text for i in found.draft.ingredients])
        # Keep the group an extractor may have set; the parser only knows the line itself.
        lines = [
            IngredientInput(p.raw_text, p.quantity, p.quantity_max, p.unit, p.name, p.note, i.group)
            for p, i in zip(parsed, found.draft.ingredients, strict=True)
        ]
        source = normalise_url(url)
        draft = replace(found.draft, ingredients=lines, source_url=source, origin="import_url")
        return ImportPreview(draft, found.image_url, recipes.find_by_source_url(source, actor))

    def save(self, draft: RecipeDraft, image_url: str | None, actor: Actor) -> SaveResult:
        recipe_id = recipes.create_recipe(replace(draft, origin="import_url"), actor)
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
