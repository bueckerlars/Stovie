"""HTTP adapter: search by ingredients, its substitutes, and the ingredient mappings of the user."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from stovie.modules.discovery.application.ports import Status
from stovie.modules.discovery.application.use_cases import MAX_ENTRIES, DiscoveryService, Mapping, Only
from stovie.modules.discovery.domain.ranking import Hit
from stovie.modules.identity.api import CurrentActor
from stovie.modules.ingredients.api import Source
from stovie.modules.recipes.api import RecipeLines, RecipeQuery, Scope
from stovie.platform.http.app import API_PREFIX, get_container
from stovie.platform.kernel.container import Container


def service(c: Annotated[Container, Depends(get_container)]) -> DiscoveryService:
    return c.get(DiscoveryService)


Svc = Annotated[DiscoveryService, Depends(service)]


class Req(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SearchIn(Req):
    ingredients: list[Annotated[str, Field(min_length=1, max_length=60)]] = Field(
        min_length=1, max_length=MAX_ENTRIES
    )
    tags: list[Annotated[str, Field(max_length=50)]] = Field(default_factory=list, max_length=10)
    max_time: int | None = Field(None, ge=0, le=100_000)
    favorite: bool | None = None
    scope: Scope = Scope.ALL


class HitRecipe(BaseModel):
    id: UUID
    title: str
    prep_min: int | None
    cook_min: int | None
    cover_image_url: str | None
    is_owner: bool
    created_by_name: str | None


class HitOut(BaseModel):
    recipe: HitRecipe
    have: int
    need: int
    missing: list[str]

    @classmethod
    def of(cls, h: Hit[RecipeLines], viewer: UUID) -> HitOut:
        i = h.recipe.item
        recipe = HitRecipe(
            id=i.id,
            title=i.title,
            prep_min=i.prep_min,
            cook_min=i.cook_min,
            cover_image_url=None if i.cover_image_id is None else f"{API_PREFIX}/media/{i.cover_image_id}",
            is_owner=i.created_by == viewer,
            created_by_name=i.created_by_name,
        )
        return cls(recipe=recipe, have=h.have, need=h.need, missing=h.missing)


class SearchOut(BaseModel):
    items: list[HitOut]
    substitutes_id: UUID | None  # poll GET /search/substitutes/{id}; None: nothing to wait for


class SubstituteOut(BaseModel):
    recipe_id: UUID
    missing: str
    substitute: str


class SubstitutesOut(BaseModel):
    status: Status
    items: list[SubstituteOut]


class MappingOut(BaseModel):
    name: str
    count: int
    catalog_name: str | None
    source: Source | None

    @classmethod
    def of(cls, m: Mapping) -> MappingOut:
        return cls(name=m.name, count=m.count, catalog_name=m.food, source=m.source)


class MappingsOut(BaseModel):
    items: list[MappingOut]


class MappingIn(Req):
    name: str = Field(min_length=1, max_length=200)
    catalog_name: str | None = Field(min_length=1, max_length=100)  # null: no catalogue entry


def build_router() -> APIRouter:
    router = APIRouter(tags=["discovery"])

    @router.post("/search/by-ingredients")
    def by_ingredients(body: SearchIn, actor: CurrentActor, svc: Svc) -> SearchOut:
        query = RecipeQuery(tags=body.tags, max_time=body.max_time, favorite=body.favorite, scope=body.scope)
        found = svc.find(body.ingredients, query, actor)
        items = [HitOut.of(h, actor.id) for h in found.hits]
        return SearchOut(items=items, substitutes_id=found.substitutes_id)

    @router.get("/search/substitutes/{request_id}")
    def substitutes(request_id: UUID, actor: CurrentActor, svc: Svc) -> SubstitutesOut:
        found = svc.substitutes(request_id, actor)
        items = [
            SubstituteOut(recipe_id=a.recipe_id, missing=a.missing, substitute=a.substitute)
            for a in found.answers or []
        ]
        return SubstitutesOut(status=found.status, items=items)

    @router.get("/ingredients/mappings")
    def mappings(
        actor: CurrentActor, svc: Svc, q: Annotated[str, Query(max_length=100)] = "", only: Only = Only.ALL
    ) -> MappingsOut:
        return MappingsOut(items=[MappingOut.of(m) for m in svc.mappings(actor, q, only)])

    @router.put("/ingredients/mappings")
    def correct(body: MappingIn, actor: CurrentActor, svc: Svc) -> MappingOut:
        return MappingOut.of(svc.correct(actor, body.name, body.catalog_name))

    return router
