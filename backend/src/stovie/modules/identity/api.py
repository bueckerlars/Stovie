"""Public facade of identity. Other modules import only this (and `events`)."""

from __future__ import annotations

from collections.abc import Collection
from typing import Annotated, Protocol
from uuid import UUID

from fastapi import Depends

from stovie.modules.identity.adapters.inbound.http import TOKEN_SCOPE, client_ip_dependency
from stovie.modules.identity.application.dto import ClientInfo
from stovie.modules.identity.domain.model import Actor, ApiScope, McpAuth, Role
from stovie.platform.http.auth import optional_actor, require_actor

CurrentActor = Annotated[Actor, Depends(require_actor)]
"""Route parameter type: `actor: CurrentActor`. Authorization (role, ownership) belongs in use cases."""

OptionalActor = Annotated[Actor | None, Depends(optional_actor)]
"""For public routes whose answer depends on being logged in: `actor: OptionalActor` is None for guests."""

ClientIp = Annotated[str, Depends(client_ip_dependency)]
"""The client address, honouring trusted proxies (for rate limits on public routes)."""


def accepts_token(scope: ApiScope) -> dict[str, str]:
    """`openapi_extra` of a route that also takes a personal API token holding `scope` (ADR-0024).
    Every other route answers a bearer request with 401."""
    return {TOKEN_SCOPE: scope.value}


class UserDirectory(Protocol):
    """Port provided by identity (`container.get(UserDirectory)`): resolves stored user ids for display."""

    def display_names(self, user_ids: Collection[UUID]) -> dict[UUID, str]: ...  # unknown ids are absent


class McpTokens(Protocol):
    """Port provided by identity (`container.get(McpTokens)`): who holds a token and what it may do."""

    def authenticate(self, raw: str) -> McpAuth | None: ...
    def record_call(self, auth: McpAuth, tool: str, target: str, client: ClientInfo) -> None: ...


__all__ = [
    "Actor",
    "ApiScope",
    "ClientInfo",
    "ClientIp",
    "CurrentActor",
    "McpAuth",
    "McpTokens",
    "OptionalActor",
    "Role",
    "UserDirectory",
    "accepts_token",
]
