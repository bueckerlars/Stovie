from decimal import Decimal
from uuid import uuid4

import pytest

from recipes_fakes import World
from stovie.modules.recipes.application.dto import IngredientInput, RecipeDraft
from stovie.modules.recipes.events import RecipeCreated, RecipeDeleted, RecipeRestored, RecipeVersionCreated
from stovie.platform.kernel.errors import NotFoundError, ValidationFailed

ME = uuid4()


def draft(**kw):
    return RecipeDraft(
        title="Gulasch", servings=4, ingredients=[IngredientInput(raw_text="500 g Rindfleisch")], **kw
    )


def test_create_parses_raw_text_and_emits_event():
    w = World()
    rid = w.service.create(draft(tags=["Fleisch", "fleisch"]), ME)
    view = w.service.get(rid)
    line = view.version.content.ingredients[0]
    assert (line.quantity, line.unit, line.name) == (Decimal(500), "g", "Rindfleisch")
    assert view.recipe.tags == ["Fleisch"]
    assert [type(e) for e in w.events] == [RecipeCreated]


def test_explicit_parts_are_stored_as_sent():
    w = World()
    rid = w.service.create(
        RecipeDraft(
            title="X", ingredients=[IngredientInput(name="Mehl", quantity=Decimal(3), unit="g", group="Teig")]
        ),
        ME,
    )
    line = w.service.get(rid).version.content.ingredients[0]
    assert (line.name, line.quantity, line.group, line.raw_text) == ("Mehl", Decimal(3), "Teig", "Mehl")


def test_update_creates_version_and_keeps_history():
    w = World()
    rid = w.service.create(draft(), ME)
    v1 = w.service.get(rid).version
    view = w.service.update(rid, {"servings": 6, "change_summary": "mehr"}, ME)
    assert (view.version.version_no, view.version.parent_version_id, view.version.change_summary) == (
        2,
        v1.id,
        "mehr",
    )
    assert view.version.content.ingredients == v1.content.ingredients  # untouched parts carry over
    assert w.repo.versions_[v1.id].content.servings == 4
    assert isinstance(w.events[-1], RecipeVersionCreated)


def test_restore_copies_old_content_into_a_new_version():
    w = World()
    rid = w.service.create(draft(), ME)
    v1 = w.service.get(rid).version
    w.service.update(rid, {"servings": 9, "steps": ["a"]}, ME)
    view = w.service.restore(rid, v1.id, ME)
    assert view.version.version_no == 3
    assert view.version.content.servings == 4 and view.version.content.steps == ()
    assert isinstance(w.events[-1], RecipeRestored)
    assert [v.version_no for v in w.service.versions(rid)] == [3, 2, 1]
    assert w.service.versions(rid)[0].editor_name == "Anna"
    with pytest.raises(NotFoundError):
        w.service.restore(rid, uuid4(), ME)


def test_restore_reverts_title_tags_and_source():
    w = World()
    rid = w.service.create(draft(tags=["Fleisch"], source_url="https://a.example/x", source_text="Oma"), ME)
    v1 = w.service.get(rid).version
    w.service.update(rid, {"title": "Suppe", "tags": ["Suppe"], "source_url": None, "source_text": None}, ME)
    w.service.update(rid, {"servings": 2}, ME)  # unchanged fields carry over
    cur = w.service.get(rid)
    assert (cur.recipe.title, cur.version.content.title, cur.recipe.tags) == ("Suppe", "Suppe", ["Suppe"])
    view = w.service.restore(rid, v1.id, ME)
    r = w.service.get(rid).recipe
    assert (r.title, r.tags, r.source_url, r.source_text) == (
        "Gulasch",
        ["Fleisch"],
        "https://a.example/x",
        "Oma",
    )
    assert view.version.content.title == "Gulasch"
    assert [v.title for v in w.service.versions(rid)] == ["Gulasch", "Suppe", "Suppe", "Gulasch"]


def test_delete_hides_the_recipe():
    w = World()
    rid = w.service.create(draft(), ME)
    w.service.delete(rid)
    assert isinstance(w.events[-1], RecipeDeleted)
    for call in (
        lambda: w.service.get(rid),
        lambda: w.service.delete(rid),
        lambda: w.service.set_favorite(rid, True),
    ):
        with pytest.raises(NotFoundError):
            call()


@pytest.mark.parametrize("url", ["javascript:alert(1)", "ftp://x.de", "data:text/html,x"])
def test_source_url_must_be_http(url):
    with pytest.raises(ValidationFailed):
        World().service.create(draft(source_url=url), ME)


def test_duplicate_copies_content_and_images():
    w = World()
    rid = w.service.create(draft(tags=["a"], source_url="https://x.de/r"), ME)
    w.service.add_image(rid, b"img")
    new = w.service.duplicate(rid, ME)
    v = w.service.get(new)
    assert v.recipe.title == "Gulasch (Kopie)" and v.recipe.tags == ["a"] and not v.recipe.is_favorite
    assert v.version.content.ingredients == w.service.get(rid).version.content.ingredients
    assert len(v.images) == 1 and v.images[0].blob_path != w.service.get(rid).images[0].blob_path


def test_image_limits_and_order():
    w = World()
    rid = w.service.create(draft(), ME)
    imgs = [w.service.add_image(rid, b"i%d" % n) for n in range(10)]
    with pytest.raises(ValidationFailed) as e:
        w.service.add_image(rid, b"one more")
    assert e.value.code == "too_many_images"
    with pytest.raises(ValidationFailed) as e:
        w.service.add_image(w.service.create(draft(), ME), b"x" * (15 * 1024 * 1024 + 1))
    assert e.value.code == "image_too_large"
    w.service.reorder_images(rid, [i.id for i in reversed(imgs)])
    assert w.service.get(rid).images[0].id == imgs[-1].id
    w.service.delete_image(rid, imgs[-1].id)
    assert [i.position for i in w.service.get(rid).images] == list(range(9))
    assert imgs[-1].blob_path not in w.blobs.data


def test_failed_image_processing_stores_nothing():
    w = World()
    rid = w.service.create(draft(), ME)
    with pytest.raises(ValidationFailed):
        w.service.add_image(rid, b"bad")
    assert not w.blobs.data


def test_scaled_ingredients_use_display_formatting():
    w = World()
    rid = w.service.create(
        RecipeDraft(title="X", servings=2, ingredients=[IngredientInput(raw_text="1 EL Öl")]), ME
    )
    assert w.service.scaled(w.service.get(rid), 3)[0].display == "1 ½ EL Öl"
    no_servings = w.service.create(RecipeDraft(title="Y"), ME)
    with pytest.raises(ValidationFailed):
        w.service.scaled(w.service.get(no_servings), 3)
