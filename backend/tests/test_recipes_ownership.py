# ruff: noqa: F811  (fixtures imported from test_recipes_http)
"""Ownership and visibility (ADR-0017): Anna is the admin, Bob a plain member."""

import io
import json
import zipfile

import pytest
from sqlalchemy import text

from test_identity_http import PW, Api, invite_link, register
from test_recipes_http import api, listing, new, png, upload, world  # noqa: F401  (fixtures)

ZERO = "00000000-0000-0000-0000-000000000000"


@pytest.fixture
def bob(world, api):
    b = Api(world[1])
    assert register(b, "bob@example.com", invite_link(api)).status_code == 202
    assert b.login("bob@example.com", PW).status_code == 200
    return b


def put(c, path, body):
    return c.req("PUT", path, json=body)


def private_recipe(api, **kw):
    r = new(api, tags=["geheim"], title="Omas Torte", **kw)
    r["image"] = upload(api, r["id"], png()).json()
    return r


def test_default_private_shape_and_owner_fields(api, bob):
    r = new(api)
    assert (r["visibility"], r["is_owner"], r["created_by_name"]) == ("private", True, "Anna")
    assert new(api, visibility="public")["visibility"] == "public"
    assert api.post("/recipes", {"title": "x", "visibility": "world"}).status_code == 422
    item = listing(api)["items"][0]
    assert (item["visibility"], item["is_owner"], item["created_by_name"]) == ("public", True, "Anna")


def test_private_recipe_is_invisible_to_others(api, bob):
    r = private_recipe(api, note="meins")
    rid, img = r["id"], r["image"]["id"]
    share = api.post(f"/recipes/{rid}/shares", {"kind": "internal"}).json()
    assert listing(bob)["items"] == [] and listing(bob, q="Torte")["items"] == []
    assert listing(bob, tags="geheim")["items"] == [] and listing(bob, scope="mine")["items"] == []
    assert bob.get("/tags").json()["items"] == []
    for method, path, body in (
        ("get", f"/recipes/{rid}", None),
        ("patch", f"/recipes/{rid}", {"title": "x"}),
        ("delete", f"/recipes/{rid}", None),
        ("post", f"/recipes/{rid}/duplicate", None),
        ("get", f"/recipes/{rid}/versions", None),
        ("get", f"/recipes/{rid}/versions/{ZERO}", None),
        ("post", f"/recipes/{rid}/versions/{ZERO}/restore", None),
        ("post", f"/recipes/{rid}/images", None),
        ("delete", f"/recipes/{rid}/images/{img}", None),
        ("patch", f"/recipes/{rid}/images", {"order": [img]}),
        ("get", f"/media/{img}", None),
        ("get", f"/export/{rid}", None),
        ("get", f"/recipes/{rid}/shares", None),
        ("post", f"/recipes/{rid}/shares", {"kind": "public"}),
        ("patch", f"/recipes/{rid}/shares/{share['id']}", {"label": "x"}),
        ("delete", f"/recipes/{rid}/shares/{share['id']}", None),
        ("put", f"/recipes/{rid}/favorite", {"favorite": True}),
        ("put", f"/recipes/{rid}/visibility", {"visibility": "public"}),
    ):
        kw = {"json": body} if body is not None else {}
        got = bob.req(method.upper(), path, **kw)
        gone = api.req(method.upper(), path.replace(rid, ZERO).replace(img, ZERO), **kw)
        assert got.status_code == 404 == gone.status_code or (  # the upload has no body to validate
            method == "post" and path.endswith("/images") and got.status_code in (404, 422)
        ), (method, path, got.status_code)
        if got.status_code == 404:
            assert got.json()["code"] == "not_found"
    z = zipfile.ZipFile(io.BytesIO(bob.get("/export/all").content))
    assert json.loads(z.read("manifest.json"))["recipes"] == []
    assert api.get(f"/recipes/{rid}").json()["title"] == "Omas Torte"  # untouched
    assert api.get(f"/media/{img}").status_code == 200


def test_admin_has_no_rights_over_private_recipes(api, bob):
    rid = new(bob, title="Bobs Geheimnis")["id"]
    assert api.get("/me").json()["role"] == "admin"
    assert api.get(f"/recipes/{rid}").status_code == 404
    assert api.patch(f"/recipes/{rid}", {"title": "x"}).status_code == 404
    assert api.delete(f"/recipes/{rid}").status_code == 404
    assert listing(api)["items"] == []
    assert bob.get(f"/recipes/{rid}").status_code == 200
    # public: readable, still not writable
    assert put(bob, f"/recipes/{rid}/visibility", {"visibility": "public"}).status_code == 200
    assert api.get(f"/recipes/{rid}").status_code == 200
    r = api.delete(f"/recipes/{rid}")
    assert r.status_code == 403 and r.json()["code"] == "not_owner"


