"""SQLAlchemy tables and repositories for identity. Domain objects are mapped by field name."""

from __future__ import annotations

import json
from collections.abc import Collection
from dataclasses import fields
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    TypeDecorator,
    Uuid,
    delete,
    func,
    select,
    text,
    update,
)
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from stovie.modules.identity.domain.model import (
    ApiScope,
    ApiToken,
    AuditEvent,
    AuthSession,
    Invite,
    InvitePurpose,
    Passkey,
    RefreshToken,
    Role,
    SessionInfo,
    User,
)
from stovie.platform.kernel.events import EventBus
from stovie.platform.persistence import Base
from stovie.platform.persistence.engine import SqlAlchemyUnitOfWork


class UtcDateTime(TypeDecorator[datetime]):
    """SQLite has no time zones: store naive UTC, return aware UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        return None if value is None else value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


class UserRow(Base):
    __tablename__ = "users"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    email: Mapped[str] = mapped_column(String(254, collation="NOCASE"), unique=True)
    display_name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(16))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    last_login_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    password_changed_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    avatar_key: Mapped[str | None] = mapped_column(String(35), nullable=True)
    avatar_thumb_key: Mapped[str | None] = mapped_column(String(35), nullable=True)


class SessionRow(Base):
    __tablename__ = "sessions"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    family_id: Mapped[UUID] = mapped_column(Uuid, index=True)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    user_agent: Mapped[str] = mapped_column(String(256), default="")
    ip: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    last_used_at: Mapped[datetime] = mapped_column(UtcDateTime)


class RefreshTokenRow(Base):
    __tablename__ = "refresh_tokens"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    family_id: Mapped[UUID] = mapped_column(Uuid, index=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)
    used_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    persistent: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class InviteRow(Base):
    __tablename__ = "invites"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    role: Mapped[str] = mapped_column(String(16))
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    purpose: Mapped[str] = mapped_column(String(16))
    user_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)
    used_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    created_by: Mapped[UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class ApiTokenRow(Base):
    __tablename__ = "api_tokens"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    scopes: Mapped[str] = mapped_column(Text)  # space separated
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    expires_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class McpLimitRow(Base):
    """The admin's ceiling per user. No row: everything is allowed."""

    __tablename__ = "mcp_limits"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    scopes: Mapped[str] = mapped_column(Text)


class PasskeyRow(Base):
    __tablename__ = "passkeys"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    credential_id: Mapped[str] = mapped_column(Text, unique=True)
    public_key: Mapped[bytes] = mapped_column(LargeBinary)
    sign_count: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
    last_used_at: Mapped[datetime | None] = mapped_column(UtcDateTime, nullable=True)


class PasskeyChallengeRow(Base):
    """Open WebAuthn ceremonies. `user_id` is set while adding a passkey and null for a login."""

    __tablename__ = "passkey_challenges"
    challenge_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)


class AppSettingRow(Base):
    __tablename__ = "app_settings"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class AuditEventRow(Base):
    __tablename__ = "audit_events"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    type: Mapped[str] = mapped_column(String(48))
    ip: Mapped[str] = mapped_column(String(64), default="")
    user_agent: Mapped[str] = mapped_column(String(256), default="")
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)


