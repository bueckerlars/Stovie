"""Export formats: schema.org/Recipe JSON-LD and Markdown. Pure functions."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict
from typing import Any

from stovie.modules.recipes.application.formatting import format_line
from stovie.modules.recipes.domain.model import RecipeView

EXPORT_VERSION = 1


def slug(title: str) -> str:
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "rezept"


def _iso_minutes(m: int | None) -> str | None:
    return None if m is None else f"PT{m}M"


def to_jsonld(
    view: RecipeView, images: list[str] | None = None, step_images: list[str | None] | None = None
) -> dict[str, Any]:
    """`images`: urls to put into `image` (relative paths inside a ZIP, or none)."""
    r, c = view.recipe, view.version.content
    total = None if c.prep_min is None and c.cook_min is None else (c.prep_min or 0) + (c.cook_min or 0)
    doc: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "name": r.title,
        "description": c.description,
        "recipeYield": None if c.servings is None else str(c.servings),
        "prepTime": _iso_minutes(c.prep_min),
        "cookTime": _iso_minutes(c.cook_min),
        "totalTime": _iso_minutes(total),
        "recipeIngredient": [format_line(i) for i in c.ingredients],
        "recipeInstructions": [
            {"@type": "HowToStep", "text": s}
            | ({"image": step_images[n]} if step_images and step_images[n] else {})
            for n, s in enumerate(c.steps)
        ],
        "keywords": ", ".join(r.tags) or None,
        "isBasedOn": r.source_url,
        "dateCreated": r.created_at.isoformat(),
        "image": images or None,
        "identifier": str(r.id),
        # what schema.org cannot hold, so a backup loses nothing
        "x-stovie": {
            "version_no": view.version.version_no,
            "note": c.note,
            "source_text": r.source_text,
            "origin": r.origin,
            "is_favorite": r.is_favorite,
            "step_ingredients": [None if p is None else asdict(p) for p in c.step_ingredients],
            "ingredients": [
                {
                    "raw_text": i.raw_text,
                    "quantity": None if i.quantity is None else float(i.quantity),
                    "quantity_max": None if i.quantity_max is None else float(i.quantity_max),
                    "unit": i.unit,
                    "name": i.name,
                    "note": i.note,
                    "group": i.group,
                }
                for i in c.ingredients
            ],
        },
    }
    return {k: v for k, v in doc.items() if v is not None}


def to_markdown(view: RecipeView) -> str:
    r, c = view.recipe, view.version.content
    out = [f"# {r.title}", ""]
    if c.description:
        out += [c.description, ""]
    facts = [
        f"Portionen: {c.servings}" if c.servings else "",
        f"Vorbereitung: {c.prep_min} Min." if c.prep_min is not None else "",
        f"Kochzeit: {c.cook_min} Min." if c.cook_min is not None else "",
    ]
    if any(facts):
        out += ["*" + " · ".join(f for f in facts if f) + "*", ""]
    if c.ingredients:
        out += ["## Zutaten", ""]
        group: str | None = None
        for i in c.ingredients:
            if i.group != group and i.group:
                out += ["", f"### {i.group}", ""]
            group = i.group
            out.append(f"- {format_line(i)}")
        out.append("")
    if c.steps:
        out += ["## Zubereitung", ""]
        out += [f"{n}. {s}" for n, s in enumerate(c.steps, 1)]
        out.append("")
    if c.note:
        out += ["## Notiz", "", c.note, ""]
    if r.tags:
        out += [f"Tags: {', '.join(r.tags)}", ""]
    if r.source_url or r.source_text:
        out += [f"Quelle: {r.source_url or r.source_text}", ""]
    return "\n".join(out)
