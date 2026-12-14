"""Ports and errors of the importing module."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from stovie.modules.recipes.api import RecipeDraft
from stovie.platform.kernel.errors import ValidationFailed

MAX_TEXT_CHARS = 20_000  # most text a ModelExtractor takes
MAX_IMPORT_IMAGES = 10  # pages of one recipe (SPEC 8.1)


class ImportFailed(ValidationFailed):
    """Base of the import problems; all are 422 with a German detail for the UI."""


class NoRecipeFound(ImportFailed):
    code = "no_recipe_found"
    title = "No recipe found"

    def __init__(
        self, detail: str = "Auf dieser Seite wurde kein Rezept erkannt. Du kannst es manuell anlegen."
    ) -> None:
        super().__init__(detail)


class ExtractionFailed(ImportFailed):
    code = "extraction_failed"
    title = "Extraction failed"

    def __init__(self) -> None:
        super().__init__("Die KI konnte die Eingabe nicht verarbeiten. Bitte versuche es später erneut.")


class NoVisionModel(ImportFailed):
    code = "no_vision_model"
    title = "No vision model"

    def __init__(self, detail: str = "Für Bilder ist ein Bildmodell nötig.") -> None:
        super().__init__(detail)


class FetchFailed(ImportFailed):
    code = "fetch_failed"
    title = "Fetch failed"

    def __init__(self, detail: str = "Die Seite konnte nicht abgerufen werden.") -> None:
        super().__init__(detail)


class UrlNotAllowedError(ImportFailed):
    code = "url_not_allowed"
    title = "URL not allowed"

    def __init__(self) -> None:
        super().__init__("Diese Adresse darf nicht abgerufen werden.")


class FetchTimeout(ImportFailed):
    code = "fetch_timeout"
    title = "Fetch timeout"

    def __init__(self) -> None:
        super().__init__("Die Seite hat nicht rechtzeitig geantwortet.")


@dataclass(frozen=True)
class FetchedPage:
    url: str  # final URL after redirects
    html: str


@dataclass(frozen=True)
class Extracted:
    draft: RecipeDraft
    image_url: str | None


class PageFetcher(Protocol):
    """SSRF-safe fetching. Raises UrlNotAllowedError, FetchTimeout or FetchFailed."""

    def fetch_html(self, url: str) -> FetchedPage: ...

    def fetch_image(self, url: str, max_bytes: int) -> bytes: ...


class RecipeExtractor(Protocol):
    def extract(self, page: FetchedPage) -> Extracted:
        """Raises NoRecipeFound."""


class ModelExtractor(Protocol):
    """Extension point (ADR-0021): free text or images to draft, provided by the `ai` module."""

    def extract(self, text: str, user_id: UUID, known_tags: list[str]) -> RecipeDraft:
        """`known_tags` are reused where they fit. Raises NoRecipeFound or ImportFailed."""

    def extract_images(self, images: list[bytes], user_id: UUID, known_tags: list[str]) -> RecipeDraft:
        """WebP pages of one recipe, in order. Raises like `extract`, or NoVisionModel."""
