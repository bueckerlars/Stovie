"""Events published by identity (IDs only)."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from stovie.platform.kernel.events import Event


@dataclass(frozen=True, kw_only=True)
class UserRegistered(Event):
    user_id: UUID
    role: str


@dataclass(frozen=True, kw_only=True)
class UserDeactivated(Event):
    user_id: UUID
