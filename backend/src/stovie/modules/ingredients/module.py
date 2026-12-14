"""Module registration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from stovie.modules.ingredients.adapters.inbound.http import build_router
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner


class IngredientsModule:
    name = "ingredients"
    requires: tuple[str, ...] = ()

    def register(self, container: Container) -> None:
        """Nothing to wire: the parser is pure."""

    def routers(self) -> list[APIRouter]:
        return [build_router()]

    def event_handlers(self) -> list[Subscription]:
        return []

    def health_checks(self) -> list[HealthCheck]:
        return []

    def jobs(self) -> list[JobRunner]:
        return []

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {}


module = IngredientsModule()
