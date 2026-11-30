import io

import pytest
from PIL import Image

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import Settings
from stovie.modules.identity.module import IdentityModule
from stovie.modules.importing.adapters.outbound.extractor import SchemaOrgExtractor
from stovie.modules.importing.application.ports import FetchedPage, FetchFailed, UrlNotAllowedError
from stovie.modules.importing.application.use_cases import ImportService
from stovie.modules.importing.module import ImportingModule
from stovie.modules.ingredients.module import module as ingredients_module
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
