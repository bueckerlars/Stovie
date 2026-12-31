"""What an ingredient is called on the shopping list, and how amounts of the same article are merged.

An entry is an article ("Zwiebeln") and a specification ("2, Rote Zwiebel"): amounts joined with " + ",
then the name from the recipe if the article alone is too general. Flour is told apart by its type
("Mehl", "Type 550"). What fits into one usual package has no amount: people buy the package."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal

from stovie.modules.ingredients import api as ingredients
from stovie.modules.shopping.application.ports import ListItem

_BASE = {"kg": ("g", 1000), "l": ("ml", 1000)}
_PLUS, _COMMA = " + ", ", "
# Grams at most, for goods sold in packages. A unit that is not here ("2 Packungen") is never left out.
_GRAMS: dict[str | None, Decimal | int] = {
    "mg": Decimal("0.001"), "g": 1, "kg": 1000, "ml": 1, "l": 1000, "Prise": 1, "TL": 5, "EL": 15,
    "Tasse": 250, "cup": 240, "oz": 29, "lb": 454,
}  # fmt: skip
# Foods whose aliases all mean the same thing to buy: "Weizenmehl" is just "Mehl".
_PLAIN = {"wheat_flour", "sugar", "breadcrumbs", "cornstarch"}
# "Type 550", "Tipo 00", and the bare number in "Weizenmehl 550" (but not "Mehl 550 g").
_TYPE = re.compile(
    r"\(?(?:\bTyp[e.]?\s*(?P<type>\d{3,4})\b|\bTipo\s*(?P<tipo>00?)\b"
    r"|(?<=mehl )\(?(?P<bare>405|550|630|812|997|1050|1150|1370|1600|1700)\b(?!\s*(?:k?g|ml|gramm)\b))\)?",
    re.IGNORECASE,
)


def split_type(text: str) -> tuple[str, str]:
    """ "Dinkelmehl (Type 630)" -> "Dinkelmehl", "Type 630"; the type is "" if there is none."""
    m = _TYPE.search(text)
    if m is None:
        return text, ""
    kind = f"Tipo {m['tipo']}" if m["tipo"] else f"Type {m['type'] or m['bare']}"
    return " ".join((text[: m.start()] + " " + text[m.end() :]).split()).strip(" ,"), kind


def food_name(name: str) -> str:
    """The name to look up in the catalogue: without the flour type, unless that is all there is."""
    return split_type(name)[0] or name


type Variant = tuple[str, str, str]  # article, kind, flour type


@dataclass(frozen=True, slots=True)
class Line:
    """An ingredient as the recipe page shows it."""

    quantity: str
    unit: str | None
    name: str
    note: str | None = None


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
    name: str  # as in the recipe, with the flour type; "" if the article says it all
    amounts: tuple[Amount | str, ...]  # text: something written by hand
    staple: bool = False
    lines: tuple[int, ...] = ()  # the recipe lines it stands for

    @property
    def variant(self) -> Variant:
        kind, flour_type = split_type(self.name)
        return ingredients.normalise(self.article), ingredients.normalise(kind), flour_type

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


def _fits(amounts: Iterable[Amount | str], pack: int) -> bool:
    total = Decimal(0)
    for a in amounts:
        if isinstance(a, str) or a.unit not in _GRAMS:
            return False
        total += (a.high or a.low) * _GRAMS[a.unit]
    return total <= pack


def _find(variants: Sequence[Variant], wanted: Variant) -> int | None:
    """The same thing to buy. A flour without a type goes with any type, but the same type comes first."""
    if wanted in variants:
        return variants.index(wanted)
    *what, flour_type = wanted
    return next((i for i, (*w, t) in enumerate(variants) if w == what and not (t and flour_type)), None)


def _add_type(name: str, variant: Variant, wanted: Variant) -> str:
    """`name`, made more precise if only the wanted entry knows the flour type."""
    return name if variant[2] else " ".join(filter(None, (name, wanted[2])))


class Namer:
    """Names articles. `foods`: what each `food_name` that will be asked for means to the user.
    `known`: the articles the shopping list app has itself, by normalised name."""

    def __init__(self, foods: Mapping[str, ingredients.Food | None], known: Mapping[str, str]) -> None:
        self._foods, self._known = foods, known

    def resolve(self, name: str) -> tuple[str, str]:
        """Article and the name to add to the specification: "Rote Zwiebel" -> "Zwiebeln", "Rote Zwiebel"."""
        flour_type, name = split_type(name)[1], food_name(name)
        article, own = self._resolve(name)
        if own == flour_type:  # "Tipo 00" alone
            return article, own
        return article, " ".join(filter(None, (own, flour_type)))

    def _resolve(self, name: str) -> tuple[str, str]:
        if known := self._known.get(ingredients.normalise(name)):
            return known, ""
        food = self._foods.get(name)
        if food is None:
            return name, ""
        article = food.bring or food.plural or food.name
        forms = {food.name, food.plural} if article in (food.name, food.plural) else {article}
        says_it_all = ingredients.normalise(name) in {ingredients.normalise(f) for f in forms if f}
        says_it_all = says_it_all or food.key in _PLAIN
        return article, "" if says_it_all else name

    def entries(self, lines: Sequence[Line]) -> list[Entry]:
        """One entry per thing to buy, in the order of the recipe."""
        found: list[Entry] = []
        for i, line in enumerate(lines):
            article, name = self.resolve(line.name)
            # A note says how to prepare it ("gesiebt"); only the flour type matters in the shop.
            if not split_type(name)[1]:
                name = " ".join(filter(None, (name, split_type(f"{line.name} {line.note or ''}")[1])))
            amount = read_amount(line.quantity) if line.quantity else None
            if amount and line.unit:
                amount = replace(amount, unit=ingredients.canonical_unit(line.unit))
            food = self._food(line)
            amounts = (amount,) if amount else ()
            entry = Entry(article, name, amounts, food.staple if food else False, (i,))
            at = _find([e.variant for e in found], entry.variant)
            if at is None:
                found.append(entry)
                continue
            old = found[at]
            found[at] = replace(
                old,
                name=_add_type(old.name, old.variant, entry.variant),
                amounts=merge(old.amounts, amounts),
                lines=(*old.lines, i),
            )
        return [self._without_small_amounts(e, self._food(lines[e.lines[0]])) for e in found]

    def _food(self, line: Line) -> ingredients.Food | None:
        return self._foods.get(food_name(line.name))

    @staticmethod
    def _without_small_amounts(entry: Entry, food: ingredients.Food | None) -> Entry:
        # shortcut: two recipes that need more than a package only together go unnoticed; to see that,
        # Stovie would have to remember what it sent.
        return replace(entry, amounts=()) if food and food.pack and _fits(entry.amounts, food.pack) else entry

    def read(self, article: str, specification: str) -> Entry:
        """An entry from the list. Whatever is not a known name or amount stays as text."""
        text, name = specification.strip(), ""
        head, comma, tail = text.rpartition(_COMMA)
        for before, candidate in (("", text), (head, tail)) if comma else (("", text),):
            bare, flour_type = split_type(candidate)
            if flour_type and not bare:
                text, name = before, flour_type
                break
            if food := self._foods.get(food_name(candidate)):
                own_article, own_name = self.resolve(candidate)
                if article in (own_article, food.bring):  # "Mehl", "Dinkelmehl": written by hand
                    text, name = before, own_name if article == own_article else candidate
                    break
        parts = [read_amount(p) or p for p in text.split(_PLUS) if p.strip()]
        return Entry(article, name, tuple(parts))


def names_in(items: Iterable[ListItem]) -> set[str]:
    """Every text in the entries that may be an ingredient name, see `Namer.read`."""
    found: set[str] = set()
    for item in items:
        text = item.specification.strip()
        found |= {item.article, text, text.rpartition(_COMMA)[2]}
    return {food_name(text) for text in found - {""}}


def add_to_list(namer: Namer, current: Sequence[ListItem], wanted: Sequence[ListItem]) -> list[ListItem]:
    """The entries to write: changed ones keep their id, new ones have none.
    What is already there is left out."""
    rows: list[tuple[ListItem | None, Entry]] = []
    variants: list[Variant] = []
    for item in current:
        # An article written by hand ("Rote Zwiebel") may already say what we would add to "Zwiebeln".
        article, _ = namer.resolve(item.article)
        entry = namer.read(article, item.specification)
        what, kind, _ = Entry(*namer.resolve(split_type(entry.name)[0] or item.article), ()).variant
        flour_type = split_type(item.article)[1] or split_type(f"{item.article} {item.specification}")[1]
        rows.append((item, entry))
        variants.append((what, kind, flour_type))
    changed: dict[int, ListItem] = {}
    for new in wanted:
        entry = namer.read(new.article, new.specification)
        at = _find(variants, entry.variant)
        if at is None:
            at = len(rows)
            rows.append((None, entry))
            variants.append(entry.variant)
        else:
            on_list, old = rows[at]
            name = _add_type(old.name, variants[at], entry.variant)
            merged = replace(old, name=name, amounts=merge(old.amounts, entry.amounts))
            if merged == old:
                continue
            rows[at] = (on_list, merged)
            variants[at] = (*variants[at][:2], variants[at][2] or entry.variant[2])
        on_list, entry = rows[at]
        changed[at] = ListItem(
            on_list.article if on_list else entry.article,
            entry.specification,
            on_list.id if on_list else None,
        )
    return list(changed.values())
