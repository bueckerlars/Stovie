"""AI module registration. Without `MODEL_SPECIFICATION` it registers nothing."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from stovie.modules.importing.api import ImportService
from stovie.platform.health.model import HealthCheck
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription


class AiModule:
    name = "ai"
    requires: tuple[str, ...] = ("identity", "importing")

    def register(self, container: Container) -> None:
        ai = container.settings.ai
        if not ai.model_specification:
            return
        # Imported here so an instance without AI does not pay for the SDKs in memory.
        from pydantic_ai.models import Model

        from stovie.modules.ai.adapters.outbound.extractor import LlmExtractor
        from stovie.modules.ai.adapters.outbound.registry import build_model

        model = build_model(ai.model_specification, ai.provider_api_key, ai.provider_base_url)
        container.provide(Model, model)
        container.get(ImportService).model_extractor = LlmExtractor(model, container.clock)

    def routers(self) -> list[APIRouter]:
        return []

    def event_handlers(self) -> list[Subscription]:
        return []

    def health_checks(self) -> list[HealthCheck]:
        return []

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {"ai.import_text": bool(settings.ai.model_specification)}  # covers images too
