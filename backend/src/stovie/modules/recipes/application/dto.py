"""Application DTOs: what use cases take and return. Plain dataclasses, no framework."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from stovie.modules.recipes.domain.model import (
    Content,
    IngredientLine,
    Origin,
    StepIngredients,
    Visibility,
)


class Sort(StrEnum):
    """Whitelist for `?sort=`: the repository maps each value to its own ORDER BY."""

    CREATED_DESC = "created_desc"
    TITLE_ASC = "title_asc"
    VIEWED_DESC = "viewed_desc"
    CREATED_ASC = "created_asc"
    TITLE_DESC = "title_desc"
    VIEWED_ASC = "viewed_asc"


class Scope(StrEnum):
    ALL = "all"  # own recipes plus other people's public ones
    MINE = "mine"


class ExportFormat(StrEnum):
    JSONLD = "jsonld"
    MD = "md"


@dataclass(frozen=True)
class IngredientInput:
    """If only `raw_text` is given it is parsed (ingredients.api); otherwise the parts are taken as sent."""

    raw_text: str = ""
    quantity: Decimal | None = None
    quantity_max: Decimal | None = None
    unit: str | None = None
    name: str = ""
    note: str | None = None
    group: str | None = None


@dataclass(frozen=True)
class RecipeDraft:
    """What `create_recipe` takes (also used by the importing module)."""

    title: str
    description: str | None = None
    servings: int | None = None
    prep_min: int | None = None
    cook_min: int | None = None
    ingredients: Sequence[IngredientInput] = ()
    steps: Sequence[str] = ()
    tags: Sequence[str] = ()
    source_url: str | None = None
    source_text: str | None = None
    note: str | None = None
    origin: str = Origin.MANUAL
    change_summary: str | None = None
    visibility: Visibility = Visibility.PRIVATE
    step_ingredients: Sequence[StepIngredients | None] = ()  # parallel to `steps`


@dataclass(frozen=True)
class RecipeQuery:
    q: str | None = None
    tags: Sequence[str] = ()
    max_time: int | None = None
    favorite: bool | None = None
    sort: Sort = Sort.CREATED_DESC
    scope: Scope = Scope.ALL


@dataclass(frozen=True)
class ListItem:
    id: UUID
    title: str
    description: str | None
    servings: int | None
    prep_min: int | None
    cook_min: int | None
    tags: list[str]
    is_favorite: bool
    created_at: datetime
    cover_image_id: UUID | None
    sort_key: str  # opaque value of the active sort, for the cursor
    created_by: UUID
    visibility: Visibility
    created_by_name: str | None = None


@dataclass(frozen=True)
class RecipeLines:
    """A recipe with its current ingredient lines, for matching against a pantry."""

    item: ListItem
    version_id: UUID
    lines: list[IngredientLine]


@dataclass(frozen=True)
class VersionInfo:
    id: UUID
    version_no: int
    created_at: datetime
    created_by: UUID
    editor_name: str | None
    change_summary: str | None
    is_current: bool
    title: str


@dataclass(frozen=True)
class VersionDetail:
    info: VersionInfo
    content: Content


@dataclass(frozen=True)
class ScaledLine:
    display: str
    quantity: str  # formatted quantity, "" without one
    unit: str | None
    name: str
    note: str | None
    group: str | None


@dataclass(frozen=True)
class ProcessedImage:
    data: bytes
    mime: str
    width: int
    height: int
