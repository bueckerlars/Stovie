"""Identity domain: stdlib only. Tokens, email and password rules, plain dataclasses."""

from __future__ import annotations

import hashlib
import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from stovie.platform.kernel.errors import ValidationFailed


class Role(StrEnum):
    ADMIN = "admin"
    MEMBER = "member"


class RegistrationMode(StrEnum):
    OPEN = "open"
    INVITE = "invite"
    CLOSED = "closed"


class InvitePurpose(StrEnum):
    INVITE = "invite"
    RESET = "reset"


class ApiScope(StrEnum):
    """What an API token may do (ADR-0020). Stored as text."""

    MCP_READ = "mcp:read"
    MCP_CREATE = "mcp:create"
    MCP_UPDATE = "mcp:update"
    MCP_DELETE = "mcp:delete"
    MCP_SHARE = "mcp:share"
    MCP_IMPORT = "mcp:import"
    IMPORTS_CREATE = "imports:create"  # REST: POST /api/v1/imports (ADR-0024)


MCP_SCOPES = frozenset(s for s in ApiScope if s.value.startswith("mcp:"))
API_TOKEN_PREFIX = "stv_"  # noqa: S105  recognisable in config files and secret scanners


@dataclass(frozen=True)
class Actor:
    """The authenticated caller. Other modules receive this from `identity.api`."""

    id: UUID
    role: Role

    @property
    def is_admin(self) -> bool:
        return self.role is Role.ADMIN


@dataclass
class User:
    id: UUID
    email: str
    display_name: str
    password_hash: str
    role: Role
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None
    password_changed_at: datetime | None = None
    avatar_key: str | None = None  # of the stored picture
    avatar_thumb_key: str | None = None


@dataclass
class AuthSession:
    id: UUID
    user_id: UUID
    token_hash: str
    family_id: UUID
    expires_at: datetime
    created_at: datetime
    last_used_at: datetime
    user_agent: str = ""
    ip: str = ""
    revoked_at: datetime | None = None


@dataclass
class RefreshToken:
    id: UUID
    family_id: UUID
    user_id: UUID
    token_hash: str
    expires_at: datetime
    persistent: bool
    created_at: datetime
    used_at: datetime | None = None
    revoked_at: datetime | None = None


@dataclass
class Invite:
    """Single-use link token: an invitation to register or a password reset for `user_id`."""

    id: UUID
    token_hash: str
    role: Role
    purpose: InvitePurpose
    expires_at: datetime
    created_by: UUID
    created_at: datetime
    email: str | None = None
    user_id: UUID | None = None
    used_at: datetime | None = None
    revoked_at: datetime | None = None

    def usable(self, now: datetime) -> bool:
        return self.used_at is None and self.revoked_at is None and self.expires_at > now


@dataclass
class ApiToken:
    id: UUID
    user_id: UUID
    name: str
    token_hash: str
    scopes: frozenset[ApiScope]
    created_at: datetime
    expires_at: datetime | None = None
    last_used_at: datetime | None = None
    revoked_at: datetime | None = None

    def usable(self, now: datetime) -> bool:
        return self.revoked_at is None and (self.expires_at is None or self.expires_at > now)


@dataclass
class Passkey:
    """A WebAuthn credential (ADR-0029). The private key never leaves the user's device."""

    id: UUID
    user_id: UUID
    name: str
    credential_id: str  # base64url, as the browser sends it
    public_key: bytes
    sign_count: int
    created_at: datetime
    last_used_at: datetime | None = None

    def is_replay(self, sign_count: int) -> bool:
        """The counter did not grow: possibly a cloned key. Synced passkeys always report 0."""
        return (sign_count > 0 or self.sign_count > 0) and sign_count <= self.sign_count


@dataclass(frozen=True)
class McpAuth:
    """A caller authenticated by token. Its `mcp:*` scopes are already cut down to the admin's ceiling."""

    actor: Actor
    token_id: UUID
    scopes: frozenset[ApiScope]


@dataclass(frozen=True)
class AuditEvent:
    id: UUID
    type: str
    created_at: datetime
    user_id: UUID | None = None
    ip: str = ""
    user_agent: str = ""
    details: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class SessionInfo:
    """One login (token family) as shown in "Aktive Sitzungen"."""

    family_id: UUID
    user_agent: str
    ip: str
    last_used_at: datetime


def new_token() -> str:
    return secrets.token_urlsafe(32)  # 32 random bytes


def hash_token(token: str) -> str:
    """SHA-256 hex. Also used to fingerprint emails and IPs in the rate-limit table."""
    return hashlib.sha256(token.encode()).hexdigest()


# Same rule as valibot's `email()` in the frontend (features/auth/validation.svelte.ts).
_EMAIL = re.compile(r"[\w+-]+(?:\.[\w+-]+)*@[\da-z]+(?:[.-][\da-z]+)*\.[a-z]{2,}", re.ASCII | re.IGNORECASE)


def normalize_email(raw: str) -> str:
    email = raw.strip()
    if len(email) > 254 or not email.isascii() or not _EMAIL.fullmatch(email):
        raise ValidationFailed("Bitte gib eine gültige E-Mail-Adresse an.", code="invalid_email")
    return email.lower()


class PasswordPolicy:
    """NIST 800-63B: length and a common-password list, no composition rules. bcrypt sees 72 bytes only."""

    MIN_LENGTH = 12
    MAX_BYTES = 72

    def __init__(self, common: frozenset[str] = frozenset()) -> None:
        self._common = common

    def check(self, password: str) -> None:
        if len(password) < self.MIN_LENGTH:
            raise ValidationFailed(
                f"Das Passwort muss mindestens {self.MIN_LENGTH} Zeichen lang sein.",
                code="password_too_short",
            )
        if len(password.encode()) > self.MAX_BYTES:
            raise ValidationFailed(
                f"Das Passwort darf höchstens {self.MAX_BYTES} Byte (UTF-8) lang sein. "
                "Sonderzeichen und Umlaute zählen mehrfach. Bitte wähle ein kürzeres Passwort.",
                code="password_too_long",
            )
        if password.lower() in self._common:
            raise ValidationFailed(
                "Dieses Passwort ist zu häufig. Bitte wähle ein anderes.", code="password_common"
            )
