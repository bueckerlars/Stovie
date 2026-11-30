"""Display strings for ingredients (German), shared by scaling, Markdown and JSON-LD."""

from __future__ import annotations

from decimal import Decimal

from stovie.modules.ingredients import api as ingredients
from stovie.modules.recipes.application.dto import ScaledLine
from stovie.modules.recipes.domain.model import IngredientLine


def _display(quantity: str, unit: str | None, name: str, note: str | None) -> str:
    text = " ".join(p for p in (quantity, unit, name) if p)
    return f"{text}, {note}" if note else text


def format_line(line: IngredientLine) -> str:
    q = ingredients.format_quantity(line.quantity, line.quantity_max)
    return _display(q, line.unit, line.name, line.note)


def scale_line(line: IngredientLine, factor: Decimal) -> ScaledLine:
    p = ingredients.scale(
        ingredients.ParsedIngredient(
            line.raw_text, line.quantity, line.quantity_max, line.unit, line.name, line.note
        ),
        factor,
    )
    q = ingredients.format_quantity(p.quantity, p.quantity_max)
    return ScaledLine(_display(q, p.unit, p.name, p.note), q, p.unit, p.name, p.note, line.group)
