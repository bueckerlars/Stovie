import io
from decimal import Decimal

import pytest
from PIL import Image

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import Settings
from stovie.modules.identity.module import IdentityModule
from stovie.modules.importing.adapters.outbound.extractor import SchemaOrgExtractor
from stovie.modules.importing.application.ports import (
    FetchedPage,
    FetchFailed,
    NoRecipeFound,
    UrlNotAllowedError,
)
from stovie.modules.importing.application.use_cases import ImportService
from stovie.modules.importing.module import ImportingModule
from stovie.modules.ingredients.module import module as ingredients_module
from stovie.modules.recipes.api import IngredientInput, RecipeDraft
from stovie.modules.recipes.module import RecipesModule
from stovie.platform.http.app import create_app
from stovie.platform.persistence.alembic_setup import upgrade_to_head
from test_identity_http import PW, Api
from test_importing_extractor import FIX
from test_recipes_http import make_app  # noqa: F401


def png() -> bytes:
    b = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(b, "PNG")
    return b.getvalue()


class FakeFetcher:
    def __init__(self):
        self.pages: dict[str, str] = {"https://koch.example/r/1": (FIX / "chefkoch_jsonld.html").read_text()}
        self.images: dict[str, bytes | Exception] = {}

    def fetch_html(self, url):
        if url == "http://127.0.0.1/":
            raise UrlNotAllowedError
        key = url.split("?")[0].split("#")[0]
        if key not in self.pages:
            raise FetchFailed
        return FetchedPage(url, self.pages[key])

    def fetch_image(self, url, max_bytes):
        r = self.images[url]
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def env(tmp_path):
    s = Settings(
        app_secret_key="x" * 32, data_dir=tmp_path / "data", frontend_dir=None, app_base_url="http://testserver",
        app_env="dev",
    )  # fmt: skip
    w = build(s, [IdentityModule(bcrypt_cost=4), ingredients_module, RecipesModule(), ImportingModule()])
    upgrade_to_head(w.engine)
    fake = FakeFetcher()
    w.container.provide(ImportService, ImportService(fake, SchemaOrgExtractor()))
    app = create_app(container=w.container, routers=[r for m in w.modules for r in m.routers()], version="t")
    a = Api(app)
    assert (
        a.post("/auth/setup", {"email": "a@example.com", "password": PW, "display_name": "A"}).status_code
        == 201
    )
    assert a.login("a@example.com").status_code == 200
    return a, fake


def test_requires_login(env):
    a, _ = env
    assert Api(a.c.app).post("/import/url", {"url": "https://koch.example/r/1"}).status_code == 401


def test_capability(env):
    assert env[0].get("/system/capabilities").json()["capabilities"]["recipes.import_url"] is True


def test_preview_and_duplicate_hint(env):
    a, _ = env
    r = a.post("/import/url", {"url": "https://koch.example/r/1?utm_source=x#frag"})
    assert r.status_code == 200, r.text
    j = r.json()
    d = j["draft"]
    assert d["title"] == "Spaghetti Bolognese" and d["origin"] == "import_url"
    assert d["source_url"] == "https://koch.example/r/1" and d["source_text"] is None and d["note"] is None
    assert d["ingredients"][0] == {
        "raw_text": "500 g Spaghetti", "quantity": 500.0, "quantity_max": None, "unit": "g",
        "name": "Spaghetti", "note": None, "group": None,
    }  # fmt: skip
    assert j["image_url"] == "https://img.example.de/bolo.jpg" and j["duplicate_of"] is None
    rid = a.post("/import/save", {"draft": d, "image_url": None}).json()["id"]
    assert a.post("/import/url", {"url": "https://koch.example/r/1"}).json()["duplicate_of"] == rid


def test_errors(env):
    a, fake = env
    fake.pages["https://koch.example/none"] = (FIX / "no_recipe.html").read_text()
    r = a.post("/import/url", {"url": "https://koch.example/none"})
    assert (r.status_code, r.json()["code"]) == (422, "no_recipe_found")
    assert r.json()["detail"] == "Auf dieser Seite wurde kein Rezept erkannt. Du kannst es manuell anlegen."
    assert a.post("/import/url", {"url": "https://koch.example/404"}).json()["code"] == "fetch_failed"
    assert a.post("/import/url", {"url": "http://127.0.0.1/"}).json()["code"] == "url_not_allowed"
    assert a.post("/import/url", {"url": "ftp://x.example/"}).status_code == 422
    assert a.post("/import/url", {"url": "https://x.example/", "extra": 1}).status_code == 422


def test_save_with_image_and_image_failure(env):
    a, fake = env
    d = a.post("/import/url", {"url": "https://koch.example/r/1"}).json()["draft"]
    fake.images["https://img/ok.png"] = png()
    r = a.post("/import/save", {"draft": d, "image_url": "https://img/ok.png"})
    assert r.status_code == 201 and r.json()["image_error"] is None
    rid = r.json()["id"]
    detail = a.get(f"/recipes/{rid}").json()
    assert detail["origin"] == "import_url" and len(detail["images"]) == 1

    fake.images["https://img/bad.png"] = UrlNotAllowedError()
    fake.images["https://img/junk.png"] = b"not an image"
    r = a.post("/import/save", {"draft": d, "image_url": "https://img/bad.png"})
    assert r.status_code == 201 and r.json()["image_error"] == "url_not_allowed"
    r = a.post("/import/save", {"draft": d, "image_url": "https://img/junk.png"})
    assert r.status_code == 201 and r.json()["image_error"]


