"""Use cases of the ingredients module. Pure and synchronous, so there are no ports yet."""

from __future__ import annotations

from collections.abc import Sequence

from stovie.modules.ingredients.domain.model import ParsedIngredient
from stovie.modules.ingredients.domain.parser import parse_line


def parse_ingredient_lines(lines: Sequence[str]) -> list[ParsedIngredient]:
    return [parse_line(line) for line in lines]
