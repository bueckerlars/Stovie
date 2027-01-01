"""Ports and errors of the importing module."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from types import TracebackType
from typing import Protocol, Self
from uuid import UUID

from stovie.modules.importing.domain.job import ImportJob, JobStatus, SourceAsset
from stovie.modules.recipes.api import RecipeDraft
from stovie.platform.kernel.errors import ValidationFailed

MAX_TEXT_CHARS = 20_000  # most text a ModelExtractor takes
MAX_IMPORT_IMAGES = 10  # pages of one recipe (SPEC 8.1)
MAX_PDF_PAGES = 10
MIN_PDF_TEXT = 200  # characters of text layer below which a PDF counts as scanned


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


@dataclass(frozen=True)
class GenerateRequest:
    """What the model should cook up. Everything in it is typed by the user."""

    ingredients: list[str]
    cuisine: str = ""
    max_minutes: int | None = None
    servings: int | None = None
    diet: str = ""  # "", "vegetarisch" or "vegan"
    extra_items: int = 0  # how many ingredients may be bought in addition
    avoid_titles: list[str] = field(default_factory=list)  # proposals the user has already seen
    refine: RecipeDraft | None = None  # change this recipe ...
    wish: str = ""  # ... like this


class ModelExtractor(Protocol):
    """Extension point (ADR-0021): text, images or a request to draft, provided by the `ai` module."""

    def extract(self, text: str, user_id: UUID, known_tags: list[str]) -> RecipeDraft:
        """`known_tags` are reused where they fit. Raises NoRecipeFound or ImportFailed."""

    def extract_images(self, images: list[bytes], user_id: UUID, known_tags: list[str]) -> RecipeDraft:
        """WebP pages of one recipe, in order. Raises like `extract`, or NoVisionModel."""

    def generate(self, request: GenerateRequest, user_id: UUID, known_tags: list[str]) -> RecipeDraft:
        """A new recipe, or `request.refine` changed. Raises like `extract`."""


class PdfReader(Protocol):
    def pages(self, data: bytes) -> Iterator[tuple[str, bytes]]:
        """Per page, one at a time: its text layer and the page rendered as an image.
        Raises ValidationFailed: broken, password protected, or not 1 to MAX_PDF_PAGES pages."""


class ImportJobRepository(Protocol):
    def add(self, job: ImportJob) -> None: ...
    def get(self, job_id: UUID) -> ImportJob | None: ...
    def update(self, job: ImportJob) -> None: ...
    def delete(self, job_id: UUID) -> None: ...  # with its assets
    def claim_next(self, now: datetime) -> ImportJob | None:
        """Moves the oldest queued job to extracting in one statement; only one caller gets it."""

    def move(self, job_id: UUID, old: JobStatus, new: JobStatus, now: datetime) -> bool:
        """Sets `new` only if the job is in `old`, in one statement. False if another caller was first."""

    def running(self) -> list[ImportJob]: ...  # in extracting
    def count_queued(self) -> int: ...
    def open_jobs(self, user_id: UUID) -> list[ImportJob]: ...  # not done, newest first
    def count_ai_since(self, user_id: UUID, since: datetime) -> int: ...  # recorded uses
    def ai_uses_since(self, since: datetime) -> dict[UUID, int]:
        """Per user, from `since` on."""
        ...

    def ai_limits(self) -> dict[UUID, int | None]: ...

    def set_ai_limit(self, user_id: UUID, limit: int | None) -> None: ...

    def delete_ai_limit(self, user_id: UUID) -> None: ...

    def forget_ai_uses(self, before: datetime) -> None: ...

    def record_ai_use(self, user_id: UUID, now: datetime) -> None: ...
    def add_asset(self, asset: SourceAsset) -> None: ...
    def assets(self, job_id: UUID) -> list[SourceAsset]: ...  # by page_no
    def get_asset(self, asset_id: UUID) -> SourceAsset | None: ...
    def recipe_assets(self, recipe_id: UUID) -> list[SourceAsset]: ...
    def link_assets(self, job_id: UUID, recipe_id: UUID) -> None: ...


class ImportingUow(Protocol):
    @property
    def jobs(self) -> ImportJobRepository: ...

    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def __enter__(self) -> Self: ...
    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None: ...
