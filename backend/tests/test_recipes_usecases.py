from decimal import Decimal
from uuid import uuid4

import pytest

from recipes_fakes import World
from stovie.modules.identity.api import Actor, Role
from stovie.modules.recipes.application.dto import IngredientInput, RecipeDraft
from stovie.modules.recipes.domain.model import Visibility
from stovie.modules.recipes.events import RecipeCreated, RecipeDeleted, RecipeRestored, RecipeVersionCreated
from stovie.platform.kernel.errors import ForbiddenError, NotFoundError, ValidationFailed

ME = Actor(uuid4(), Role.MEMBER)
OTHER = Actor(uuid4(), Role.MEMBER)


def draft(**kw):
    return RecipeDraft(
        title="Gulasch", servings=4, ingredients=[IngredientInput(raw_text="500 g Rindfleisch")], **kw
    )


def test_create_parses_raw_text_and_emits_event():
    w = World()
    rid = w.service.create(draft(tags=["Fleisch", "fleisch"]), ME.id)
    view = w.service.get(rid, ME)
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
        ME.id,
    )
    line = w.service.get(rid, ME).version.content.ingredients[0]
    assert (line.name, line.quantity, line.group, line.raw_text) == ("Mehl", Decimal(3), "Teig", "Mehl")


def test_update_creates_version_and_keeps_history():
    w = World()
    rid = w.service.create(draft(), ME.id)
    v1 = w.service.get(rid, ME).version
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
    rid = w.service.create(draft(), ME.id)
    v1 = w.service.get(rid, ME).version
    w.service.update(rid, {"servings": 9, "steps": ["a"]}, ME)
    view = w.service.restore(rid, v1.id, ME)
    assert view.version.version_no == 3
    assert view.version.content.servings == 4 and view.version.content.steps == ()
    assert isinstance(w.events[-1], RecipeRestored)
    assert [v.version_no for v in w.service.versions(rid, ME)] == [3, 2, 1]
    assert w.service.versions(rid, ME)[0].editor_name == "Anna"
    with pytest.raises(NotFoundError):
        w.service.restore(rid, uuid4(), ME)


def test_restore_reverts_title_tags_and_source():
    w = World()
    rid = w.service.create(
        draft(tags=["Fleisch"], source_url="https://a.example/x", source_text="Oma"), ME.id
    )
    v1 = w.service.get(rid, ME).version
    w.service.update(rid, {"title": "Suppe", "tags": ["Suppe"], "source_url": None, "source_text": None}, ME)
    w.service.update(rid, {"servings": 2}, ME)  # unchanged fields carry over
    cur = w.service.get(rid, ME)
    assert (cur.recipe.title, cur.version.content.title, cur.recipe.tags) == ("Suppe", "Suppe", ["Suppe"])
    view = w.service.restore(rid, v1.id, ME)
    r = w.service.get(rid, ME).recipe
    assert (r.title, r.tags, r.source_url, r.source_text) == (
        "Gulasch",
        ["Fleisch"],
        "https://a.example/x",
        "Oma",
    )
    assert view.version.content.title == "Gulasch"
    assert [v.title for v in w.service.versions(rid, ME)] == ["Gulasch", "Suppe", "Suppe", "Gulasch"]


def test_delete_hides_the_recipe():
    w = World()
    rid = w.service.create(draft(), ME.id)
    w.service.delete(rid, ME)
    assert isinstance(w.events[-1], RecipeDeleted)
    for call in (
        lambda: w.service.get(rid, ME),
        lambda: w.service.delete(rid, ME),
        lambda: w.service.set_favorite(rid, True, ME),
    ):
        with pytest.raises(NotFoundError):
            call()


@pytest.mark.parametrize("url", ["javascript:alert(1)", "ftp://x.de", "data:text/html,x"])
def test_source_url_must_be_http(url):
    with pytest.raises(ValidationFailed):
        World().service.create(draft(source_url=url), ME.id)


