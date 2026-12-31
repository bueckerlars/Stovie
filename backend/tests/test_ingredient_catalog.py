from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.orm import sessionmaker

from stovie.modules.ingredients.adapters.outbound.persistence import SqlIngredientsUow
from stovie.modules.ingredients.adapters.outbound.seed import load_catalog
from stovie.modules.ingredients.application.ports import Alias, Source
from stovie.modules.ingredients.application.use_cases import IngredientService
from stovie.modules.ingredients.domain.catalog import Catalog, Food, normalise, without_leading_words
from stovie.platform.kernel.errors import ValidationFailed
from stovie.platform.kernel.events import EventBus
from stovie.platform.kernel.ids import SystemClock
from stovie.platform.persistence import create_sqlite_engine
from stovie.platform.persistence.alembic_setup import upgrade_to_head

CATALOG = load_catalog()
T0 = datetime(2026, 1, 1, tzinfo=UTC)


def key(name):
    food = CATALOG.match(name)
    return food and food.key


# The seed file


def test_seed_is_unambiguous():
    assert len({f.key for f in CATALOG.foods}) == len(CATALOG.foods) >= 500
    owner: dict[str, str] = {}
    for food in CATALOG.foods:
        assert food.key.isascii() and food.key.replace("_", "").isalnum() and food.key.islower()
        assert food.key != "none"  # the decision models' own label for "no match"
        for spelling in food.spellings():
            assert owner.setdefault(normalise(spelling), food.key) == food.key, spelling


def test_seed_covers_brings_articles():
    """The food sections of https://web.getbring.com/locale/catalog.de-DE.json, spelled as there."""
    articles = (Path(__file__).parent / "fixtures" / "bring_articles_de.txt").read_text("utf-8").splitlines()
    assert {a for a in articles if CATALOG.match(a) is None} == {
        "Bring!",
        "Chinesisches Essen",
        "Indisches Essen",
        "Italienisches Essen",
        "Mett für Igel",
        "Thai Essen",
        "Vielen Dank",
        "Zigaretten",
    }
    for food in CATALOG.foods:
        assert not food.bring or food.bring in articles, food.key
        own = {food.name, food.plural} & set(articles)
        assert not own or food.bring in own, food.key
    assert {
        k: f.bring for k in ("onion", "red_onion", "carrot", "gouda", "capers") if (f := CATALOG.by_key(k))
    } == {
        "onion": "Zwiebeln",
        "red_onion": "Zwiebeln",
        "carrot": "Karotten",
        "gouda": "Käse",
        "capers": "",
    }


def test_seed_staples():
    staples = {f.key for f in CATALOG.foods if f.staple}
    assert {"salt", "pepper", "oil", "olive_oil", "water", "sugar"} <= staples
    assert not staples & {"butter", "wheat_flour", "egg"}


def test_seed_packs():
    packs = {f.key: f.pack for f in CATALOG.foods if f.pack}
    assert (packs["wheat_flour"], packs["rice"]) == (1000, 500)
    assert not packs.keys() & {"onion", "butter", "milk", "beef"}


def test_ids_are_stable():
    # Stored in databases: a changed namespace or key would unlink every recipe.
    assert str(Food("carrot", "Möhre").id) == "fc98b183-980a-5b9f-9611-2699e410a87a"


# Matching


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Möhren", "carrot"),
        ("  KAROTTE ", "carrot"),
        ("Moehre", "carrot"),
        ("Mo\u0308hre", "carrot"),  # decomposed umlaut, as macOS sends it
        ("carrots", "carrot"),
        ("Creme fraiche", "creme_fraiche"),
        ("Mehl (Type 405)", "wheat_flour"),
        ("Lauchzwiebel", "spring_onion"),
        ("Bio-Zitrone", "lemon"),
        ("TK Erbsen", "pea"),
        ("frisch gemahlener Pfeffer", "pepper"),
        ("getrocknete Tomaten", "sun_dried_tomatoes"),  # the whole name wins over dropping the first word
        ("Zuchini", None),  # typos are only suggested, never matched
        ("Einhornstaub", None),
        ("", None),
        ("frisch", None),
    ],
)
def test_match(name, expected):
    assert key(name) == expected


