"""Scaling, display rounding, unit promotion and German display formatting. Pure functions, stdlib only.

Rounding (after scaling, before display):
- g, ml: below 10 in steps of 0.5, below 100 whole numbers, above in steps of 5.
- kg, l: steps of 0.05. Promotion: g/ml >= 1000 become kg/l. Demotion: kg/l < 1 become g/ml.
- EL, TL, cup, Tasse, oz, lb, dl, cl: quarters below 10, whole numbers above.
- everything else (pieces, unitless): halves below 10, whole numbers above.
A positive amount never rounds to 0; it becomes the smallest step.
Ranges are converted to one common unit (decided by the upper value) and both ends are rounded.

Display (`format_quantity`): whole numbers plain ("2"), fractions that have a glyph (halves, thirds,
quarters, fifths, sixths, eighths) as such ("½", "1 ¼", "⅜"), anything else as a decimal with comma and at
most 2 places ("2,35"). Ranges use an en dash ("1–2", "½–1"). Fractions beat "0,5" because they read faster
in a recipe.
"""
# ruff: noqa: RUF001, RUF002

from __future__ import annotations

from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal

from stovie.modules.ingredients.domain.model import ParsedIngredient

_THOUSAND = Decimal(1000)
_QUARTERS = {"EL", "TL", "cup", "Tasse", "oz", "lb", "dl", "cl"}
_PROMOTE = {"g": "kg", "ml": "l"}
_DEMOTE = {v: k for k, v in _PROMOTE.items()}
_GLYPHS = [
    (Decimal(n) / d, glyph)
    for n, d, glyph in (
        (1, 2, "½"), (1, 4, "¼"), (3, 4, "¾"), (1, 3, "⅓"), (2, 3, "⅔"),
        (1, 5, "⅕"), (2, 5, "⅖"), (3, 5, "⅗"), (4, 5, "⅘"), (1, 6, "⅙"), (5, 6, "⅚"),
        (1, 8, "⅛"), (3, 8, "⅜"), (5, 8, "⅝"), (7, 8, "⅞"),
    )
]  # fmt: skip


def _step(value: Decimal, unit: str | None) -> Decimal:
    if unit in ("g", "ml"):
        return Decimal("0.5") if value < 10 else Decimal(1) if value < 100 else Decimal(5)
    if unit in ("kg", "l"):
        return Decimal("0.05")
    if unit in _QUARTERS:
        return Decimal("0.25") if value < 10 else Decimal(1)
    return Decimal("0.5") if value < 10 else Decimal(1)


def _round(value: Decimal, unit: str | None) -> Decimal:
    step = _step(value, unit)
    return max((value / step).quantize(Decimal(1), ROUND_HALF_UP) * step, step)


def _convert(top: Decimal, unit: str | None) -> tuple[Decimal, str | None]:
    """Factor and unit after promotion/demotion, decided by the (upper) value `top`."""
    if unit in _PROMOTE and top >= _THOUSAND:
        return 1 / _THOUSAND, _PROMOTE[unit]
    if unit in _DEMOTE and top < 1:
        return _THOUSAND, _DEMOTE[unit]
    return Decimal(1), unit


def scale(ingredient: ParsedIngredient, factor: Decimal) -> ParsedIngredient:
    """Scale quantity (and range end) by `factor`, then round for display and promote/demote the unit."""
    if ingredient.quantity is None or factor <= 0:
        return ingredient
    values = [ingredient.quantity * factor]
    if ingredient.quantity_max is not None:
        values.append(ingredient.quantity_max * factor)
    mult, unit = _convert(values[-1], ingredient.unit)
    values = [_round(v * mult, unit) for v in values]
    mult, unit = _convert(values[-1], unit)  # rounding can reach 1000 g
    values = [v * mult for v in values]
    low, high = values[0], (values[1] if len(values) > 1 and values[1] != values[0] else None)
    return replace(ingredient, quantity=low, quantity_max=high, unit=unit)


def _one(q: Decimal) -> str:
    whole = int(q)
    frac = q - whole
    if frac < Decimal("0.01"):
        return str(whole)
    for value, glyph in _GLYPHS:
        if abs(frac - value) < Decimal("0.004"):
            return f"{whole} {glyph}" if whole else glyph
    if frac > Decimal("0.99"):
        return str(whole + 1)
    return format(q.quantize(Decimal("0.01"), ROUND_HALF_UP).normalize(), "f").replace(".", ",")


def format_quantity(quantity: Decimal | None, quantity_max: Decimal | None = None) -> str:
    """German display string for a quantity or range; empty string for no quantity."""
    if quantity is None:
        return ""
    if quantity_max is None:
        return _one(quantity)
    return f"{_one(quantity)}–{_one(quantity_max)}"
