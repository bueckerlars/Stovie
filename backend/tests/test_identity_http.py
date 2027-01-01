import io
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from starlette.requests import Request

from stovie.bootstrap.container import build
from stovie.bootstrap.settings import Settings
from stovie.modules.identity.adapters.inbound.web import client_info, web_config
from stovie.modules.identity.module import IdentityModule
from stovie.platform.http.app import create_app
from stovie.platform.persistence.alembic_setup import upgrade_to_head

PW = "correct horse battery"
BASE = "/api/v1"


def make_app(tmp_path, **kw):
    s = Settings(
        app_secret_key="x" * 32, data_dir=tmp_path / "data", frontend_dir=None, app_base_url="http://testserver",
        app_env="dev", **kw,
    )  # fmt: skip
    w = build(s, [IdentityModule(bcrypt_cost=4)])
    upgrade_to_head(w.engine)
    app = create_app(container=w.container, routers=[r for m in w.modules for r in m.routers()], version="t")
    return app


class Api:
    """A browser: keeps cookies, sends Origin and the CSRF header like the SPA does."""

    def __init__(self, app, base_url="http://testserver", origin="http://testserver"):
        self.c = TestClient(app, base_url=base_url, raise_server_exceptions=False)
        self.origin = origin
        self.c.get(f"{BASE}/auth/status")  # hands out the csrf cookie

    def req(self, method, path, csrf=True, origin=True, **kw):
        headers = {}
        if origin:
            headers["Origin"] = self.origin
        if csrf:
            headers["X-CSRF-Token"] = self.c.cookies.get("csrf", "")
        return self.c.request(method, BASE + path, headers=headers, **kw)

    def get(self, path, **kw):
        return self.req("GET", path, **kw)

    def post(self, path, json=None, **kw):
        return self.req("POST", path, json=json, **kw)

    def patch(self, path, json=None, **kw):
        return self.req("PATCH", path, json=json, **kw)

    def delete(self, path, **kw):
        return self.req("DELETE", path, **kw)

    def login(self, email="admin@example.com", pw=PW, remember=False):
        return self.post("/auth/login", {"email": email, "password": pw, "remember_me": remember})


@pytest.fixture
def app(tmp_path):
    return make_app(tmp_path)


@pytest.fixture
def admin(app):
    a = Api(app)
    r = a.post("/auth/setup", {"email": "admin@example.com", "password": PW, "display_name": "Admin"})
    assert r.status_code == 201
    assert a.login().status_code == 200
    return a


def invite_link(admin, **body):
    r = admin.post("/admin/invites", body)
    assert r.status_code == 201, r.text
    return r.json()["link"].split("invite=")[1]


def register(api, email, token=None, pw=PW):
    body = {"email": email, "password": pw, "display_name": "Neu"}
    return api.post("/auth/register", {**body, "invite_token": token} if token else body)


def test_setup_flow_and_lock(app):
    a = Api(app)
    st = a.get("/auth/status").json()
    assert st["setup_required"] is True and st["user"] is None
    body = {"email": "Admin@Example.com", "password": PW, "display_name": "Admin"}
    assert a.post("/auth/setup", body).status_code == 201
    st = a.get("/auth/status").json()
    assert st["setup_required"] is False and st["registration_mode"] == "invite"
    again = a.post(
        "/auth/setup", {**body, "email": "evil@example.com"}
    )  # now a normal registration: invite only
    assert again.status_code == 422 and again.json()["code"] == "invite_required"
    assert a.login("evil@example.com").status_code == 401
    me = (a.login() and a.get("/me")).json()
    assert me["role"] == "admin" and me["email"] == "admin@example.com"


def test_setup_race_only_one_wins(app):
    clients = [Api(app) for _ in range(4)]

    def go(i, api):
        return api.post(
            "/auth/setup", {"email": f"u{i}@example.com", "password": PW, "display_name": "X"}
        ).status_code

    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(lambda t: go(*t), enumerate(clients)))
    assert sorted(codes) == [201, 422, 422, 422]
    assert clients[0].get("/auth/status").json()["setup_required"] is False


def test_password_over_72_bytes_rejected_with_clear_message(app):
    a = Api(app)
    r = a.post("/auth/setup", {"email": "a@example.com", "password": "ä" * 40, "display_name": "A"})
    assert (
        r.status_code == 422 and r.json()["code"] == "password_too_long" and "72 Byte" in r.json()["detail"]
    )
    r = a.post("/auth/setup", {"email": "a@example.com", "password": "kurz", "display_name": "A"})
    assert r.json()["code"] == "password_too_short"
    assert a.get("/auth/status").json()["setup_required"] is True


