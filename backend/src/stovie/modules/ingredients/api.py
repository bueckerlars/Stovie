"""Public facade of the ingredients module. Other modules import only this file and `events`."""
# ruff: noqa: RUF002

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from stovie.modules.ingredients.application.use_cases import parse_ingredient_lines
from stovie.modules.ingredients.domain.model import ParsedIngredient
from stovie.modules.ingredients.domain.parser import canonical_unit, split_listing
from stovie.modules.ingredients.domain.parser import parse_line as _parse_line
from stovie.modules.ingredients.domain.scaling import format_quantity as _format_quantity
from stovie.modules.ingredients.domain.scaling import scale as _scale

__all__ = [
    "ParsedIngredient",
    "canonical_unit",
    "format_quantity",
    "parse_line",
    "parse_lines",
    "scale",
    "split_listing",
]


def parse_line(text: str) -> ParsedIngredient:
    return _parse_line(text)


def parse_lines(lines: Sequence[str]) -> list[ParsedIngredient]:
    return parse_ingredient_lines(lines)


def scale(ingredient: ParsedIngredient, factor: Decimal) -> ParsedIngredient:
    """Scaled copy: rounded for display, unit promoted/demoted (1000 g -> 1 kg). Factor must be > 0."""
    return _scale(ingredient, factor)


def format_quantity(quantity: Decimal | None, quantity_max: Decimal | None = None) -> str:
    """German display string, e.g. "1 ½", "1–2", "2,35"; "" when quantity is None."""
    return _format_quantity(quantity, quantity_max)
