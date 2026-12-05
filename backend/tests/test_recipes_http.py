import io
import json
import time
import zipfile

import pytest
from PIL import Image

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import Settings
from stovie.modules.identity.module import IdentityModule
from stovie.modules.ingredients.module import module as ingredients_module
from stovie.modules.recipes.module import RecipesModule
from stovie.platform.http.app import create_app
from stovie.platform.persistence.alembic_setup import upgrade_to_head
from test_identity_http import PW, Api


def make_app(tmp_path):
    s = Settings(
        app_secret_key="x" * 32, data_dir=tmp_path / "data", frontend_dir=None, app_base_url="http://testserver",
        app_env="dev",
    )  # fmt: skip
    w = build(s, [IdentityModule(bcrypt_cost=4), ingredients_module, RecipesModule()])
    upgrade_to_head(w.engine)
    return w, create_app(
        container=w.container, routers=[r for m in w.modules for r in m.routers()], version="t"
    )


@pytest.fixture
def world(tmp_path):
    return make_app(tmp_path)


@pytest.fixture
def api(world):
    a = Api(world[1])
    assert (
        a.post("/auth/setup", {"email": "a@example.com", "password": PW, "display_name": "Anna"}).status_code
        == 201
    )
    assert a.login("a@example.com").status_code == 200
    return a


def new(api, **kw):
    body = {"title": "Gulasch", "servings": 4, "ingredients": [{"raw_text": "500 g Rindfleisch"}], **kw}
    r = api.post("/recipes", body)
    assert r.status_code == 201, r.text
    return r.json()