def test_duplicate_copies_content_and_images():
    w = World()
    rid = w.service.create(draft(tags=["a"], source_url="https://x.de/r"), ME.id)
    w.service.add_image(rid, b"img", ME)
    new = w.service.duplicate(rid, ME)
    v = w.service.get(new, ME)
    assert v.recipe.title == "Gulasch (Kopie)" and v.recipe.tags == ["a"] and not v.recipe.is_favorite
    assert v.version.content.ingredients == w.service.get(rid, ME).version.content.ingredients
    assert len(v.images) == 1 and v.images[0].blob_path != w.service.get(rid, ME).images[0].blob_path


def test_image_limits_and_order():
    w = World()
    rid = w.service.create(draft(), ME.id)
    imgs = [w.service.add_image(rid, b"i%d" % n, ME) for n in range(10)]
    with pytest.raises(ValidationFailed) as e:
        w.service.add_image(rid, b"one more", ME)
    assert e.value.code == "too_many_images"
    with pytest.raises(ValidationFailed) as e:
        w.service.add_image(w.service.create(draft(), ME.id), b"x" * (15 * 1024 * 1024 + 1), ME)
    assert e.value.code == "image_too_large"
    w.service.reorder_images(rid, [i.id for i in reversed(imgs)], ME)
    assert w.service.get(rid, ME).images[0].id == imgs[-1].id
    w.service.delete_image(rid, imgs[-1].id, ME)
    assert [i.position for i in w.service.get(rid, ME).images] == list(range(9))
    assert imgs[-1].blob_path not in w.blobs.data


def test_failed_image_processing_stores_nothing():
    w = World()
    rid = w.service.create(draft(), ME.id)
    with pytest.raises(ValidationFailed):
        w.service.add_image(rid, b"bad", ME)
    assert not w.blobs.data


def test_scaled_ingredients_use_display_formatting():
    w = World()
    rid = w.service.create(
        RecipeDraft(title="X", servings=2, ingredients=[IngredientInput(raw_text="1 EL Öl")]), ME.id
    )
    assert w.service.scaled(w.service.get(rid, ME), 3)[0].display == "1 ½ EL Öl"
    no_servings = w.service.create(RecipeDraft(title="Y"), ME.id)
    with pytest.raises(ValidationFailed):
        w.service.scaled(w.service.get(no_servings, ME), 3)


def test_only_the_owner_changes_a_recipe():
    w = World()
    rid = w.service.create(draft(visibility=Visibility.PUBLIC), ME.id)
    v1 = w.service.get(rid, ME).version
    writes = (
        lambda: w.service.update(rid, {"servings": 2}, OTHER),
        lambda: w.service.restore(rid, v1.id, OTHER),
        lambda: w.service.delete(rid, OTHER),
        lambda: w.service.set_visibility(rid, Visibility.PRIVATE, OTHER),
        lambda: w.service.add_image(rid, b"i", OTHER),
        lambda: w.service.versions(rid, OTHER),
    )
    for call in writes:
        with pytest.raises(ForbiddenError) as e:
            call()
        assert e.value.code == "not_owner"
    admin = Actor(uuid4(), Role.ADMIN)  # no extra rights
    with pytest.raises(ForbiddenError):
        w.service.delete(rid, admin)
    w.service.set_visibility(rid, Visibility.PRIVATE, ME)
    for call in (
        *writes,
        lambda: w.service.get(rid, admin),
        lambda: w.service.set_favorite(rid, True, OTHER),
    ):
        with pytest.raises(NotFoundError):  # private: a stranger cannot even tell it exists
            call()


def test_duplicate_of_a_public_recipe_is_private_and_owned_by_the_actor():
    w = World()
    rid = w.service.create(draft(note="geheim", visibility=Visibility.PUBLIC), ME.id)
    new = w.service.get(w.service.duplicate(rid, OTHER), OTHER)
    assert new.recipe.created_by == OTHER.id and new.recipe.visibility is Visibility.PRIVATE
    assert new.version.content.note is None  # the owner's note stays behind
    assert w.service.get(w.service.duplicate(rid, ME), ME).version.content.note == "geheim"
