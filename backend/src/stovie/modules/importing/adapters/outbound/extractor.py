"""RecipeExtractor on recipe-scrapers (schema.org JSON-LD / Microdata, any site)."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from recipe_scrapers import scrape_html

from stovie.modules.importing.application.ports import Extracted, FetchedPage, NoRecipeFound
from stovie.modules.recipes.api import IngredientInput, RecipeDraft

MAX_TAGS = 10


def _get[T](fn: Callable[[], T]) -> T | None:
    """recipe-scrapers raises for every missing field; a missing optional field is just None."""
    try:
        return fn()
    except Exception:
        return None


class SchemaOrgExtractor:
    def extract(self, page: FetchedPage) -> Extracted:
        try:
            s: Any = scrape_html(page.html, page.url, supported_only=False)
            title = (s.title() or "").strip()
            ingredients = s.ingredients()
        except Exception as e:
            raise NoRecipeFound from e
        if not title or not ingredients:
            raise NoRecipeFound
        prep, cook, total = (_get(getattr(s, m)) for m in ("prep_time", "cook_time", "total_time"))
        if not prep and not cook:
            cook = total  # only the total is known
        yields = re.search(r"\d+", _get(s.yields) or "")
        tags: dict[str, None] = {}  # ordered, case-insensitive dedupe
        for t in [*(_get(s.keywords) or []), _get(s.category)]:
            if t and t.strip() and t.strip().lower() not in {k.lower() for k in tags}:
                tags[t.strip()] = None
        # recipe-scrapers flattens HowToSection and keeps the section names as steps; drop them.
        raw = _get(lambda: s.schema.data.get("recipeInstructions")) or []
        sections = {
            x["name"].strip()
            for x in raw
            if isinstance(x, dict) and x.get("@type") == "HowToSection" and x.get("name")
        }
        draft = RecipeDraft(
            title=title,
            description=(_get(s.description) or "").strip() or None,
            servings=int(yields.group()) if yields else None,
            prep_min=prep or None,
            cook_min=cook or None,
            ingredients=[IngredientInput(raw_text=i.strip()) for i in ingredients if i.strip()],
            steps=[
                x.strip() for x in _get(s.instructions_list) or [] if x.strip() and x.strip() not in sections
            ],
            tags=list(tags)[:MAX_TAGS],
            origin="import_url",
        )
        return Extracted(draft, _get(s.image))
