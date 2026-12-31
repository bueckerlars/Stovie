"""Public facade of the ingredients module. Other modules import only this file and `events`."""
# ruff: noqa: RUF002

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from decimal import Decimal
from uuid import UUID

from stovie.modules.ingredients.application.ports import Source
from stovie.modules.ingredients.application.use_cases import IngredientService, parse_ingredient_lines
from stovie.modules.ingredients.domain.catalog import Food, normalise
from stovie.modules.ingredients.domain.model import ParsedIngredient
from stovie.modules.ingredients.domain.parser import canonical_unit, split_listing
from stovie.modules.ingredients.domain.parser import parse_line as _parse_line
from stovie.modules.ingredients.domain.scaling import format_quantity as _format_quantity
from stovie.modules.ingredients.domain.scaling import scale as _scale

__all__ = [
    "Food",
    "ParsedIngredient",
    "Source",
    "canonical_unit",
    "correct",
    "explain",
    "foods",
    "format_quantity",
    "learn",
    "match_names",
    "normalise",
    "parse_line",
    "parse_lines",
    "scale",
    "split_listing",
    "untried",
]

# Set by IngredientsModule.register (one app per process; the last registration wins).
_service: IngredientService | None = None


def _svc() -> IngredientService:
    if _service is None:
        raise RuntimeError("ingredients module is not registered")
    return _service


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


def foods() -> Sequence[Food]:
    """The whole catalogue."""
    return _svc().catalog.foods


def match_names(names: Iterable[str], owner_id: UUID) -> dict[str, UUID | None]:
    """The catalogue id per name, None without a match. Exact, plus the owner's aliases."""
    return _svc().match_names(names, owner_id)


def explain(names: Iterable[str], owner_id: UUID) -> dict[str, tuple[Food | None, Source | None]]:
    """Like `match_names`, with the food and where the mapping comes from."""
    return _svc().explain(names, owner_id)


def untried(names: Iterable[str], owner_id: UUID) -> list[str]:
    """The names nobody has an answer for yet, neither a food nor "no match"."""
    return _svc().untried(names, owner_id)


def learn(owner_id: UUID, answers: Mapping[str, str | None]) -> None:
    """Stores a model's answers, name to `Food.key` or None, as private aliases. Never replaces one."""
    _svc().learn(owner_id, answers)


def correct(owner_id: UUID, name: str, catalog_name: str | None) -> None:
    """The owner's own mapping; wins over catalogue and model. Raises ValidationFailed for an unknown food."""
    _svc().correct(owner_id, name, catalog_name)