def test_csrf_and_origin_are_enforced(app, admin):
    assert (
        admin.post("/me/password", {"current_password": PW, "new_password": PW}, csrf=False).status_code
        == 403
    )
    r = admin.c.post(BASE + "/auth/logout", headers={"Origin": "http://testserver", "X-CSRF-Token": "forged"})
    assert r.status_code == 403
    assert admin.post("/auth/logout-all", origin=False).status_code == 403  # no Origin/Referer
    admin.origin = "http://evil.example"
    assert admin.post("/auth/logout-all").status_code == 403
    r = admin.c.post(
        BASE + "/auth/logout-all",
        headers={"Referer": "http://testserver/x", "X-CSRF-Token": admin.c.cookies["csrf"]},
    )
    assert r.status_code == 204  # Referer is enough when Origin is absent
    assert (
        admin.get("/me", csrf=False, origin=False).status_code == 401
    )  # GET needs no token (and we are out)


def test_login_cookies_dev_and_me(app):
    a = Api(app)
    a.post("/auth/setup", {"email": "admin@example.com", "password": PW, "display_name": "Admin"})
    r = a.login(remember=True)
    cookies = r.headers.get_list("set-cookie")
    assert {c.split("=")[0] for c in cookies} == {"session", "refresh", "csrf"}
    assert a.get("/me").status_code == 200
    assert a.post("/auth/logout").status_code == 204
    assert a.get("/me").status_code == 401


def test_prod_cookie_attributes(tmp_path):
    s = Settings(
        app_secret_key="x" * 32, data_dir=tmp_path / "d", frontend_dir=None, app_base_url="https://stovie.example",
        app_env="prod",
    )  # fmt: skip
    w = build(s, [IdentityModule(bcrypt_cost=4)])
    upgrade_to_head(w.engine)
    app = create_app(container=w.container, routers=[r for m in w.modules for r in m.routers()], version="t")
    a = Api(app, base_url="https://stovie.example", origin="https://stovie.example")
    a.post("/auth/setup", {"email": "admin@example.com", "password": PW, "display_name": "Admin"})
    by_name = {c.split("=")[0]: c.lower() for c in a.login(remember=True).headers.get_list("set-cookie")}
    assert set(by_name) == {"__Host-session", "__Host-refresh", "csrf"}
    sess, ref, csrf = by_name["__Host-session"], by_name["__Host-refresh"], by_name["csrf"]
    for c in (sess, ref, csrf):
        assert "secure" in c and "path=/" in c and "domain" not in c
    assert "httponly" in sess and "samesite=lax" in sess and "max-age=900" in sess
    assert "httponly" in ref and "samesite=strict" in ref and "max-age=2592000" in ref
    assert "httponly" not in csrf
    assert (
        "max-age" not in a.login(remember=False).headers.get_list("set-cookie")[1].lower()
    )  # browser-session cookie


def test_refresh_rotation_and_reuse_revokes_family(app, admin):
    admin.login(remember=True)
    old_refresh = admin.c.cookies["refresh"]
    assert admin.post("/auth/refresh").status_code == 204
    assert admin.c.cookies["refresh"] != old_refresh
    assert admin.get("/me").status_code == 200
    # an attacker replays the consumed refresh token
    thief = Api(app)
    thief.c.cookies.set("refresh", old_refresh)
    assert thief.post("/auth/refresh").status_code == 401
    # the whole family is gone, including the legitimate client's newest tokens
    assert admin.get("/me").status_code == 401
    assert admin.post("/auth/refresh").status_code == 401
    audit_types = {e["type"] for e in (admin.login() and admin.get("/admin/audit?limit=100")).json()["items"]}
    assert {"refresh_reuse", "login"} <= audit_types


def test_login_rate_limit(app, admin):
    other = Api(app)
    for _ in range(5):
        assert other.login(pw="wrong password!!").status_code == 401
    r = other.login()
    assert r.status_code == 429 and r.json()["code"] == "rate_limited"


def test_login_negative_payloads(app, admin):
    other = Api(app)
    for evil in ["' OR 1=1--", '"; DROP TABLE users;--', "admin@example.com' --", "%", "\x00", "a" * 255]:
        r = other.login(email=evil, pw=evil)
        assert r.status_code in (401, 422, 429) and r.status_code != 500
    assert (
        other.post("/auth/login", {"email": "a@b.de", "password": "x", "is_admin": True}).status_code == 422
    )
    assert other.post("/auth/login", {"email": "a@b.de", "password": "x" * 300}).status_code == 422
    assert admin.login().status_code == 200  # the table is still there


