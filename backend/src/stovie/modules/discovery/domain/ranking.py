"""Ranks recipes by how much of them a pantry covers (SPEC 3.3)."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Line:
    label: str  # as written in the recipe
    name: str  # normalised
    food: UUID | None = None  # the catalogue entry, if the name has one
    ignored: bool = False  # staples and optional ingredients are neither needed nor missing


@dataclass(frozen=True, slots=True)
class Hit[T]:
    recipe: T
    have: int
    need: int
    missing: list[str]


def rank[T](
    recipes: Iterable[tuple[T, str, Sequence[Line]]],  # recipe, title, lines
    foods: Collection[UUID],
    names: Collection[str],
    limit: int = 50,
) -> list[Hit[T]]:
    """Fewest missing first, then most covered, then by title. Recipes without any hit are left out."""
    hits: list[tuple[int, int, str, Hit[T]]] = []
    for recipe, title, lines in recipes:
        needed: dict[UUID | str, Line] = {}  # the same food twice counts once
        for line in lines:
            if not line.ignored:
                needed.setdefault(line.food or line.name, line)
        missing = [i.label for i in needed.values() if i.food not in foods and i.name not in names]
        have = len(needed) - len(missing)
        if have:
            hits.append((len(missing), -have, title.casefold(), Hit(recipe, have, len(needed), missing)))
    hits.sort(key=lambda h: h[:3])
    return [h[3] for h in hits[:limit]]
