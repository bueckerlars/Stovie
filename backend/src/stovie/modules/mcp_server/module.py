"""MCP module registration. No tables, no REST routes: one ASGI endpoint at /mcp."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from stovie.modules.mcp_server.adapters.inbound.endpoint import McpEndpoint
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner


class McpModule:
    name = "mcp"
    requires: tuple[str, ...] = ("identity", "recipes", "importing")

    def register(self, container: Container) -> None:
        container.provide(McpEndpoint, McpEndpoint(container))

    def routers(self) -> list[APIRouter]:
        return []

    def event_handlers(self) -> list[Subscription]:
        return []

    def health_checks(self) -> list[HealthCheck]:
        return []

    def jobs(self) -> list[JobRunner]:
        return []

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {"mcp.server": True}
