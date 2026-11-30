"""Rule-based ingredient line parser (SPEC 3.1a step 1): quantity, unit, name, note (German, English)."""
# ruff: noqa: RUF001

from __future__ import annotations

import re
from decimal import Decimal

from stovie.modules.ingredients.domain.model import ParsedIngredient
from stovie.modules.ingredients.domain.units import UNITS

_VULGAR = {
    "½": "1/2", "¼": "1/4", "¾": "3/4", "⅓": "1/3", "⅔": "2/3", "⅕": "1/5", "⅖": "2/5",
    "⅗": "3/5", "⅘": "4/5", "⅙": "1/6", "⅚": "5/6", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8",
}  # fmt: skip
_VULGAR_RE = f"[{''.join(_VULGAR)}]"
_WORDS = {
    "ein": 1, "eine": 1, "einen": 1, "einem": 1, "einer": 1, "eines": 1, "zwei": 2, "drei": 3, "vier": 4,
    "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "zwölf": 12,
    "halbe": "0.5", "halber": "0.5", "halben": "0.5", "halbes": "0.5",
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "half": "0.5",
}  # fmt: skip
_NUM = r"\d+\s+[1-9]\d*/[1-9]\d*|\d+/[1-9]\d*|\d+(?:[.,]\d+)?"
_QTY = re.compile(
    rf"^(?P<a>{_NUM})(?:(?:\s*[-–—]\s*|\s+(?:bis|to)\s+)(?P<b>{_NUM}))?(?=\s|[^\W\d_]|$)", re.IGNORECASE
)
_VAGUE = re.compile(r"^(?:ein paar|ein wenig|einige|etwas|some|a few|a little|a bit of)(?:\s+|$)", re.I)
_HALF = re.compile(r"^(?:eine?n?|a|an)\s+(?:halbe[nrs]?|half)\s+", re.I)
_WORD = re.compile(r"^(\w+)\s+", re.I)
_UNIT = re.compile(r"^([^\W\d_]+)\.?(?=\s|$)")
_BRACKET = re.compile(r"\(([^()]*)\)")
_NOTE_COMMA = re.compile(r"(?<!\d),|,(?!\d)")  # a comma between digits is a decimal comma


def _dec(s: str) -> Decimal:
    s = s.strip().replace(",", ".")
    if "/" not in s:
        return Decimal(s)
    whole, _, frac = s.rpartition(" ")
    num, den = frac.split("/")
    return (Decimal(whole) if whole else Decimal(0)) + Decimal(num) / Decimal(den)


def _prepare(text: str) -> str:
    text = re.sub(rf"(\d)\s*({_VULGAR_RE})", lambda m: f"{m[1]} {_VULGAR[m[2]]}", text)
    text = re.sub(_VULGAR_RE, lambda m: _VULGAR[m[0]], text).replace("⁄", "/")
    return " ".join(text.split())


def parse_line(text: str) -> ParsedIngredient:
    raw = text.strip()
    s = _prepare(raw)

    notes = _BRACKET.findall(s)
    s = " ".join(_BRACKET.sub(" ", s).split())
    head, *tail = _NOTE_COMMA.split(s, maxsplit=1)
    notes += tail
    note = ", ".join(n.strip() for n in notes if n.strip()) or None
    rest = head.strip()

    qty: Decimal | None = None
    qty_max: Decimal | None = None
    if m := _QTY.match(rest):
        qty = _dec(m["a"])
        qty_max = _dec(m["b"]) if m["b"] else None
        rest = rest[m.end() :].strip()
    elif _VAGUE.match(rest):
        rest = _VAGUE.sub("", rest, count=1)
    elif m := _HALF.match(rest):
        qty, rest = Decimal("0.5"), rest[m.end() :]
    elif (m := _WORD.match(rest)) and m[1].lower() in _WORDS:
        qty, rest = Decimal(str(_WORDS[m[1].lower()])), rest[m.end() :]
        if m[1].lower() == "half":
            rest = re.sub(r"^a\s+", "", rest, flags=re.I)

    if qty_max is not None and qty is not None:
        if qty_max < qty:
            qty, qty_max = qty_max, qty
        if qty_max == qty:
            qty_max = None

    unit: str | None = None
    if qty is not None and (m := _UNIT.match(rest)) and m[1].lower() in UNITS:
        unit = UNITS[m[1].lower()]
        rest = re.sub(r"^(?:von|of)\s+", "", rest[m.end() :].strip(), flags=re.I)

    return ParsedIngredient(raw, qty, qty_max, unit, rest.strip(), note)
