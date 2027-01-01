import io
import threading
import time
from decimal import Decimal

import pytest
from PIL import Image

from stovie.bootstrap import worker_main
from stovie.bootstrap.container import build
from stovie.bootstrap.settings import Settings
from stovie.modules.identity.module import IdentityModule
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
from test_identity_http import PW, Api, invite_link, register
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
def env(tmp_path, monkeypatch):
    s = Settings(
        app_secret_key="x" * 32, data_dir=tmp_path / "data", frontend_dir=None, app_base_url="http://testserver",
        app_env="dev",
    )  # fmt: skip
    w = build(s, [IdentityModule(bcrypt_cost=4), ingredients_module, RecipesModule(), ImportingModule()])
    upgrade_to_head(w.engine)
    fake = FakeFetcher()
    w.container.get(ImportService)._fetcher = fake
    app = create_app(container=w.container, routers=[r for m in w.modules for r in m.routers()], version="t")
    monkeypatch.setattr(worker_main, "IDLE_S", 0.01)
    stop = threading.Event()
    worker = threading.Thread(target=worker_main.run, args=([r for m in w.modules for r in m.jobs()], stop))
    worker.start()
    a = Api(app)
    assert (
        a.post("/auth/setup", {"email": "a@example.com", "password": PW, "display_name": "A"}).status_code
        == 201
    )
    assert a.login("a@example.com").status_code == 200
    yield a, fake
    stop.set()
    worker.join()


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
        self.requests = []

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

    def generate(self, request, user_id, known_tags):
        self.requests.append(request)
        return self.extract("", user_id, known_tags)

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
    assert upload(b"%PDF-1.4").json()["code"] == "pdf_invalid"  # a PDF job now
    assert upload(*[png()] * 11).status_code == 422
    assert len(fake.seen) == 1  # rejected uploads never reach the model


def test_existing_tags_go_to_the_model_and_win(env):
    a, _ = env
    fake = ai(env)
    assert a.post("/recipes", {"title": "Alt", "tags": ["SÜSS-Speise", "Süß"]}).status_code == 201
    d = a.post("/import/text", {"text": "x"}).json()["draft"]
    assert sorted(fake.known_tags) == ["SÜSS-Speise", "Süß"]
    assert d["tags"] == ["Süß", "Frühstück"]


def multipart(a, data=None, files=()):
    headers = {"X-CSRF-Token": a.c.cookies.get("csrf"), "Origin": "http://testserver"}
    parts = [("files", (f"{n}.png", f, "image/png")) for n, f in enumerate(files)]
    return a.c.post("/api/v1/imports", data=data or {}, files=parts or None, headers=headers)


def until(a, job_id, *statuses):
    for _ in range(400):
        j = a.get(f"/imports/{job_id}").json()
        if j["status"] in statuses:
            return j
        time.sleep(0.01)
    raise AssertionError(j)


@pytest.fixture
def bob(env):
    a, _ = env
    b = Api(a.c.app)
    assert register(b, "bob@example.com", invite_link(a)).status_code == 202
    assert b.login("bob@example.com", PW).status_code == 200
    return b


def test_text_job_from_submit_to_saved_recipe_with_its_source(env, bob):
    a, _ = env
    ai(env)
    r = multipart(a, {"text": "Pfannkuchen: 200 g Mehl"})
    assert r.status_code == 202, r.text
    job = r.json()
    assert job["status"] == "queued" and job["source_type"] == "text" and job["draft"] is None
    j = until(a, job["id"], "review")
    assert j["title"] == "Pfannkuchen" and j["draft"]["origin"] == "import_text"
    (src,) = j["sources"]
    text = a.get(src["url"].removeprefix("/api/v1"))
    assert text.text == "Pfannkuchen: 200 g Mehl" and text.headers["content-type"].startswith("text/plain")
    assert [x["id"] for x in a.get("/imports").json()] == [job["id"]]

    assert bob.get(f"/imports/{job['id']}").status_code == 404
    assert bob.get(src["url"].removeprefix("/api/v1")).status_code == 404
    assert bob.delete(f"/imports/{job['id']}").status_code == 404
    assert bob.post(f"/imports/{job['id']}/confirm", {"draft": j["draft"]}).status_code == 404

    saved = a.post(f"/imports/{job['id']}/confirm", {"draft": j["draft"] | {"origin": "manual"}})
    assert saved.status_code == 201, saved.text
    rid = saved.json()["id"]
    assert a.get(f"/recipes/{rid}").json()["origin"] == "import_text"
    assert a.get("/imports").json() == []
    assert a.get(f"/imports/{job['id']}").json()["status"] == "done"
    assert [x["id"] for x in a.get(f"/imports/sources?recipe_id={rid}").json()] == [src["id"]]
    assert a.post(f"/imports/{job['id']}/confirm", {"draft": j["draft"]}).status_code == 409
    assert a.delete(f"/imports/{job['id']}").status_code == 409  # the recipe keeps its sources

    # Readers of the recipe may see its sources, others not.
    assert bob.get(f"/imports/sources?recipe_id={rid}").status_code == 404
    assert a.req("PUT", f"/recipes/{rid}/visibility", json={"visibility": "public"}).status_code == 200
    assert bob.get(f"/imports/sources?recipe_id={rid}").status_code == 200
    assert bob.get(src["url"].removeprefix("/api/v1")).text == "Pfannkuchen: 200 g Mehl"


