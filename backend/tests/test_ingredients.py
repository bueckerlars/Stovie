# ruff: noqa: RUF001
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from stovie.modules.ingredients import api
from stovie.modules.ingredients.module import module
from stovie.platform.http.app import create_app
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.ids import SystemClock, Uuid7Generator

# line -> (quantity, quantity_max, unit, name, note)
PARSE = [
    ("1 gr. Glas Schnittbohnen", D(1), None, "Glas", "Schnittbohnen", "groß"),
    ("1 gr. Möhre", D(1), None, None, "Möhre", "groß"),
    ("1gr. Dose Linsen", D(1), None, "Dose", "Linsen", "groß"),
    ("200 gr. Mehl", D(200), None, "g", "Mehl", None),
    ("2 gr Safran", D(2), None, "g", "Safran", None),
    ("Kartoffeln (ca. 500g)", D(500), None, "g", "Kartoffeln", "ca."),
    ("Milch (250-500 ml), warm", D(250), D(500), "ml", "Milch", "warm"),
    ("Eier (Größe M)", None, None, None, "Eier", "Größe M"),
    ("200 g Mehl", D(200), None, "g", "Mehl", None),
    ("200g Mehl", D(200), None, "g", "Mehl", None),
    ("1,5 kg Kartoffeln", D("1.5"), None, "kg", "Kartoffeln", None),
    ("0,5 l Milch", D("0.5"), None, "l", "Milch", None),
    ("1.5 l Brühe", D("1.5"), None, "l", "Brühe", None),
    ("250 ml Sahne", D(250), None, "ml", "Sahne", None),
    ("1–2 EL Olivenöl, extra vergine", D(1), D(2), "EL", "Olivenöl", "extra vergine"),
    ("1-2 EL Olivenöl", D(1), D(2), "EL", "Olivenöl", None),
    ("2 bis 3 Zwiebeln", D(2), D(3), None, "Zwiebeln", None),
    ("3-2 TL Zimt", D(2), D(3), "TL", "Zimt", None),
    ("½ TL Salz", D("0.5"), None, "TL", "Salz", None),
    ("1½ TL Backpulver", D("1.5"), None, "TL", "Backpulver", None),
    ("1 ½ EL Honig", D("1.5"), None, "EL", "Honig", None),
    ("1 1/2 Tassen Zucker", D("1.5"), None, "Tasse", "Zucker", None),
    ("3/4 l Wasser", D("0.75"), None, "l", "Wasser", None),
    ("¼ Zitrone", D("0.25"), None, None, "Zitrone", None),
    ("¾ cup sugar", D("0.75"), None, "cup", "sugar", None),
    ("⅓ Bund Petersilie", Ellipsis, None, "Bund", "Petersilie", None),
    ("eine Prise Muskat", D(1), None, "Prise", "Muskat", None),
    ("1 Prise Salz", D(1), None, "Prise", "Salz", None),
    ("etwas Salz", None, None, None, "Salz", None),
    ("ein paar Basilikumblätter", None, None, None, "Basilikumblätter", None),
    ("ein Bund Petersilie", D(1), None, "Bund", "Petersilie", None),
    ("eine Zwiebel", D(1), None, None, "Zwiebel", None),
    ("zwei Knoblauchzehen", D(2), None, None, "Knoblauchzehen", None),
    ("eine halbe Zitrone", D("0.5"), None, None, "Zitrone", None),
    ("3 Eier (Größe M)", D(3), None, None, "Eier", "Größe M"),
    ("1 Dose gehackte Tomaten (400 g)", D(1), None, "Dose", "gehackte Tomaten", "400 g"),
    ("2 Zehen Knoblauch, fein gehackt", D(2), None, "Zehe", "Knoblauch", "fein gehackt"),
    ("1 Pck. Vanillezucker", D(1), None, "Packung", "Vanillezucker", None),
    ("2 Päckchen Hefe", D(2), None, "Packung", "Hefe", None),
    ("4 Stk. Brötchen", D(4), None, "Stück", "Brötchen", None),
    ("2 Scheiben Brot", D(2), None, "Scheibe", "Brot", None),
    ("1 Becher saure Sahne", D(1), None, "Becher", "saure Sahne", None),
    ("3 Esslöffel Öl", D(3), None, "EL", "Öl", None),
    ("2 Teelöffel Senf", D(2), None, "TL", "Senf", None),
    ("1 EL. Butter, zimmerwarm", D(1), None, "EL", "Butter", "zimmerwarm"),
    ("2 cups flour", D(2), None, "cup", "flour", None),
    ("2 cups of flour", D(2), None, "cup", "flour", None),
    ("1 tbsp olive oil", D(1), None, "EL", "olive oil", None),
    ("1/2 tsp salt", D("0.5"), None, "TL", "salt", None),
    ("8 oz cream cheese, softened", D(8), None, "oz", "cream cheese", "softened"),
    ("1 lb ground beef", D(1), None, "lb", "ground beef", None),
    ("a pinch of salt", D(1), None, "Prise", "salt", None),
    ("half a lemon", D("0.5"), None, None, "lemon", None),
    ("3 cloves garlic", D(3), None, "Zehe", "garlic", None),
    ("Salz und Pfeffer", None, None, None, "Salz und Pfeffer", None),
    ("Salz", None, None, None, "Salz", None),
    ("Butter für die Form", None, None, None, "Butter für die Form", None),
    ("5-Minuten-Ei", None, None, None, "5-Minuten-Ei", None),
    ("  1   kg   Mehl  ", D(1), None, "kg", "Mehl", None),
    ("Tomaten (400 g), gehackt", D(400), None, "g", "Tomaten", "gehackt"),
    ("", None, None, None, "", None),
]