class FakeTextExtractor:
    def __init__(self):
        self.seen: list[str] = []
        self.found = True
        self.extra: list[IngredientInput] = []

    def extract(self, text, user_id, known_tags):
        self.known_tags = known_tags
        self.seen.append(text)
        if not self.found:
            raise NoRecipeFound("In diesem Text wurde kein Rezept erkannt.")
        return RecipeDraft(
            title="Pfannkuchen",
            tags=["süß", "frühstück"],
            ingredients=[IngredientInput(raw_text="200 g Mehl", group="Teig"), *self.extra],
        )

    def extract_images(self, images, user_id, known_tags):
        self.images = images
        return self.extract("images", user_id, known_tags)


def ai(env) -> FakeTextExtractor:
    a, _ = env
    fake = FakeTextExtractor()
    a.c.app.state.container.get(ImportService).model_extractor = fake
    return fake


def test_text_import_is_off_without_a_model(env):
    assert env[0].post("/import/text", {"text": "x"}).status_code == 404


def test_text_import_keeps_its_origin(env):
    a, _ = env
    ai(env)
    j = a.post("/import/text", {"text": "Pfannkuchen: 200 g Mehl"}).json()
    d = j["draft"]
    assert d["origin"] == "import_text" and j["image_url"] is None and d["source_url"] is None
    assert d["ingredients"][0]["name"] == "Mehl" and d["ingredients"][0]["group"] == "Teig"
    rid = a.post("/import/save", {"draft": d, "image_url": None}).json()["id"]
    assert a.get(f"/recipes/{rid}").json()["origin"] == "import_text"
    forged = a.post("/import/save", {"draft": d | {"origin": "manual"}, "image_url": None}).json()["id"]
    assert a.get(f"/recipes/{forged}").json()["origin"] == "import_url"
    assert a.post("/import/text", {"text": "x" * 20_001}).status_code == 422


def test_ingredients_already_in_parts_are_not_parsed_again(env):
    a, _ = env
    ai(env).extra = [
        IngredientInput("1 Dose Linsen (groß)", Decimal(1), unit="dose", name="Linsen", note="groß"),
        IngredientInput("Pfeffer, Salz", name="Pfeffer, Salz"),
    ]
    got = a.post("/import/text", {"text": "x"}).json()["draft"]["ingredients"][1:]
    assert [(i["unit"], i["name"], i["note"]) for i in got] == [
        ("Dose", "Linsen", "groß"),
        (None, "Pfeffer", None),
        (None, "Salz", None),
    ]


def test_link_falls_back_to_the_model(env):
    a, fake_fetcher = env
    fake = ai(env)
    fake_fetcher.pages["https://koch.example/none"] = (
        "<nav>Menü</nav><script>var x</script><h1>Pfannkuchen</h1><ul><li>200 g Mehl</li></ul>"
    )
    r = a.post("/import/url", {"url": "https://koch.example/none"})
    assert r.status_code == 200, r.text
    assert fake.seen == ["Pfannkuchen\n200 g Mehl"]
    assert r.json()["draft"]["origin"] == "import_url"
    assert r.json()["draft"]["source_url"] == "https://koch.example/none"
    a.post("/import/url", {"url": "https://koch.example/r/1"})
    assert len(fake.seen) == 1  # structured data never costs a model call
    fake.found = False
    r = a.post("/import/url", {"url": "https://koch.example/none"})
    assert r.json()["detail"].startswith("Auf dieser Seite")


def test_image_import(env):
    a, _ = env
    csrf = {"X-CSRF-Token": a.c.cookies.get("csrf"), "Origin": "http://testserver"}

    def upload(*files):
        parts = [("files", (f"{n}.png", data, "image/png")) for n, data in enumerate(files)]
        return a.c.post("/api/v1/import/images", files=parts, headers=csrf)

    assert upload(png()).status_code == 404  # no model
    fake = ai(env)
    r = upload(png(), png())
    assert r.status_code == 200, r.text
    d = r.json()["draft"]
    assert d["origin"] == "import_image" and d["ingredients"][0]["name"] == "Mehl"
    assert len(fake.images) == 2 and all(i[8:12] == b"WEBP" for i in fake.images)  # re-encoded
    rid = a.post("/import/save", {"draft": d, "image_url": None}).json()["id"]
    assert a.get(f"/recipes/{rid}").json()["origin"] == "import_image"
    assert upload(b"%PDF-1.4").json()["code"] == "image_type_unsupported"
    assert upload(*[png()] * 11).status_code == 422
    assert len(fake.seen) == 1  # rejected uploads never reach the model


def test_existing_tags_go_to_the_model_and_win(env):
    a, _ = env
    fake = ai(env)
    assert a.post("/recipes", {"title": "Alt", "tags": ["SÜSS-Speise", "Süß"]}).status_code == 201
    d = a.post("/import/text", {"text": "x"}).json()["draft"]
    assert sorted(fake.known_tags) == ["SÜSS-Speise", "Süß"]
    assert d["tags"] == ["Süß", "Frühstück"]