def listing(api, **params):
    r = api.get("/recipes", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def png(exif=False, size=(40, 30)):
    im = Image.new("RGB", size, (200, 30, 30))
    out = io.BytesIO()
    if exif:
        e = Image.Exif()
        e[0x010F] = "SecretCam"  # Make
        e[0x0112] = 6  # rotate 90 degrees
        im.save(out, "JPEG", exif=e)
    else:
        im.save(out, "PNG")
    return out.getvalue()


def upload(api, rid, data, name="x.png"):
    return api.post(f"/recipes/{rid}/images", files={"file": (name, data, "application/octet-stream")})


def test_requires_login(world):
    anon = Api(world[1])
    for path in ("/recipes", "/tags", "/export/all", "/media/00000000-0000-0000-0000-000000000000"):
        assert anon.get(path).status_code == 401


def test_crud_and_parsing(api):
    r = new(
        api,
        tags=["Fleisch", "Winter"],
        steps=["Anbraten", "Schmoren"],
        note="Mit Paprika",
        source_url="https://x.de/g",
    )
    assert r["version_no"] == 1 and r["origin"] == "manual" and r["is_favorite"] is False
    assert r["ingredients"][0] == {
        "raw_text": "500 g Rindfleisch", "quantity": 500.0, "quantity_max": None, "unit": "g",
        "name": "Rindfleisch", "note": None, "group": None,
    }  # fmt: skip
    got = api.get(f"/recipes/{r['id']}").json()
    assert got["steps"] == ["Anbraten", "Schmoren"] and got["note"] == "Mit Paprika" and got["last_viewed_at"]
    assert api.delete(f"/recipes/{r['id']}").status_code == 204


def test_validation(api):
    bad = [
        {},
        {"title": ""},
        {"title": "x" * 201},
        {"title": "x", "unknown": 1},
        {"title": "x", "servings": 0},
        {"title": "x", "ingredients": [{"raw_text": "x" * 501}]},
        {"title": "x", "ingredients": [{"name": "", "raw_text": ""}]},
        {"title": "x", "tags": ["t"] * 31},
        {"title": "x", "origin": "nope"},
        {"title": "x", "source_url": "javascript:alert(1)"},
    ]
    for body in bad:
        assert api.post("/recipes", body).status_code == 422, body
    assert api.patch(f"/recipes/{new(api)['id']}", {"origin": "manual"}).status_code == 422


def test_unknown_and_malformed_ids_are_404_or_422(api):
    zero = "00000000-0000-0000-0000-000000000000"
    assert api.get(f"/recipes/{zero}").status_code == 404
    assert api.patch(f"/recipes/{zero}", {"title": "x"}).status_code == 404
    assert api.delete(f"/recipes/{zero}").status_code == 404
    assert api.get(f"/export/{zero}").status_code == 404
    assert api.get(f"/media/{zero}").status_code == 404
    assert api.get("/recipes/nope").status_code == 422


def test_patch_creates_versions_and_restore(api):
    r = new(api)
    rid = r["id"]
    p = api.patch(f"/recipes/{rid}", {"servings": 8, "title": "Gulasch pur", "change_summary": "Mehr"})
    assert p.status_code == 200 and p.json()["version_no"] == 2 and p.json()["servings"] == 8
    assert api.patch(f"/recipes/{rid}", {"steps": ["a"]}).json()["version_no"] == 3
    versions = api.get(f"/recipes/{rid}/versions").json()
    assert versions["next_cursor"] is None
    items = versions["items"]
    assert [v["version_no"] for v in items] == [3, 2, 1]
    assert items[0]["is_current"] and items[0]["editor_name"] == "Anna"
    assert items[1]["change_summary"] == "Mehr"
    v1 = items[2]["id"]
    restored = api.post(f"/recipes/{rid}/versions/{v1}/restore")
    assert restored.status_code == 200
    body = restored.json()
    assert body["version_no"] == 4 and body["servings"] == 4 and body["steps"] == []
    assert body["title"] == "Gulasch"  # title is versioned (ADR-0015)
    assert [v["title"] for v in api.get(f"/recipes/{rid}/versions").json()["items"]] == [
        "Gulasch", "Gulasch pur", "Gulasch pur", "Gulasch",
    ]  # fmt: skip
    assert len(api.get(f"/recipes/{rid}/versions").json()["items"]) == 4
    other = new(api)["id"]
    assert api.post(f"/recipes/{other}/versions/{v1}/restore").status_code == 404
    one = api.get(f"/recipes/{rid}/versions/{items[1]['id']}").json()
    assert (one["version_no"], one["title"], one["servings"], one["created_by_name"]) == (
        2,
        "Gulasch pur",
        8,
        "Anna",
    )
    assert one["is_current"] is False and isinstance(one["ingredients"], list) and one["tags"] == []
    assert api.get(f"/recipes/{other}/versions/{v1}").status_code == 404  # not a version of that recipe


def test_duplicate_favorite_and_viewed(api):
    r = new(api, tags=["a"])
    d = api.post(f"/recipes/{r['id']}/duplicate")
    assert d.status_code == 201 and d.json()["title"] == "Gulasch (Kopie)" and d.json()["id"] != r["id"]
    assert d.json()["ingredients"] == r["ingredients"]
    assert api.req("PUT", f"/recipes/{r['id']}/favorite", json={"favorite": True}).json() == {
        "id": r["id"],
        "is_favorite": True,
    }
    assert [i["id"] for i in listing(api, favorite="true")["items"]] == [r["id"]]
    assert len(listing(api, favorite="false")["items"]) == 1
    assert api.req("PUT", f"/recipes/{r['id']}/favorite", json={"favorite": "x"}).status_code == 422
    api.get(f"/recipes/{d.json()['id']}")
    assert listing(api, sort="viewed_desc")["items"][0]["id"] == d.json()["id"]


def test_scaled_ingredients(api):
    r = new(api, servings=2, ingredients=[{"raw_text": "1 EL Öl"}, {"raw_text": "Salz"}])
    got = api.get(f"/recipes/{r['id']}", params={"servings": 3}).json()
    assert [s["display"] for s in got["scaled_ingredients"]] == ["1 ½ EL Öl", "Salz"]
    assert got["ingredients"][0]["quantity"] == 1.0  # stored values stay original
    assert api.get(f"/recipes/{r['id']}").json()["scaled_ingredients"] is None
    assert api.get(f"/recipes/{r['id']}", params={"servings": 0}).status_code == 422


def test_sorting_filtering_and_paging(api):
    ids = {}
    for title, tags, prep, cook in [
        ("Äpfel", ["süß"], 10, 20),
        ("Bohnen", ["herzhaft", "schnell"], 5, 5),
        ("Curry", ["schnell"], None, None),
    ]:
        ids[title] = new(api, title=title, tags=tags, prep_min=prep, cook_min=cook)["id"]
    titles = lambda **p: [i["title"] for i in listing(api, **p)["items"]]  # noqa: E731
    assert titles() == ["Curry", "Bohnen", "Äpfel"]
    assert titles(sort="title_asc") == ["Äpfel", "Bohnen", "Curry"]
    assert titles(tags="schnell") == ["Curry", "Bohnen"]
    assert titles(tags=["schnell", "herzhaft"]) == ["Bohnen"]
    assert titles(max_time=10) == ["Bohnen"]  # recipes without times are not "quick"
    assert titles(max_time=30) == ["Bohnen", "Äpfel"]
    first = listing(api, limit=2, sort="title_asc")
    assert [i["title"] for i in first["items"]] == ["Äpfel", "Bohnen"] and first["next_cursor"]
    second = listing(api, limit=2, sort="title_asc", cursor=first["next_cursor"])
    assert [i["title"] for i in second["items"]] == ["Curry"] and second["next_cursor"] is None
    for fwd, rev in [
        ("created_desc", "created_asc"),
        ("title_asc", "title_desc"),
        ("viewed_desc", "viewed_asc"),
    ]:
        assert titles(sort=rev) == titles(sort=fwd)[::-1]
        p1 = listing(api, limit=2, sort=rev)
        p2 = listing(api, limit=2, sort=rev, cursor=p1["next_cursor"])
        assert [i["title"] for i in p1["items"] + p2["items"]] == titles(sort=rev) and p2[
            "next_cursor"
        ] is None
    seen = []
    cur = None
    while True:
        page = listing(api, limit=1, **({"cursor": cur} if cur else {}))
        seen += [i["title"] for i in page["items"]]
        cur = page["next_cursor"]
        if not cur:
            break
    assert seen == ["Curry", "Bohnen", "Äpfel"]
    tags = {t["name"]: t["count"] for t in api.get("/tags").json()["items"]}
    assert tags == {"Schnell": 2, "Herzhaft": 1, "Süß": 1}


@pytest.mark.parametrize(
    "params",
    [
        {"sort": "id; DROP TABLE recipes"},
        {"sort": "title"},
        {"max_time": "abc"},
        {"max_time": -1},
        {"favorite": "maybe"},
        {"limit": 0},
        {"limit": 1000},
        {"q": "x" * 201},
    ],
)
def test_list_rejects_bad_params(api, params):
    assert api.get("/recipes", params=params).status_code == 422


def test_bad_cursors_are_rejected(api):
    new(api)
    for c in ("###", "e30", "W10"):  # not base64 json / empty object / not an object
        assert api.get("/recipes", params={"cursor": c}).status_code == 422


def test_search_finds_by_title_ingredient_step_tag_and_prefix(api):
    a = new(
        api,
        title="Linsensuppe",
        ingredients=[{"raw_text": "200 g rote Linsen"}],
        steps=["Zwiebeln andünsten"],
        tags=["Eintopf"],
    )
    new(api, title="Pasta", ingredients=[{"raw_text": "Spaghetti"}])
    ids = lambda q: [i["id"] for i in listing(api, q=q)["items"]]  # noqa: E731
    for q in ("Linsensuppe", "linsen", "zwiebeln", "eintopf", "Linsens", "rote linsen", "andunsten"):
        assert ids(q) == [a["id"]], q
    assert ids("Spaghetti") != [a["id"]] and len(ids("Spaghetti")) == 1
    assert ids("gibtesnicht") == []
    # a change is searchable, the old text is gone
    api.patch(f"/recipes/{a['id']}", {"steps": ["Kürbis würfeln"]})
    assert ids("zwiebeln") == [] and ids("kürbis") == [a["id"]]


@pytest.mark.parametrize(
    "q",
    ["' OR 1=1--", '"; DROP TABLE recipes;--', "NEAR(", "NEAR(a b)", "*", "^", '"', '""', '"unbalanced', "a AND", "OR", "title:x",
     "-", "(", ")", "{", "a*b", "\x00", "x" * 200, "a " * 100, "ü" * 60, "\\", "'"],
)  # fmt: skip
def test_search_negative_payloads_never_500(api, q):
    new(api, title="Suppe")
    r = api.get("/recipes", params={"q": q})
    assert r.status_code == 200, (q, r.text)
    assert api.get("/recipes").json()["items"][0]["title"] == "Suppe"  # nothing was dropped


def test_soft_delete_hides_everywhere(api):
    r = new(api, title="Unsichtbar", tags=["weg"], source_url="https://x.de/u")
    rid = r["id"]
    img = upload(api, rid, png()).json()
    api.req("PUT", f"/recipes/{rid}/favorite", json={"favorite": True})
    assert api.delete(f"/recipes/{rid}").status_code == 204
    assert listing(api)["items"] == [] and listing(api, q="Unsichtbar")["items"] == []
    assert listing(api, favorite="true")["items"] == [] and listing(api, tags="weg")["items"] == []
    assert api.get("/tags").json()["items"] == []
    assert api.get(f"/recipes/{rid}").status_code == 404
    assert api.get(f"/media/{img['id']}").status_code == 404
    assert api.get(f"/export/{rid}").status_code == 404
    assert api.get(f"/recipes/{rid}/versions").status_code == 404
    z = zipfile.ZipFile(io.BytesIO(api.get("/export/all").content))
    assert json.loads(z.read("manifest.json"))["recipes"] == []


def test_image_upload_reencodes_and_strips_exif(api):
    rid = new(api)["id"]
    raw = png(exif=True, size=(60, 20))
    assert b"SecretCam" in raw
    r = upload(api, rid, raw, "evil.exe")
    assert r.status_code == 201, r.text
    img = r.json()
    assert (img["width"], img["height"]) == (20, 60)  # EXIF rotation applied, then dropped
    m = api.get(img["url"].removeprefix("/api/v1"))
    assert m.status_code == 200 and m.headers["content-type"] == "image/webp"
    assert m.headers["content-disposition"] == "inline" and m.headers["x-content-type-options"] == "nosniff"
    assert b"SecretCam" not in m.content
    out = Image.open(io.BytesIO(m.content))
    assert out.format == "WEBP" and not dict(out.getexif())
    assert api.get(f"/recipes/{rid}").json()["images"][0]["id"] == img["id"]
    assert listing(api)["items"][0]["cover_image_url"] == img["url"]


def test_large_image_is_downscaled(api):
    rid = new(api)["id"]
    r = upload(api, rid, png(size=(3000, 1000)))
    assert (r.json()["width"], r.json()["height"]) == (2048, 683)


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"MZ\x90\x00 just an exe", "image_type_unsupported"),
        (b"<svg xmlns='http://www.w3.org/2000/svg'/>", "image_type_unsupported"),
        (b"GIF89a....", "image_type_unsupported"),
        (b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00mif1heic", "image_heic_unsupported"),
        (b"\x89PNG\r\n\x1a\n" + b"garbage", "image_invalid"),
        (b"\xff\xd8\xff\xe0 truncated", "image_invalid"),
        (b"", "image_type_unsupported"),
    ],
)
def test_image_upload_rejects_by_magic_bytes(api, data, code):
    rid = new(api)["id"]
    r = upload(api, rid, data, "photo.jpg")  # the extension lies
    assert r.status_code == 422 and r.json()["code"] == code, r.text
    assert api.get(f"/recipes/{rid}").json()["images"] == []