class LoginAttemptRow(Base):
    __tablename__ = "login_attempts"
    __table_args__ = (Index("ix_login_attempts_lookup", "key", "value_hash", "attempted_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(16))  # account | ip | register | setup | reset | passkey
    value_hash: Mapped[str] = mapped_column(String(64))
    attempted_at: Mapped[datetime] = mapped_column(UtcDateTime)


_ENUMS: dict[str, type[StrEnum]] = {"role": Role, "purpose": InvitePurpose}


def _to_domain[T](cls: type[T], row: Any) -> T:
    values = {f.name: getattr(row, f.name) for f in fields(cls)}  # type: ignore[arg-type]
    for name, enum in _ENUMS.items():
        if name in values:
            values[name] = enum(values[name])
    return cls(**values)


def _to_row(row_cls: type[Base], obj: Any) -> Any:
    values = {f.name: getattr(obj, f.name) for f in fields(obj)}
    return row_cls(**{k: (v.value if isinstance(v, StrEnum) else v) for k, v in values.items()})


def _apply(row: Any, obj: Any) -> None:
    for f in fields(obj):
        v = getattr(obj, f.name)
        setattr(row, f.name, v.value if isinstance(v, StrEnum) else v)


class SqlUserRepository:
    def __init__(self, s: Session) -> None:
        self.s = s

    def add(self, user: User) -> None:
        self.s.add(_to_row(UserRow, user))
        self.s.flush()

    def get(self, user_id: UUID) -> User | None:
        row = self.s.get(UserRow, user_id)
        return _to_domain(User, row) if row else None

    def get_by_email(self, email: str) -> User | None:
        row = self.s.scalars(select(UserRow).where(UserRow.email == email)).first()
        return _to_domain(User, row) if row else None

    def update(self, user: User) -> None:
        row = self.s.get(UserRow, user.id)
        if row is not None:
            _apply(row, user)
            self.s.flush()

    def count(self) -> int:
        return self.s.scalar(select(func.count()).select_from(UserRow)) or 0

    def count_active_admins(self) -> int:
        q = select(func.count()).select_from(UserRow).where(UserRow.role == "admin", UserRow.is_active)
        return self.s.scalar(q) or 0

    def page(self, limit: int, after_id: UUID | None) -> list[User]:
        q = select(UserRow).order_by(UserRow.id).limit(limit)  # UUIDv7: id order is creation order
        if after_id is not None:
            q = q.where(UserRow.id > after_id)
        return [_to_domain(User, r) for r in self.s.scalars(q)]


class SqlSessionRepository:
    def __init__(self, s: Session) -> None:
        self.s = s

    def add_session(self, session: AuthSession) -> None:
        self.s.add(_to_row(SessionRow, session))
        self.s.flush()

    def get_session_by_hash(self, token_hash: str) -> AuthSession | None:
        row = self.s.scalars(select(SessionRow).where(SessionRow.token_hash == token_hash)).first()
        return _to_domain(AuthSession, row) if row else None

    def touch(self, session_id: UUID, now: datetime) -> None:
        self.s.execute(update(SessionRow).where(SessionRow.id == session_id).values(last_used_at=now))

    def add_refresh(self, token: RefreshToken) -> None:
        self.s.add(_to_row(RefreshTokenRow, token))
        self.s.flush()

    def get_refresh_by_hash(self, token_hash: str) -> RefreshToken | None:
        row = self.s.scalars(select(RefreshTokenRow).where(RefreshTokenRow.token_hash == token_hash)).first()
        return _to_domain(RefreshToken, row) if row else None

    def consume_refresh(self, token_id: UUID, now: datetime) -> bool:
        res = self.s.execute(
            update(RefreshTokenRow)
            .where(RefreshTokenRow.id == token_id, RefreshTokenRow.used_at.is_(None))
            .values(used_at=now)
        )
        return res.rowcount == 1  # type: ignore[attr-defined,no-any-return]

    def revoke_sessions(self, family_id: UUID, now: datetime) -> None:
        self.s.execute(
            update(SessionRow)
            .where(SessionRow.family_id == family_id, SessionRow.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    def revoke_family(self, family_id: UUID, now: datetime) -> None:
        self.revoke_sessions(family_id, now)
        self.s.execute(
            update(RefreshTokenRow)
            .where(RefreshTokenRow.family_id == family_id, RefreshTokenRow.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    def revoke_family_of_user(self, user_id: UUID, family_id: UUID, now: datetime) -> bool:
        owned = self.s.scalar(
            select(func.count())
            .select_from(RefreshTokenRow)
            .where(RefreshTokenRow.family_id == family_id, RefreshTokenRow.user_id == user_id)
        )
        if not owned:
            return False
        self.revoke_family(family_id, now)
        return True

    def revoke_user(self, user_id: UUID, now: datetime, keep_family: UUID | None = None) -> None:
        for table in (SessionRow, RefreshTokenRow):
            q = update(table).where(table.user_id == user_id, table.revoked_at.is_(None))
            if keep_family is not None:
                q = q.where(table.family_id != keep_family)
            self.s.execute(q.values(revoked_at=now))

    def list_families(self, user_id: UUID, now: datetime) -> list[SessionInfo]:
        live = select(RefreshTokenRow.family_id).where(
            RefreshTokenRow.user_id == user_id,
            RefreshTokenRow.used_at.is_(None),
            RefreshTokenRow.revoked_at.is_(None),
            RefreshTokenRow.expires_at > now,
        )
        rows = self.s.scalars(
            select(SessionRow).where(SessionRow.family_id.in_(live)).order_by(SessionRow.created_at.desc())
        )
        latest: dict[UUID, SessionInfo] = {}
        for r in rows:  # newest session of each family carries the device info
            latest.setdefault(r.family_id, SessionInfo(r.family_id, r.user_agent, r.ip, r.last_used_at))
        return sorted(latest.values(), key=lambda i: i.last_used_at, reverse=True)

    def purge(self, before: datetime) -> None:
        self.s.execute(delete(SessionRow).where(SessionRow.expires_at < before))
        self.s.execute(delete(RefreshTokenRow).where(RefreshTokenRow.expires_at < before))


def _parse_scopes(raw: str) -> frozenset[ApiScope]:
    return frozenset(ApiScope(s) for s in raw.split() if s in ApiScope)


def _dump_scopes(scopes: frozenset[ApiScope]) -> str:
    return " ".join(sorted(s.value for s in scopes))


def _token(row: ApiTokenRow) -> ApiToken:
    return ApiToken(
        row.id, row.user_id, row.name, row.token_hash, _parse_scopes(row.scopes), row.created_at,
        row.expires_at, row.last_used_at, row.revoked_at,
    )  # fmt: skip


class SqlApiTokenRepository:
    def __init__(self, s: Session) -> None:
        self.s = s

    def add(self, token: ApiToken) -> None:
        values = {f.name: getattr(token, f.name) for f in fields(token)}
        self.s.add(ApiTokenRow(**values | {"scopes": _dump_scopes(token.scopes)}))
        self.s.flush()

    def get_by_hash(self, token_hash: str) -> ApiToken | None:
        row = self.s.scalars(select(ApiTokenRow).where(ApiTokenRow.token_hash == token_hash)).first()
        return _token(row) if row else None

    def get(self, user_id: UUID, token_id: UUID) -> ApiToken | None:
        row = self.s.get(ApiTokenRow, token_id)
        return _token(row) if row and row.user_id == user_id else None

    def update(self, token: ApiToken) -> None:
        self.s.execute(
            update(ApiTokenRow)
            .where(ApiTokenRow.id == token.id)
            .values(
                scopes=_dump_scopes(token.scopes),
                last_used_at=token.last_used_at,
                revoked_at=token.revoked_at,
            )
        )

    def list_live(self, user_id: UUID) -> list[ApiToken]:
        q = (
            select(ApiTokenRow)
            .where(ApiTokenRow.user_id == user_id, ApiTokenRow.revoked_at.is_(None))
            .order_by(ApiTokenRow.id.desc())
        )
        return [_token(r) for r in self.s.scalars(q)]

    def revoke_user(self, user_id: UUID, now: datetime) -> None:
        self.s.execute(
            update(ApiTokenRow)
            .where(ApiTokenRow.user_id == user_id, ApiTokenRow.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    def ceiling(self, user_id: UUID) -> frozenset[ApiScope] | None:
        row = self.s.get(McpLimitRow, user_id)
        return None if row is None else _parse_scopes(row.scopes)

    def set_ceiling(self, user_id: UUID, scopes: frozenset[ApiScope]) -> None:
        self.s.merge(McpLimitRow(user_id=user_id, scopes=_dump_scopes(scopes)))
        self.s.flush()


class SqlPasskeyRepository:
    def __init__(self, s: Session) -> None:
        self.s = s

    def add(self, passkey: Passkey) -> None:
        self.s.add(_to_row(PasskeyRow, passkey))
        self.s.flush()

    def get_by_credential(self, credential_id: str) -> Passkey | None:
        row = self.s.scalars(select(PasskeyRow).where(PasskeyRow.credential_id == credential_id)).first()
        return _to_domain(Passkey, row) if row else None

    def list(self, user_id: UUID) -> list[Passkey]:
        q = select(PasskeyRow).where(PasskeyRow.user_id == user_id).order_by(PasskeyRow.id.desc())
        return [_to_domain(Passkey, r) for r in self.s.scalars(q)]

    def mark_used(self, passkey: Passkey, sign_count: int, now: datetime) -> bool:
        res = self.s.execute(
            update(PasskeyRow)
            .where(PasskeyRow.id == passkey.id, PasskeyRow.sign_count == passkey.sign_count)
            .values(sign_count=sign_count, last_used_at=now)
        )
        return res.rowcount == 1  # type: ignore[attr-defined,no-any-return]

    def delete(self, user_id: UUID, passkey_id: UUID) -> bool:
        res = self.s.execute(
            delete(PasskeyRow).where(PasskeyRow.id == passkey_id, PasskeyRow.user_id == user_id)
        )
        return res.rowcount == 1  # type: ignore[attr-defined,no-any-return]

    def delete_user(self, user_id: UUID) -> None:
        self.s.execute(delete(PasskeyRow).where(PasskeyRow.user_id == user_id))

    def add_challenge(self, challenge_hash: str, user_id: UUID | None, expires_at: datetime) -> None:
        self.s.add(PasskeyChallengeRow(challenge_hash=challenge_hash, user_id=user_id, expires_at=expires_at))
        self.s.flush()

    def take_challenge(self, challenge_hash: str, user_id: UUID | None, now: datetime) -> bool:
        res = self.s.execute(
            delete(PasskeyChallengeRow).where(
                PasskeyChallengeRow.challenge_hash == challenge_hash,
                PasskeyChallengeRow.user_id == user_id,  # None compiles to IS NULL
                PasskeyChallengeRow.expires_at > now,
            )
        )
        return res.rowcount == 1  # type: ignore[attr-defined,no-any-return]

    def purge_challenges(self, now: datetime) -> None:
        self.s.execute(delete(PasskeyChallengeRow).where(PasskeyChallengeRow.expires_at <= now))


class SqlInviteRepository:
    def __init__(self, s: Session) -> None:
        self.s = s

    def add(self, invite: Invite) -> None:
        self.s.add(_to_row(InviteRow, invite))
        self.s.flush()

    def get_by_hash(self, token_hash: str) -> Invite | None:
        row = self.s.scalars(select(InviteRow).where(InviteRow.token_hash == token_hash)).first()
        return _to_domain(Invite, row) if row else None

    def consume(self, invite_id: UUID, now: datetime) -> bool:
        res = self.s.execute(
            update(InviteRow)
            .where(InviteRow.id == invite_id, InviteRow.used_at.is_(None), InviteRow.revoked_at.is_(None))
            .values(used_at=now)
        )
        return res.rowcount == 1  # type: ignore[attr-defined,no-any-return]

    def revoke(self, invite_id: UUID, now: datetime) -> bool:
        res = self.s.execute(
            update(InviteRow)
            .where(InviteRow.id == invite_id, InviteRow.used_at.is_(None), InviteRow.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        return res.rowcount == 1  # type: ignore[attr-defined,no-any-return]

    def page(self, purpose: InvitePurpose, limit: int, before_id: UUID | None) -> list[Invite]:
        q = (
            select(InviteRow)
            .where(InviteRow.purpose == purpose.value)
            .order_by(InviteRow.id.desc())
            .limit(limit)
        )
        if before_id is not None:
            q = q.where(InviteRow.id < before_id)
        return [_to_domain(Invite, r) for r in self.s.scalars(q)]


class SqlSettingsRepository:
    def __init__(self, s: Session) -> None:
        self.s = s

    def get(self, key: str) -> str | None:
        row = self.s.get(AppSettingRow, key)
        return row.value if row else None

    def set(self, key: str, value: str) -> None:
        row = self.s.get(AppSettingRow, key)
        if row is None:
            self.s.add(AppSettingRow(key=key, value=value))
        else:
            row.value = value
        self.s.flush()


class SqlAuditLog:
    def __init__(self, s: Session) -> None:
        self.s = s

    def add(self, event: AuditEvent) -> None:
        self.s.add(
            AuditEventRow(
                id=event.id,
                user_id=event.user_id,
                type=event.type,
                ip=event.ip,
                user_agent=event.user_agent,
                details_json=json.dumps(event.details),
                created_at=event.created_at,
            )
        )
        self.s.flush()

    def page(self, limit: int, before_id: UUID | None) -> list[AuditEvent]:
        q = select(AuditEventRow).order_by(AuditEventRow.id.desc()).limit(limit)
        if before_id is not None:
            q = q.where(AuditEventRow.id < before_id)
        return [
            AuditEvent(r.id, r.type, r.created_at, r.user_id, r.ip, r.user_agent, json.loads(r.details_json))
            for r in self.s.scalars(q)
        ]


class SqlAttemptRepository:
    def __init__(self, s: Session) -> None:
        self.s = s

    def count(self, key: str, value_hash: str, since: datetime) -> int:
        q = (
            select(func.count())
            .select_from(LoginAttemptRow)
            .where(
                LoginAttemptRow.key == key,
                LoginAttemptRow.value_hash == value_hash,
                LoginAttemptRow.attempted_at >= since,
            )
        )
        return self.s.scalar(q) or 0

    def add(self, key: str, value_hash: str, at: datetime) -> None:
        self.s.add(LoginAttemptRow(key=key, value_hash=value_hash, attempted_at=at))
        self.s.flush()

    def purge(self, before: datetime) -> None:
        self.s.execute(delete(LoginAttemptRow).where(LoginAttemptRow.attempted_at < before))


class SqlIdentityUow(SqlAlchemyUnitOfWork):
    def __init__(self, session_factory: sessionmaker[Session], bus: EventBus) -> None:
        super().__init__(session_factory, bus)
        self.users = SqlUserRepository(self.session)
        self.sessions = SqlSessionRepository(self.session)
        self.api_tokens = SqlApiTokenRepository(self.session)
        self.passkeys = SqlPasskeyRepository(self.session)
        self.invites = SqlInviteRepository(self.session)
        self.settings = SqlSettingsRepository(self.session)
        self.audit = SqlAuditLog(self.session)
        self.attempts = SqlAttemptRepository(self.session)

    def begin_immediate(self) -> None:
        self.session.execute(text("BEGIN IMMEDIATE"))  # constant statement, no user input


class SqlUserDirectory:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def display_names(self, user_ids: Collection[UUID]) -> dict[UUID, str]:
        if not user_ids:
            return {}
        with self._sessions() as session:
            rows = session.execute(
                select(UserRow.id, UserRow.display_name).where(UserRow.id.in_(list(user_ids)))
            )
            return {r.id: r.display_name for r in rows}
