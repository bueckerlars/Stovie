"""Reads the curated catalogue, `data/catalog.tsv`. It ships with the code; a change is a reviewed PR."""

from __future__ import annotations

import csv
from pathlib import Path

from stovie.modules.ingredients.domain.catalog import Catalog, Food

_FILE = Path(__file__).parents[2] / "data" / "catalog.tsv"


def load_catalog() -> Catalog:
    with _FILE.open(encoding="utf-8", newline="") as f:
        return Catalog(
            Food(
                r["key"],
                r["name"],
                r["plural"],
                tuple(filter(None, r["aliases"].split("|"))),
                r["staple"] == "1",
                r["bring"],
                int(r["pack"] or 0),
            )
            for r in csv.DictReader(f, delimiter="\t")
        )