def test_image_limits_order_and_delete(api, world):
    rid = new(api)["id"]
    ids = [upload(api, rid, png()).json()["id"] for _ in range(10)]
    r = upload(api, rid, png())
    assert r.status_code == 422 and r.json()["code"] == "too_many_images"
    assert api.patch(f"/recipes/{rid}/images", {"order": ids[:3]}).status_code == 422
    rev = list(reversed(ids))
    r = api.patch(f"/recipes/{rid}/images", {"order": rev})
    assert [i["id"] for i in r.json()] == rev
    assert api.delete(f"/recipes/{rid}/images/{rev[0]}").status_code == 204
    assert api.get(f"/media/{rev[0]}").status_code == 404
    assert api.delete(f"/recipes/{rid}/images/{rev[0]}").status_code == 404
    assert [i["position"] for i in api.get(f"/recipes/{rid}").json()["images"]] == list(range(9))


def test_image_over_15mb_is_rejected(api):
    rid = new(api)["id"]
    r = upload(api, rid, b"\x89PNG\r\n\x1a\n" + b"0" * (15 * 1024 * 1024))
    assert r.status_code == 422 and r.json()["code"] == "image_too_large"


def test_export_jsonld_and_markdown(api):
    r = new(
        api, title="Käsespätzle", description="Lecker", prep_min=10, cook_min=20, tags=["Pasta", "Käse"],
        ingredients=[{"raw_text": "400 g Mehl", "group": "Teig"}, {"raw_text": "2 EL Butter, weich", "group": "Zwiebeln"}],
        steps=["Teig rühren", "Spätzle schaben"], note="Mit Röstzwiebeln", source_url="https://x.de/k",
    )  # fmt: skip
    j = api.get(f"/export/{r['id']}", params={"format": "jsonld"})
    assert j.status_code == 200 and j.headers["content-type"].startswith("application/ld+json")
    assert (
        "attachment" in j.headers["content-disposition"]
        and "kasespatzle.jsonld" in j.headers["content-disposition"]
    )
    d = j.json()
    assert d["@type"] == "Recipe" and d["name"] == "Käsespätzle" and d["totalTime"] == "PT30M"
    assert d["recipeIngredient"] == ["400 g Mehl", "2 EL Butter, weich"]
    assert d["recipeInstructions"] == [
        {"@type": "HowToStep", "text": t} for t in ("Teig rühren", "Spätzle schaben")
    ]
    assert d["keywords"] == "Pasta, Käse" and d["isBasedOn"] == "https://x.de/k" and d["recipeYield"] == "4"
    md = api.get(f"/export/{r['id']}", params={"format": "md"})
    assert md.headers["content-type"].startswith("text/markdown")
    for part in (
        "# Käsespätzle",
        "### Teig",
        "- 400 g Mehl",
        "- 2 EL Butter, weich",
        "1. Teig rühren",
        "Tags: Pasta, Käse",
    ):
        assert part in md.text
    assert api.get(f"/export/{r['id']}").json()["name"] == "Käsespätzle"  # jsonld is the default
    assert api.get(f"/export/{r['id']}", params={"format": "pdf"}).status_code == 422