def test_leading_words_never_eat_the_whole_name():
    assert without_leading_words("bio") == "bio"
    assert without_leading_words("tk bio erbsen") == "erbsen"


def test_suggestions():
    assert CATALOG.suggest("Zuchini")[0] == "Zucchini"
    assert CATALOG.suggest("zwie")[0] == "Zwiebel"
    assert all(s.lower().startswith("möhr") for s in CATALOG.suggest("möhr"))
    assert "Kartoffelstärke" in CATALOG.suggest("stärke")
    assert len(CATALOG.suggest("e")) == 8 and CATALOG.suggest(" ") == [] == CATALOG.suggest("xqzxqz")


# Aliases: the fake and SQLAlchemy behave the same.


class FakeAliases:
    def __init__(self):
        self.rows = {}

    def for_user(self, user_id):
        return dict(self.rows.get(user_id, {}))

    def add_missing(self, user_id, aliases, at):
        self.rows[user_id] = {**aliases, **self.rows.get(user_id, {})}

    def put(self, user_id, name, alias, at):
        self.rows.setdefault(user_id, {})[name] = alias


class FakeUow:
    def __init__(self, aliases):
        self.aliases = aliases

    def commit(self): ...
    def rollback(self): ...
    def __enter__(self):
        return self

    def __exit__(self, *exc): ...


@pytest.fixture(params=["fake", "sql"])
def uow(request, tmp_path):
    if request.param == "fake":
        aliases = FakeAliases()
        return lambda: FakeUow(aliases)
    engine = create_sqlite_engine(tmp_path / "t.db")
    upgrade_to_head(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)
    return lambda: SqlIngredientsUow(sessions, EventBus())


def test_contract_aliases(uow):
    me, other, food = uuid4(), uuid4(), uuid4()
    with uow() as u:
        u.aliases.add_missing(me, {"a": Alias(food, Source.MODEL), "b": Alias(None, Source.MODEL)}, T0)
        u.aliases.add_missing(me, {"a": Alias(None, Source.MODEL)}, T0)
        u.aliases.put(me, "b", Alias(food, Source.USER), T0)
        u.commit()
    with uow() as u:
        assert u.aliases.for_user(me) == {"a": Alias(food, Source.MODEL), "b": Alias(food, Source.USER)}
        assert u.aliases.for_user(other) == {}


@pytest.fixture
def service(uow):
    foods = [Food("carrot", "Möhre", "Möhren"), Food("milk", "Milch")]
    return IngredientService(Catalog(foods), uow, SystemClock())


def test_a_model_answer_is_asked_once_and_stays_private(service):
    me, other = uuid4(), uuid4()
    carrot = service.catalog.by_key("carrot")
    assert service.untried(["Wurzeln", "WURZELN", "Milch", "Krams", " "], me) == ["WURZELN", "Krams"]
    service.learn(me, {"Wurzeln": "carrot", "Krams": None, "Zeug": "invented_key"})
    assert service.untried(["Wurzeln", "Krams", "Zeug"], me) == []
    assert service.match_names(["wurzeln", "Krams", "Zeug"], me) == {
        "wurzeln": carrot.id,
        "Krams": None,
        "Zeug": None,
    }
    assert service.match_names(["Wurzeln"], other) == {"Wurzeln": None}


def test_the_users_correction_wins_over_catalogue_and_model(service):
    me = uuid4()
    milk = service.catalog.by_key("milk")
    service.correct(me, "Möhre", "Milch")
    service.correct(me, "Milch", None)
    service.learn(me, {"Möhre": "carrot", "Rest": "milk"})
    assert service.explain(["Möhre", "Milch", "Rest", "neu"], me) == {
        "Möhre": (milk, Source.USER),
        "Milch": (None, Source.USER),
        "Rest": (milk, Source.MODEL),
        "neu": (None, None),
    }
    assert service.untried(["Milch"], me) == []
    with pytest.raises(ValidationFailed):
        service.correct(me, "Möhre", "Einhorn")


def test_the_catalogue_wins_over_an_older_model_answer(service):
    me = uuid4()
    service.learn(me, {"Milch": None})
    assert service.match_names(["Milch"], me)["Milch"] == service.catalog.by_key("milk").id
