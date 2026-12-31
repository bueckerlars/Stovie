"""AI module registration. Without a model specification it registers nothing."""

from __future__ import annotations

import threading
from collections.abc import Callable
from functools import cache
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter

from stovie.modules.ai import api
from stovie.modules.ai.adapters.outbound.capabilities import vision_entries
from stovie.modules.ai.adapters.outbound.registry import check_specification
from stovie.modules.ai.application.decisions import DecisionModel
from stovie.modules.ai.application.ingredient_mapping import MapIngredients
from stovie.modules.importing.api import GenerateRequest, ImportService, ModelExtractor
from stovie.modules.recipes.api import RecipeDraft
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.errors import ModuleConfigError
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner

log = structlog.get_logger()


class LazyExtractor:
    """Builds the real extractor on first use: a process that never extracts never imports pydantic_ai."""

    def __init__(self, build: Callable[[], ModelExtractor]) -> None:
        self._build = build
        self._lock = threading.Lock()
        self._extractor: ModelExtractor | None = None

    def get(self) -> ModelExtractor:
        with self._lock:
            if self._extractor is None:
                try:
                    self._extractor = self._build()
                except ModuleConfigError as e:  # what check_specification cannot see, e.g. a bad base URL
                    log.error("ai_model_unusable", detail=str(e))
                    raise
            return self._extractor

    def extract(self, text: str, user_id: UUID, known_tags: list[str]) -> RecipeDraft:
        return self.get().extract(text, user_id, known_tags)

    def extract_images(self, images: list[bytes], user_id: UUID, known_tags: list[str]) -> RecipeDraft:
        return self.get().extract_images(images, user_id, known_tags)

    def generate(self, request: GenerateRequest, user_id: UUID, known_tags: list[str]) -> RecipeDraft:
        return self.get().generate(request, user_id, known_tags)


class AiModule:
    name = "ai"
    requires: tuple[str, ...] = ("identity", "ingredients", "recipes", "importing")

    def __init__(self) -> None:
        self._jobs: list[JobRunner] = []

    def register(self, container: Container) -> None:
        ai = container.settings.ai
        self._register_decisions(container)
        if not ai.model_specification:
            return
        keys, urls = ai.provider_api_key, ai.provider_base_url
        check_specification(ai.model_specification, keys, urls)  # fail fast in every process
        vision = vision_entries(ai.model_specification, ai.model_capabilities)
        if not vision:
            log.warning("ai_no_vision_model", hint="photo and scanned PDF import are off")

        def build() -> ModelExtractor:
            # The SDKs cost memory; only the process that calls models loads them.
            from stovie.modules.ai.adapters.outbound.extractor import LlmExtractor
            from stovie.modules.ai.adapters.outbound.registry import build_model

            model = build_model(ai.model_specification, keys, urls)
            return LlmExtractor(model, build_model(vision, keys, urls) if vision else None)

        container.get(ImportService).model_extractor = LazyExtractor(build)

    def _register_decisions(self, container: Container) -> None:
        ai = container.settings.ai
        self._jobs, api._decision_model = [], None
        if not ai.decision_model_specification:
            return
        spec, keys, urls = ai.decision_model_specification, ai.provider_api_key, ai.provider_base_url
        check_specification(spec, keys, urls, decisions=True)

        @cache
        def build() -> DecisionModel:
            from stovie.modules.ai.adapters.outbound.decision import PydanticDecisionModel
            from stovie.modules.ai.adapters.outbound.registry import build_model

            return PydanticDecisionModel(build_model(spec, keys, urls, decisions=True))

        api._decision_model = build
        self._jobs = [JobRunner("map_ingredients", MapIngredients(build, container.clock).run_next)]

    def routers(self) -> list[APIRouter]:
        return []

    def event_handlers(self) -> list[Subscription]:
        return []

    def health_checks(self) -> list[HealthCheck]:
        return []

    def jobs(self) -> list[JobRunner]:
        return self._jobs

    def capabilities(self, settings: Any) -> dict[str, bool]:
        spec = settings.ai.model_specification
        return {
            "ai.import_text": bool(spec),
            "ai.import_image": bool(vision_entries(spec, settings.ai.model_capabilities)),
            "ai.generate": bool(spec),
            "ai.import_pdf": bool(spec),  # a text layer needs no vision; scans fail without it
        }
