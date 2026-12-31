"""Discovery module registration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from sqlalchemy.orm import Session, sessionmaker

from stovie.modules.ai import api as ai
from stovie.modules.discovery.adapters.inbound.http import build_router
from stovie.modules.discovery.adapters.outbound.persistence import SqlDiscoveryUow
from stovie.modules.discovery.application.use_cases import DiscoveryService
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner


class DiscoveryModule:
    name = "discovery"
    # Not ai: with that module disabled the search still works, without substitutes.
    requires: tuple[str, ...] = ("identity", "ingredients", "recipes")

    def __init__(self) -> None:
        self._service: DiscoveryService | None = None

    def register(self, container: Container) -> None:
        sessions = container.get(sessionmaker[Session])
        service = DiscoveryService(
            lambda: SqlDiscoveryUow(sessions, container.bus), container.clock, container.ids
        )
        container.provide(DiscoveryService, service)
        self._service = service

    def routers(self) -> list[APIRouter]:
        return [build_router()]

    def event_handlers(self) -> list[Subscription]:
        return []

    def health_checks(self) -> list[HealthCheck]:
        return []

    def jobs(self) -> list[JobRunner]:
        s = self._service
        assert s is not None  # noqa: S101  (register runs first)
        return [JobRunner("substitutes", s.run_next, s.recover, s.queued)] if ai.has_decision_model() else []

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {
            "discovery.by_ingredients": True,
            "discovery.substitutes": bool(settings.ai.decision_model_specification),
        }
