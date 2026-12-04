"""API process entry point (port 8000)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
import uvicorn
from fastapi import FastAPI
from pydantic import ValidationError

from stovie import __version__
from stovie.bootstrap.container import build
from stovie.bootstrap.logging_setup import configure_logging
from stovie.bootstrap.settings import Settings
from stovie.bootstrap.telemetry import configure_telemetry
from stovie.modules.mcp_server.adapters.inbound.endpoint import McpEndpoint
from stovie.modules.mcp_server.module import McpModule
from stovie.platform.http.app import create_app
from stovie.platform.kernel.errors import ModuleConfigError
from stovie.platform.persistence.alembic_setup import upgrade_to_head

log = structlog.get_logger()


def create_api_app(settings: Settings) -> FastAPI:
    wiring = build(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        upgrade_to_head(wiring.engine)
        log.info("api_started", modules=[m.name for m in wiring.modules])
        yield

    routers = [r for m in wiring.modules for r in m.routers()]
    mcp_on = any(isinstance(m, McpModule) for m in wiring.modules)
    return create_app(
        endpoints={"/mcp": wiring.container.get(McpEndpoint)} if mcp_on else {},
        container=wiring.container,
        routers=routers,
        version=__version__,
        static_dir=settings.frontend_dir,
        lifespan=lifespan,
    )


def main() -> None:
    try:
        settings = Settings()  # type: ignore[call-arg]
    except ValidationError as exc:  # never print input values (the secret)
        fields = ", ".join(str(e["loc"][0]) + ": " + e["msg"] for e in exc.errors())
        raise SystemExit(f"Invalid configuration: {fields}") from None
    configure_logging(dev=settings.app_env == "dev")
    # proxy_headers off: /internal/ping must see the real peer address
    if settings.ai.model_specification and settings.ai.logfire_token:
        configure_telemetry(settings.ai.logfire_token)
    try:
        app = create_api_app(settings)
    except ModuleConfigError as exc:
        raise SystemExit(f"Invalid configuration: {exc}") from None
    uvicorn.run(app, host=settings.host, port=settings.port, proxy_headers=False)


if __name__ == "__main__":
    main()
