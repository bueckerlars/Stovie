import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.orm import sessionmaker

from stovie.modules.ai.api import Answer, DecisionFailed
from stovie.modules.discovery.adapters.outbound.persistence import SqlDiscoveryUow
from stovie.modules.discovery.application.ports import MissingItem, Status, Substitute, SubstituteRequest
from stovie.modules.discovery.application.use_cases import DiscoveryService, Only
from stovie.modules.discovery.domain.ranking import Line, rank
from stovie.modules.identity.api import Actor, Role
from stovie.modules.ingredients import api as ingredients
from stovie.modules.recipes.api import IngredientInput, RecipeDraft, RecipeQuery, RecipeService, Visibility
from stovie.platform.kernel.errors import NotFoundError, ValidationFailed
from stovie.platform.kernel.events import EventBus
from stovie.platform.kernel.ids import Uuid7Generator
from stovie.platform.persistence import create_sqlite_engine
from stovie.platform.persistence.alembic_setup import upgrade_to_head
from test_recipes_http import make_app

T0 = datetime(2026, 1, 1, tzinfo=UTC)
ME, OTHER = Actor(uuid4(), Role.MEMBER), Actor(uuid4(), Role.MEMBER)
A, B, C = uuid4(), uuid4(), uuid4()


# Ranking


def lines(*foods, names=(), ignored=()):
    return (
        [Line(str(f)[:4], str(f), f) for f in foods]
        + [Line(n.upper(), n) for n in names]
        + [Line("x", "x", f, ignored=True) for f in ignored]
    )


def test_ranking_order_and_counts():
    recipes = [
        ("two missing", "a", lines(A, B, C)),
        ("one of two", "b", lines(A, B)),
        ("all, small", "z", lines(A)),
        ("all, big", "z", lines(A, names=["mett"])),
        ("tie", "Z2", lines(A)),
        ("nothing", "c", lines(B)),
        ("only staples", "d", lines(ignored=[A])),
    ]
    hits = rank(recipes, {A}, {"mett"})
    assert [h.recipe for h in hits] == ["all, big", "all, small", "tie", "one of two", "two missing"]
    assert (hits[3].have, hits[3].need, hits[3].missing) == (1, 2, [str(B)[:4]])
    assert len(rank(recipes, {A}, set(), limit=2)) == 2


def test_ranking_counts_a_food_once_and_matches_text():
    twice = [Line("Milch", "milch", A), Line("kalte Milch", "kalte milch", A), Line("Krams", "krams")]
    (hit,) = rank([("r", "r", twice)], {A}, set())
    assert (hit.have, hit.need, hit.missing) == (1, 2, ["Krams"])
    (hit,) = rank([("r", "r", twice)], set(), {"krams"})
    assert (hit.have, hit.missing) == (1, ["Milch"])


# Queue: the fake and SQLAlchemy behave the same.


class FakeRequests:
    def __init__(self):
        self.rows = {}

    def add(self, r):
        self.rows[r.id] = r

    def get(self, i):
        return self.rows.get(i)

    def _of(self, user, since):
        return [r for r in self.rows.values() if r.user_id == user and r.created_at > since]

    def find_since(self, user, digest, since):
        same = [r for r in self._of(user, since) if r.request_hash == digest and r.status != Status.FAILED]
        return max(same, key=lambda r: r.created_at).id if same else None

    def count_since(self, user, since):
        return len(self._of(user, since))

    def _set(self, r, **kw):
        self.rows[r.id] = replace(r, **kw)
        return self.rows[r.id]

    def claim_next(self):
        queued = [r for r in self.rows.values() if r.status == Status.QUEUED]
        return self._set(min(queued, key=lambda r: r.created_at), status=Status.RUNNING) if queued else None

    def finish(self, i, status, answers):
        self._set(self.rows[i], status=status, answers=answers)

    def requeue_running(self):
        for r in list(self.rows.values()):
            if r.status == Status.RUNNING:
                self._set(r, status=Status.QUEUED)

    def count_queued(self):
        return sum(r.status == Status.QUEUED for r in self.rows.values())

    def delete_before(self, before):
        self.rows = {i: r for i, r in self.rows.items() if r.created_at >= before}


