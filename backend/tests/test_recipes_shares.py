# ruff: noqa: F811  (fixtures imported from test_recipes_http)
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from stovie.modules.recipes.adapters.inbound import shares_http
from stovie.platform.kernel.errors import RateLimitedError
from stovie.platform.kernel.ids import uuid7
from test_identity_http import Api
from test_recipes_http import api, make_app, new, png, upload, world  # noqa: F401  (fixtures)

FUTURE = (datetime.now(UTC) + timedelta(days=3)).isoformat()


def share(api, rid, **kw):
    r = api.post(f"/recipes/{rid}/shares", {"kind": "public", **kw})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def guest(world):
    return Api(world[1])


def expire(world, share_id):
    with world[0].engine.begin() as c:
        c.execute(
            text("UPDATE recipe_shares SET expires_at = :t WHERE id = :i"),
            {"t": datetime(2020, 1, 1), "i": share_id.replace("-", "")},
        )


def test_capability(api):
    assert api.get("/system/capabilities").json()["capabilities"]["recipes.share"] is True


@pytest.mark.parametrize("slug", ["ab", "-abc", "abc-", "Abc", "a_b_c", "a b c", "ä" * 3, "a" * 65])
def test_slug_invalid(api, slug):
    rid = new(api)["id"]
    r = api.post(f"/recipes/{rid}/shares", {"kind": "public", "slug": slug})
    assert r.status_code == 422 and r.json()["code"] == "slug_invalid"


@pytest.mark.parametrize("slug", ["api", "admin", "login", "media", "_app", "static"])
def test_slug_reserved(api, slug):
    rid = new(api)["id"]
    r = api.post(f"/recipes/{rid}/shares", {"kind": "public", "slug": slug})
    # `_app` is not a valid pattern at all, so it fails earlier; both are 422
    assert r.status_code == 422 and r.json()["code"] in ("slug_reserved", "slug_invalid")
    if slug != "_app":
        assert r.json()["code"] == "slug_reserved"


def test_create_random_and_custom_slug(api):
    rid = new(api)["id"]
    a = share(api, rid)
    assert len(a["slug"]) >= 20 and a["url"] == f"http://testserver/s/{a['slug']}"
    assert a["created_by_name"] == "Anna" and a["revoked_at"] is None and a["recipe_id"] == rid
    b = share(api, rid, slug="mein-gulasch", label="  Oma ")
    assert b["slug"] == "mein-gulasch" and b["label"] == "Oma"
    assert share(api, rid, slug="abc")["slug"] == "abc"  # 3 chars is the minimum


def test_slug_taken_and_never_reused(api):
    rid, other = new(api)["id"], new(api, title="Suppe")["id"]
    s = share(api, rid, slug="gulasch")
    r = api.post(f"/recipes/{other}/shares", {"kind": "public", "slug": "gulasch"})
    assert r.status_code == 409 and r.json()["code"] == "slug_taken"
    assert api.delete(f"/recipes/{rid}/shares/{s['id']}").status_code == 204
    r = api.post(f"/recipes/{other}/shares", {"kind": "public", "slug": "gulasch"})
    assert r.status_code == 409 and r.json()["code"] == "slug_taken"  # revoked slugs stay taken


def test_slug_race_is_409(api, monkeypatch):
    from stovie.modules.recipes.adapters.outbound.persistence import SqlShareRepository

    rid = new(api)["id"]
    share(api, rid, slug="rennen")
    monkeypatch.setattr(SqlShareRepository, "by_slug", lambda self, slug: None)  # the pre-check lost the race
    r = api.post(f"/recipes/{rid}/shares", {"kind": "public", "slug": "rennen"})
    assert r.status_code == 409 and r.json()["code"] == "slug_taken"


def test_create_validation(api):
    rid = new(api)["id"]
    path = f"/recipes/{rid}/shares"
    past = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    r = api.post(path, {"kind": "public", "expires_at": past})
    assert r.status_code == 422 and r.json()["code"] == "expires_in_past"
    assert api.post(path, {"kind": "public", "label": "x" * 81}).status_code == 422
    assert api.post(path, {"kind": "world"}).status_code == 422
    assert api.post(path, {"kind": "public", "extra": 1}).status_code == 422
    missing = "00000000-0000-0000-0000-000000000000"
    assert api.post(f"/recipes/{missing}/shares", {"kind": "public"}).status_code == 404
    assert api.get(f"/recipes/{missing}/shares").status_code == 404