def test_image_job_keeps_the_pages(env):
    a, _ = env
    ai(env)
    job = multipart(a, files=[png(), png()]).json()
    j = until(a, job["id"], "review")
    assert [(s["kind"], s["page_no"], s["mime"]) for s in j["sources"]] == [
        ("image", 1, "image/webp"),
        ("image", 2, "image/webp"),
    ]
    page = a.get(j["sources"][0]["url"].removeprefix("/api/v1"))
    assert page.headers["content-type"] == "image/webp" and page.headers["content-disposition"] == "inline"
    assert page.content[8:12] == b"WEBP"


def test_url_job_and_link_source(env):
    a, _ = env
    j = until(a, multipart(a, {"url": "https://koch.example/r/1"}).json()["id"], "review")
    assert (
        j["draft"]["title"] == "Spaghetti Bolognese" and j["image_url"] == "https://img.example.de/bolo.jpg"
    )
    assert j["sources"][0] | {"id": None} == {
        "id": None, "kind": "url", "mime": None, "page_no": None, "url": "https://koch.example/r/1",
    }  # fmt: skip
    r = a.post(f"/imports/{j['id']}/confirm", {"draft": j["draft"], "keep_image": False})
    assert r.status_code == 201 and r.json()["image_error"] is None
    assert a.get(f"/recipes/{r.json()['id']}").json()["images"] == []  # the page image was declined


def test_failed_job_keeps_its_source_and_can_be_retried_or_discarded(env):
    a, _ = env
    fake = ai(env)
    fake.found = False
    job = multipart(a, {"text": "Hallo"}).json()
    j = until(a, job["id"], "failed")
    assert j["error"] == {"code": "no_recipe_found", "detail": "In diesem Text wurde kein Rezept erkannt."}
    assert a.get(j["sources"][0]["url"].removeprefix("/api/v1")).text == "Hallo"
    fake.found = True
    assert a.post(f"/imports/{job['id']}/retry").status_code == 202
    assert until(a, job["id"], "review")["error"] is None
    assert a.post(f"/imports/{job['id']}/retry").status_code == 409
    assert a.delete(f"/imports/{job['id']}").status_code == 204
    assert a.get(f"/imports/{job['id']}").status_code == 404
    assert a.get(j["sources"][0]["url"].removeprefix("/api/v1")).status_code == 404


def test_submit_limits(env):
    a, _ = env
    assert multipart(a, {"text": "x"}).status_code == 404  # no model: no AI import
    ai(env)
    assert multipart(a).status_code == 422
    assert multipart(a, {"text": "x", "url": "https://koch.example/r/1"}).status_code == 422
    assert multipart(a, {"url": "ftp://x"}).status_code == 422
    assert multipart(a, {"text": "x" * 20_001}).status_code == 422
    assert multipart(a, files=[png()] * 11).status_code == 422
    assert multipart(a, files=[b"x" * (15 * 1024 * 1024 + 1)]).json()["code"] == "image_too_large"
    assert multipart(a, files=[b"GIF89a"]).json()["code"] == "image_type_unsupported"
    assert multipart(a, files=[b"%PDF-1.4", png()]).status_code == 422
    assert a.get("/imports").json() == []  # nothing refused is kept


