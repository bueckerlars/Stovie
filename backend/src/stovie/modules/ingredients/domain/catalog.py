"""The ingredient catalogue: exact lookup after normalisation, and spelling suggestions (ADR-0025)."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from difflib import get_close_matches
from uuid import UUID, uuid5

_NAMESPACE = UUID(
    "5b0a3c1e-6f5d-4c0e-9a57-3f2f6f0f7a11"
)  # never change: every stored ingredient_id is built on it
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"})  # casefold turns ß into ss
_LEADING = re.compile(r"(?:(?:frisch|getrocknet|gemahlen)(?:e[mnrs]?)?|tk|bio) (?=.)")


@dataclass(frozen=True, slots=True)
class Food:
    key: str  # English, snake_case, never renamed
    name: str
    plural: str = ""
    aliases: tuple[str, ...] = ()
    staple: bool = False
    bring: str = ""  # Bring!'s German article for it or its wider kind ("Gouda" -> "Käse"); "" if it has none
    pack: int = 0  # grams in a usual package, for dry goods nobody buys by weight; 0: not such a food

    @property
    def id(self) -> UUID:
        return uuid5(_NAMESPACE, self.key)

    def spellings(self) -> list[str]:
        """Everything that means this food; the key itself counts as its English name."""
        return [s for s in (self.name, self.plural, self.key.replace("_", " "), *self.aliases) if s]


def normalise(name: str) -> str:
    """Lower case, umlauts written out, no accents or punctuation, single spaces."""
    text = unicodedata.normalize("NFC", name).casefold().translate(_UMLAUTS)
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


def without_leading_words(normalised: str) -> str:
    """ "frisch gemahlener pfeffer" -> "pfeffer": words that do not change which food it is."""
    while m := _LEADING.match(normalised):
        normalised = normalised[m.end() :]
    return normalised


class Catalog:
    def __init__(self, foods: Iterable[Food]) -> None:
        self.foods: Sequence[Food] = tuple(foods)
        self._by_key = {f.key: f for f in self.foods}
        self._by_id = {f.id: f for f in self.foods}
        self._by_name: dict[str, Food] = {}
        # What suggestions offer: German names only, normalised -> as written.
        self._offered: dict[str, str] = {}
        for food in self.foods:
            for spelling in food.spellings():
                self._by_name.setdefault(normalise(spelling), food)
            for spelling in filter(None, (food.name, food.plural)):
                self._offered.setdefault(normalise(spelling), spelling)

    def by_key(self, key: str) -> Food | None:
        return self._by_key.get(key)

    def by_id(self, ingredient_id: UUID) -> Food | None:
        return self._by_id.get(ingredient_id)

    def match(self, name: str) -> Food | None:
        """Exact only: a wrong food is worse than none."""
        n = normalise(name)
        return self._by_name.get(n) or self._by_name.get(without_leading_words(n))

    def suggest(self, q: str, limit: int = 8) -> list[str]:
        """Prefix hits, then the text anywhere, then similar spellings for typos."""
        typed = normalise(q)
        if not typed:
            return []
        hits = sorted(
            (n for n in self._offered if typed in n), key=lambda n: (not n.startswith(typed), len(n), n)
        )
        if len(hits) < limit:
            close = get_close_matches(typed, self._offered, n=limit, cutoff=0.75)
            hits += [n for n in close if n not in hits]
        return [self._offered[n] for n in hits[:limit]]
