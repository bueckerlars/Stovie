"""Own profile, password and sessions."""

from __future__ import annotations

from collections.abc import Iterable
from uuid import UUID

from stovie.modules.identity.application.dto import AuthContext, ClientInfo
from stovie.modules.identity.application.use_cases.common import (
    Deps,
    audit,
    confirm_password,
)
from stovie.modules.identity.domain.model import SessionInfo, User
from stovie.platform.kernel.errors import NotFoundError, ValidationFailed

MAX_AVATAR_BYTES = 15 * 1024 * 1024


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


class SetAvatar:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, ctx: AuthContext, data: bytes) -> User:
        if len(data) > MAX_AVATAR_BYTES:
            raise ValidationFailed("Das Bild ist größer als 15 MB.", code="image_too_large")
        keys: list[str] = []
        try:
            for image in self.d.process_avatar(data):
                keys.append(self.d.blobs.put(image))
            with self.d.uow() as uow:
                user = uow.users.get(ctx.actor.id)
                if user is None:
                    raise NotFoundError()
                old = (user.avatar_key, user.avatar_thumb_key)
                user.avatar_key, user.avatar_thumb_key = keys
                uow.users.update(user)
                uow.commit()
        except Exception:
            _delete(self.d, keys)
            raise
        _delete(self.d, old)
        return user


class DeleteAvatar:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, ctx: AuthContext) -> User:
        with self.d.uow() as uow:
            user = uow.users.get(ctx.actor.id)
            if user is None:
                raise NotFoundError()
            old = (user.avatar_key, user.avatar_thumb_key)
            user.avatar_key = user.avatar_thumb_key = None
            uow.users.update(user)
            uow.commit()
        _delete(self.d, old)
        return user


def _delete(d: Deps, keys: Iterable[str | None]) -> None:
    for key in keys:
        if key:
            d.blobs.delete(key)


class GetAvatar:
    """Everyone who is logged in may see everyone's picture."""

    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, user_id: UUID, *, thumb: bool = False) -> bytes:
        with self.d.uow() as uow:
            user = uow.users.get(user_id)
        if user is None or user.avatar_key is None:
            raise NotFoundError()
        try:
            return self.d.blobs.get((thumb and user.avatar_thumb_key) or user.avatar_key)
        except KeyError:  # e.g. a database restored without its media
            raise NotFoundError() from None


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
            confirm_password(d, uow, user, current)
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