def test_export_all_zip(api):
    a = new(api, title="Eins")
    b = new(api, title="Zwei")
    img = upload(api, a["id"], png()).json()
    r = api.get("/export/all")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    z = zipfile.ZipFile(io.BytesIO(r.content))
    manifest = json.loads(z.read("manifest.json"))
    assert manifest["stovie_export_version"] == 1
    assert {e["id"] for e in manifest["recipes"]} == {a["id"], b["id"]}
    entry = next(e for e in manifest["recipes"] if e["id"] == a["id"])
    assert len(entry["images"]) == 1 and Image.open(io.BytesIO(z.read(entry["images"][0]))).format == "WEBP"
    doc = json.loads(z.read(entry["file"]))
    assert doc["@type"] == "Recipe" and doc["image"] == [f"../{entry['images'][0]}"]
    assert img["id"]  # uploaded image belongs to the recipe


@pytest.mark.slow
def test_search_stays_fast_with_500_recipes(world, api):
    from uuid import UUID

    from stovie.modules.recipes.application.dto import IngredientInput, RecipeDraft
    from stovie.modules.recipes.application.use_cases import RecipeService

    svc = world[0].container.get(RecipeService)
    me = UUID(api.get("/me").json()["id"])
    for n in range(500):
        svc.create(
            RecipeDraft(
                title=f"Rezept {n} {'Suppe' if n % 7 == 0 else 'Salat'}",
                tags=["alltag", f"t{n % 10}"],
                prep_min=n % 60,
                ingredients=[
                    IngredientInput(raw_text=f"{n} g Zutat{n % 13}"),
                    IngredientInput(raw_text="Salz"),
                ],
                steps=[f"Schritt {n} Zwiebeln schneiden"],
            ),
            me,
        )
    for params in (
        {"q": "suppe"},
        {"q": "zutat5", "sort": "title_asc"},
        {"q": "zwiebeln", "tags": "t3", "max_time": 40},
        {},
    ):
        t = time.perf_counter()
        r = listing(api, limit=50, **params)
        assert time.perf_counter() - t < 0.2, params
        assert r["items"]