@pytest.mark.parametrize(("line", "qty", "qmax", "unit", "name", "note"), PARSE)
def test_parse(line, qty, qmax, unit, name, note):
    p = api.parse_line(line)
    if qty is Ellipsis:  # one third is a repeating decimal
        assert p.quantity is not None and abs(p.quantity - D(1) / 3) < D("1e-9")
    else:
        assert p.quantity == qty
    assert (p.quantity_max, p.unit, p.name, p.note) == (qmax, unit, name, note)
    assert p.raw_text == line.strip()


def test_parse_lines_keeps_order():
    assert [p.name for p in api.parse_lines(["1 Ei", "2 Eier"])] == ["Ei", "Eier"]


def ing(q, unit=None, qmax=None):
    return api.ParsedIngredient("x", D(q), None if qmax is None else D(qmax), unit, "n", None)


# (quantity, max, unit, factor) -> (quantity, max, unit)
SCALE = [
    ("200", None, "g", "2", "400", None, "g"),
    ("200", None, "g", "5", "1", None, "kg"),  # promotion
    ("500", None, "g", "3", "1.5", None, "kg"),
    ("999", None, "g", "1", "1", None, "kg"),  # rounding reaches 1000
    ("1", None, "kg", "0.5", "500", None, "g"),  # demotion
    ("1", None, "l", "0.75", "750", None, "ml"),
    ("1000", None, "ml", "1", "1", None, "l"),
    ("333", None, "g", "1", "335", None, "g"),
    ("33.3", None, "g", "1", "33", None, "g"),
    ("7.3", None, "g", "1", "7.5", None, "g"),
    ("1", None, "EL", "1.5", "1.5", None, "EL"),
    ("1", None, "TL", "0.3", "0.3", None, "TL"),
    ("1", None, "TL", "0.001", "0.01", None, "TL"),  # never 0
    ("0.5", None, "TL", "3", "1.5", None, "TL"),
    ("3", None, None, "1.5", "4.5", None, None),
    ("3", None, None, "1.1", "3.3", None, None),
    ("0.5", None, None, "0.5", "0.25", None, None),  # fractions are not rounded away
    ("0.5", None, "Packung", "1.5", "0.75", None, "Packung"),
    ("12", None, "Stück", "1.5", "18", None, "Stück"),
    ("1", "2", "EL", "2", "2", "4", "EL"),
    ("500", "800", "g", "2", "1", "1.6", "kg"),  # range follows the upper value
    ("1", "1", "EL", "1", "1", None, "EL"),
]


@pytest.mark.parametrize(("q", "qmax", "unit", "factor", "eq", "eqmax", "eunit"), SCALE)
def test_scale(q, qmax, unit, factor, eq, eqmax, eunit):
    s = api.scale(ing(q, unit, qmax), D(factor))
    assert (s.quantity, s.quantity_max, s.unit) == (
        D(eq),
        None if eqmax is None else D(eqmax),
        eunit,
    )


def test_scale_without_quantity_or_bad_factor_is_identity():
    p = api.parse_line("Salz")
    assert api.scale(p, D(2)) is p
    q = ing("2", "g")
    assert api.scale(q, D(0)) is q


