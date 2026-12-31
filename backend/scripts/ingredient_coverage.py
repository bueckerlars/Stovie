"""How many ingredient lines the catalogue maps, and the most frequent names it does not know.

    uv run python scripts/ingredient_coverage.py data/stovie.db

Read-only. Counts current versions of recipes that are not deleted, without private aliases.
"""

from __future__ import annotations

import sqlite3
import sys
from collections import Counter

from stovie.modules.ingredients.adapters.outbound.seed import load_catalog
from stovie.modules.ingredients.domain.catalog import normalise

SQL = """SELECT i.name FROM recipe_ingredients i JOIN recipes r ON r.current_version_id = i.version_id
WHERE r.deleted_at IS NULL"""


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    names = [n for (n,) in sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True).execute(SQL)]
    catalog = load_catalog()
    unknown = Counter(normalise(n) for n in names if catalog.match(n) is None)
    mapped = len(names) - unknown.total()
    print(f"{mapped} of {len(names)} lines mapped ({mapped / max(len(names), 1):.0%})")
    for name, count in unknown.most_common(200):
        print(f"{count:4} {name}")


if __name__ == "__main__":
    main()
