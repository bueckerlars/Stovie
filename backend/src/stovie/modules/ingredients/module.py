"""Module registration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from sqlalchemy.orm import Session, sessionmaker

from stovie.modules.ingredients import api
from stovie.modules.ingredients.adapters.inbound.http import build_router
from stovie.modules.ingredients.adapters.outbound.persistence import SqlIngredientsUow
from stovie.modules.ingredients.adapters.outbound.seed import load_catalog
from stovie.modules.ingredients.application.use_cases import IngredientService
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner


class IngredientsModule:
    name = "ingredients"
    requires: tuple[str, ...] = ()

    def register(self, container: Container) -> None:
        sessions = container.get(sessionmaker[Session])
        service = IngredientService(
            load_catalog(), lambda: SqlIngredientsUow(sessions, container.bus), container.clock
        )
        container.provide(IngredientService, service)
        api._service = service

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