def test_restore_reindexes_search_with_restored_title(api):
    rid = new(api, title="Gulasch")["id"]
    v1 = api.get(f"/recipes/{rid}/versions").json()["items"][0]["id"]
    api.patch(f"/recipes/{rid}", {"title": "Risotto", "tags": ["Reis"]})
    assert api.post(f"/recipes/{rid}/versions/{v1}/restore").status_code == 200
    found = lambda q: [i["id"] for i in listing(api, q=q)["items"]]  # noqa: E731
    assert found("Gulasch") == [rid] and found("Risotto") == []


def test_step_images(api):
    rid = new(api, steps=["Anbraten", "Schmoren"])["id"]
    other = new(api)["id"]

    def step_upload(recipe_id):
        r = api.post(f"/recipes/{recipe_id}/step-images", files={"file": ("s.png", png(), "image/png")})
        assert r.status_code == 201, r.text
        return r.json()["id"]

    img = step_upload(rid)
    patch = lambda body: api.patch(f"/recipes/{rid}", body)  # noqa: E731
    foreign = patch({"step_images": [step_upload(other), None]})
    assert foreign.status_code == 422 and foreign.json()["code"] == "invalid_step_images"
    assert patch({"step_images": [img]}).status_code == 422  # wrong length

    r = patch({"steps": ["Anbraten", " ", "Schmoren"], "step_images": [None, None, img]}).json()
    assert r["steps"] == ["Anbraten", "Schmoren"]
    assert r["step_images"][0] is None and r["step_images"][1]["id"] == img
    assert r["images"] == [] and listing(api)["items"][-1]["cover_image_url"] is None
    assert api.get(f"/media/{img}").status_code == 200
    with_image = r["version_id"]
    assert patch({"title": "Neu"}).json()["step_images"][1]["id"] == img  # untouched steps keep it

    copy = api.post(f"/recipes/{rid}/duplicate").json()
    copied = copy["step_images"][1]
    assert copied["id"] != img and api.get(f"/media/{copied['id']}").status_code == 200

    z = zipfile.ZipFile(io.BytesIO(api.get("/export/all").content))
    assert any(n.endswith("step-2.webp") for n in z.namelist())

    assert patch({"steps": ["Alles neu"]}).json()["step_images"] == [None]
    restored = api.post(f"/recipes/{rid}/versions/{with_image}/restore").json()
    assert restored["step_images"][1]["id"] == img