def test_invite_single_use_closed_mode_and_revoke(admin, app):
    anon = Api(app)
    assert register(anon, "m@example.com").json()["code"] == "invite_required"
    token = invite_link(admin, role="member")
    assert register(anon, "m@example.com", token).status_code == 202
    assert register(anon, "x@example.com", token).status_code == 422  # used
    assert anon.login("m@example.com").json()["role"] == "member"
    assert admin.get("/admin/invites").json()["items"][0]["used_at"] is not None
    # revocable
    r = admin.post("/admin/invites", {"role": "member", "email": "z@example.com"})
    assert admin.delete(f"/admin/invites/{r.json()['id']}").status_code == 204
    assert register(Api(app), "z@example.com", r.json()["link"].split("=")[1]).status_code == 422
    # closed: the capability flips and registration stops, even with an invite
    assert admin.get("/system/capabilities").json()["capabilities"]["auth.registration"] is True
    assert admin.patch("/admin/settings", {"registration_mode": "closed"}).json() == {
        "registration_mode": "closed"
    }
    assert admin.get("/system/capabilities").json()["capabilities"]["auth.registration"] is False
    assert register(Api(app), "q@example.com", invite_link(admin)).json()["code"] == "registration_closed"
    admin.patch("/admin/settings", {"registration_mode": "open"})
    assert register(Api(app), "q@example.com").status_code == 202


def test_register_hides_existing_email(admin, app):
    admin.patch("/admin/settings", {"registration_mode": "open"})
    a, b = register(Api(app), "new@example.com"), register(Api(app), "admin@example.com")
    assert (a.status_code, a.json()) == (b.status_code, b.json())


def test_admin_endpoints_and_roles(admin, app):
    admin.patch("/admin/settings", {"registration_mode": "open"})
    m = Api(app)
    register(m, "m@example.com")
    m.login("m@example.com")
    for path in ["/admin/users", "/admin/invites", "/admin/settings", "/admin/audit"]:
        assert m.get(path).status_code == 404
    assert m.post("/admin/invites", {}).status_code == 404
    assert Api(app).get("/admin/users").status_code == 401
    users = admin.get("/admin/users?limit=1").json()
    assert len(users["items"]) == 1 and users["next_cursor"]
    assert len(admin.get(f"/admin/users?limit=1&cursor={users['next_cursor']}").json()["items"]) == 1
    assert admin.get("/admin/users?cursor=garbage").status_code == 422
    member_id = next(
        u["id"] for u in admin.get("/admin/users").json()["items"] if u["email"] == "m@example.com"
    )
    assert admin.patch(f"/admin/users/{member_id}", {"role": "admin"}).json()["role"] == "admin"
    assert (
        admin.patch("/admin/users/00000000-0000-0000-0000-000000000000", {"is_active": False}).status_code
        == 404
    )
    assert admin.patch(f"/admin/users/{member_id}", {"nope": 1}).status_code == 422


def test_last_admin_cannot_demote_or_deactivate_self(admin):
    me = admin.get("/me").json()["id"]
    for body in ({"role": "member"}, {"is_active": False}):
        r = admin.patch(f"/admin/users/{me}", body)
        assert r.status_code == 409 and r.json()["code"] == "last_admin"


def test_reset_link_flow(admin, app):
    admin.patch("/admin/settings", {"registration_mode": "open"})
    m = Api(app)
    register(m, "m@example.com")
    m.login("m@example.com")
    uid = m.get("/me").json()["id"]
    link = admin.post(f"/admin/users/{uid}/reset-link").json()["link"]
    token = link.split("token=")[1]
    anon = Api(app)
    assert (
        anon.post(
            "/auth/reset", {"reset_token": token, "new_password": "my brand new passphrase"}
        ).status_code
        == 204
    )
    assert (
        anon.post(
            "/auth/reset", {"reset_token": token, "new_password": "my brand new passphrase"}
        ).status_code
        == 422
    )
    assert m.get("/me").status_code == 401  # old sessions are gone
    assert anon.login("m@example.com", "my brand new passphrase").status_code == 200
    # an invite token is not a reset token
    assert (
        anon.post(
            "/auth/reset", {"reset_token": invite_link(admin), "new_password": "my brand new passphrase"}
        ).status_code
        == 422
    )


