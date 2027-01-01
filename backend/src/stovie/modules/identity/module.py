"""Identity module registration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from sqlalchemy.orm import Session, sessionmaker

from stovie.modules.identity.adapters.inbound import http
from stovie.modules.identity.adapters.inbound.web import WebConfig, web_config
from stovie.modules.identity.adapters.outbound.passkeys import WebAuthnAuthenticator
from stovie.modules.identity.adapters.outbound.persistence import SqlIdentityUow, SqlUserDirectory
from stovie.modules.identity.adapters.outbound.security import BcryptHasher, load_common_passwords
from stovie.modules.identity.api import McpTokens, UserDirectory
from stovie.modules.identity.application.use_cases import IdentityServices, build_services
from stovie.modules.identity.application.use_cases.common import Deps
from stovie.modules.identity.domain.model import PasswordPolicy, RegistrationMode
from stovie.platform.health.model import HealthCheck
from stovie.platform.http.auth import csrf_guard, optional_actor, require_actor
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.events import Subscription
from stovie.platform.kernel.module import JobRunner
from stovie.platform.storage.blob import BlobStorage
from stovie.platform.storage.images import PillowImageProcessor

AVATAR_EDGE = 512
THUMB_EDGE = 96  # the small avatars are 36 px, so this still is sharp on dense screens


class IdentityModule:
    name = "identity"
    requires: tuple[str, ...] = ()

    def __init__(self, bcrypt_cost: int = 12) -> None:  # tests lower the cost
        self.bcrypt_cost = bcrypt_cost

    def register(self, container: Container) -> None:
        sessions = container.get(sessionmaker[Session])
        web = web_config(container.settings)
        images = PillowImageProcessor()

        def process_avatar(data: bytes) -> tuple[bytes, bytes]:
            full = images.process(data, square=AVATAR_EDGE).data
            return full, images.process(full, square=THUMB_EDGE).data

        deps = Deps(
            uow=lambda: SqlIdentityUow(sessions, container.bus),
            hasher=BcryptHasher(self.bcrypt_cost),
            clock=container.clock,
            ids=container.ids,
            policy=PasswordPolicy(load_common_passwords()),
            base_url=container.settings.app_base_url.rstrip("/"),
            passkeys=WebAuthnAuthenticator(web.base_origin),
            blobs=container.get(BlobStorage),
            process_avatar=process_avatar,
        )
        services = build_services(deps)
        container.provide(IdentityServices, services)
        container.provide(McpTokens, services.api_tokens)
        container.provide(UserDirectory, SqlUserDirectory(sessions))
        container.provide(WebConfig, web)
        container.dependency_overrides[require_actor] = http.actor_dependency
        container.dependency_overrides[optional_actor] = http.optional_actor_dependency
        container.dependency_overrides[csrf_guard] = http.csrf_dependency
        container.capabilities.add_provider(
            lambda: {"auth.registration": services.get_mode.execute(None) is not RegistrationMode.CLOSED}
        )

    def routers(self) -> list[APIRouter]:
        return [http.public_router(), http.private_router()]

    def event_handlers(self) -> list[Subscription]:
        return []

    def health_checks(self) -> list[HealthCheck]:
        return []

    def jobs(self) -> list[JobRunner]:
        return []

    def capabilities(self, settings: Any) -> dict[str, bool]:
        return {}  # `auth.registration` depends on a setting: see the provider in register()
