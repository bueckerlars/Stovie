"""Recipes domain: stdlib only. Versions are immutable, every change creates a new one."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from stovie.platform.kernel.errors import ValidationFailed

MAX_IMAGES = 10
MAX_TITLE = 200
MAX_STEP_IMAGES = 500  # per recipe, replaced and unused ones included


class Origin(StrEnum):
    MANUAL = "manual"
    IMPORT_URL = "import_url"
    IMPORT_TEXT = "import_text"
    IMPORT_IMAGE = "import_image"
    IMPORT_PDF = "import_pdf"
    AI_GENERATED = "ai_generated"


class Visibility(StrEnum):
    PRIVATE = "private"  # only the owner
    PUBLIC = "public"  # readable by every logged-in user of the instance


@dataclass(frozen=True, slots=True)
class IngredientLine:
    raw_text: str
    name: str
    quantity: Decimal | None = None
    quantity_max: Decimal | None = None
    unit: str | None = None
    note: str | None = None
    group: str | None = None  # "Für den Teig"; order in the tuple is the position
    ingredient_id: UUID | None = None  # the catalogue food (ingredients module), set on every save


@dataclass(frozen=True, slots=True)
class StepIngredients:
    """The ingredients picked by hand for one step (ADR-0022)."""

    lines: tuple[int, ...] = ()  # positions in `Content.ingredients`
    groups: tuple[str, ...] = ()  # every line of these groups


@dataclass(frozen=True, slots=True)
class Content:
    """The versioned part of a recipe. Title, tags and source are versioned too (ADR-0015); `Recipe`
    holds a denormalised copy of the current version's values."""

    title: str = ""
    tags: tuple[str, ...] = ()
    source_url: str | None = None
    source_text: str | None = None
    description: str | None = None
    servings: int | None = None
    prep_min: int | None = None
    cook_min: int | None = None
    ingredients: tuple[IngredientLine, ...] = ()
    steps: tuple[str, ...] = ()
    step_images: tuple[UUID | None, ...] = ()  # parallel to `steps`; () = none
    note: str | None = None
    step_ingredients: tuple[StepIngredients | None, ...] = ()  # parallel to `steps`; () = all automatic


@dataclass(frozen=True, slots=True)
class RecipeVersion:
    id: UUID
    recipe_id: UUID
    version_no: int
    parent_version_id: UUID | None
    content: Content
    change_summary: str | None
    created_by: UUID
    created_at: datetime


@dataclass
class Recipe:
    """Identity and flags; title, tags and source are copies of the current version (see `Content`).
    `is_favorite` and `last_viewed_at` belong to the viewer the recipe was loaded for, not to the recipe."""

    id: UUID
    title: str
    tags: list[str]
    source_url: str | None
    source_text: str | None
    origin: str
    is_favorite: bool
    current_version_id: UUID
    created_at: datetime
    created_by: UUID  # the owner: the only one who may change the recipe (ADR-0017)
    visibility: Visibility = Visibility.PRIVATE
    deleted_at: datetime | None = None
    last_viewed_at: datetime | None = None

    def readable_by(self, user_id: UUID) -> bool:
        return self.created_by == user_id or self.visibility is Visibility.PUBLIC


@dataclass(frozen=True, slots=True)
class RecipeImage:
    id: UUID
    recipe_id: UUID
    blob_path: str
    mime: str
    width: int
    height: int
    position: int
    is_step: bool = False  # belongs to a step: not in the gallery, kept for old versions


@dataclass(frozen=True, slots=True)
class RecipeView:
    """A recipe with its current version, as handed to the adapters."""

    recipe: Recipe
    version: RecipeVersion
    images: list[RecipeImage] = field(default_factory=list)
    owner_name: str | None = None  # filled by the service for responses
    step_files: list[RecipeImage] = field(default_factory=list)  # all step images of the recipe

    def step_images(self) -> list[RecipeImage | None]:
        """One entry per step of the current version."""
        by_id = {i.id: i for i in self.step_files}
        ids = self.version.content.step_images
        return [by_id.get(i) if (i := ids[n] if n < len(ids) else None) else None
                for n in range(len(self.version.content.steps))]  # fmt: skip


