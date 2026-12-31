"""FastAPI app factory: mounts module routers under /api/v1, problem details, security headers, SPA."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractAsyncContextManager
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import FileResponse, Response
from starlette.exceptions import HTTPException
from starlette.routing import Route
from starlette.types import ASGIApp

from stovie.platform.http.auth import PublicRouter, csrf_guard, require_actor
from stovie.platform.http.problems import install_problem_handlers
from stovie.platform.http.security import SecurityHeadersMiddleware
from stovie.platform.kernel.container import Container

API_PREFIX = "/api/v1"
_LOCAL = {"127.0.0.1", "::1"}


def get_container(request: Request) -> Container:
    """Dependency for routers that need DI access: `Depends(get_container)`."""
    container: Container = request.app.state.container
    return container


def _system_router() -> APIRouter:
    router = PublicRouter(prefix="/system", tags=["system"])

    @router.get("/capabilities")
    def capabilities(request: Request) -> dict[str, Any]:
        container: Container = request.app.state.container
        return {"capabilities": container.capabilities.snapshot()}

    return router


def create_app(
    *,
    container: Container,
    routers: Sequence[APIRouter],
    version: str,
    static_dir: Path | None = None,
    endpoints: Mapping[str, ASGIApp] | None = None,
    lifespan: Callable[[FastAPI], AbstractAsyncContextManager[None]] | None = None,
) -> FastAPI:
    # docs UI is off: it loads scripts from a CDN, which the CSP forbids. /api/v1/openapi.json stays.
    app = FastAPI(
        title="Stovie",
        version=version,
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.container = container
    app.add_middleware(SecurityHeadersMiddleware)
    install_problem_handlers(app)

    api = APIRouter(prefix=API_PREFIX)
    for router in [_system_router(), *routers]:
        # deny by default: only PublicRouter instances skip the actor dependency
        deps = [Depends(csrf_guard)] + ([] if isinstance(router, PublicRouter) else [Depends(require_actor)])
        api.include_router(router, dependencies=deps)
    app.include_router(api)
    # raw ASGI endpoints outside /api/v1: they authenticate themselves (no cookies, so no CSRF)
    for path, endpoint in (endpoints or {}).items():
        app.router.routes.append(Route(path, endpoint=endpoint))
    app.dependency_overrides.update(container.dependency_overrides)

    @app.get("/internal/ping", include_in_schema=False)
    def ping(request: Request) -> dict[str, str]:
        # only the health process on the same host; a forwarded request is not local
        client = request.client.host if request.client else None
        if client not in _LOCAL or "x-forwarded-for" in request.headers:
            raise HTTPException(404)
        return {"status": "ok"}

    if static_dir is not None and (static_dir / "index.html").is_file():
        _mount_spa(app, static_dir.resolve())
    return app


def _mount_spa(app: FastAPI, root: Path) -> None:
    # Always explicit: without it, browsers and CDNs pick a lifetime and mix files of two releases.
    revalidate = {"Cache-Control": "no-cache"}
    hashed = {"Cache-Control": "public, max-age=31536000, immutable"}

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> Response:
        if path == "api" or path.startswith(("api/", "internal/")):
            raise HTTPException(404)
        target = (root / path).resolve()
        if path and target.is_relative_to(root) and target.is_file():
            immutable = target.is_relative_to(root / "_app" / "immutable")
            return FileResponse(target, headers=hashed if immutable else revalidate)
        if path.startswith("_app/"):  # a chunk of another release: HTML here would be cached as the script
            return Response(status_code=404, headers={"Cache-Control": "no-store"})
        return FileResponse(root / "index.html", headers=revalidate)
