"""Importing module registration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from stovie.modules.importing.adapters.inbound.http import build_router
from stovie.modules.importing.adapters.outbound.extractor import SchemaOrgExtractor
from stovie.modules.importing.adapters.outbound.fetcher import HttpxFetcher
from stovie.modules.importing.application.use_cases import ImportService
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription


class ImportingModule:
    name = "importing"
    requires: tuple[str, ...] = ("identity", "ingredients", "recipes")

    def register(self, container: Container) -> None:
        hosts = frozenset(container.settings.importing_allowed_internal_hosts)
        container.provide(ImportService, ImportService(HttpxFetcher(hosts), SchemaOrgExtractor()))

    def routers(self) -> list[APIRouter]:
        return [build_router()]

    def event_handlers(self) -> list[Subscription]:
        return []

    def health_checks(self) -> list[HealthCheck]:
        return []

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {"recipes.import_url": True}
