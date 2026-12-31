# ruff: noqa: RUF001
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import Settings
from stovie.modules.identity.events import UserDeactivated
from stovie.modules.identity.module import IdentityModule
from stovie.modules.ingredients.adapters.outbound.seed import load_catalog
from stovie.modules.ingredients.module import module as ingredients_module
from stovie.modules.shopping.adapters.inbound import http as shopping_http
from stovie.modules.shopping.adapters.outbound.bring import BringProvider
from stovie.modules.shopping.application.articles import Line, Namer, add_to_list, food_name, names_in
from stovie.modules.shopping.application.ports import ListItem
from stovie.modules.shopping.module import ShoppingModule
from stovie.platform.http.app import create_app
from stovie.platform.persistence.alembic_setup import upgrade_to_head
from test_identity_http import PW, Api

CATALOG, KNOWN = load_catalog(), BringProvider().articles()


def namer(names):
    return Namer({n: CATALOG.match(n) for n in names}, KNOWN)


def entries(*lines):
    found = namer({food_name(line[2]) for line in lines}).entries([Line(*line) for line in lines])
    return [(e.article, e.specification) for e in found]


def merged(current, *wanted):
    current = [ListItem(a, s, f"id{i}") for i, (a, s) in enumerate(current)]
    wanted = [ListItem(*w) for w in wanted]
    changed = add_to_list(namer(names_in([*current, *wanted])), current, wanted)
    return [(i.article, i.specification, i.id) for i in changed]


# Naming


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        (("2", None, "Zwiebel"), ("Zwiebeln", "2")),
        (("2", None, "zwiebeln"), ("Zwiebeln", "2")),
        (("2", None, "Rote Zwiebel"), ("Zwiebeln", "2, Rote Zwiebel")),
        (("500", "g", "Mehl Type 550"), ("Mehl", "Type 550")),
        (("450", "g", "Mehl", "Type 550"), ("Mehl", "Type 550")),
        (("450", "g", "Weizenmehl", "gesiebt, Type 550"), ("Mehl", "Type 550")),
        (("450", "g", "Weizenmehl", "550"), ("Mehl", "Type 550")),
        (("450", "g", "Weizenmehl 1050"), ("Mehl", "Type 1050")),
        (("450", "g", "Mehl", "500 g zum Bestäuben"), ("Mehl", "")),
        (("450", "g", "Mehl", "Tipo 00"), ("Mehl", "Tipo 00")),
        (("450", "g", "Tipo 00"), ("Mehl", "Tipo 00")),
        (("1,5", "kg", "Dinkelmehl (Type 630)"), ("Dinkelmehl", "1 ½ kg, Type 630")),
        (("1", "kg", "Mehl"), ("Mehl", "")),
        (("2", "Packung", "Mehl"), ("Mehl", "2 Packung")),
        (("200", "g", "Mehl", "gesiebt"), ("Mehl", "")),
        (("200", "g", "Gouda"), ("Gouda", "200 g")),  # an article of its own
        (("200", "g", "Emmentaler"), ("Käse", "200 g, Emmentaler")),
        (("1½", "Tasse", "Basmatireis"), ("Basmatireis", "")),
        (("", None, "Salz"), ("Salz", "")),
        (("1–2", "EL", "Krams vom Markt"), ("Krams vom Markt", "1–2 EL")),
        (("3", "Blatt", "Krams"), ("Krams", "3 Blatt")),
    ],
)
def test_article_and_specification(line, expected):
    assert entries(line) == [expected]