def test_list_patch_revoke(api):
    rid = new(api)["id"]
    first = share(api, rid, slug="erster")
    second = share(api, rid, kind="internal")
    items = api.get(f"/recipes/{rid}/shares").json()["items"]
    assert [i["id"] for i in items] == [second["id"], first["id"]]  # newest first

    r = api.patch(f"/recipes/{rid}/shares/{first['id']}", {"label": "Fest", "expires_at": FUTURE})
    assert r.status_code == 200
    body = r.json()
    assert (body["label"], body["slug"], body["kind"]) == ("Fest", "erster", "public")
    assert "permission" not in body  # links are view-only (ADR-0017)
    assert body["expires_at"] is not None
    cleared = api.patch(f"/recipes/{rid}/shares/{first['id']}", {"label": None, "expires_at": None}).json()
    assert cleared["label"] is None and cleared["expires_at"] is None
    # slug and kind are immutable
    assert api.patch(f"/recipes/{rid}/shares/{first['id']}", {"permission": "edit"}).status_code == 422
    assert api.post(f"/recipes/{rid}/shares", {"kind": "public", "permission": "view"}).status_code == 422
    assert api.patch(f"/recipes/{rid}/shares/{first['id']}", {"slug": "neu"}).status_code == 422
    assert api.patch(f"/recipes/{rid}/shares/{first['id']}", {"kind": "internal"}).status_code == 422
    past = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    r = api.patch(f"/recipes/{rid}/shares/{first['id']}", {"expires_at": past})
    assert r.status_code == 422 and r.json()["code"] == "expires_in_past"

    assert api.delete(f"/recipes/{rid}/shares/{first['id']}").status_code == 204
    assert api.delete(f"/recipes/{rid}/shares/{first['id']}").status_code == 204  # idempotent
    items = {i["id"]: i for i in api.get(f"/recipes/{rid}/shares").json()["items"]}
    assert items[first["id"]]["revoked_at"] is not None and items[second["id"]]["revoked_at"] is None
    assert api.patch(f"/recipes/{rid}/shares/{first['id']}", {"label": "x"}).status_code == 404
    other = new(api, title="Suppe")["id"]  # a share belongs to its recipe only
    assert api.patch(f"/recipes/{other}/shares/{second['id']}", {"label": "x"}).status_code == 404
    assert api.delete(f"/recipes/{other}/shares/{second['id']}").status_code == 404
    assert api.delete(f"/recipes/{rid}/shares/{uuid7()}").status_code == 404


def test_management_needs_login_and_csrf(api, guest):
    rid = new(api)["id"]
    s = share(api, rid)
    for method, path, body in (
        ("get", f"/recipes/{rid}/shares", None),
        ("post", f"/recipes/{rid}/shares", {"kind": "public"}),
        ("patch", f"/recipes/{rid}/shares/{s['id']}", {"label": "x"}),
        ("delete", f"/recipes/{rid}/shares/{s['id']}", None),
    ):
        kw = {"json": body} if body else {}
        assert getattr(guest, method)(path, **kw).status_code == 401
        if method != "get":  # safe methods are not CSRF-checked
            assert getattr(api, method)(path, csrf=False, **kw).status_code == 403
            assert getattr(api, method)(path, origin=False, **kw).status_code == 403


def test_public_view_anonymous(api, guest):
    rid = new(api, note="Eigene Notiz", description="lecker", tags=["Fleisch"], source_text="Oma")["id"]
    s = share(api, rid, slug="gulasch")
    r = guest.get("/shares/gulasch")
    assert r.status_code == 200
    d = r.json()
    assert set(d) == {"kind", "logged_in", "recipe"}
    assert (d["kind"], d["logged_in"]) == ("public", False)
    rec = d["recipe"]
    assert rec["id"] is None and rec["note"] is None  # the owner's note
    assert rec["title"] == "Gulasch" and rec["description"] == "lecker" and rec["tags"] == ["Fleisch"]
    assert rec["scaled_ingredients"] is None and rec["ingredients"][0]["name"] == "Rindfleisch"
    assert set(rec) == {
        "id", "title", "description", "servings", "prep_min", "cook_min", "ingredients", "scaled_ingredients",
        "steps", "step_images", "step_ingredients", "tags", "source_url", "source_text", "note", "images",
    }  # fmt: skip
    # logged in: the same link shows id and note
    d = api.get("/shares/gulasch").json()
    assert d["logged_in"] is True and d["recipe"]["id"] == rid and d["recipe"]["note"] == "Eigene Notiz"
    # servings scaling
    sc = guest.get("/shares/gulasch", params={"servings": 8}).json()["recipe"]["scaled_ingredients"]
    assert (sc[0]["quantity"], sc[0]["unit"]) == ("1", "kg")
    assert guest.get("/shares/gulasch", params={"servings": 0}).status_code == 422
    assert s["slug"] == "gulasch"


def test_share_view_does_not_mark_viewed(api, guest, world):
    rid = new(api)["id"]
    share(api, rid, slug="gulasch")
    guest.get("/shares/gulasch")
    api.get("/shares/gulasch")
    with world[0].engine.connect() as c:
        row = c.execute(
            text("SELECT count(*) FROM recipe_user_state WHERE recipe_id = :i"), {"i": rid.replace("-", "")}
        )
        assert row.scalar() == 0


