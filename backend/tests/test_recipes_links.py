"""Recipe lines and the ingredient catalogue: links on save, backfill, queries. Fake and SQL."""

from uuid import uuid4

import pytest

from recipes_fakes import World
from stovie.modules.identity.api import Actor, Role
from stovie.modules.ingredients import api as ingredients
from stovie.modules.recipes.api import (
    IngredientInput,
    RecipeDraft,
    RecipeQuery,
    RecipeService,
    Scope,
    Visibility,
)
from test_recipes_http import make_app

ME, OTHER = Actor(uuid4(), Role.MEMBER), Actor(uuid4(), Role.MEMBER)


@pytest.fixture(params=["fake", "sql"])
def service(request, tmp_path):
    w, _ = make_app(tmp_path)  # registers the real catalogue
    if request.param == "sql":
        return w.container.get(RecipeService)
    fake = World().service
    fake._match = ingredients.match_names
    return fake


def save(service, *names, by=ME, **kw):
    draft = RecipeDraft("Test", ingredients=[IngredientInput(name=n) for n in names], **kw)
    return service.create(draft, by.id)


def lines(service, recipe_id, by=ME):
    found = service.get(recipe_id, by).version.content.ingredients
    foods = {f.id: f.key for f in ingredients.foods()}
    return [(i.name, foods.get(i.ingredient_id)) for i in found]


def unlink(service):
    with service._uow() as u:
        for owner, names in u.recipes.ingredient_names(None).items():
            u.recipes.link_ingredients(owner, names, None)
        u.commit()


def test_every_save_links_and_keeps_the_typed_name(service):
    rid = save(service, "Karotten", "Krams")
    assert lines(service, rid) == [("Karotten", "carrot"), ("Krams", None)]
    service.update(rid, {"ingredients": [IngredientInput(raw_text="200 ml Milch")]}, ME)
    assert lines(service, rid) == [("Milch", "milk")]
    first = service.versions(rid, ME)[-1].id
    service.restore(rid, first, ME)
    assert lines(service, rid) == [("Karotten", "carrot"), ("Krams", None)]
    assert lines(service, service.duplicate(rid, ME)) == lines(service, rid)
    service.update(rid, {"title": "Neu"}, ME)
    assert lines(service, rid)[0] == ("Karotten", "carrot")


def test_backfill_fills_only_open_lines_and_is_idempotent(service):
    mine, theirs = save(service, "Milch", "Krams"), save(service, "Milch", by=OTHER)
    unlink(service)
    names = {user: sorted(n) for user, n in service.unlinked_names().items()}
    assert names == {ME.id: ["Krams", "Milch"], OTHER.id: ["Milch"]}
    assert service.link_unlinked(ME.id) == 1
    assert lines(service, theirs, OTHER) == [("Milch", None)]
    assert service.link_unlinked() == 1 and service.link_unlinked() == 0
    assert lines(service, mine) == [("Milch", "milk"), ("Krams", None)]


def test_a_correction_relinks_only_the_owner(service):
    mine, theirs = save(service, "Milch", "milch"), save(service, "Milch", by=OTHER)
    ingredients.correct(ME.id, "Milch", "Hafermilch")
    assert service.relink_name("MILCH", ME) == 2
    assert lines(service, mine) == [("Milch", "oat_milk"), ("milch", "oat_milk")]
    assert lines(service, theirs, OTHER) == [("Milch", "milk")]
    ingredients.correct(ME.id, "Milch", None)
    service.relink_name("Milch", ME)
    assert lines(service, mine)[0] == ("Milch", None)
    assert service.ingredient_names(ME) == {"Milch": 1, "milch": 1}


def test_index_shows_only_readable_recipes(service):
    mine = save(service, "Milch", "Mehl")
    save(service, "Eier", by=OTHER)
    public = save(service, "Butter", by=OTHER, visibility=Visibility.PUBLIC)
    deleted = save(service, "Reis")
    service.delete(deleted, ME)
    found = {r.item.id: [i.name for i in r.lines] for r in service.ingredient_index(RecipeQuery(), ME)}
    assert found == {mine: ["Milch", "Mehl"], public: ["Butter"]}


def test_index_uses_the_collection_filters(tmp_path):
    w, _ = make_app(tmp_path)
    service = w.container.get(RecipeService)
    quick = save(service, "Milch", tags=["Suppe"], prep_min=10)
    save(service, "Milch", prep_min=60)
    save(service, "Milch", by=OTHER, visibility=Visibility.PUBLIC, prep_min=5)

    def ids(**query):
        return [r.item.id for r in service.ingredient_index(RecipeQuery(**query), ME)]

    assert ids(tags=["suppe"]) == [quick] == ids(max_time=30, scope=Scope.MINE)
    assert len(ids()) == 3 and ids(favorite=True) == []


def test_worker_links_once(tmp_path):
    w, _ = make_app(tmp_path)
    service = w.container.get(RecipeService)
    rid = save(service, "Milch")
    unlink(service)
    (runner,) = [r for m in w.modules for r in m.jobs()]
    assert runner.run_next() and not runner.run_next()
    assert lines(service, rid) == [("Milch", "milk")]
