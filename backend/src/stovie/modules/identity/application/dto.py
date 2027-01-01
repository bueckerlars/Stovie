"""Plain data passed between adapters and use cases."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from stovie.modules.identity.domain.model import Actor, Invite, RegistrationMode, User


@dataclass(frozen=True)
class ClientInfo:
    ip: str
    user_agent: str


@dataclass(frozen=True)
class AuthContext:
    actor: Actor
    session_id: UUID
    family_id: UUID


@dataclass(frozen=True)
class IssuedTokens:
    """Raw tokens exist only here, in memory, and in the cookies."""

    session_token: str
    refresh_token: str
    persistent: bool


@dataclass(frozen=True)
class LoginResult:
    user: User
    tokens: IssuedTokens


@dataclass(frozen=True)
class StatusResult:
    setup_required: bool
    registration_mode: RegistrationMode
    user: User | None
    passkeys: bool  # offered by this instance


@dataclass(frozen=True)
class CreatedLink:
    invite: Invite
    link: str  # shown once; only the hash is stored
