"""Value objects of the ingredients module (stdlib only)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class ParsedIngredient:
    """One ingredient line split into parts. `name` stays free text in 0.1.0 (no catalogue yet).

    `unit` is a canonical singular label ("EL", "TL", "g", "Prise", "cup", ...), never a plural or alias.
    `quantity_max` is set only for ranges ("1-2 EL": quantity=1, quantity_max=2).
    """

    raw_text: str
    quantity: Decimal | None
    quantity_max: Decimal | None
    unit: str | None
    name: str
    note: str | None
