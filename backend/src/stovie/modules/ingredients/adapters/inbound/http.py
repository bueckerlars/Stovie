"""HTTP adapter: POST /ingredients/parse."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from stovie.modules.ingredients.application.use_cases import parse_ingredient_lines
from stovie.modules.ingredients.domain.model import ParsedIngredient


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


def build_router() -> APIRouter:
    router = APIRouter(prefix="/ingredients", tags=["ingredients"])

    @router.post("/parse")
    def parse(body: ParseRequest) -> ParseResponse:
        return ParseResponse(items=[ParsedIngredientOut.of(p) for p in parse_ingredient_lines(body.lines)])

    return router
