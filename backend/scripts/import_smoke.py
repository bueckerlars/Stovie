"""Manual smoke test of the link import against real sites (SPEC 8: 20-URL test set). Needs network.

    uv run python scripts/import_smoke.py [url ...]

URLs rot; a failure here is information (site changed or blocks bots), not necessarily a bug.
"""

from __future__ import annotations

import sys

from stovie.modules.importing.adapters.outbound.extractor import SchemaOrgExtractor
from stovie.modules.importing.adapters.outbound.fetcher import HttpxFetcher
from stovie.modules.importing.application.ports import ImportFailed

URLS = [
    "https://www.chefkoch.de/rezepte/1208161226570428/Spaghetti-Carbonara.html",
    "https://www.chefkoch.de/rezepte/74441028021809/Tiramisu.html",
    "https://www.kitchenstories.com/de/rezepte/spaghetti-carbonara",
    "https://cooking.nytimes.com/recipes/1015819-chocolate-chip-cookies",
    "https://www.bbcgoodfood.com/recipes/classic-lasagne-0",
    "https://www.bbcgoodfood.com/recipes/easy-pancakes",
    "https://www.seriouseats.com/the-best-slow-cooked-bolognese-sauce-recipe",
    "https://www.eatsmarter.de/rezepte/spaghetti-bolognese",
    "https://www.allrecipes.com/recipe/10813/best-chocolate-chip-cookies/",
    "https://www.simplyrecipes.com/recipes/perfect_guacamole/",
    "https://www.bonappetit.com/recipe/bas-best-chocolate-chip-cookies",
    "https://www.gutekueche.at/spaghetti-bolognese-rezept-4010",
    "https://www.kitchenstories.com/currywurst/173535",
    "https://eatsmarter.de/rezepte/gulaschsuppe-nach-ungarischer-art",
    "https://www.lecker.de/blechkartoffeln-19154.html",
    "https://www.lecker.de/gefuellte-kartoffeln-aus-dem-ofen-84218.html",
    "https://www.essen-und-trinken.de/rezepte/52711-rzpt-hauptgericht-fischeintopf",
    "https://www.chefkoch.de/rezepte/1062121211526182/Vegetarischer-Gemuesecurry.html",
    "https://www.bbcgoodfood.com/recipes/easy-chocolate-cake",
    "https://www.bbcgoodfood.com/recipes/ultimate-chocolate-cake",
]


def main() -> int:
    fetcher, extractor = HttpxFetcher(), SchemaOrgExtractor()
    ok = 0
    print(f"{'result':8} {'ingr':>4} {'steps':>5} {'img':3}  url / detail")
    for url in sys.argv[1:] or URLS:
        try:
            found = extractor.extract(fetcher.fetch_html(url))
            d = found.draft
            good = bool(d.title and d.ingredients and d.steps)
            ok += good
            img = "y" if found.image_url else "-"
            print(f"{'PASS' if good else 'PARTIAL':8} {len(d.ingredients):4} {len(d.steps):5} {img:3}  {url}")
        except ImportFailed as e:
            print(f"{'FAIL':8} {'':4} {'':5} {'':3}  {url}  [{e.code}: {e.detail}]")
        except Exception as e:
            print(f"{'ERROR':8} {'':4} {'':5} {'':3}  {url}  [{type(e).__name__}: {e}]")
    total = len(sys.argv[1:] or URLS)
    print(f"\n{ok}/{total} usable (title + ingredients + steps)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