class FakeUow:
    def __init__(self, requests):
        self.requests = requests

    def commit(self): ...
    def rollback(self): ...
    def __enter__(self):
        return self

    def __exit__(self, *exc): ...


@pytest.fixture(params=["fake", "sql"])
def uow(request, tmp_path):
    if request.param == "fake":
        requests = FakeRequests()
        return lambda: FakeUow(requests)
    engine = create_sqlite_engine(tmp_path / "queue.db")
    upgrade_to_head(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)
    return lambda: SqlDiscoveryUow(sessions, EventBus())


def test_contract_queue(uow):
    me, item = uuid4(), MissingItem(uuid4(), "Sahne", "?", {"milk": "Milch"})
    first, second = (
        SubstituteRequest(uuid4(), me, h, T0 + timedelta(minutes=n), [item]) for n, h in ((0, "a"), (1, "b"))
    )
    before = T0 - timedelta(minutes=1)
    with uow() as u:
        u.requests.add(second)
        u.requests.add(first)
        assert u.requests.claim_next() == replace(first, status=Status.RUNNING)
        assert u.requests.count_queued() == 1
        u.requests.requeue_running()
        assert u.requests.count_queued() == 2
        u.requests.claim_next()
        answers = [Substitute(item.recipe_id, "Sahne", "Milch")]
        u.requests.finish(first.id, Status.DONE, answers)
        u.commit()
    with uow() as u:
        assert u.requests.get(first.id) == replace(first, status=Status.DONE, answers=answers)
        assert u.requests.find_since(me, "a", before) == first.id
        assert (
            u.requests.find_since(me, "a", T0) is None and u.requests.find_since(uuid4(), "a", before) is None
        )
        assert u.requests.count_since(me, T0) == 1 and u.requests.count_since(me, before) == 2
        u.requests.claim_next()
        u.requests.finish(second.id, Status.FAILED, [])
        assert u.requests.find_since(me, "b", before) is None and u.requests.claim_next() is None
        u.requests.delete_before(T0 + timedelta(seconds=1))
        assert u.requests.get(first.id) is None and u.requests.get(second.id)


# Use cases


class Clock:
    t = T0

    def now(self):
        return self.t


class FakeModel:
    def __init__(self, answer):
        self.answer, self.questions = answer, []

    def choose_many(self, use_case, background, questions):
        self.questions += questions
        return [self.answer(q) for q in questions]


class Env:
    def __init__(self, tmp_path, uow):
        w, self.client = make_app(tmp_path)
        self.recipes, self.clock = w.container.get(RecipeService), Clock()
        self.model = FakeModel(lambda q: Answer(next(iter(q.options)), 0.95))
        self.can_ask = True
        self.svc = DiscoveryService(
            uow, self.clock, Uuid7Generator(), lambda: self.model, lambda: self.can_ask
        )

    def add(self, title, *names, by=ME, **kw):
        items = [n if isinstance(n, IngredientInput) else IngredientInput(name=n) for n in names]
        return self.recipes.create(RecipeDraft(title, ingredients=items, **kw), by.id)

    def find(self, *entries, by=ME, **query):
        return self.svc.find(entries, RecipeQuery(**query), by)

    def titles(self, *entries, **kw):
        return [(h.recipe.item.title, h.missing) for h in self.find(*entries, **kw).hits]


@pytest.fixture
def env(tmp_path, uow):
    return Env(tmp_path, uow)


def test_find_ignores_staples_and_optional_lines(env):
    env.add("Suppe", "Möhren", "Salz", "Wasser", IngredientInput(name="Dill", note="optional"), "Sahne")
    env.add("Fremdes Geheimnis", "Möhren", by=OTHER)
    env.add("Öffentlich", "Karotte", "Krams", by=OTHER, visibility=Visibility.PUBLIC)
    assert env.titles("Karotten") == [("Suppe", ["Sahne"]), ("Öffentlich", ["Krams"])]
    assert env.titles("carrot", "KRAMS") == [("Öffentlich", []), ("Suppe", ["Sahne"])]
    assert env.titles("Einhorn") == []