def test_profile_password_and_sessions(admin, app):
    assert admin.patch("/me", {"display_name": "  Chef "}).json()["display_name"] == "Chef"
    second = Api(app)
    second.login()
    assert len(admin.get("/me/sessions").json()) == 2
    assert [s["current"] for s in admin.get("/me/sessions").json()].count(True) == 1
    # wrong current password
    assert (
        admin.post(
            "/me/password", {"current_password": "wrong password!!", "new_password": "a brand new passphrase"}
        ).status_code
        == 422
    )
    assert (
        admin.post(
            "/me/password", {"current_password": PW, "new_password": "a brand new passphrase"}
        ).status_code
        == 204
    )
    assert admin.get("/me").status_code == 200 and second.get("/me").status_code == 401  # others revoked
    third = Api(app)
    third.login(pw="a brand new passphrase")
    other = next(s["id"] for s in admin.get("/me/sessions").json() if not s["current"])
    assert admin.delete(f"/me/sessions/{other}").status_code == 204
    assert third.get("/me").status_code == 401
    assert admin.delete("/me/sessions/00000000-0000-0000-0000-000000000000").status_code == 404
    assert admin.post("/auth/logout-all").status_code == 204
    assert admin.get("/me").status_code == 401


def test_deactivated_user_is_logged_out(admin, app):
    admin.patch("/admin/settings", {"registration_mode": "open"})
    m = Api(app)
    register(m, "m@example.com")
    m.login("m@example.com")
    uid = m.get("/me").json()["id"]
    assert admin.patch(f"/admin/users/{uid}", {"is_active": False}).json()["is_active"] is False
    assert m.get("/me").status_code == 401
    assert m.login("m@example.com").status_code == 401


def test_other_modules_routes_are_authenticated(app):
    assert Api(app).get("/me").status_code == 401


def test_client_ip_trusts_forwarded_for_only_from_trusted_proxies():
    def request(peer, xff):
        return Request({"type": "http", "headers": [(b"x-forwarded-for", xff.encode())], "client": (peer, 1)})

    settings = SimpleNamespace(app_env="dev", app_base_url="http://x", trusted_proxies=["10.0.0.0/8"])

    cfg = web_config(settings)
    assert client_info(request("10.0.0.1", "6.6.6.6, 10.0.0.2"), cfg).ip == "6.6.6.6"
    assert client_info(request("10.0.0.1", "1.1.1.1, 6.6.6.6"), cfg).ip == "6.6.6.6"  # spoofed prefix ignored
    assert client_info(request("8.8.8.8", "6.6.6.6"), cfg).ip == "8.8.8.8"  # untrusted peer: header ignored


def test_avatar_upload_serve_and_remove(app):
    a = Api(app)
    a.post("/auth/setup", {"email": "admin@example.com", "password": PW, "display_name": "A"})
    assert a.login().json()["avatar_url"] is None
    b = io.BytesIO()
    Image.new("RGB", (900, 300), "red").save(b, "JPEG")
    large = io.BytesIO()
    Image.new("RGB", (2000, 1500), "red").save(large, "JPEG")
    bad = a.req("PUT", "/me/avatar", files={"file": ("x.png", b"nope", "image/png")})
    assert bad.status_code == 422 and bad.json()["code"] == "image_type_unsupported"
    user = a.req("PUT", "/me/avatar", files={"file": ("x.jpg", b.getvalue(), "image/jpeg")}).json()
    assert "avatar_key" not in user and user["avatar_url"].startswith(f"/api/v1/users/{user['id']}/avatar?v=")
    path = user["avatar_url"].removeprefix("/api/v1")
    served = a.get(path)
    assert served.headers["content-type"] == "image/webp"
    assert Image.open(io.BytesIO(served.content)).size == (300, 300)  # never scaled up
    user = a.req("PUT", "/me/avatar", files={"file": ("x.jpg", large.getvalue(), "image/jpeg")}).json()
    for url, edge in ((user["avatar_url"], 512), (user["avatar_thumb_url"], 96)):
        assert Image.open(io.BytesIO(a.get(url.removeprefix("/api/v1")).content)).size == (edge, edge)
    path = user["avatar_url"].removeprefix("/api/v1")
    assert Api(app).get(path).status_code == 401
    assert a.delete("/me/avatar").json()["avatar_url"] is None
    assert a.get(path).status_code == 404
