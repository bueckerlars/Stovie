"""Public facade of identity. Other modules import only this (and `events`)."""

from __future__ import annotations

from collections.abc import Collection
from typing import Annotated, Protocol
from uuid import UUID

from fastapi import Depends

from stovie.modules.identity.domain.model import Actor, Role
from stovie.platform.http.auth import require_actor

CurrentActor = Annotated[Actor, Depends(require_actor)]
"""Route parameter type: `actor: CurrentActor`. Authorization (role, ownership) belongs in use cases."""


class UserDirectory(Protocol):
    """Port provided by identity (`container.get(UserDirectory)`): resolves stored user ids for display."""

    def display_names(self, user_ids: Collection[UUID]) -> dict[UUID, str]: ...  # unknown ids are absent


__all__ = ["Actor", "CurrentActor", "Role", "UserDirectory"]
