"""HTTP adapter: POST /ingredients/parse, GET /ingredients/suggest."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from stovie.modules.ingredients.application.use_cases import IngredientService, parse_ingredient_lines
from stovie.modules.ingredients.domain.model import ParsedIngredient
from stovie.platform.http.app import get_container
from stovie.platform.kernel.container import Container


class ParseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lines: list[Annotated[str, Field(max_length=500)]] = Field(max_length=200)


class ParsedIngredientOut(BaseModel):
    raw_text: str
    quantity: float | None
    quantity_max: float | None
    unit: str | None
    name: str
    note: str | None

    @classmethod
    def of(cls, p: ParsedIngredient) -> ParsedIngredientOut:
        return cls(
            raw_text=p.raw_text,
            quantity=None if p.quantity is None else float(p.quantity),
            quantity_max=None if p.quantity_max is None else float(p.quantity_max),
            unit=p.unit,
            name=p.name,
            note=p.note,
        )


class ParseResponse(BaseModel):
    items: list[ParsedIngredientOut]


class SuggestResponse(BaseModel):
    items: list[str]


def service(c: Annotated[Container, Depends(get_container)]) -> IngredientService:
    return c.get(IngredientService)


def build_router() -> APIRouter:
    router = APIRouter(prefix="/ingredients", tags=["ingredients"])

    @router.post("/parse")
    def parse(body: ParseRequest) -> ParseResponse:
        return ParseResponse(items=[ParsedIngredientOut.of(p) for p in parse_ingredient_lines(body.lines)])

    @router.get("/suggest")
    def suggest(
        svc: Annotated[IngredientService, Depends(service)],
        q: Annotated[str, Query(max_length=100)],
        limit: Annotated[int, Query(ge=1, le=20)] = 8,
    ) -> SuggestResponse:
        """Catalogue spellings for a typed name, typos included. Never another user's names."""
        return SuggestResponse(items=svc.catalog.suggest(q, limit))

    return router
