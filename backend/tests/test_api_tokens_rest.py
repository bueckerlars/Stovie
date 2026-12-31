"""Personal API tokens on the REST API (ADR-0024): only routes that name a scope take them."""

import re
from datetime import UTC, datetime, timedelta
from uuid import UUID

import sqlalchemy as sa
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient

import test_importing_http
import test_mcp
from stovie.modules.identity.adapters.outbound.persistence import ApiTokenRow
from test_importing_http import ai, until
from test_mcp import ALL, make_token, rpc

env, app, admin = test_importing_http.env, test_mcp.app, test_mcp.admin  # fixtures

IMPORTS = "/api/v1/imports"


def bearer(raw):
    return {"Authorization": f"Bearer {raw}"}


def submit(app, raw, **data):
    return TestClient(app).post(IMPORTS, data=data, headers=bearer(raw))


def test_bearer_is_refused_on_every_route_but_the_import(app, admin):
    raw = make_token(admin, [*ALL, "imports:create"])["token"]
    # a logged-in browser that also sends the token: the session must not rescue the request
    headers = bearer(raw) | {"Origin": "http://testserver", "X-CSRF-Token": admin.c.cookies["csrf"]}
    checked = 0
    for route in iter_route_contexts(app.routes):
        if not (route.path or "").startswith("/api/v1") or route.path == "/api/v1/openapi.json":
            continue  # the schema is a static public document
        path = re.sub(r"\{[^}]+\}", "0190b8a0-0000-7000-8000-000000000000", route.path)
        for method in route.methods or ():
            if (method, route.path) == ("POST", IMPORTS):
                continue
            assert admin.c.request(method, path, headers=headers).status_code == 401, (method, path)
            checked += 1
    assert checked > 50, checked
    assert admin.get("/me").status_code == 200  # the session alone still works
    assert submit(app, raw, url="https://koch.example/r/1").status_code == 202  # the one opted-in route


def test_scopes_do_not_cross(app, admin):
    mcp = make_token(admin, ALL)["token"]
    imports = make_token(admin, ["imports:create"])["token"]
    assert submit(app, mcp, url="https://koch.example/r/1").status_code == 401
    assert rpc(app, imports, "tools/list").status_code == 401
    assert rpc(app, mcp, "tools/list").status_code == 200


def test_ceiling_covers_only_mcp_scopes(app, admin):
    uid = admin.get("/me").json()["id"]
    raw = make_token(admin, ["imports:create", "mcp:read"])["token"]
    r = admin.req("PUT", f"/admin/users/{uid}/mcp", json={"scopes": ["imports:create", "mcp:read"]})
    assert r.json()["scopes"] == ["mcp:read"]
    admin.req("PUT", f"/admin/users/{uid}/mcp", json={"scopes": []})
    assert rpc(app, raw, "tools/list").status_code == 401
    assert submit(app, raw, url="https://koch.example/r/1").status_code == 202


def test_token_import_lands_in_the_owners_open_imports(env):
    a, _ = env
    raw = make_token(a, ["imports:create"], expires_in_days=365)["token"]
    # no CSRF header and no Origin: a bearer request needs neither
    r = submit(a.c.app, raw, url="https://koch.example/r/1")
    assert r.status_code == 202, r.text
    assert until(a, r.json()["id"], "review")["draft"]["title"] == "Spaghetti Bolognese"
    assert [j["id"] for j in a.get("/imports").json()] == [r.json()["id"]]
    # cookies are ignored once a token is sent
    r = a.c.post(IMPORTS, data={"url": "https://koch.example/r/1"}, headers=bearer("stv_nope"))
    assert r.status_code == 401


def test_bad_tokens_are_refused(env):
    a, _ = env
    for raw in ("", "stv_nope", make_token(a, ["mcp:import"])["token"]):
        assert submit(a.c.app, raw, url="https://koch.example/r/1").status_code == 401
    revoked = make_token(a, ["imports:create"])
    assert a.delete(f"/me/tokens/{revoked['id']}").status_code == 204
    assert submit(a.c.app, revoked["token"], url="https://koch.example/r/1").status_code == 401
    expired = make_token(a, ["imports:create"], expires_in_days=30)
    engine = a.c.app.state.container.get(sa.Engine)
    with engine.begin() as conn:
        assert (
            conn.execute(
                sa.update(ApiTokenRow)
                .where(ApiTokenRow.id == UUID(expired["id"]))
                .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
            ).rowcount
            == 1
        )
    assert submit(a.c.app, expired["token"], url="https://koch.example/r/1").status_code == 401
    assert a.get("/imports").json() == []


def test_cookie_requests_still_need_csrf(env):
    a, _ = env
    r = a.c.post(IMPORTS, data={"url": "https://koch.example/r/1"}, headers={"Origin": "http://testserver"})
    assert r.status_code == 403


def test_token_imports_are_rate_limited(env):
    a, _ = env
    ai(env)
    raw = make_token(a, ["imports:create"])["token"]
    for _ in range(20):
        assert submit(a.c.app, raw, text="Pfannkuchen").status_code == 202
    assert submit(a.c.app, raw, text="Pfannkuchen").status_code == 429
