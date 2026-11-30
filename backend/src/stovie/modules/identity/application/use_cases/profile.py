"""Own profile, password and sessions."""

from __future__ import annotations

from uuid import UUID

from stovie.modules.identity.application.dto import AuthContext, ClientInfo
from stovie.modules.identity.application.use_cases.common import (
    LOGIN_FAILS_PER_ACCOUNT,
    Deps,
    audit,
    check_limit,
    record_attempt,
)
from stovie.modules.identity.domain.model import SessionInfo, User
from stovie.platform.kernel.errors import NotFoundError, ValidationFailed


class GetMe:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, ctx: AuthContext) -> User:
        with self.d.uow() as uow:
            user = uow.users.get(ctx.actor.id)
            if user is None:
                raise NotFoundError()
            return user


class UpdateProfile:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, ctx: AuthContext, display_name: str) -> User:
        with self.d.uow() as uow:
            user = uow.users.get(ctx.actor.id)
            if user is None:
                raise NotFoundError()
            user.display_name = display_name.strip()
            uow.users.update(user)
            uow.commit()
            return user


class ChangePassword:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, ctx: AuthContext, current: str, new: str, client: ClientInfo) -> None:
        d = self.d
        d.policy.check(new)
        with d.uow() as uow:
            user = uow.users.get(ctx.actor.id)
            if user is None:
                raise NotFoundError()
            check_limit(
                d, uow, "account", user.email, LOGIN_FAILS_PER_ACCOUNT
            )  # a stolen session can't guess
            if not d.hasher.verify(current, user.password_hash):
                record_attempt(d, uow, "account", user.email)
                uow.commit()
                raise ValidationFailed("Das aktuelle Passwort ist falsch.", code="wrong_password")
            now = d.clock.now()
            user.password_hash, user.password_changed_at = d.hasher.hash(new), now
            uow.users.update(user)
            uow.sessions.revoke_user(user.id, now, keep_family=ctx.family_id)
            audit(d, uow, "password_change", client, user.id)
            uow.commit()


class ListSessions:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, ctx: AuthContext) -> list[SessionInfo]:
        with self.d.uow() as uow:
            return uow.sessions.list_families(ctx.actor.id, self.d.clock.now())


class RevokeSession:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, ctx: AuthContext, family_id: UUID) -> None:
        with self.d.uow() as uow:
            if not uow.sessions.revoke_family_of_user(ctx.actor.id, family_id, self.d.clock.now()):
                raise NotFoundError()
            uow.commit()