FORMAT = [
    (None, None, ""),
    ("2", None, "2"),
    ("0.5", None, "½"),
    ("1.5", None, "1 ½"),
    ("2.25", None, "2 ¼"),
    ("0.75", None, "¾"),
    ("0.3333333333", None, "⅓"),
    ("2.35", None, "2,35"),
    ("0.1", None, "0,1"),
    ("1000", None, "1000"),
    ("2.999", None, "3"),
    ("1", "2", "1–2"),
    ("0.5", "1", "½–1"),
]


@pytest.mark.parametrize(("q", "qmax", "out"), FORMAT)
def test_format(q, qmax, out):
    assert api.format_quantity(None if q is None else D(q), None if qmax is None else D(qmax)) == out


def make_client():
    c = Container(settings=None, clock=SystemClock(), ids=Uuid7Generator())
    app = create_app(container=c, routers=module.routers(), version="t")
    return TestClient(app, raise_server_exceptions=False)


def test_http_parse_ok_with_actor_override():
    from stovie.platform.http.auth import require_actor

    c = Container(settings=None, clock=SystemClock(), ids=Uuid7Generator())
    c.dependency_overrides[require_actor] = lambda: object()
    client = TestClient(create_app(container=c, routers=module.routers(), version="t"))
    r = client.post("/api/v1/ingredients/parse", json={"lines": ["1–2 EL Olivenöl, extra vergine", "Salz"]})
    assert r.status_code == 200
    assert r.json()["items"][0] == {
        "raw_text": "1–2 EL Olivenöl, extra vergine",
        "quantity": 1.0,
        "quantity_max": 2.0,
        "unit": "EL",
        "name": "Olivenöl",
        "note": "extra vergine",
    }
    assert r.json()["items"][1]["quantity"] is None
    assert client.post("/api/v1/ingredients/parse", json={"lines": []}).json() == {"items": []}
    assert client.post("/api/v1/ingredients/parse", json={"lines": ["a" * 500]}).status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"lines": "200 g Mehl"},
        {"lines": [1, 2]},
        {"lines": [None]},
        {"lines": ["x"], "extra": 1},
        {"lines": ["a" * 501]},
        {"lines": ["x"] * 201},
        [],
    ],
)
def test_http_parse_rejects_bad_payload(payload):
    from stovie.platform.http.auth import require_actor

    c = Container(settings=None, clock=SystemClock(), ids=Uuid7Generator())
    c.dependency_overrides[require_actor] = lambda: object()
    client = TestClient(create_app(container=c, routers=module.routers(), version="t"))
    assert client.post("/api/v1/ingredients/parse", json=payload).status_code == 422


def test_http_parse_requires_auth():
    assert make_client().post("/api/v1/ingredients/parse", json={"lines": ["x"]}).status_code == 401


def test_eighths_keep_their_fraction() -> None:
    line = api.parse_line("3/8 l Milch")
    assert api.format_quantity(line.quantity) == "⅜"


def test_yeast_cube_is_a_unit() -> None:
    line = api.parse_line("1 Würfel Hefe")
    assert (line.unit, line.name) == ("Würfel", "Hefe")


@pytest.mark.parametrize(
    ("line", "parts"),
    [
        ("Pfeffer, Salz", ["Pfeffer", "Salz"]),
        ("Pfeffer, Salz, Maggi", ["Pfeffer", "Salz", "Maggi"]),
        ("Petersilie, gehackt", ["Petersilie, gehackt"]),
        ("1 Zwiebel, Ring", ["1 Zwiebel, Ring"]),
        ("Salz", ["Salz"]),
    ],
)
def test_split_listing(line, parts):
    assert api.split_listing(line) == parts


def test_http_suggest(tmp_path):
    from test_identity_http import PW, Api
    from test_recipes_http import make_app

    a = Api(make_app(tmp_path)[1])
    assert a.get("/ingredients/suggest?q=zuchini").status_code == 401
    a.post("/auth/setup", {"email": "a@example.com", "password": PW, "display_name": "A"})
    a.login("a@example.com")
    assert a.get("/ingredients/suggest?q=zuchini").json()["items"][0] == "Zucchini"
    assert len(a.get("/ingredients/suggest?q=e&limit=3").json()["items"]) == 3
    assert a.get("/ingredients/suggest?q=" + "a" * 101).status_code == 422