def test_step_ingredients_follow_steps_and_ingredients(api):
    lines = [{"raw_text": "200 g Mehl", "group": "Vorteig"}, {"raw_text": "2 Eier", "group": "Teig"}]
    pick = {"lines": [1], "groups": ["Vorteig"]}
    r = api.post(
        "/recipes",
        json={
            "title": "T",
            "ingredients": lines,
            "steps": ["a", " ", "b"],
            "step_ingredients": [None, pick, pick],
        },
    ).json()
    assert r["step_ingredients"] == [None, pick]  # the empty step took its slot with it
    url = f"/recipes/{r['id']}"
    assert api.patch(url, json={"description": "x"}).json()["step_ingredients"] == [None, pick]
    copy = api.post(f"{url}/duplicate").json()
    assert api.get(f"/recipes/{copy['id']}").json()["step_ingredients"] == [None, pick]
    # positions would point elsewhere: back to automatic unless sent again
    assert api.patch(url, json={"ingredients": lines[::-1]}).json()["step_ingredients"] == [None, None]
    for bad in ([{"lines": [5]}, None], [{"groups": ["Nein"]}, None], [None]):
        assert api.patch(url, json={"step_ingredients": bad}).status_code == 422
    empty = api.patch(url, json={"step_ingredients": [{"lines": [], "groups": []}, None]})
    assert empty.json()["step_ingredients"] == [None, None]