def test_internal_needs_login(api, guest):
    rid = new(api, note="n")["id"]
    share(api, rid, slug="intern", kind="internal")
    r = guest.get("/shares/intern")
    assert r.status_code == 401 and r.json()["code"] == "login_required"
    d = api.get("/shares/intern").json()
    assert d["kind"] == "internal" and d["logged_in"] is True and d["recipe"]["id"] == rid


def test_unavailable_links_look_identical(api, guest, world):
    rid = new(api)["id"]
    revoked = share(api, rid, slug="weg")
    expired = share(api, rid, slug="alt", expires_at=FUTURE)
    gone = new(api, title="Weg")["id"]
    share(api, gone, slug="geloescht")
    api.delete(f"/recipes/{rid}/shares/{revoked['id']}")
    expire(world, expired["id"])
    assert api.delete(f"/recipes/{gone}").status_code == 204
    internal_gone = share(api, rid, slug="intern-weg", kind="internal")
    api.delete(f"/recipes/{rid}/shares/{internal_gone['id']}")

    bodies = set()
    for slug in ("weg", "alt", "geloescht", "gibt-es-nicht", "intern-weg"):
        for client in (guest, api):  # a login changes nothing
            r = client.get(f"/shares/{slug}")
            assert r.status_code == 404 and r.json()["code"] == "not_found", slug
            bodies.add(r.text)
    assert len(bodies) == 1


def test_media_only_for_the_shared_recipe(api, guest):
    rid, other = new(api)["id"], new(api, title="Suppe")["id"]
    img = upload(api, rid, png()).json()
    foreign = upload(api, other, png()).json()
    share(api, rid, slug="gulasch")
    internal = share(api, rid, slug="intern", kind="internal")

    d = guest.get("/shares/gulasch").json()["recipe"]
    assert d["images"] == [
        {"id": img["id"], "url": f"/api/v1/shares/gulasch/media/{img['id']}", "width": 40, "height": 30}
    ]
    ok = guest.get(f"/shares/gulasch/media/{img['id']}")
    assert ok.status_code == 200 and ok.headers["content-type"].startswith("image/") and ok.content
    assert guest.get(f"/shares/gulasch/media/{foreign['id']}").status_code == 404
    assert guest.get(f"/shares/nope/media/{img['id']}").status_code == 404
    assert guest.get(f"/shares/intern/media/{img['id']}").status_code == 401
    assert api.get(f"/shares/intern/media/{img['id']}").status_code == 200
    api.delete(f"/recipes/{rid}/shares/{internal['id']}")
    assert api.get(f"/shares/intern/media/{img['id']}").status_code == 404


def test_headers(api, guest):
    rid = new(api)["id"]
    upload(api, rid, png())
    share(api, rid, slug="gulasch")
    img = api.get(f"/recipes/{rid}").json()["images"][0]["id"]
    for path in (
        "/shares/gulasch",
        "/shares/nope",
        f"/shares/gulasch/media/{img}",
        "/shares/gulasch?servings=0",
    ):
        h = guest.get(path).headers
        assert h["x-robots-tag"] == "noindex, nofollow", path
        assert h["referrer-policy"] == "no-referrer", path
        assert h["cache-control"] == "private, no-store", path
        assert "default-src" in h["content-security-policy"]  # the platform headers stay


def test_guest_limiter_per_address():
    limiter = shares_http.GuestLimiter(limit=3, window=60)
    for _ in range(3):
        limiter.hit("1.2.3.4")
    with pytest.raises(RateLimitedError):
        limiter.hit("1.2.3.4")
    limiter.hit("5.6.7.8")  # other addresses are unaffected


def test_guest_rate_limit_http(tmp_path):
    _, app = make_app(tmp_path)
    a = Api(app)
    a.post(
        "/auth/setup", {"email": "a@example.com", "password": "correct horse battery", "display_name": "Anna"}
    )
    a.login("a@example.com")
    rid = new(a)["id"]
    share(a, rid, slug="gulasch")
    g = Api(app)
    codes = [g.get("/shares/gulasch").status_code for _ in range(shares_http.GUEST_LIMIT + 1)]
    assert codes[: shares_http.GUEST_LIMIT] == [200] * shares_http.GUEST_LIMIT and codes[-1] == 429
    assert g.get("/shares/gulasch").headers["x-robots-tag"] == "noindex, nofollow"
    assert all(a.get("/shares/gulasch").status_code == 200 for _ in range(5))  # members are not limited


def test_shared_step_image(api, guest):
    rid = new(api, steps=["Anbraten"])["id"]
    up = api.post(f"/recipes/{rid}/step-images", files={"file": ("s.png", png(), "image/png")}).json()
    slug = share(api, rid)["slug"]
    url = f"/shares/{slug}/media/{up['id']}"
    assert guest.get(url).status_code == 404  # uploaded but on no step
    assert api.patch(f"/recipes/{rid}", {"step_images": [up["id"]]}).status_code == 200
    assert guest.get(f"/shares/{slug}").json()["recipe"]["step_images"][0]["id"] == up["id"]
    assert guest.get(url).status_code == 200