@pytest.mark.parametrize("entries", [[], [" ", "!"], ["x"] * 41])
def test_find_limits_the_entries(env, entries):
    with pytest.raises(ValidationFailed):
        env.find(*entries)


def test_substitutes_come_from_the_pantry(env):
    rid = env.add("Suppe", "Möhren", "Sahne", "Salz")
    found = env.find("Möhren", "Joghurt", "Milch", "Krams")
    assert env.svc.substitutes(found.substitutes_id, ME).status is Status.QUEUED and env.svc.queued() == 1
    env.model.answer = lambda q: Answer("yogurt", 0.9)
    assert env.svc.run_next() and not env.svc.run_next()
    (question,) = env.model.questions
    assert question.options == {"milk": "Milch", "yogurt": "Joghurt"}  # not what the recipe already uses
    assert "Sahne" in question.text and "Suppe" in question.text
    done = env.svc.substitutes(found.substitutes_id, ME)
    assert (done.status, done.answers) == (Status.DONE, [Substitute(rid, "Sahne", "Joghurt")])
    with pytest.raises(NotFoundError):
        env.svc.substitutes(found.substitutes_id, OTHER)


@pytest.mark.parametrize("answer", [Answer("milk", 0.89), Answer(None, 1), Answer("invented", 0.99)])
def test_unlikely_or_invented_substitutes_are_dropped(env, answer):
    env.add("Suppe", "Möhren", "Sahne")
    found = env.find("Möhren", "Milch")
    env.model.answer = lambda _: answer
    env.svc.run_next()
    done = env.svc.substitutes(found.substitutes_id, ME)
    assert (done.status, done.answers) == (Status.DONE, [])


def test_a_provider_error_fails_only_the_substitutes(env):
    def fail(_):
        raise DecisionFailed

    env.add("Suppe", "Möhren", "Sahne")
    first = env.find("Möhren", "Milch").substitutes_id
    env.model.answer = fail
    assert env.svc.run_next()
    assert env.svc.substitutes(first, ME).status is Status.FAILED
    assert env.find("Möhren", "Milch").substitutes_id != first  # asked again


def test_nothing_to_ask(env):
    env.add("Suppe", "Möhren", "Sahne")
    env.add("Groß", "Lauch", "Reis", "Eier", "Speck", "Mango")
    assert env.find("Möhren").substitutes_id is None  # nothing left to replace it with
    assert env.find("Lauch", "Milch").substitutes_id is None  # too much missing
    env.can_ask = False
    found = env.find("Möhren", "Milch")
    assert found.substitutes_id is None and len(found.hits) == 1


def test_the_same_question_is_asked_once_an_hour(env):
    rid = env.add("Suppe", "Möhren", "Sahne")
    first = env.find("Möhren", "Milch").substitutes_id
    assert env.find("milch", "Karotten").substitutes_id == first
    env.recipes.update(rid, {"title": "Eintopf"}, ME)
    assert env.find("Möhren", "Milch").substitutes_id != first
    env.clock.t += timedelta(hours=2)
    again = env.find("Möhren", "Milch").substitutes_id
    assert again != first and env.svc.substitutes(first, ME)
    env.clock.t += timedelta(days=2)
    env.svc.recover()
    with pytest.raises(NotFoundError):
        env.svc.substitutes(again, ME)


def test_at_most_30_requests_an_hour(env):
    env.add("Suppe", "Möhren", "Sahne")
    foods = [f.name for f in ingredients.foods() if f.name not in ("Möhre", "Sahne")]
    ids = [env.find("Möhren", foods[n]).substitutes_id for n in range(31)]
    assert all(ids[:30]) and ids[30] is None
    assert env.find("Möhren", foods[0]).substitutes_id == ids[0]
    env.clock.t += timedelta(minutes=61)
    assert env.find("Möhren", foods[30]).substitutes_id


