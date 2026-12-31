"""What an ingredient is called on the shopping list, and how amounts of the same article are merged.

An entry is an article ("Zwiebeln") and a specification ("2, Rote Zwiebel"): amounts joined with " + ",
then the name from the recipe if the article alone is too general."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal

from stovie.modules.ingredients import api as ingredients
from stovie.modules.shopping.application.ports import ListItem

_BASE = {"kg": ("g", 1000), "l": ("ml", 1000)}
_PLUS, _COMMA = " + ", ", "


@dataclass(frozen=True, slots=True)
class Line:
    """An ingredient as the recipe page shows it."""

    quantity: str
    unit: str | None
    name: str


@dataclass(frozen=True, slots=True)
class Amount:
    low: Decimal
    high: Decimal | None
    unit: str | None

    def __str__(self) -> str:
        return " ".join(filter(None, (ingredients.format_quantity(self.low, self.high), self.unit)))


@dataclass(frozen=True, slots=True)
class Entry:
    article: str
    name: str  # as in the recipe; "" if the article says it all
    amounts: tuple[Amount | str, ...]  # text: something written by hand
    staple: bool = False
    lines: tuple[int, ...] = ()  # the recipe lines it stands for

    @property
    def key(self) -> tuple[str, str]:
        return ingredients.normalise(self.article), ingredients.normalise(self.name)

    @property
    def specification(self) -> str:
        return _COMMA.join(filter(None, (_PLUS.join(map(str, self.amounts)), self.name)))


def read_amount(text: str) -> Amount | None:
    """ "500 g", "1–2 EL", "3 Blatt"; None if there is more to it, as in "500 g Bio"."""  # noqa: RUF002
    p = ingredients.parse_line(text)
    if p.quantity is None or p.note or (p.name and (p.unit or " " in p.name)):
        return None
    return Amount(p.quantity, p.quantity_max, p.unit or p.name or None)


def _add(a: Amount, b: Amount) -> Amount | None:
    """The sum, None if the units differ. Rounded and promoted (1100 g -> 1,1 kg) like scaled recipes."""
    unit, factors = a.unit, (1, 1)
    if a.unit != b.unit:
        (unit_a, fa), (unit_b, fb) = (_BASE.get(u or "", (u, 1)) for u in (a.unit, b.unit))
        if unit_a != unit_b:
            return None
        unit, factors = unit_a, (fa, fb)
    low = a.low * factors[0] + b.low * factors[1]
    high = (a.high or a.low) * factors[0] + (b.high or b.low) * factors[1]
    p = ingredients.scale(
        ingredients.ParsedIngredient("", low, high if high > low else None, unit, "", None), Decimal(1)
    )
    assert p.quantity is not None  # noqa: S101  (scale keeps a quantity)
    return Amount(p.quantity, p.quantity_max, p.unit)


def merge(have: Sequence[Amount | str], more: Iterable[Amount | str]) -> tuple[Amount | str, ...]:
    merged = list(have)
    for new in more:
        for i, old in enumerate(merged):
            if isinstance(old, Amount) and isinstance(new, Amount) and (total := _add(old, new)):
                merged[i] = total
                break
        else:
            merged.append(new)
    return tuple(merged)


class Namer:
    """Names articles. `foods`: what each name that will be asked for means to the user.
    `known`: the articles the shopping list app has itself, by normalised name."""

    def __init__(self, foods: Mapping[str, ingredients.Food | None], known: Mapping[str, str]) -> None:
        self._foods, self._known = foods, known

    def resolve(self, name: str) -> tuple[str, str]:
        """Article and the name to add to the specification: "Rote Zwiebel" -> "Zwiebeln", "Rote Zwiebel"."""
        if known := self._known.get(ingredients.normalise(name)):
            return known, ""
        food = self._foods.get(name)
        if food is None:
            return name, ""
        article = food.bring or food.plural or food.name
        forms = {food.name, food.plural} if article in (food.name, food.plural) else {article}
        says_it_all = ingredients.normalise(name) in {ingredients.normalise(f) for f in forms if f}
        return article, "" if says_it_all else name

    def entries(self, lines: Sequence[Line]) -> list[Entry]:
        """One entry per article and name, in the order of the recipe."""
        found: dict[tuple[str, str], Entry] = {}
        for i, line in enumerate(lines):
            article, name = self.resolve(line.name)
            amount = read_amount(line.quantity) if line.quantity else None
            if amount and line.unit:
                amount = replace(amount, unit=ingredients.canonical_unit(line.unit))
            food = self._foods.get(line.name)
            amounts = (amount,) if amount else ()
            entry = Entry(article, name, amounts, food.staple if food else False, (i,))
            if old := found.get(entry.key):
                entry = replace(old, amounts=merge(old.amounts, amounts), lines=(*old.lines, i))
            found[entry.key] = entry
        return list(found.values())

    def read(self, article: str, specification: str) -> Entry:
        """An entry from the list. Whatever is not a known name or amount stays as text."""
        text, name = specification.strip(), ""
        head, comma, tail = text.rpartition(_COMMA)
        for before, candidate in (("", text), (head, tail)) if comma else (("", text),):
            if self._foods.get(candidate) and self.resolve(candidate) == (article, candidate):
                text, name = before, candidate
                break
        parts = [read_amount(p) or p for p in text.split(_PLUS) if p.strip()]
        return Entry(article, name, tuple(parts))


def names_in(items: Iterable[ListItem]) -> set[str]:
    """Every text in the entries that may be an ingredient name, see `Namer.read`."""
    found: set[str] = set()
    for item in items:
        text = item.specification.strip()
        found |= {item.article, text, text.rpartition(_COMMA)[2]}
    return found - {""}


def add_to_list(namer: Namer, current: Sequence[ListItem], wanted: Sequence[ListItem]) -> list[ListItem]:
    """The entries to write: changed ones keep their id, new ones have none."""
    rows: dict[tuple[str, str], tuple[ListItem | None, Entry]] = {}
    for item in current:
        # An article written by hand ("Rote Zwiebel") may already say what we would add to "Zwiebeln".
        article, own_name = namer.resolve(item.article)
        entry = namer.read(article, item.specification)
        key = replace(entry, name=entry.name or own_name).key
        rows.setdefault(key, (item, entry))
    changed: dict[tuple[str, str], ListItem] = {}
    for new in wanted:
        entry = namer.read(new.article, new.specification)
        key, on_list = entry.key, None
        if key in rows:
            on_list, old = rows[key]
            entry = replace(old, amounts=merge(old.amounts, entry.amounts))
        rows[key] = (on_list, entry)
        changed[key] = ListItem(
            on_list.article if on_list else entry.article,
            entry.specification,
            on_list.id if on_list else None,
        )
    return list(changed.values())