def test_public_recipe_is_read_only_for_others(api, bob):
    r = new(api, visibility="public", note="meins", tags=["offen"])
    rid = r["id"]
    img = upload(api, rid, png()).json()["id"]
    share = api.post(f"/recipes/{rid}/shares", {"kind": "internal"}).json()
    v1 = api.get(f"/recipes/{rid}/versions").json()["items"][0]["id"]

    got = bob.get(f"/recipes/{rid}", params={"servings": 8})
    assert got.status_code == 200
    d = got.json()
    assert (d["is_owner"], d["created_by_name"], d["visibility"]) == (False, "Anna", "public")
    assert d["note"] is None and d["scaled_ingredients"] is not None  # the note is the owner's
    assert [i["id"] for i in listing(bob)["items"]] == [rid] and listing(bob)["items"][0]["is_owner"] is False
    assert listing(bob, scope="mine")["items"] == [] and len(listing(bob, q="Gulasch")["items"]) == 1
    assert [t["name"] for t in bob.get("/tags").json()["items"]] == ["Offen"]
    assert bob.get(f"/media/{img}").status_code == 200
    assert bob.get(f"/export/{rid}").json()["x-stovie"].get("note") is None
    assert api.get(f"/export/{rid}").json()["x-stovie"]["note"] == "meins"
    assert (
        json.loads(zipfile.ZipFile(io.BytesIO(bob.get("/export/all").content)).read("manifest.json"))[
            "recipes"
        ]
        == []
    )  # export is the actor's OWN recipes only

    writes = (
        ("patch", f"/recipes/{rid}", {"title": "x"}),
        ("delete", f"/recipes/{rid}", None),
        ("post", f"/recipes/{rid}/versions/{v1}/restore", None),
        ("put", f"/recipes/{rid}/visibility", {"visibility": "private"}),
        ("get", f"/recipes/{rid}/versions", None),
        ("get", f"/recipes/{rid}/versions/{v1}", None),
        ("get", f"/recipes/{rid}/shares", None),
        ("post", f"/recipes/{rid}/shares", {"kind": "public"}),
        ("patch", f"/recipes/{rid}/shares/{share['id']}", {"label": "x"}),
        ("delete", f"/recipes/{rid}/shares/{share['id']}", None),
        ("delete", f"/recipes/{rid}/images/{img}", None),
        ("patch", f"/recipes/{rid}/images", {"order": [img]}),
    )
    for method, path, body in writes:
        kw = {"json": body} if body is not None else {}
        r = bob.req(method.upper(), path, **kw)
        assert r.status_code == 403 and r.json()["code"] == "not_owner", (method, path, r.text)
    up = upload(bob, rid, png())
    assert up.status_code == 403 and up.json()["code"] == "not_owner"
    assert (
        api.get(f"/recipes/{rid}").json()["title"] == "Gulasch"
        and len(api.get(f"/recipes/{rid}").json()["images"]) == 1
    )


def test_readers_keep_their_own_favourite_and_last_viewed(api, bob):
    rid = new(api, visibility="public")["id"]
    assert put(bob, f"/recipes/{rid}/favorite", {"favorite": True}).status_code == 200
    assert [i["id"] for i in listing(bob, favorite="true")["items"]] == [rid]
    assert listing(api, favorite="true")["items"] == []  # Anna's flag is hers
    assert api.get(f"/recipes/{rid}").json()["is_favorite"] is False
    assert bob.get(f"/recipes/{rid}").json()["is_favorite"] is True
    assert bob.get(f"/recipes/{rid}").json()["last_viewed_at"]
    assert [i["id"] for i in listing(bob, sort="viewed_desc")["items"]] == [rid]


def test_scope_mine_and_all(api, bob):
    mine, theirs, hidden = (
        new(bob, title="B1")["id"],
        new(api, title="A1", visibility="public")["id"],
        new(api, title="A2")["id"],
    )
    assert {i["id"] for i in listing(bob)["items"]} == {mine, theirs}
    assert {i["id"] for i in listing(bob, scope="all")["items"]} == {mine, theirs}
    assert [i["id"] for i in listing(bob, scope="mine")["items"]] == [mine]
    assert {i["id"] for i in listing(api)["items"]} == {theirs, hidden}
    assert api.get("/recipes", params={"scope": "everything"}).status_code == 422
    new(bob, title="Tagged", tags=["x"], visibility="public")
    new(bob, title="Hidden tag", tags=["y"])
    assert [t["name"] for t in api.get("/tags").json()["items"]] == ["X"]