def test_mappings_and_corrections(env):
    env.add("Suppe", "Möhren", "Krams", "Milch")
    env.add("Mus", "möhren", "-")
    env.add("Fremd", "Lauch", by=OTHER)
    assert [(m.name, m.count, m.food, m.source) for m in env.svc.mappings(ME)] == [
        ("Krams", 1, None, None),
        ("Milch", 1, "Milch", "catalog"),
        ("Möhren", 2, "Möhre", "catalog"),
    ]
    ingredients.learn(ME.id, {"Krams": None})
    changed = env.svc.correct(ME, "Krams", "Sellerie")
    assert (changed.food, changed.source) == ("Knollensellerie", "user")
    assert [m.name for m in env.svc.mappings(ME, only=Only.USER)] == ["Krams"]
    assert env.svc.mappings(ME, only=Only.UNMAPPED) == [] == env.svc.mappings(ME, only=Only.MODEL)
    assert [m.name for m in env.svc.mappings(ME, q="sellerie")] == ["Krams"]
    assert ("Suppe", ["Möhren", "Milch"]) in env.titles("Knollensellerie")
    assert env.svc.correct(ME, "Möhren", None).food is None
    assert env.titles("Karotten") == []
    with pytest.raises(NotFoundError):
        env.svc.correct(ME, "Lauch", "Milch")
    with pytest.raises(ValidationFailed):
        env.svc.correct(ME, "Krams", "Einhorn")


def test_500_recipes_answer_fast(tmp_path):
    env = Env(tmp_path, None)
    env.can_ask = False
    names = [f.name for f in ingredients.foods()]
    for n in range(500):
        env.add(f"Rezept {n}", *[names[(n * 7 + k * 31) % len(names)] for k in range(12)])
    env.find("Möhren")
    start = time.perf_counter()
    assert len(env.find(*names[:40]).hits) == 50
    took = time.perf_counter() - start
    print(f"{took * 1000:.0f} ms")
    assert took < 1  # the target is 200 ms; this only catches a slow query on a busy CI machine


# HTTP


def test_http(settings, tmp_path):
    from fastapi.testclient import TestClient

    from stovie.bootstrap.api_main import create_api_app
    from test_identity_http import PW, Api

    settings.app_base_url = "http://testserver"
    app = create_api_app(settings)
    with TestClient(app):  # migrates
        a = Api(app)
        assert a.post("/search/by-ingredients", {"ingredients": ["x"]}).status_code == 401
        assert a.get("/ingredients/mappings").status_code == 401
        a.post("/auth/setup", {"email": "a@example.com", "password": PW, "display_name": "A"})
        a.login("a@example.com")
        capabilities = a.get("/system/capabilities").json()["capabilities"]
        assert capabilities["discovery.by_ingredients"] and not capabilities["discovery.substitutes"]
        a.post("/recipes", {"title": "Suppe", "ingredients": [{"name": "Möhren"}, {"name": "Lauch"}]})
        found = a.post("/search/by-ingredients", {"ingredients": ["Karotte"]}).json()
        assert found["substitutes_id"] is None
        (hit,) = found["items"]
        assert (hit["recipe"]["title"], hit["have"], hit["need"], hit["missing"]) == (
            "Suppe",
            1,
            2,
            ["Lauch"],
        )
        for bad in ({"ingredients": []}, {"ingredients": ["x" * 61]}, {"ingredients": ["x"], "foo": 1}):
            assert a.post("/search/by-ingredients", bad).status_code == 422
        assert a.get(f"/search/substitutes/{uuid4()}").status_code == 404
        fixed = a.req("PUT", "/ingredients/mappings", json={"name": "Lauch", "catalog_name": "Kartoffel"})
        assert fixed.json() == {"name": "Lauch", "count": 1, "catalog_name": "Kartoffel", "source": "user"}
        assert a.get("/ingredients/mappings?only=user").json()["items"] == [fixed.json()]
        assert (
            a.req("PUT", "/ingredients/mappings", json={"name": "Reis", "catalog_name": None}).status_code
            == 404
        )