def test_same_article_within_a_recipe():
    lines = [
        ("800", "g", "Mehl"),
        ("2", "EL", "Mehl"),
        ("1", "kg", "Mehl"),
        ("2", None, "Rote Zwiebel"),
        ("1", None, "Zwiebel"),
    ]
    assert entries(*lines) == [("Mehl", "1 ⅘ kg + 2 EL"), ("Zwiebeln", "2, Rote Zwiebel"), ("Zwiebeln", "1")]
    found = namer({"Mehl", "Rote Zwiebel", "Zwiebel"}).entries([Line(*line) for line in lines])
    assert [e.lines for e in found] == [(0, 1, 2), (3,), (4,)]
    # flour to dust with is the same flour; another type is not
    assert entries(("50", "g", "Mehl"), ("450", "g", "Weizenmehl Type 550")) == [("Mehl", "Type 550")]
    assert entries(("600", "g", "Mehl"), ("600", "g", "Mehl 550")) == [("Mehl", "1 ⅕ kg, Type 550")]
    assert entries(("50", "g", "Mehl 405"), ("450", "g", "Mehl 550")) == [
        ("Mehl", "Type 405"),
        ("Mehl", "Type 550"),
    ]


# Merging into the list


@pytest.mark.parametrize(
    ("on_list", "wanted", "result"),
    [
        (("Mehl", "500 g"), ("Mehl", "200 g"), ("Mehl", "700 g", "id0")),
        (("Mehl", "900 g"), ("Mehl", "0,2 kg"), ("Mehl", "1,1 kg", "id0")),
        (("Mehl", "500 g"), ("Mehl", "2 EL"), ("Mehl", "500 g + 2 EL", "id0")),
        (("Mehl", "500 g + 2 EL"), ("Mehl", "1 EL"), ("Mehl", "500 g + 3 EL", "id0")),
        (("Mehl", ""), ("Mehl", "200 g"), ("Mehl", "200 g", "id0")),
        (("Mehl", "Bio"), ("Mehl", "200 g"), ("Mehl", "Bio + 200 g", "id0")),
        (("Mehl", "500g Bio, regional"), ("Mehl", "200 g"), ("Mehl", "500g Bio, regional + 200 g", "id0")),
        (("Mehl", "1–2 EL"), ("Mehl", "2 EL"), ("Mehl", "3–4 EL", "id0")),
        (("Käse", "200 g, Emmentaler"), ("Käse", "100 g, Emmentaler"), ("Käse", "300 g, Emmentaler", "id0")),
        (("Käse", "Emmentaler"), ("Käse", "100 g, Emmentaler"), ("Käse", "100 g, Emmentaler", "id0")),
        # flour types
        (("Mehl", ""), ("Mehl", "Type 550"), ("Mehl", "Type 550", "id0")),
        (("Mehl", "Bio"), ("Mehl", "Type 550"), ("Mehl", "Bio, Type 550", "id0")),
        (("Mehl", "Type 405"), ("Mehl", "Type 550"), ("Mehl", "Type 550", None)),
        (("Mehl", "Type 550"), ("Mehl", "1,5 kg"), ("Mehl", "1 ½ kg, Type 550", "id0")),
        (("Mehl", "Type 550"), ("Dinkelmehl", "Type 630"), ("Dinkelmehl", "Type 630", None)),
        (("Mehl", "Dinkelmehl"), ("Dinkelmehl", "Type 630"), ("Mehl", "Dinkelmehl Type 630", "id0")),
        (("Mehl", "Dinkelmehl"), ("Mehl", ""), ("Mehl", "", None)),
        # another name is another entry: no id, so a new one
        (("Käse", "200 g"), ("Käse", "100 g, Emmentaler"), ("Käse", "100 g, Emmentaler", None)),
        (("Zwiebeln", "2, Rote Zwiebel"), ("Zwiebeln", "1"), ("Zwiebeln", "1", None)),
        # articles written by hand keep their spelling
        (("Zwiebel", "3"), ("Zwiebeln", "1"), ("Zwiebel", "4", "id0")),
        (("Rote Zwiebel", "3"), ("Zwiebeln", "1, Rote Zwiebel"), ("Rote Zwiebel", "4", "id0")),
        (("Milch", "1 l"), ("Mehl", "200 g"), ("Mehl", "200 g", None)),
    ],
)  # fmt: skip
def test_merge(on_list, wanted, result):
    assert merged([on_list], wanted) == [result]


