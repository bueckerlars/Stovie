"""Importing module registration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from sqlalchemy.orm import Session, sessionmaker

from stovie.modules.importing.adapters.inbound.http import (
    build_ai_limits_router,
    build_ai_router,
    build_jobs_router,
    build_router,
)
from stovie.modules.importing.adapters.outbound.extractor import SchemaOrgExtractor
from stovie.modules.importing.adapters.outbound.fetcher import HttpxFetcher
from stovie.modules.importing.adapters.outbound.pdf import PdfiumReader
from stovie.modules.importing.adapters.outbound.persistence import SqlImportingUow
from stovie.modules.importing.application.jobs import ImportJobs
from stovie.modules.importing.application.limits import AiLimits
from stovie.modules.importing.application.use_cases import ImportService
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner
from stovie.platform.storage.blob import BlobStorage


class ImportingModule:
    name = "importing"
    requires: tuple[str, ...] = ("identity", "ingredients", "recipes")

    def __init__(self) -> None:
        self._jobs: ImportJobs | None = None

    def register(self, container: Container) -> None:
        hosts = frozenset(container.settings.importing_allowed_internal_hosts)
        service = ImportService(HttpxFetcher(hosts), SchemaOrgExtractor())
        container.provide(ImportService, service)
        sessions = container.get(sessionmaker[Session])

        def uow() -> SqlImportingUow:
            return SqlImportingUow(sessions, container.bus)

        container.provide(AiLimits, AiLimits(uow, container.clock))
        jobs = ImportJobs(
            uow=uow,
            blobs=container.get(BlobStorage),
            imports=service,
            pdf=PdfiumReader(),
            clock=container.clock,
            ids=container.ids,
        )
        container.provide(ImportJobs, jobs)
        self._jobs = jobs

    def routers(self) -> list[APIRouter]:
        return [build_router(), build_jobs_router(), build_ai_router(), build_ai_limits_router()]

    def event_handlers(self) -> list[Subscription]:
        return []

    def health_checks(self) -> list[HealthCheck]:
        return []

    def jobs(self) -> list[JobRunner]:
        jobs = self._jobs
        assert jobs is not None  # noqa: S101  (register runs first)
        return [JobRunner("import", jobs.run_next, jobs.recover, jobs.queued)]

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {"recipes.import_url": True}
