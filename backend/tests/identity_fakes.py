"""In-memory fakes for the identity ports (application-layer tests)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import UUID

from recipes_fakes import FakeBlobs
from stovie.modules.identity.application.use_cases.common import Deps
from stovie.modules.identity.domain.model import (
    AuditEvent,
    AuthSession,
    Invite,
    InvitePurpose,
    PasswordPolicy,
    RefreshToken,
    SessionInfo,
    User,
)
from stovie.platform.kernel.events import Event
from stovie.platform.kernel.ids import Uuid7Generator


class FakeClock:
    def __init__(self) -> None:
        self.t = datetime(2026, 1, 1, tzinfo=UTC)

    def now(self) -> datetime:
        return self.t

    def advance(self, **kw: float) -> None:
        self.t += timedelta(**kw)


class FakeHasher:
    dummy_hash = "fake$dummy"

    def hash(self, password: str) -> str:
        return f"fake${password}"

    def verify(self, password: str, hashed: str) -> bool:
        return hashed == f"fake${password}"

    def needs_rehash(self, hashed: str) -> bool:
        return False


class Store:
    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}
        self.sessions: dict[UUID, AuthSession] = {}
        self.refresh: dict[UUID, RefreshToken] = {}
        self.invites: dict[UUID, Invite] = {}
        self.settings: dict[str, str] = {}
        self.audit: list[AuditEvent] = []
        self.attempts: list[tuple[str, str, datetime]] = []
        self.events: list[Event] = []


class _Users:
    def __init__(self, s: Store) -> None:
        self.s = s

    def add(self, user: User) -> None:
        self.s.users[user.id] = user

    def get(self, user_id: UUID) -> User | None:
        return self.s.users.get(user_id)

    def get_by_email(self, email: str) -> User | None:
        return next((u for u in self.s.users.values() if u.email == email.lower()), None)

    def update(self, user: User) -> None:
        self.s.users[user.id] = user

    def count(self) -> int:
        return len(self.s.users)

    def count_active_admins(self) -> int:
        return sum(1 for u in self.s.users.values() if u.role == "admin" and u.is_active)

    def page(self, limit: int, after_id: UUID | None) -> list[User]:
        return sorted(
            (u for u in self.s.users.values() if after_id is None or u.id > after_id), key=lambda u: u.id
        )[:limit]


class _Sessions:
    def __init__(self, s: Store) -> None:
        self.s = s

    def add_session(self, session: AuthSession) -> None:
        self.s.sessions[session.id] = session

    def get_session_by_hash(self, token_hash: str) -> AuthSession | None:
        return next((x for x in self.s.sessions.values() if x.token_hash == token_hash), None)

    def touch(self, session_id: UUID, now: datetime) -> None:
        self.s.sessions[session_id].last_used_at = now

    def add_refresh(self, token: RefreshToken) -> None:
        self.s.refresh[token.id] = token

    def get_refresh_by_hash(self, token_hash: str) -> RefreshToken | None:
        return next((x for x in self.s.refresh.values() if x.token_hash == token_hash), None)

    def consume_refresh(self, token_id: UUID, now: datetime) -> bool:
        t = self.s.refresh[token_id]
        if t.used_at is not None:
            return False
        t.used_at = now
        return True

    def revoke_sessions(self, family_id: UUID, now: datetime) -> None:
        for x in self.s.sessions.values():
            if x.family_id == family_id and x.revoked_at is None:
                x.revoked_at = now

    def revoke_family(self, family_id: UUID, now: datetime) -> None:
        self.revoke_sessions(family_id, now)
        for t in self.s.refresh.values():
            if t.family_id == family_id and t.revoked_at is None:
                t.revoked_at = now

    def revoke_family_of_user(self, user_id: UUID, family_id: UUID, now: datetime) -> bool:
        if not any(t.family_id == family_id and t.user_id == user_id for t in self.s.refresh.values()):
            return False
        self.revoke_family(family_id, now)
        return True

    def revoke_user(self, user_id: UUID, now: datetime, keep_family: UUID | None = None) -> None:
        for x in [*self.s.sessions.values(), *self.s.refresh.values()]:
            if x.user_id == user_id and x.family_id != keep_family and x.revoked_at is None:
                x.revoked_at = now

    def list_families(self, user_id: UUID, now: datetime) -> list[SessionInfo]:
        live = {
            t.family_id
            for t in self.s.refresh.values()
            if t.user_id == user_id and t.used_at is None and t.revoked_at is None and t.expires_at > now
        }
        return [
            SessionInfo(x.family_id, x.user_agent, x.ip, x.last_used_at)
            for x in self.s.sessions.values()
            if x.family_id in live
        ]

    def purge(self, before: datetime) -> None:
        pass


class _Invites:
    def __init__(self, s: Store) -> None:
        self.s = s

    def add(self, invite: Invite) -> None:
        self.s.invites[invite.id] = invite

    def get_by_hash(self, token_hash: str) -> Invite | None:
        return next((i for i in self.s.invites.values() if i.token_hash == token_hash), None)

    def consume(self, invite_id: UUID, now: datetime) -> bool:
        i = self.s.invites[invite_id]
        if i.used_at is not None or i.revoked_at is not None:
            return False
        i.used_at = now
        return True

    def revoke(self, invite_id: UUID, now: datetime) -> bool:
        i = self.s.invites.get(invite_id)
        if i is None or i.used_at is not None or i.revoked_at is not None:
            return False
        i.revoked_at = now
        return True

    def page(self, purpose: InvitePurpose, limit: int, before_id: UUID | None) -> list[Invite]:
        rows = [
            i
            for i in self.s.invites.values()
            if i.purpose == purpose and (before_id is None or i.id < before_id)
        ]
        return sorted(rows, key=lambda i: i.id, reverse=True)[:limit]


class _Settings:
    def __init__(self, s: Store) -> None:
        self.s = s

    def get(self, key: str) -> str | None:
        return self.s.settings.get(key)

    def set(self, key: str, value: str) -> None:
        self.s.settings[key] = value


class _Audit:
    def __init__(self, s: Store) -> None:
        self.s = s

    def add(self, event: AuditEvent) -> None:
        self.s.audit.append(event)

    def page(self, limit: int, before_id: UUID | None) -> list[AuditEvent]:
        return sorted(self.s.audit, key=lambda e: e.id, reverse=True)[:limit]


class _ApiTokens:
    """Only what the non-MCP use cases touch; tokens are tested end to end in test_mcp.py."""

    def __init__(self):
        self.revoked: list = []

    def revoke_user(self, user_id, now):
        self.revoked.append(user_id)


class _Passkeys:
    """Only what the other use cases touch; passkeys are tested end to end in test_passkeys.py."""

    def delete_user(self, user_id):
        pass


class _Attempts:
    def __init__(self, s: Store) -> None:
        self.s = s

    def count(self, key: str, value_hash: str, since: datetime) -> int:
        return sum(1 for k, v, t in self.s.attempts if (k, v) == (key, value_hash) and t >= since)

    def add(self, key: str, value_hash: str, at: datetime) -> None:
        self.s.attempts.append((key, value_hash, at))

    def purge(self, before: datetime) -> None:
        pass


class FakeUow:
    def __init__(self, store: Store) -> None:
        self.store = store
        self.api_tokens = _ApiTokens()
        self.passkeys = _Passkeys()
        self.users, self.sessions, self.invites = _Users(store), _Sessions(store), _Invites(store)
        self.settings, self.audit, self.attempts = _Settings(store), _Audit(store), _Attempts(store)
        self._events: list[Event] = []

    def begin_immediate(self) -> None:
        pass

    def collect(self, event: Event) -> None:
        self._events.append(event)

    def commit(self) -> None:
        self.store.events += self._events
        self._events = []

    def rollback(self) -> None:
        self._events = []

    def __enter__(self) -> FakeUow:
        return self

    def __exit__(self, *exc: object) -> None:
        pass


def make_deps(store: Store | None = None, clock: FakeClock | None = None) -> tuple[Deps, Store, FakeClock]:
    store, clock = store or Store(), clock or FakeClock()
    deps = Deps(
        uow=lambda: FakeUow(store),  # type: ignore[arg-type,return-value]
        hasher=FakeHasher(),
        clock=clock,
        ids=Uuid7Generator(),
        policy=PasswordPolicy(frozenset({"password1234"})),
        base_url="http://localhost:8000",
        passkeys=SimpleNamespace(available=False),  # type: ignore[arg-type]
        blobs=FakeBlobs(),
        process_avatar=lambda data: (b"square:" + data, b"thumb:" + data),
    )
    return deps, store, clock
