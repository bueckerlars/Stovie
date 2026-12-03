"""The tool catalogue: one entry per tool with its required scope, input schema and handler.

A handler gets the services, the actor and validated input, and returns (result, audit target)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from stovie.modules.identity.api import Actor, ApiScope
from stovie.modules.importing.api import ImportService
from stovie.modules.recipes.api import (
    IngredientInput,
    RecipeDraft,
    RecipeQuery,
    RecipeService,
    RecipeView,
    Scope,
    ShareInfo,
    ShareKind,
    ShareService,
    Visibility,
)
from stovie.platform.http.paging import decode_cursor, encode_cursor
from stovie.platform.kernel.errors import ValidationFailed


@dataclass(frozen=True)
class Services:
    recipes: RecipeService
    shares: ShareService
    imports: ImportService


class In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NoArgs(In):
    pass


class SearchIn(In):
    query: str | None = Field(None, max_length=200, description="Volltextsuche")
    tags: list[Annotated[str, Field(max_length=50)]] = Field([], max_length=10)
    max_minutes: int | None = Field(None, ge=0, le=100_000)
    favorites_only: bool = False
    only_mine: bool = False
    limit: int = Field(20, ge=1, le=50)
    cursor: str | None = Field(None, max_length=500, description="next_cursor der vorigen Antwort")


class RecipeRef(In):
    recipe_id: UUID


class GetIn(RecipeRef):
    servings: int | None = Field(None, ge=1, le=1000, description="Zutaten auf diese Portionen umrechnen")


class FavoriteIn(RecipeRef):
    favorite: bool


class Ingredient(In):
    text: str = Field(min_length=1, max_length=500, description="Eine Zeile, z. B. '200 g Mehl'")
    group: str | None = Field(None, max_length=100)

    def to_input(self) -> IngredientInput:
        return IngredientInput(raw_text=self.text, group=self.group)


Title = Annotated[str, Field(min_length=1, max_length=200)]
Ingredients = Annotated[list[Ingredient], Field(max_length=200)]
Steps = Annotated[list[Annotated[str, Field(max_length=5000)]], Field(max_length=100)]
Tags = Annotated[list[Annotated[str, Field(max_length=50)]], Field(max_length=30)]


class _Content(In):
    description: str | None = Field(None, max_length=5000)
    servings: int | None = Field(None, ge=1, le=1000)
    prep_min: int | None = Field(None, ge=0, le=100_000)
    cook_min: int | None = Field(None, ge=0, le=100_000)
    source_url: str | None = Field(None, max_length=2048)
    source_text: str | None = Field(None, max_length=500)
    note: str | None = Field(None, max_length=5000)


class CreateIn(_Content):
    title: Title
    ingredients: Ingredients = []
    steps: Steps = []
    tags: Tags = []


class UpdateIn(_Content):
    recipe_id: UUID
    title: Title | None = None
    ingredients: Ingredients | None = Field(None, description="Ersetzt die ganze Zutatenliste")
    steps: Steps | None = Field(None, description="Ersetzt alle Schritte")
    tags: Tags | None = None
    change_summary: str | None = Field(None, max_length=300)


class VisibilityIn(RecipeRef):
    visibility: Visibility


class ShareIn(RecipeRef):
    kind: ShareKind = Field(description="internal: nur angemeldet; public: jeder mit dem Link")
    label: str | None = Field(None, max_length=100)
    expires_at: datetime | None = None


class RevokeShareIn(RecipeRef):
    share_id: UUID


class ImportIn(In):
    url: str = Field(min_length=1, max_length=2048)


def _recipe(view: RecipeView, actor: Actor) -> dict[str, Any]:
    r, c = view.recipe, view.version.content
    return {
        "id": str(r.id),
        "title": r.title,
        "description": c.description,
        "servings": c.servings,
        "prep_min": c.prep_min,
        "cook_min": c.cook_min,
        "ingredients": [{"text": i.raw_text, "group": i.group} for i in c.ingredients],
        "steps": list(c.steps),
        "tags": r.tags,
        "source_url": r.source_url,
        "source_text": r.source_text,
        "note": c.note if r.created_by == actor.id else None,  # the note is the owner's
        "visibility": r.visibility.value,
        "is_owner": r.created_by == actor.id,
        "is_favorite": r.is_favorite,
        "version_no": view.version.version_no,
    }


def _share(info: ShareInfo) -> dict[str, Any]:
    s = info.share
    return {
        "id": str(s.id),
        "url": info.url,
        "kind": s.kind.value,
        "label": s.label,
        "expires_at": s.expires_at.isoformat() if s.expires_at else None,
        "revoked": s.revoked_at is not None,
    }


def search(s: Services, actor: Actor, a: SearchIn) -> tuple[Any, str]:
    after = None
    data = decode_cursor(a.cursor)
    if data is not None:
        try:
            after = str(data["k"]), UUID(str(data["id"]))
        except (KeyError, ValueError):
            raise ValidationFailed("Invalid cursor", code="invalid_cursor") from None
    query = RecipeQuery(
        q=a.query,
        tags=a.tags,
        max_time=a.max_minutes,
        favorite=True if a.favorites_only else None,
        scope=Scope.MINE if a.only_mine else Scope.ALL,
    )
    rows = s.recipes.search(query, a.limit, after, actor)
    more = len(rows) > a.limit
    rows = rows[: a.limit]
    items = [
        {
            "id": str(i.id),
            "title": i.title,
            "description": i.description,
            "tags": i.tags,
            "servings": i.servings,
            "prep_min": i.prep_min,
            "cook_min": i.cook_min,
            "is_favorite": i.is_favorite,
            "is_owner": i.created_by == actor.id,
        }
        for i in rows
    ]
    cursor = encode_cursor({"k": rows[-1].sort_key, "id": rows[-1].id.hex}) if more else None
    return {"items": items, "next_cursor": cursor}, ""


def get(s: Services, actor: Actor, a: GetIn) -> tuple[Any, str]:
    view = s.recipes.get(a.recipe_id, actor)
    out = _recipe(view, actor)
    if a.servings is not None:
        out["scaled_ingredients"] = [
            {"text": line.display, "group": line.group} for line in s.recipes.scaled(view, a.servings)
        ]
    return out, ""


def tags(s: Services, actor: Actor, a: NoArgs) -> tuple[Any, str]:
    return {"tags": [{"name": n, "count": c} for n, c in s.recipes.tags(actor)]}, ""


def favorite(s: Services, actor: Actor, a: FavoriteIn) -> tuple[Any, str]:
    s.recipes.set_favorite(a.recipe_id, a.favorite, actor)
    return {"id": str(a.recipe_id), "is_favorite": a.favorite}, str(a.recipe_id)


def create(s: Services, actor: Actor, a: CreateIn) -> tuple[Any, str]:
    # always private: making it public needs the share scope
    draft = RecipeDraft(
        **a.model_dump(exclude={"ingredients"}),
        ingredients=[i.to_input() for i in a.ingredients],
        visibility=Visibility.PRIVATE,
    )
    recipe_id = s.recipes.create(draft, actor.id)
    return _recipe(s.recipes.get(recipe_id, actor), actor), str(recipe_id)


def update(s: Services, actor: Actor, a: UpdateIn) -> tuple[Any, str]:
    # null means "unchanged": clients often send every property
    changes = a.model_dump(exclude={"recipe_id", "ingredients"}, exclude_none=True)
    if a.ingredients is not None:
        changes["ingredients"] = [i.to_input() for i in a.ingredients]
    view = s.recipes.update(a.recipe_id, changes, actor)
    return _recipe(view, actor), str(a.recipe_id)


def delete(s: Services, actor: Actor, a: RecipeRef) -> tuple[Any, str]:
    s.recipes.delete(a.recipe_id, actor)
    return {"deleted": str(a.recipe_id)}, str(a.recipe_id)


def set_visibility(s: Services, actor: Actor, a: VisibilityIn) -> tuple[Any, str]:
    s.recipes.set_visibility(a.recipe_id, a.visibility, actor)
    return {"id": str(a.recipe_id), "visibility": a.visibility.value}, str(a.recipe_id)


def list_shares(s: Services, actor: Actor, a: RecipeRef) -> tuple[Any, str]:
    return {"shares": [_share(i) for i in s.shares.list(a.recipe_id, actor)]}, ""


def create_share(s: Services, actor: Actor, a: ShareIn) -> tuple[Any, str]:
    info = s.shares.create(a.recipe_id, a.kind, None, a.label, a.expires_at, actor)
    return _share(info), str(a.recipe_id)


def revoke_share(s: Services, actor: Actor, a: RevokeShareIn) -> tuple[Any, str]:
    s.shares.revoke(a.recipe_id, a.share_id, actor)
    return {"revoked": str(a.share_id)}, str(a.recipe_id)


def import_url(s: Services, actor: Actor, a: ImportIn) -> tuple[Any, str]:
    preview = s.imports.preview(a.url, actor)
    if preview.duplicate_of is not None:
        return {"id": str(preview.duplicate_of), "already_imported": True}, str(preview.duplicate_of)
    saved = s.imports.save(preview.draft, preview.image_url, actor)
    out = _recipe(s.recipes.get(saved.id, actor), actor)
    return out | {"already_imported": False, "image_error": saved.image_error}, str(saved.id)


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    scope: ApiScope
    input: type[In]
    run: Callable[[Services, Actor, Any], tuple[Any, str]]
    writes: bool = True
    destructive: bool = False


_R, _C, _U = ApiScope.MCP_READ, ApiScope.MCP_CREATE, ApiScope.MCP_UPDATE
_D, _S, _I = ApiScope.MCP_DELETE, ApiScope.MCP_SHARE, ApiScope.MCP_IMPORT

TOOLS: dict[str, Tool] = {
    t.name: t
    for t in (
        Tool("search_recipes", "Rezepte suchen und auflisten.", _R, SearchIn, search, writes=False),
        Tool("get_recipe", "Ein Rezept vollständig lesen.", _R, GetIn, get, writes=False),
        Tool("list_tags", "Alle Tags mit Anzahl.", _R, NoArgs, tags, writes=False),
        Tool("set_favorite", "Rezept als eigenen Favoriten setzen oder entfernen.", _R, FavoriteIn, favorite),
        Tool("create_recipe", "Neues privates Rezept anlegen.", _C, CreateIn, create),
        Tool(
            "update_recipe",
            "Eigenes Rezept ändern (neue Fassung). Nur gesendete Felder ändern sich.",
            _U,
            UpdateIn,
            update,
        ),
        Tool("delete_recipe", "Eigenes Rezept löschen.", _D, RecipeRef, delete, destructive=True),
        Tool(
            "set_visibility",
            "Eigenes Rezept privat oder öffentlich machen.",
            _S,
            VisibilityIn,
            set_visibility,
        ),
        Tool(
            "list_share_links", "Share-Links eines eigenen Rezepts.", _S, RecipeRef, list_shares, writes=False
        ),
        Tool("create_share_link", "Share-Link für ein eigenes Rezept erzeugen.", _S, ShareIn, create_share),
        Tool(
            "revoke_share_link", "Share-Link widerrufen.", _S, RevokeShareIn, revoke_share, destructive=True
        ),
        Tool(
            "import_recipe_from_url",
            "Rezept von einer Webseite (schema.org) als privates Rezept speichern.",
            _I,
            ImportIn,
            import_url,
        ),
    )
}
