"""Setup, registration, login, refresh, logout, reset, status (SPEC 3.7)."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from stovie.modules.identity.application.dto import (
    AuthContext,
    ClientInfo,
    IssuedTokens,
    LoginResult,
    StatusResult,
)
from stovie.modules.identity.application.use_cases.common import (
    INVALID_CREDENTIALS,
    LOGIN_FAILS_PER_ACCOUNT,
    LOGIN_FAILS_PER_IP,
    MODE_KEY,
    RATE_WINDOW,
    SIGNUPS_PER_IP,
    Deps,
    audit,
    check_limit,
    issue_tokens,
    record_attempt,
    registration_mode,
)
from stovie.modules.identity.domain.model import (
    Actor,
    InvitePurpose,
    RegistrationMode,
    Role,
    User,
    hash_token,
    normalize_email,
)
from stovie.modules.identity.events import UserRegistered
from stovie.platform.kernel.errors import UnauthenticatedError, ValidationFailed

_INVALID_INVITE = "Die Einladung ist ungültig oder abgelaufen."
_INVALID_LINK = "Der Link ist ungültig oder abgelaufen."


def _new_user(d: Deps, email: str, password_hash: str, display_name: str, role: Role) -> User:
    return User(
        id=d.ids.new_id(),
        email=email,
        display_name=display_name.strip(),
        password_hash=password_hash,
        role=role,
        is_active=True,
        created_at=d.clock.now(),
        password_changed_at=d.clock.now(),
    )


class Register:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(
        self, email: str, password: str, display_name: str, invite_token: str | None, client: ClientInfo
    ) -> None:
        """Returns silently for an existing email so the response does not reveal it."""
        d = self.d
        email = normalize_email(email)
        d.policy.check(password)
        with d.uow() as uow:
            check_limit(d, uow, "register", client.ip, SIGNUPS_PER_IP)
            record_attempt(d, uow, "register", client.ip)
            uow.commit()  # the attempt counts even when the request fails below
            if uow.users.count() == 0:
                raise ValidationFailed("Die Einrichtung ist noch nicht abgeschlossen.", code="setup_required")
            mode = registration_mode(uow)
            if mode is RegistrationMode.CLOSED:
                raise ValidationFailed("Die Registrierung ist geschlossen.", code="registration_closed")
            invite = uow.invites.get_by_hash(hash_token(invite_token)) if invite_token else None
            if invite_token:
                if (
                    invite is None
                    or invite.purpose is not InvitePurpose.INVITE
                    or not invite.usable(d.clock.now())
                    or (invite.email is not None and invite.email != email)
                ):
                    raise ValidationFailed(_INVALID_INVITE, code="invalid_invite")
            elif mode is not RegistrationMode.OPEN:
                raise ValidationFailed(
                    "Für die Registrierung brauchst du eine Einladung.", code="invite_required"
                )
            hashed = d.hasher.hash(password)  # also for duplicates, so timing matches
            if uow.users.get_by_email(email) is not None:
                return
            if invite is not None and not uow.invites.consume(invite.id, d.clock.now()):
                raise ValidationFailed(_INVALID_INVITE, code="invalid_invite")  # lost the race
            user = _new_user(d, email, hashed, display_name, invite.role if invite else Role.MEMBER)
            uow.users.add(user)
            if invite is not None:
                audit(d, uow, "invite_used", client, user.id, invite_id=str(invite.id))
            uow.collect(UserRegistered(user_id=user.id, role=user.role.value))
            uow.commit()


class Setup:
    def __init__(self, d: Deps, register: Register) -> None:
        self.d, self.register = d, register

    def execute(self, email: str, password: str, display_name: str, client: ClientInfo) -> None:
        d = self.d
        email = normalize_email(email)
        d.policy.check(password)
        hashed = d.hasher.hash(password)  # before taking the write lock
        with d.uow() as uow:
            uow.begin_immediate()  # count check and insert under one SQLite write lock
            check_limit(d, uow, "setup", client.ip, SIGNUPS_PER_IP)
            record_attempt(d, uow, "setup", client.ip)
            if uow.users.count() == 0:
                user = _new_user(d, email, hashed, display_name, Role.ADMIN)
                uow.users.add(user)
                uow.settings.set(MODE_KEY, RegistrationMode.INVITE.value)
                audit(d, uow, "setup", client, user.id)
                uow.collect(UserRegistered(user_id=user.id, role=user.role.value))
                uow.commit()
                return
            uow.commit()
        self.register.execute(email, password, display_name, None, client)  # lost the race: normal signup


class Login:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, email: str, password: str, remember_me: bool, client: ClientInfo) -> LoginResult:
        d = self.d
        email = email.strip().lower()
        with d.uow() as uow:
            check_limit(d, uow, "account", email, LOGIN_FAILS_PER_ACCOUNT)
            check_limit(d, uow, "ip", client.ip, LOGIN_FAILS_PER_IP)
            user = uow.users.get_by_email(email)
            # always verify against some hash: unknown emails cost the same time
            valid = d.hasher.verify(password, user.password_hash if user else d.hasher.dummy_hash)
            if user is None or not user.is_active or not valid:
                record_attempt(d, uow, "account", email)
                record_attempt(d, uow, "ip", client.ip)
                audit(d, uow, "login_failed", client, user.id if user else None)
                uow.commit()
                raise UnauthenticatedError(INVALID_CREDENTIALS, code="invalid_credentials")
            now = d.clock.now()
            if d.hasher.needs_rehash(user.password_hash):
                user.password_hash = d.hasher.hash(password)
            user.last_login_at = now
            uow.users.update(user)
            tokens, _ = issue_tokens(d, uow, user, remember_me, client)  # always a new family and session id
            uow.sessions.purge(now - RATE_WINDOW)
            uow.attempts.purge(now - RATE_WINDOW)
            audit(d, uow, "login", client, user.id)
            uow.commit()
            return LoginResult(user, tokens)


class Refresh:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, refresh_token: str, client: ClientInfo) -> IssuedTokens:
        d = self.d
        with d.uow() as uow:
            now = d.clock.now()
            token = uow.sessions.get_refresh_by_hash(hash_token(refresh_token))
            if token is None or token.revoked_at is not None or token.expires_at <= now:
                raise UnauthenticatedError()
            if token.used_at is not None or not uow.sessions.consume_refresh(token.id, now):
                # a consumed token came back: assume theft, end the whole family
                uow.sessions.revoke_family(token.family_id, now)
                audit(d, uow, "refresh_reuse", client, token.user_id)
                uow.commit()
                raise UnauthenticatedError()
            user = uow.users.get(token.user_id)
            if user is None or not user.is_active:
                uow.sessions.revoke_family(token.family_id, now)
                uow.commit()
                raise UnauthenticatedError()
            uow.sessions.revoke_sessions(token.family_id, now)
            tokens, _ = issue_tokens(d, uow, user, token.persistent, client, token.family_id)
            uow.commit()
            return tokens


class Authenticate:
    """Resolves an access token to the caller. None when missing, expired, revoked or deactivated."""

    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, session_token: str | None) -> AuthContext | None:
        if not session_token:
            return None
        d = self.d
        with d.uow() as uow:
            now = d.clock.now()
            s = uow.sessions.get_session_by_hash(hash_token(session_token))
            if s is None or s.revoked_at is not None or s.expires_at <= now:
                return None
            user = uow.users.get(s.user_id)
            if user is None or not user.is_active:
                return None
            if now - s.last_used_at > timedelta(minutes=1):  # at most one write a minute
                uow.sessions.touch(s.id, now)
                uow.commit()
            return AuthContext(Actor(user.id, user.role), s.id, s.family_id)


class Logout:
    """Ends the current login. Works with either cookie, so an expired access token does not block it."""

    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, session_token: str | None, refresh_token: str | None) -> None:
        d = self.d
        with d.uow() as uow:
            family: UUID | None = None
            if session_token and (s := uow.sessions.get_session_by_hash(hash_token(session_token))):
                family = s.family_id
            elif refresh_token and (r := uow.sessions.get_refresh_by_hash(hash_token(refresh_token))):
                family = r.family_id
            if family is not None:
                uow.sessions.revoke_family(family, d.clock.now())
                uow.commit()


class LogoutAll:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, ctx: AuthContext) -> None:
        with self.d.uow() as uow:
            uow.sessions.revoke_user(ctx.actor.id, self.d.clock.now())
            uow.commit()


class ResetPassword:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def execute(self, reset_token: str, new_password: str, client: ClientInfo) -> None:
        d = self.d
        d.policy.check(new_password)
        hashed = d.hasher.hash(new_password)
        with d.uow() as uow:
            check_limit(d, uow, "reset", client.ip, SIGNUPS_PER_IP)
            record_attempt(d, uow, "reset", client.ip)
            uow.commit()
            now = d.clock.now()
            invite = uow.invites.get_by_hash(hash_token(reset_token))
            if invite is None or invite.purpose is not InvitePurpose.RESET or not invite.usable(now):
                raise ValidationFailed(_INVALID_LINK, code="invalid_link")
            user = uow.users.get(invite.user_id) if invite.user_id else None
            if user is None or not user.is_active or not uow.invites.consume(invite.id, now):
                raise ValidationFailed(_INVALID_LINK, code="invalid_link")
            user.password_hash, user.password_changed_at = hashed, now
            uow.users.update(user)
            uow.sessions.revoke_user(user.id, now)
            uow.api_tokens.revoke_user(user.id, now)
            audit(d, uow, "password_reset", client, user.id)
            uow.commit()


class GetStatus:
    def __init__(self, d: Deps, authenticate: Authenticate) -> None:
        self.d, self.authenticate = d, authenticate

    def execute(self, session_token: str | None) -> StatusResult:
        ctx = self.authenticate.execute(session_token)
        with self.d.uow() as uow:
            return StatusResult(
                setup_required=uow.users.count() == 0,
                registration_mode=registration_mode(uow),
                user=uow.users.get(ctx.actor.id) if ctx else None,
            )
