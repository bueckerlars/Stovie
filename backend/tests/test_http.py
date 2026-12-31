from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from stovie.platform.http.app import create_app
from stovie.platform.http.auth import PublicRouter, require_actor
from stovie.platform.http.paging import decode_cursor, encode_cursor, make_page
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.errors import ConflictError, NotFoundError
from stovie.platform.kernel.ids import SystemClock, Uuid7Generator


class Body(BaseModel):
    name: str = Field(max_length=5)


def make_client(tmp_path=None, static=None, overrides=None, **kw):
    c = Container(settings=None, clock=SystemClock(), ids=Uuid7Generator())
    c.capabilities.add({"recipes.import_url": True})
    c.dependency_overrides.update(overrides or {})
    private, public = APIRouter(), PublicRouter()

    @private.get("/secret")
    def secret():
        return {"ok": True}

    @private.get("/missing")
    def missing():
        raise NotFoundError()

    @private.get("/conflict")
    def conflict():
        raise ConflictError("exists", code="recipe_exists")

    @private.get("/boom")
    def boom():
        raise RuntimeError("secret sql SELECT * FROM users")

    @private.post("/body")
    def body(b: Body):
        return b

    @public.get("/open")
    def open_():
        return {"ok": True}

    app = create_app(container=c, routers=[private, public], version="t", static_dir=static)
    return TestClient(app, raise_server_exceptions=False, **kw)


def test_capabilities_public_and_prefixed():
    r = make_client().get("/api/v1/system/capabilities")
    assert r.status_code == 200 and r.json()["capabilities"] == {"recipes.import_url": True}


def test_deny_by_default_and_public_opt_out():
    client = make_client()
    assert client.get("/api/v1/open").status_code == 200
    r = client.get("/api/v1/secret")
    assert r.status_code == 401 and r.json()["code"] == "unauthenticated"


def test_auth_override_hook():
    client = make_client(overrides={require_actor: lambda: "alice"})
    assert client.get("/api/v1/secret").status_code == 200


def test_problem_details_shapes():
    client = make_client(overrides={require_actor: lambda: "a"})
    r = client.get("/api/v1/missing")
    assert r.status_code == 404 and r.headers["content-type"] == "application/problem+json"
    assert r.json() == {
        "type": "urn:stovie:problem:not_found",
        "code": "not_found",
        "title": "Not found",
        "status": 404,
    }
    r = client.get("/api/v1/conflict")
    assert r.status_code == 409 and r.json()["code"] == "recipe_exists" and r.json()["detail"] == "exists"
    r = client.get("/api/v1/nope")
    assert r.status_code == 404 and r.json()["code"] == "not_found"
    r = client.post("/api/v1/body", json={"name": "far too long value"})
    assert r.status_code == 422 and r.json()["code"] == "validation_error"
    assert "far too long" not in r.text  # no input echo


def test_internal_error_leaks_nothing_and_keeps_headers():
    r = make_client(overrides={require_actor: lambda: "a"}).get("/api/v1/boom")
    assert r.status_code == 500 and r.json()["code"] == "internal_error"
    assert "SELECT" not in r.text and r.headers["x-content-type-options"] == "nosniff"


def test_security_headers():
    h = make_client().get("/api/v1/system/capabilities").headers
    assert h["content-security-policy"] == "default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'"
    assert h["x-content-type-options"] == "nosniff" and h["referrer-policy"] == "same-origin"
    assert "camera=(self)" in h["permissions-policy"]


def test_internal_ping_local_only():
    assert make_client().get("/internal/ping").status_code == 404  # testclient peer is not loopback
    assert make_client(client=("127.0.0.1", 1)).get("/internal/ping").status_code == 200
    assert make_client(client=("::1", 1)).get("/internal/ping").status_code == 200
    forwarded = make_client(client=("127.0.0.1", 1)).get(
        "/internal/ping", headers={"X-Forwarded-For": "8.8.8.8"}
    )
    assert forwarded.status_code == 404


def test_spa_serving_and_api_not_swallowed(tmp_path):
    (tmp_path / "index.html").write_text("<html>app</html>")
    (tmp_path / "a.js").write_text("js")
    client = make_client(static=tmp_path)
    assert client.get("/recipes/123").text == "<html>app</html>"
    assert client.get("/a.js").text == "js"
    assert client.get("/../../etc/passwd").text == "<html>app</html>"
    r = client.get("/api/v1/unknown")
    assert r.status_code == 404 and r.json()["code"] == "not_found"
    assert make_client().get("/recipes/123").status_code == 404  # no build, no SPA


def test_spa_cache_headers_never_mix_releases(tmp_path):
    (tmp_path / "index.html").write_text("<html>app</html>")
    (tmp_path / "service-worker.js").write_text("sw")
    (tmp_path / "_app" / "immutable").mkdir(parents=True)
    (tmp_path / "_app" / "immutable" / "a.123.js").write_text("js")
    client = make_client(static=tmp_path)
    for path in ("/", "/login", "/service-worker.js"):
        assert client.get(path).headers["cache-control"] == "no-cache"
    assert "immutable" in client.get("/_app/immutable/a.123.js").headers["cache-control"]
    gone = client.get("/_app/immutable/old.js")
    assert gone.status_code == 404 and gone.headers["cache-control"] == "no-store" and not gone.content


def test_cursor_paging():
    assert decode_cursor(None) is None
    assert decode_cursor(encode_cursor({"id": "x"})) == {"id": "x"}
    for bad in ("!!!", encode_cursor({}) + "zz", "W10"):  # garbage, garbage, valid json list
        try:
            decode_cursor(bad)
        except Exception as exc:
            assert exc.code == "invalid_cursor"
        else:
            raise AssertionError(bad)
    page = make_page([1, 2, 3], 2, lambda i: {"id": i})
    assert page.items == [1, 2] and decode_cursor(page.next_cursor) == {"id": 2}
    assert make_page([1, 2], 2, lambda i: {"id": i}).next_cursor is None
