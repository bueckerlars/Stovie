"""Administration: users, invites, reset links, settings, audit. Every use case checks the role."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from stovie.modules.identity.application.dto import ClientInfo, CreatedLink
from stovie.modules.identity.application.use_cases.common import (
    MODE_KEY,
    Deps,
    audit,
    registration_mode,
    require_admin,
)
from stovie.modules.identity.domain.model import (
    Actor,
    AuditEvent,
    Invite,
    InvitePurpose,
    RegistrationMode,
    Role,
    User,
    hash_token,
    new_token,
    normalize_email,
)
from stovie.modules.identity.events import UserDeactivated
from stovie.platform.kernel.errors import ConflictError, NotFoundError

INVITE_DEFAULT_DAYS = 7
RESET_TTL = timedelta(hours=1)


class ListUsers:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, actor: Actor, limit: int, after_id: UUID | None) -> list[User]:
        require_admin(actor)
        with self.d.uow() as uow:
            return uow.users.page(limit + 1, after_id)


class UpdateUser:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(
        self, actor: Actor, user_id: UUID, role: Role | None, is_active: bool | None, client: ClientInfo
    ) -> User:
        require_admin(actor)
        d = self.d
        with d.uow() as uow:
            uow.begin_immediate()  # the last-admin check must not race
            user = uow.users.get(user_id)
            if user is None:
                raise NotFoundError()
            loses_admin = (
                user.role is Role.ADMIN and user.is_active and (role == Role.MEMBER or is_active is False)
            )
            if loses_admin and uow.users.count_active_admins() <= 1:
                raise ConflictError("Es muss mindestens einen aktiven Admin geben.", code="last_admin")
            now = d.clock.now()
            if role is not None and role is not user.role:
                audit(
                    d,
                    uow,
                    "role_change",
                    client,
                    actor.id,
                    target=str(user.id),
                    old=user.role.value,
                    new=role.value,
                )
                user.role = role
            if is_active is not None and is_active != user.is_active:
                user.is_active = is_active
                if not is_active:
                    uow.sessions.revoke_user(user.id, now)
                    uow.api_tokens.revoke_user(user.id, now)
                    audit(d, uow, "user_deactivated", client, actor.id, target=str(user.id))
                    uow.collect(UserDeactivated(user_id=user.id))
            uow.users.update(user)
            uow.commit()
            return user


class CreateResetLink:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, actor: Actor, user_id: UUID, client: ClientInfo) -> CreatedLink:
        require_admin(actor)
        d = self.d
        with d.uow() as uow:
            user = uow.users.get(user_id)
            if user is None:
                raise NotFoundError()
            token, now = new_token(), d.clock.now()
            invite = Invite(
                id=d.ids.new_id(),
                token_hash=hash_token(token),
                role=user.role,
                purpose=InvitePurpose.RESET,
                expires_at=now + RESET_TTL,
                created_by=actor.id,
                created_at=now,
                user_id=user.id,
            )
            uow.invites.add(invite)
            audit(d, uow, "reset_link_created", client, actor.id, target=str(user.id))
            uow.commit()
            return CreatedLink(invite, f"{d.base_url}/reset?token={token}")


class CreateInvite:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(
        self, actor: Actor, role: Role, email: str | None, expires_in_days: int, client: ClientInfo
    ) -> CreatedLink:
        require_admin(actor)
        d = self.d
        with d.uow() as uow:
            token, now = new_token(), d.clock.now()
            invite = Invite(
                id=d.ids.new_id(),
                token_hash=hash_token(token),
                role=role,
                purpose=InvitePurpose.INVITE,
                expires_at=now + timedelta(days=expires_in_days),
                created_by=actor.id,
                created_at=now,
                email=normalize_email(email) if email else None,
            )
            uow.invites.add(invite)
            audit(d, uow, "invite_created", client, actor.id, invite_id=str(invite.id), role=role.value)
            uow.commit()
            return CreatedLink(invite, f"{d.base_url}/register?invite={token}")


class ListInvites:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, actor: Actor, limit: int, before_id: UUID | None) -> list[Invite]:
        require_admin(actor)
        with self.d.uow() as uow:
            return uow.invites.page(InvitePurpose.INVITE, limit + 1, before_id)


class RevokeInvite:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, actor: Actor, invite_id: UUID) -> None:
        require_admin(actor)
        with self.d.uow() as uow:
            if not uow.invites.revoke(invite_id, self.d.clock.now()):
                raise NotFoundError()
            uow.commit()


class GetRegistrationMode:
    """Admin read of the setting; `None` as actor is the public capability check."""

    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, actor: Actor | None) -> RegistrationMode:
        if actor is not None:
            require_admin(actor)
        with self.d.uow() as uow:
            return registration_mode(uow)


class UpdateRegistrationMode:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, actor: Actor, mode: RegistrationMode, client: ClientInfo) -> RegistrationMode:
        require_admin(actor)
        with self.d.uow() as uow:
            uow.settings.set(MODE_KEY, mode.value)
            audit(self.d, uow, "settings_changed", client, actor.id, registration_mode=mode.value)
            uow.commit()
            return mode


class ListAudit:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, actor: Actor, limit: int, before_id: UUID | None) -> list[AuditEvent]:
        require_admin(actor)
        with self.d.uow() as uow:
            return uow.audit.page(limit + 1, before_id)