def test_duplicate_of_a_public_recipe_is_private_and_mine(api, bob):
    rid = new(api, visibility="public", note="meins")["id"]
    d = bob.post(f"/recipes/{rid}/duplicate")
    assert d.status_code == 201
    body = d.json()
    assert (body["visibility"], body["is_owner"], body["created_by_name"], body["note"]) == (
        "private", True, "Neu", None,
    )  # fmt: skip
    assert body["id"] != rid and api.get(f"/recipes/{body['id']}").status_code == 404
    assert [i["id"] for i in listing(bob, scope="mine")["items"]] == [body["id"]]


def test_visibility_endpoint_creates_no_version(api, bob):
    r = new(api)
    rid = r["id"]
    p = put(api, f"/recipes/{rid}/visibility", {"visibility": "public"})
    assert p.status_code == 200
    body = p.json()
    assert body["visibility"] == "public" and body["version_no"] == 1 and body["is_owner"] is True
    assert set(body) == set(api.get(f"/recipes/{rid}").json())  # same shape as the detail
    assert len(api.get(f"/recipes/{rid}/versions").json()["items"]) == 1
    assert bob.get(f"/recipes/{rid}").status_code == 200
    assert put(api, f"/recipes/{rid}/visibility", {"visibility": "private"}).json()["visibility"] == "private"
    assert bob.get(f"/recipes/{rid}").status_code == 404
    for bad in ({}, {"visibility": "x"}, {"visibility": "public", "extra": 1}):
        assert put(api, f"/recipes/{rid}/visibility", bad).status_code == 422
    assert api.patch(f"/recipes/{rid}", {"visibility": "public"}).status_code == 422  # not an update field


def test_internal_link_opens_a_private_recipe_for_any_member(api, bob, world):
    r = private_recipe(api, note="meins")
    rid = r["id"]
    api.post(f"/recipes/{rid}/shares", {"kind": "internal", "slug": "torte"})
    api.post(f"/recipes/{rid}/shares", {"kind": "public", "slug": "torte-oeffentlich"})
    assert bob.get(f"/recipes/{rid}").status_code == 404  # the recipe stays private
    d = bob.get("/shares/torte")
    assert d.status_code == 200 and d.json()["recipe"]["title"] == "Omas Torte"
    assert d.json()["recipe"]["note"] is None and d.json()["recipe"]["id"] == rid
    assert api.get("/shares/torte").json()["recipe"]["note"] == "meins"  # the owner sees their own note
    assert bob.get(f"/shares/torte/media/{r['image']['id']}").status_code == 200
    assert Api(world[1]).get("/shares/torte").status_code == 401
    assert Api(world[1]).get("/shares/torte-oeffentlich").status_code == 200


def test_ownership_migration_keeps_data(tmp_path):
    from alembic import command

    from stovie.platform.persistence.alembic_setup import make_alembic_config
    from stovie.platform.persistence.engine import create_sqlite_engine

    engine = create_sqlite_engine(tmp_path / "m.db")
    cfg = make_alembic_config(engine)
    command.upgrade(cfg, "478c79b3e099")
    rid, v1, v2, uid, other = "1" * 32, "2" * 32, "3" * 32, "4" * 32, "5" * 32
    with engine.begin() as c:
        c.execute(
            text(
                "INSERT INTO recipes (id, title, title_key, tags, origin, is_favorite, current_version_id, "
                "created_at, last_viewed_at) VALUES (:rid, 'G', 'g', '[]', 'manual', 1, :v2, '2026-01-01', "
                "'2026-02-02')"
            ),
            {"rid": rid, "v2": v2},
        )
        for n, vid, by in ((1, v1, uid), (2, v2, other)):
            c.execute(
                text(
                    "INSERT INTO recipe_versions (id, recipe_id, version_no, steps, created_by, created_at) "
                    "VALUES (:vid, :rid, :n, '[]', :by, '2026-01-01')"
                ),
                {"vid": vid, "rid": rid, "n": n, "by": by},
            )
        c.execute(
            text(
                "INSERT INTO recipe_shares (id, recipe_id, slug, kind, permission, created_by, created_at) "
                "VALUES ('6', :rid, 'abc', 'public', 'edit', :uid, '2026-01-01')"
            ),
            {"rid": rid, "uid": uid},
        )
    command.upgrade(cfg, "head")
    with engine.connect() as c:
        assert c.execute(text("SELECT created_by, visibility FROM recipes")).all() == [(uid, "private")]
        assert c.execute(
            text("SELECT user_id, is_favorite, last_viewed_at FROM recipe_user_state")
        ).all() == [(uid, 1, "2026-02-02")]
        assert c.execute(text("SELECT count(*) FROM recipe_versions")).scalar() == 2  # no cascade
        assert c.execute(text("SELECT slug FROM recipe_shares")).all() == [("abc",)]
    command.downgrade(cfg, "478c79b3e099")
    command.upgrade(cfg, "head")
