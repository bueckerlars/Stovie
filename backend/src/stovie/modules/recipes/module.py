"""Recipes module registration."""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter
from sqlalchemy.orm import Session, sessionmaker

from stovie.modules.identity.api import UserDirectory
from stovie.modules.recipes import api
from stovie.modules.recipes.adapters.inbound.http import build_routers
from stovie.modules.recipes.adapters.inbound.shares_http import build_share_routers
from stovie.modules.recipes.adapters.outbound.images import PillowImageProcessor
from stovie.modules.recipes.adapters.outbound.persistence import FtsIndex, SqlRecipesUow
from stovie.modules.recipes.application.shares import ShareService
from stovie.modules.recipes.application.use_cases import RecipeService
from stovie.modules.recipes.events import RecipeCreated, RecipeDeleted, RecipeRestored, RecipeVersionCreated
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner
from stovie.platform.storage.blob import BlobStorage

log = structlog.get_logger()


class RecipesModule:
    name = "recipes"
    requires: tuple[str, ...] = ("identity", "ingredients")

    def __init__(self) -> None:
        self._index: FtsIndex | None = None
        self._service: RecipeService | None = None

    def register(self, container: Container) -> None:
        sessions = container.get(sessionmaker[Session])
        service = RecipeService(
            uow=lambda: SqlRecipesUow(sessions, container.bus),
            blobs=container.get(BlobStorage),
            images=PillowImageProcessor(),
            names=container.get(UserDirectory),
            clock=container.clock,
            ids=container.ids,
        )
        container.provide(RecipeService, service)
        container.provide(
            ShareService,
            ShareService(
                uow=lambda: SqlRecipesUow(sessions, container.bus),
                recipes=service,
                blobs=container.get(BlobStorage),
                names=container.get(UserDirectory),
                clock=container.clock,
                ids=container.ids,
                base_url=container.settings.app_base_url,
            ),
        )
        api._service = self._service = service
        self._index = FtsIndex(sessions)

    def routers(self) -> list[APIRouter]:
        return [*build_routers(), *build_share_routers()]

    def event_handlers(self) -> list[Subscription]:
        index = self._index
        assert index is not None  # noqa: S101  (register runs first)
        return [
            Subscription(RecipeCreated, lambda e: index.reindex(e.recipe_id)),
            Subscription(RecipeVersionCreated, lambda e: index.reindex(e.recipe_id)),
            Subscription(RecipeRestored, lambda e: index.reindex(e.recipe_id)),
            Subscription(RecipeDeleted, lambda e: index.remove(e.recipe_id)),
        ]

    def health_checks(self) -> list[HealthCheck]:
        return []

    def jobs(self) -> list[JobRunner]:
        service = self._service
        assert service is not None  # noqa: S101  (register runs first)
        pending = [service.link_unlinked]

        def link_once() -> bool:
            """Once per worker start: the catalogue only changes with a release."""
            if not pending:
                return False
            log.info("ingredients_linked", lines=pending.pop()())
            return True

        return [JobRunner("link_ingredients", link_once)]

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {"recipes.share": True}
