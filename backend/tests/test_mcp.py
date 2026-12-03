"""MCP endpoint end to end: token management over REST, tools over /mcp, permissions enforced."""

import json

import pytest
from fastapi.testclient import TestClient

from stovie.bootstrap.api_main import create_api_app
from stovie.bootstrap.settings import Settings
from stovie.platform.persistence.alembic_setup import upgrade_to_head
from test_identity_http import PW, Api, invite_link

ALL = ["mcp:read", "mcp:create", "mcp:update", "mcp:delete", "mcp:share", "mcp:import"]


@pytest.fixture
def app(tmp_path):
    s = Settings(
        app_secret_key="x" * 32, data_dir=tmp_path / "data", frontend_dir=None, app_base_url="http://testserver",
        app_env="dev",
    )  # fmt: skip
    app = create_api_app(s)
    upgrade_to_head(app.state.container.get(__import__("sqlalchemy").Engine))
    return app


@pytest.fixture
def admin(app):
    a = Api(app)
    a.post("/auth/setup", {"email": "admin@example.com", "password": PW, "display_name": "Admin"})
    assert a.login().status_code == 200
    return a


def make_token(api, scopes, **kw):
    r = api.post("/me/tokens", {"name": "test", "scopes": scopes, **kw})
    assert r.status_code == 201, r.text
    return r.json()


def rpc(app, token, method, params=None):
    headers = {"Accept": "application/json, text/event-stream"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    return TestClient(app).post("/mcp", json=body, headers=headers)


def names(app, token):
    return {t["name"] for t in rpc(app, token, "tools/list").json()["result"]["tools"]}


def call(app, token, tool, **args):
    result = rpc(app, token, "tools/call", {"name": tool, "arguments": args}).json()["result"]
    text = result["content"][0]["text"]
    return (False, text) if result.get("isError") else (True, json.loads(text))


def test_needs_a_valid_token(app, admin):
    assert rpc(app, None, "tools/list").status_code == 401
    assert rpc(app, "stv_nope", "tools/list").status_code == 401
    token = make_token(admin, ["mcp:read"])
    assert rpc(app, token["token"], "initialize", {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"},
    }).status_code == 200  # fmt: skip
    # the token is useless on the REST API
    assert (
        TestClient(app)
        .get("/api/v1/recipes", headers={"Authorization": f"Bearer {token['token']}"})
        .status_code
        == 401
    )
    assert "token" not in admin.get("/me/tokens").json()["items"][0]
    assert admin.delete(f"/me/tokens/{token['id']}").status_code == 204
    assert rpc(app, token["token"], "tools/list").status_code == 401


def test_scopes_filter_and_enforce(app, admin):
    token = make_token(admin, ["mcp:read"])
    raw = token["token"]
    assert names(app, raw) == {"search_recipes", "get_recipe", "list_tags", "set_favorite"}
    ok, text = call(app, raw, "create_recipe", title="Nope")
    assert not ok and "nicht erlaubt" in text
    assert call(app, raw, "search_recipes")[1]["items"] == []
    # editing the token takes effect without a new one
    assert admin.patch(f"/me/tokens/{token['id']}", {"scopes": ALL}).status_code == 200
    assert len(names(app, raw)) == 12


def test_recipe_lifecycle_and_audit(app, admin):
    raw = make_token(admin, ALL)["token"]
    ok, recipe = call(
        app, raw, "create_recipe", title="Brot", servings=2, ingredients=[{"text": "200 g Mehl"}]
    )
    assert ok and recipe["visibility"] == "private"
    rid = recipe["id"]
    ok, got = call(app, raw, "get_recipe", recipe_id=rid, servings=4)
    assert ok and "400" in got["scaled_ingredients"][0]["text"]
    ok, changed = call(app, raw, "update_recipe", recipe_id=rid, title="Gutes Brot", tags=None)
    assert ok and changed["version_no"] == 2 and changed["ingredients"] == recipe["ingredients"]
    assert call(app, raw, "set_visibility", recipe_id=rid, visibility="public")[0]
    ok, share = call(app, raw, "create_share_link", recipe_id=rid, kind="public")
    assert ok and call(app, raw, "revoke_share_link", recipe_id=rid, share_id=share["id"])[0]
    assert call(app, raw, "search_recipes", query="Brot")[1]["items"][0]["id"] == rid
    assert call(app, raw, "delete_recipe", recipe_id=rid)[0]
    assert not call(app, raw, "get_recipe", recipe_id=rid)[0]
    assert not call(app, raw, "get_recipe", recipe_id="kein-uuid")[0]
    tools = [
        e["details"]["tool"] for e in admin.get("/admin/audit").json()["items"] if e["type"] == "mcp_write"
    ]
    assert "delete_recipe" in tools and "get_recipe" not in tools


def test_ceiling_reset_and_deactivation(app, admin):
    member = Api(app)
    invite = invite_link(admin)
    member.post(
        "/auth/register",
        {"email": "m@example.com", "password": PW, "display_name": "M", "invite_token": invite},
    )
    assert member.login("m@example.com").status_code == 200
    uid = member.get("/me").json()["id"]
    token = make_token(member, ["mcp:read", "mcp:delete"], expires_in_days=None)
    raw = token["token"]
    assert token["expires_at"] is None

    # nobody touches another user's token, and members have no admin routes
    assert admin.delete(f"/me/tokens/{token['id']}").status_code == 404
    assert member.req("PUT", f"/admin/users/{uid}/mcp", json={"scopes": ALL}).status_code == 404

    assert admin.req("PUT", f"/admin/users/{uid}/mcp", json={"scopes": ["mcp:read"]}).status_code == 200
    assert "delete_recipe" not in names(app, raw)
    assert member.get("/me/tokens").json()["allowed_scopes"] == ["mcp:read"]
    admin.req("PUT", f"/admin/users/{uid}/mcp", json={"scopes": []})
    assert rpc(app, raw, "tools/list").status_code == 401
    admin.req("PUT", f"/admin/users/{uid}/mcp", json={"scopes": ALL})
    assert rpc(app, raw, "tools/list").status_code == 200

    link = admin.post(f"/admin/users/{uid}/reset-link").json()["link"].split("token=")[1]
    assert member.post("/auth/reset", {"reset_token": link, "new_password": PW + "!"}).status_code == 204
    assert rpc(app, raw, "tools/list").status_code == 401

    assert member.login("m@example.com", PW + "!").status_code == 200
    raw = make_token(member, ["mcp:read"])["token"]
    admin.patch(f"/admin/users/{uid}", {"is_active": False})
    admin.patch(f"/admin/users/{uid}", {"is_active": True})
    assert rpc(app, raw, "tools/list").status_code == 401