def clean_title(title: str) -> str:
    title = title.strip()
    if not title:
        raise ValidationFailed("Der Titel darf nicht leer sein.", code="title_required")
    if len(title) > MAX_TITLE:
        raise ValidationFailed("Der Titel ist zu lang.", code="title_too_long")
    return title


def clean_tags(tags: list[str] | tuple[str, ...], known: list[str] | tuple[str, ...] = ()) -> list[str]:
    """Trimmed, no empties, first letter upper case, case-insensitive duplicates dropped. A tag that
    already exists (`known`, most used first) takes that spelling."""
    spelling = {k.casefold(): k for k in reversed(known)}
    seen: dict[str, str] = {}
    for t in tags:
        t = " ".join(t.split())
        if t:
            t = spelling.get(t.casefold(), t)
            seen.setdefault(t.casefold(), t[0].upper() + t[1:])
    return list(seen.values())


def next_version(
    previous: RecipeVersion | None,
    *,
    version_id: UUID,
    recipe_id: UUID,
    content: Content,
    change_summary: str | None,
    created_by: UUID,
    now: datetime,
) -> RecipeVersion:
    """The only way versions come to exist: numbered after the previous one, which becomes the parent."""
    return RecipeVersion(
        id=version_id,
        recipe_id=recipe_id,
        version_no=1 if previous is None else previous.version_no + 1,
        parent_version_id=None if previous is None else previous.id,
        content=content,
        change_summary=change_summary,
        created_by=created_by,
        created_at=now,
    )


def apply_changes(content: Content, changes: dict[str, object]) -> Content:
    """PATCH semantics: only keys present are replaced."""
    return replace(content, **changes)  # type: ignore[arg-type]


def reordered(images: list[RecipeImage], order: list[UUID]) -> list[RecipeImage]:
    by_id = {i.id: i for i in images}
    if len(order) != len(by_id) or set(order) != set(by_id):
        raise ValidationFailed(
            "Die Reihenfolge muss alle Bilder genau einmal enthalten.", code="invalid_order"
        )
    return [replace(by_id[i], position=n) for n, i in enumerate(order)]


# --- share links --------------------------------------------------------------------------------------

MAX_LABEL = 80
_SLUG = re.compile(r"[a-z0-9](?:[a-z0-9-]{1,62}[a-z0-9])")
# Words the SPA or the API own as first path segments.
RESERVED_SLUGS = frozenset(
    [
        "api",
        "s",
        "admin",
        "login",
        "logout",
        "setup",
        "register",
        "reset",
        "recipes",
        "media",
        "health",
        "internal",
        "static",
        "_app",
        "share",
        "shares",
        "settings",
        "account",
        "invite",
        "users",
        "me",
        "auth",
        "export",
        "tags",
        "import",
        "system",
        "assets",
        "favicon",
        "robots",
        "sitemap",
    ]
)


class ShareKind(StrEnum):
    INTERNAL = "internal"  # opening needs a login on this instance
    PUBLIC = "public"  # anyone with the link


@dataclass(frozen=True, slots=True)
class RecipeShare:
    id: UUID
    recipe_id: UUID
    slug: str
    kind: ShareKind
    label: str | None
    created_by: UUID
    created_at: datetime
    expires_at: datetime | None = None
    revoked_at: datetime | None = None

    def is_active(self, now: datetime) -> bool:
        return self.revoked_at is None and (self.expires_at is None or self.expires_at > now)


def clean_slug(slug: str) -> str:
    if not _SLUG.fullmatch(slug):
        raise ValidationFailed(
            "Der Link-Name braucht 3 bis 64 Zeichen: Kleinbuchstaben, Ziffern und Bindestriche.",
            code="slug_invalid",
        )
    if slug in RESERVED_SLUGS:
        raise ValidationFailed("Dieser Link-Name ist reserviert.", code="slug_reserved")
    return slug


def clean_label(label: str | None) -> str | None:
    label = (label or "").strip() or None
    if label and len(label) > MAX_LABEL:
        raise ValidationFailed("Die Bezeichnung ist zu lang.", code="label_too_long")
    return label


def clean_expiry(expires_at: datetime | None, now: datetime) -> datetime | None:
    if expires_at is None:
        return None
    if expires_at.tzinfo is None:  # a naive time is taken as UTC
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now:
        raise ValidationFailed("Das Ablaufdatum liegt in der Vergangenheit.", code="expires_in_past")
    return expires_at