def test_pdf_job(env):
    a, _ = env
    ai(env)
    job = multipart(a, files=[(FIX / "text.pdf").read_bytes()]).json()
    assert job["source_type"] == "pdf"
    j = until(a, job["id"], "review")
    assert j["draft"]["origin"] == "import_pdf"
    pdf, page = j["sources"]
    assert (pdf["kind"], page["kind"], page["page_no"]) == ("pdf", "page", 1)
    r = a.get(pdf["url"].removeprefix("/api/v1"))
    assert r.headers["content-type"] == "application/pdf"
    assert r.headers["content-disposition"].startswith("attachment") and r.content[:5] == b"%PDF-"
    rid = a.post(f"/imports/{job['id']}/confirm", {"draft": j["draft"]}).json()["id"]
    assert a.get(f"/recipes/{rid}").json()["origin"] == "import_pdf"


def test_old_endpoints_are_deprecated_but_not_removed(env):
    paths = env[0].get("/openapi.json").json()["paths"]
    assert paths["/api/v1/import/text"]["post"]["deprecated"] is True
    assert paths["/api/v1/import/images"]["post"]["deprecated"] is True
    assert "deprecated" not in paths["/api/v1/import/url"]["post"]


def test_generate_and_refine(env, bob):
    a, _ = env
    spec = {"ingredients": ["Mehl", "Milch"], "diet": "vegan", "max_minutes": 20}
    assert a.post("/ai/generate", spec).status_code == 404  # no model
    fake = ai(env)
    r = a.post("/ai/generate", spec)
    assert r.status_code == 202, r.text
    job = r.json()
    assert job["source_type"] == "generate" and job["sources"] == []
    j = until(a, job["id"], "review")
    assert j["request"] == {
        "ingredients": ["Mehl", "Milch"], "cuisine": "", "max_minutes": 20, "servings": None,
        "diet": "vegan", "extra_items": 0, "avoid_titles": [],
    }  # fmt: skip
    wish = {"import_job_id": job["id"], "draft": j["draft"] | {"title": "Crêpes"}, "wish": "dünner"}
    assert bob.post("/ai/refine", wish).status_code == 404
    refined = a.post("/ai/refine", wish)
    assert refined.status_code == 202, refined.text
    j = until(a, refined.json()["id"], "review")
    assert (fake.requests[-1].refine.title, fake.requests[-1].wish) == ("Crêpes", "dünner")
    assert [x["id"] for x in a.get("/imports").json()] == [j["id"]]
    other = a.post("/ai/generate", spec | {"avoid_titles": ["Crêpes"], "replaces": j["id"]})
    j = until(a, other.json()["id"], "review")
    assert [x["id"] for x in a.get("/imports").json()] == [j["id"]]
    rid = a.post(f"/imports/{j['id']}/confirm", {"draft": j["draft"]}).json()["id"]
    assert a.get(f"/recipes/{rid}").json()["origin"] == "ai_generated"
    for bad in ({"ingredients": []}, spec | {"diet": "keto"}, spec | {"extra_items": 3}, spec | {"x": 1}):
        assert a.post("/ai/generate", bad).status_code == 422


def test_monthly_ai_limit(env, bob):
    a, _ = env
    ai(env)
    assert bob.get("/ai/usage").json() | {"resets_at": None} == {"used": 0, "limit": None, "resets_at": None}
    assert bob.get("/admin/ai-limits").status_code == 404
    assert bob.req("PUT", "/admin/ai-limits", json={"default_limit": 9}).status_code == 404
    assert a.req("PUT", "/admin/ai-limits", json={"default_limit": 1}).status_code == 204

    assert multipart(bob, {"text": "Pfannkuchen"}).status_code == 202
    refused = multipart(bob, {"text": "Pfannkuchen"})
    assert refused.status_code == 429 and refused.json()["code"] == "ai_limit_reached", refused.text

    (user,) = a.get("/admin/ai-limits").json()["users"]
    assert (user["used"], user["limit"], user["has_own_limit"]) == (1, 1, False)
    path = f"/admin/ai-limits/users/{user['user_id']}"
    assert a.delete("/admin/ai-limits/users/00000000-0000-0000-0000-000000000000").status_code == 404
    assert a.req("PUT", path, json={"limit": -1}).status_code == 422
    assert a.req("PUT", path, json={}).status_code == 422  # unlimited must be said
    assert a.req("PUT", path, json={"limit": 0}).status_code == 204
    assert multipart(bob, {"text": "Pfannkuchen"}).json()["code"] == "ai_disabled"
    assert a.req("PUT", path, json={"limit": None}).status_code == 204
    assert multipart(bob, {"text": "Pfannkuchen"}).status_code == 202
    assert a.delete(path).status_code == 204
    assert bob.get("/ai/usage").json()["limit"] == 1