@pytest.mark.parametrize(
    ("on_list", "wanted"),
    [
        (("Mehl", "Type 550"), ("Mehl", "Type 550")),
        (("Mehl", "type 550, Bio"), ("Mehl", "Type 550")),
        (("Mehl", "550"), ("Mehl", "Type 550")),
        (("Mehl", "Type 550"), ("Mehl", "")),
        (("Mehl Type 550", ""), ("Mehl", "Type 550")),
        (("Weizenmehl", "Type 550"), ("Mehl", "Type 550")),
        (("Mehl", "1000g"), ("Mehl", "")),
        # written by 0.4.0 and 0.4.1
        (("Mehl", "Type 550 + 450 g"), ("Mehl", "Type 550")),
        (("Mehl", "450 g, Weizenmehl"), ("Mehl", "")),
        (("Mehl", "450 g, Weizenmehl Type 550"), ("Mehl", "Type 550")),
    ],
)
def test_what_is_on_the_list_stays_untouched(on_list, wanted):
    assert merged([on_list], wanted) == []


def test_the_same_flour_type_comes_first():
    on_list = [("Mehl", ""), ("Mehl", "Type 550")]
    assert merged(on_list, ("Mehl", "Type 550")) == []
    assert merged(on_list, ("Mehl", "1,5 kg, Type 550")) == [("Mehl", "1 ½ kg, Type 550", "id1")]


def test_two_wanted_for_one_entry_are_written_once():
    assert merged([("Mehl", "100 g")], ("Mehl", "200 g"), ("Mehl", "300 g")) == [("Mehl", "600 g", "id0")]
    assert merged([], ("Mehl", "200 g"), ("Mehl", "300 g")) == [("Mehl", "500 g", None)]


# The API with the real adapter and library against a Bring! double


