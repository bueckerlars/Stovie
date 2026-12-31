"""Use cases of the ingredients module: parsing, and mapping names to the catalogue (ADR-0025)."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from uuid import UUID

from stovie.modules.ingredients.application.ports import Alias, IngredientsUow, Source
from stovie.modules.ingredients.domain.catalog import Catalog, Food, normalise
from stovie.modules.ingredients.domain.model import ParsedIngredient
from stovie.modules.ingredients.domain.parser import parse_line
from stovie.platform.kernel.errors import ValidationFailed
from stovie.platform.kernel.ids import Clock


def parse_ingredient_lines(lines: Sequence[str]) -> list[ParsedIngredient]:
    return [parse_line(line) for line in lines]


class IngredientService:
    def __init__(self, catalog: Catalog, uow: Callable[[], IngredientsUow], clock: Clock) -> None:
        self.catalog, self._uow, self._clock = catalog, uow, clock

    def _aliases(self, owner: UUID) -> dict[str, Alias]:
        with self._uow() as uow:
            return uow.aliases.for_user(owner)

    def explain(self, names: Iterable[str], owner: UUID) -> dict[str, tuple[Food | None, Source | None]]:
        """The food per name and where that comes from; no source: nobody has looked at the name yet.
        The user's own correction wins, then the catalogue, then what the model found."""
        aliases = self._aliases(owner)
        found: dict[str, tuple[Food | None, Source | None]] = {}
        for name in names:
            alias = aliases.get(normalise(name))
            food = self.catalog.match(name)
            if alias and (alias.source is Source.USER or food is None):
                mapped = self.catalog.by_id(alias.ingredient_id) if alias.ingredient_id else None
                found[name] = (mapped, alias.source)
            else:
                found[name] = (food, Source.CATALOG if food else None)
        return found

    def match_names(self, names: Iterable[str], owner: UUID) -> dict[str, UUID | None]:
        return {name: food.id if food else None for name, (food, _) in self.explain(names, owner).items()}

    def untried(self, names: Iterable[str], owner: UUID) -> list[str]:
        """Names neither the catalogue, the user nor the model has an answer for; one per spelling."""
        open_names = {
            normalise(n): n for n, (_, source) in self.explain(names, owner).items() if source is None
        }
        return [n for key, n in open_names.items() if key]

    def learn(self, owner: UUID, answers: Mapping[str, str | None]) -> None:
        """Stores a model's answers (name to catalogue key, None for no match) as the user's aliases."""
        found: dict[str, Alias] = {}
        for name, key in answers.items():
            food = self.catalog.by_key(key) if key else None  # an invented key counts as no match
            found[normalise(name)] = Alias(food.id if food else None, Source.MODEL)
        with self._uow() as uow:
            uow.aliases.add_missing(owner, found, self._clock.now())
            uow.commit()

    def correct(self, owner: UUID, name: str, catalog_name: str | None) -> None:
        """The user's own mapping, None for "no catalogue entry". Raises ValidationFailed."""
        food = self.catalog.match(catalog_name) if catalog_name is not None else None
        if catalog_name is not None and food is None:
            raise ValidationFailed("Diese Zutat steht nicht im Katalog.", code="unknown_ingredient")
        if not normalise(name):
            raise ValidationFailed("Diese Zutat hat keinen Namen.", code="unknown_ingredient")
        with self._uow() as uow:
            alias = Alias(food.id if food else None, Source.USER)
            uow.aliases.put(owner, normalise(name), alias, self._clock.now())
            uow.commit()
