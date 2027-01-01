"""Shared pieces of the use cases: dependencies, rate limits, audit, token issuing."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from stovie.modules.identity.application.dto import ClientInfo, IssuedTokens, LoginResult
from stovie.modules.identity.application.ports import IdentityUow, PasskeyAuthenticator, PasswordHasher
from stovie.modules.identity.domain.model import (
    Actor,
    AuditEvent,
    AuthSession,
    PasswordPolicy,
    RefreshToken,
    RegistrationMode,
    User,
    hash_token,
    new_token,
)
from stovie.platform.kernel.errors import NotFoundError, RateLimitedError, ValidationFailed
from stovie.platform.kernel.ids import Clock, IdGenerator
from stovie.platform.storage.blob import BlobStorage

SESSION_TTL = timedelta(minutes=15)
REFRESH_TTL = timedelta(days=30)
REFRESH_TTL_SESSION_ONLY = timedelta(days=1)  # no "Angemeldet bleiben": the cookie dies with the browser
RATE_WINDOW = timedelta(minutes=15)
LOGIN_FAILS_PER_ACCOUNT = 5
LOGIN_FAILS_PER_IP = 20
SIGNUPS_PER_IP = 10  # register, setup and reset attempts, successful or not
MODE_KEY = "registration_mode"
INVALID_CREDENTIALS = "E-Mail oder Passwort falsch"


@dataclass(frozen=True)
class Deps:
    uow: Callable[[], IdentityUow]
    hasher: PasswordHasher
    clock: Clock
    ids: IdGenerator
    policy: PasswordPolicy
    base_url: str
    passkeys: PasskeyAuthenticator
    blobs: BlobStorage
    process_avatar: Callable[
        [bytes], tuple[bytes, bytes]
    ]  # any accepted picture to square WebP and thumbnail


def require_admin(actor: Actor) -> None:
    if not actor.is_admin:
        raise NotFoundError()  # not allowed looks like missing


def registration_mode(uow: IdentityUow) -> RegistrationMode:
    raw = uow.settings.get(MODE_KEY)
    try:
        return RegistrationMode(raw) if raw else RegistrationMode.INVITE
    except ValueError:
        return RegistrationMode.INVITE


def check_limit(d: Deps, uow: IdentityUow, key: str, value: str, limit: int) -> None:
    since = d.clock.now() - RATE_WINDOW
    if uow.attempts.count(key, hash_token(value.lower()), since) >= limit:
        raise RateLimitedError("Zu viele Versuche. Bitte versuche es später erneut.")


def record_attempt(d: Deps, uow: IdentityUow, key: str, value: str) -> None:
    uow.attempts.add(key, hash_token(value.lower()), d.clock.now())


def audit(
    d: Deps, uow: IdentityUow, type_: str, client: ClientInfo | None, user_id: UUID | None, **details: str
) -> None:
    uow.audit.add(
        AuditEvent(
            id=d.ids.new_id(),
            type=type_,
            created_at=d.clock.now(),
            user_id=user_id,
            ip=client.ip if client else "",
            user_agent=client.user_agent if client else "",
            details=details,
        )
    )


def issue_tokens(
    d: Deps, uow: IdentityUow, user: User, persistent: bool, client: ClientInfo, family_id: UUID | None = None
) -> tuple[IssuedTokens, UUID]:
    """New access session + refresh token in a family (a new family on login)."""
    now, family = d.clock.now(), family_id or d.ids.new_id()
    session_token, refresh_token = new_token(), new_token()
    uow.sessions.add_session(
        AuthSession(
            id=d.ids.new_id(),
            user_id=user.id,
            token_hash=hash_token(session_token),
            family_id=family,
            expires_at=now + SESSION_TTL,
            created_at=now,
            last_used_at=now,
            user_agent=client.user_agent,
            ip=client.ip,
        )
    )
    ttl = REFRESH_TTL if persistent else REFRESH_TTL_SESSION_ONLY
    uow.sessions.add_refresh(
        RefreshToken(
            id=d.ids.new_id(),
            family_id=family,
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            expires_at=now + ttl,
            persistent=persistent,
            created_at=now,
        )
    )
    return IssuedTokens(session_token, refresh_token, persistent), family


def complete_login(
    d: Deps, uow: IdentityUow, user: User, remember_me: bool, client: ClientInfo, **details: str
) -> LoginResult:
    """The caller has proven who they are, by password or passkey. Commits."""
    now = d.clock.now()
    user.last_login_at = now
    uow.users.update(user)
    tokens, _ = issue_tokens(d, uow, user, remember_me, client)  # always a new family and session id
    uow.sessions.purge(now - RATE_WINDOW)
    uow.attempts.purge(now - RATE_WINDOW)
    audit(d, uow, "login", client, user.id, **details)
    uow.commit()
    return LoginResult(user, tokens)


def confirm_password(d: Deps, uow: IdentityUow, user: User, password: str) -> None:
    """For changes a stolen session must not make. Shares the login's limit, so it can't guess either."""
    check_limit(d, uow, "account", user.email, LOGIN_FAILS_PER_ACCOUNT)
    if not d.hasher.verify(password, user.password_hash):
        record_attempt(d, uow, "account", user.email)
        uow.commit()
        raise ValidationFailed("Das aktuelle Passwort ist falsch.", code="wrong_password")
