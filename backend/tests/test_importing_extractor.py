from pathlib import Path

import pytest

from stovie.modules.importing.adapters.outbound.extractor import SchemaOrgExtractor
from stovie.modules.importing.application.ports import FetchedPage, NoRecipeFound

FIX = Path(__file__).parent / "fixtures" / "importing"


def extract(name, url="https://koch.example/r/1"):
    return SchemaOrgExtractor().extract(FetchedPage(url, (FIX / name).read_text()))


def test_german_jsonld():
    e = extract("chefkoch_jsonld.html")
    d = e.draft
    assert (d.title, d.servings, d.prep_min, d.cook_min) == ("Spaghetti Bolognese", 4, 30, 60)
    assert [i.raw_text for i in d.ingredients][1] == "400 g Hackfleisch"
    assert len(d.steps) == 3
    assert d.tags == ["Nudeln", "Hackfleisch", "Italien", "Hauptspeise"]  # deduped, category last
    assert e.image_url == "https://img.example.de/bolo.jpg"


def test_english_graph_total_only_and_relative_image():
    e = extract("english_graph.html", "https://cook.example.com/p/pancakes")
    assert e.draft.servings == 8
    assert (e.draft.prep_min, e.draft.cook_min) == (None, 25)
    assert e.image_url == "https://cook.example.com/img/pancakes.jpg"
    assert e.draft.tags == []


def test_microdata():
    e = extract("microdata.html")
    assert e.draft.title == "Linsensuppe"
    assert e.draft.servings == 6
    assert len(e.draft.ingredients) == 3
    assert e.image_url == "https://koch.example/bilder/linsen.jpg"


def test_howto_sections_are_flattened_without_headings():
    d = extract("howtosection.html").draft
    assert d.steps == [
        "Brown the mince.",
        "Add passata and simmer.",
        "Layer sheets and sauce.",
        "Bake for 45 minutes.",
    ]  # section names dropped
    assert (d.prep_min, d.cook_min) == (20, 45)


def test_no_recipe():
    with pytest.raises(NoRecipeFound):
        extract("no_recipe.html")


def test_tags_capped_at_ten():
    html = (
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Recipe","name":"X","recipeIngredient":["1 Ei"],'
        '"keywords":"' + ",".join(f"t{i}" for i in range(30)) + '"}</script>'
    )
    assert len(SchemaOrgExtractor().extract(FetchedPage("https://a.example/", html)).draft.tags) == 10