class FakeBring:
    """The endpoints `bring-api` calls. Article ids are Bring!'s Swiss German ones, as in the real API."""

    def __init__(self):
        self.lists = {"l1": "Zuhause", "l2": "Test"}
        self.purchase = [{"uuid": "u1", "itemId": "Zwiebeln", "specification": "2"}]
        self.fail = {}  # method + path ending -> status
        self.writes = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a): ...

            def _answer(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
                status, out = outer.answer(self.command, self.path, body)
                data = json.dumps(out).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = do_PUT = _answer

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/rest/"
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()

    def answer(self, method, path, body):
        for ending, status in self.fail.items():
            if f"{method} {path}".endswith(ending):
                return status, {}
        if path.endswith("/v2/bringauth"):
            if parse_qs(body)["password"] != ["bring-pw"]:
                return 401, {"message": "no", "error": "x", "error_description": "x", "errorcode": 0}
            token = {"access_token": "t", "refresh_token": "r", "token_type": "Bearer", "expires_in": 3600}
            return 200, {"uuid": "me", "publicUuid": "pub", "bringListUUID": "l1", **token}
        if path.endswith("/v2/bringusers/me"):
            return 200, {
                "email": "a@b.c", "emailVerified": True, "premiumConfiguration": {}, "publicUserUuid": "pub",
                "userLocale": {"language": "en", "country": "US"}, "userUuid": "me",
            }  # fmt: skip
        if path.endswith("/bringusersettings/me"):
            english = [{"key": "listArticleLanguage", "value": "en-US"}]
            return 200, {
                "usersettings": [],
                "userlistsettings": [{"listUuid": "l1", "usersettings": english}],
            }
        if path.endswith("/lists"):
            return 200, {"lists": [{"listUuid": k, "name": v, "theme": "x"} for k, v in self.lists.items()]}
        if method == "PUT":
            self.writes.append((path, json.loads(body)["changes"]))
            return 200, {}
        return 200, {"uuid": "l1", "status": "SHARED", "items": {"purchase": self.purchase, "recently": []}}


@pytest.fixture
def bring():
    fake = FakeBring()
    yield fake
    fake.server.shutdown()
    fake.server.server_close()


def make(tmp_path, bring, secret="x" * 32):
    s = Settings(
        app_secret_key=secret, data_dir=tmp_path / "data", frontend_dir=None, app_base_url="http://testserver",
        app_env="dev",
    )  # fmt: skip
    shopping = ShoppingModule(BringProvider(bring.url))
    w = build(s, [IdentityModule(bcrypt_cost=4), ingredients_module, shopping])
    upgrade_to_head(w.engine)
    app = create_app(container=w.container, routers=[r for m in w.modules for r in m.routers()], version="t")
    return w, app


def signed_in(app, setup=True):
    api = Api(app)
    if setup:
        api.post("/auth/setup", {"email": "a@example.com", "password": PW, "display_name": "Anna"})
    assert api.login("a@example.com").status_code == 200
    return api


ACCOUNT = {"email": "a@b.c", "password": "bring-pw"}


@pytest.fixture
def world(tmp_path, bring):
    return make(tmp_path, bring)


@pytest.fixture
def api(world):
    return signed_in(world[1])


@pytest.fixture
def connected(api):
    r = api.req("PUT", "/integrations/bring", json={**ACCOUNT, "list_id": "l1"})
    assert r.status_code == 200, r.text
    return api


def code(response, status):
    assert response.status_code == status, response.text
    return response.json()["code"]


def test_connect_change_list_and_disconnect(api, world):
    assert api.get("/integrations/bring").json() == {"connected": False, "email": None, "list": None}
    lists = api.post("/integrations/bring/test", ACCOUNT).json()["items"]
    assert lists == [{"id": "l1", "name": "Zuhause"}, {"id": "l2", "name": "Test"}]
    assert not api.get("/integrations/bring").json()["connected"]  # a test stores nothing

    api.req("PUT", "/integrations/bring", json={**ACCOUNT, "list_id": "l1"})
    assert api.get("/integrations/bring/lists").json()["items"] == lists
    r = api.req("PUT", "/integrations/bring", json={"list_id": "l2"})
    state = {"connected": True, "email": "a@b.c", "list": {"id": "l2", "name": "Test"}}
    assert r.json() == state == api.get("/integrations/bring").json()
    with world[0].engine.connect() as c:
        row = str(c.execute(text("SELECT * FROM shopping_connection")).one())
    assert "bring-pw" not in row

    assert api.delete("/integrations/bring").status_code == 204
    assert not api.get("/integrations/bring").json()["connected"]


def test_connect_errors(api, bring):
    wrong = {**ACCOUNT, "password": "nope"}
    assert code(api.post("/integrations/bring/test", wrong), 422) == "bring_login_failed"
    assert (
        code(api.req("PUT", "/integrations/bring", json={**wrong, "list_id": "l1"}), 422)
        == "bring_login_failed"
    )
    assert (
        code(api.req("PUT", "/integrations/bring", json={**ACCOUNT, "list_id": "zz"}), 409)
        == "bring_list_missing"
    )
    assert code(api.req("PUT", "/integrations/bring", json={"list_id": "l1"}), 409) == "bring_not_connected"
    half = {"list_id": "l1", "email": "a@b.c"}
    assert code(api.req("PUT", "/integrations/bring", json=half), 422) == "validation_error"
    bring.fail["/lists"] = 500
    assert code(api.post("/integrations/bring/test", ACCOUNT), 409) == "bring_unavailable"
    assert not api.get("/integrations/bring").json()["connected"]


def test_password_attempts_are_limited(api):
    wrong = {**ACCOUNT, "password": "nope"}
    codes = [
        api.post("/integrations/bring/test", wrong).status_code for _ in range(shopping_http.LOGIN_LIMIT)
    ]
    assert set(codes) == {422}
    assert (
        code(api.req("PUT", "/integrations/bring", json={**ACCOUNT, "list_id": "l1"}), 429) == "rate_limited"
    )


def test_routes_need_a_login(world):
    guest = Api(world[1])
    assert guest.get("/integrations/bring").status_code == 401
    assert guest.post("/shopping/send", {"items": [{"article": "Mehl"}]}).status_code == 401


def test_preview_works_without_a_connection(api):
    lines = [
        {"quantity": "2", "unit": None, "name": "Rote Zwiebel"},
        {"quantity": "", "unit": None, "name": "Salz"},
    ]
    assert api.post("/shopping/preview", {"lines": lines}).json()["items"] == [
        {"article": "Zwiebeln", "specification": "2, Rote Zwiebel", "staple": False, "lines": [0]},
        {"article": "Salz", "specification": "", "staple": True, "lines": [1]},
    ]


def test_send_adds_to_the_list_in_bring_ids(connected, bring):
    """The list is set to English; Stovie still reads and writes German articles."""
    items = [{"article": "Zwiebeln", "specification": "3"}, {"article": "Zucchini", "specification": "2"}]
    r = connected.post("/shopping/send", {"items": items})
    assert r.json() == {"id": "l1", "name": "Zuhause"}
    ((path, changes),) = bring.writes
    assert path.endswith("/v2/bringlists/l1/items")
    onions, courgettes = changes
    assert (onions["itemId"], onions["spec"], onions["uuid"]) == ("Zwiebeln", "5", "u1")
    assert (courgettes["itemId"], courgettes["spec"], courgettes["operation"]) == (
        "Zucchetti",
        "2",
        "TO_PURCHASE",
    )
    assert courgettes["uuid"] not in ("", None, "u1")


def test_nothing_is_written_if_all_is_on_the_list(connected, bring):
    bring.purchase = [{"uuid": "u1", "itemId": "Mehl", "specification": "Type 550"}]
    line = {"quantity": "450", "unit": "g", "name": "Weizenmehl", "note": "Type 550"}
    (item,) = connected.post("/shopping/preview", {"lines": [line]}).json()["items"]
    sent = {k: item[k] for k in ("article", "specification")}
    assert sent == {"article": "Mehl", "specification": "Type 550"}
    assert connected.post("/shopping/send", {"items": [sent]}).status_code == 200
    assert not bring.writes


def test_send_errors(api, bring):
    body = {"items": [{"article": "Mehl", "specification": "200 g"}]}
    assert code(api.post("/shopping/send", body), 409) == "bring_not_connected"
    api.req("PUT", "/integrations/bring", json={**ACCOUNT, "list_id": "l1"})
    bring.fail["PUT /rest/v2/bringlists/l1/items"] = 500
    assert code(api.post("/shopping/send", body), 409) == "bring_send_unconfirmed"
    bring.fail = {"GET /rest/v2/bringlists/l1": 500}
    assert code(api.post("/shopping/send", body), 409) == "bring_unavailable"
    bring.fail = {}
    del bring.lists["l1"]
    assert code(api.post("/shopping/send", body), 409) == "bring_list_missing"
    assert not bring.writes


def test_a_connection_goes_with_the_user(connected, world):
    w = world[0]
    me = connected.get("/me").json()["id"]
    w.container.bus.dispatch([UserDeactivated(user_id=uuid4())])
    assert connected.get("/integrations/bring").json()["connected"]
    w.container.bus.dispatch([UserDeactivated(user_id=UUID(me))])
    assert not connected.get("/integrations/bring").json()["connected"]


def test_a_new_app_secret_means_connecting_again(connected, tmp_path, bring):
    api = signed_in(make(tmp_path, bring, secret="y" * 32)[1], setup=False)
    assert not api.get("/integrations/bring").json()["connected"]
    r = api.req("PUT", "/integrations/bring", json={**ACCOUNT, "list_id": "l2"})
    assert r.json()["list"]["name"] == "Test"
