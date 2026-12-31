"""Shopping module registration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from sqlalchemy.orm import Session, sessionmaker

from stovie.modules.identity.events import UserDeactivated
from stovie.modules.shopping.adapters.inbound.http import build_router
from stovie.modules.shopping.adapters.outbound.bring import BringProvider
from stovie.modules.shopping.adapters.outbound.persistence import SqlShoppingUow, make_cipher
from stovie.modules.shopping.application.ports import ShoppingListProvider
from stovie.modules.shopping.application.use_cases import ShoppingService
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner


class ShoppingModule:
    name = "shopping"
    requires: tuple[str, ...] = ("identity", "ingredients")

    def __init__(self, provider: ShoppingListProvider | None = None) -> None:
        self._provider = provider or BringProvider()
        self._service: ShoppingService | None = None

    def register(self, container: Container) -> None:
        sessions = container.get(sessionmaker[Session])
        cipher = make_cipher(container.settings.app_secret_key.get_secret_value())
        self._service = ShoppingService(
            lambda: SqlShoppingUow(sessions, container.bus, cipher), self._provider
        )
        container.provide(ShoppingService, self._service)

    def routers(self) -> list[APIRouter]:
        return [build_router()]

    def event_handlers(self) -> list[Subscription]:
        s = self._service
        assert s is not None  # noqa: S101  (register runs first)
        return [Subscription(UserDeactivated, lambda e: s.disconnect(e.user_id))]

    def health_checks(self) -> list[HealthCheck]:
        return []

    def jobs(self) -> list[JobRunner]:
        return []

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {"shopping": True}
