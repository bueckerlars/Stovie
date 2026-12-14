"""Personal API tokens for MCP clients (ADR-0020) and REST imports (ADR-0024): own tokens, the admin's
per-user ceiling on `mcp:*` scopes, and authentication of a presented token."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, replace
from datetime import timedelta
from uuid import UUID

from stovie.modules.identity.application.dto import ClientInfo
from stovie.modules.identity.application.ports import IdentityUow
from stovie.modules.identity.application.use_cases.common import Deps, audit, require_admin
from stovie.modules.identity.domain.model import (
    API_TOKEN_PREFIX,
    MCP_SCOPES,
    Actor,
    ApiScope,
    ApiToken,
    McpAuth,
    hash_token,
    new_token,
)
from stovie.platform.kernel.errors import NotFoundError, ValidationFailed

_TOUCH_EVERY = timedelta(minutes=1)


def _ceiling(uow: IdentityUow, user_id: UUID) -> frozenset[ApiScope]:
    limit = uow.api_tokens.ceiling(user_id)
    return MCP_SCOPES if limit is None else limit


def _scopes(scopes: Collection[ApiScope]) -> frozenset[ApiScope]:
    if not scopes:
        raise ValidationFailed("Wähle mindestens ein Recht.", code="scopes_empty")
    return frozenset(scopes)


def _join(scopes: Collection[ApiScope]) -> str:
    return " ".join(sorted(s.value for s in scopes))


@dataclass(frozen=True)
class TokenList:
    tokens: list[ApiToken]
    allowed: frozenset[ApiScope]


class ApiTokens:
    def __init__(self, d: Deps) -> None:
        self.d = d

    def list(self, actor: Actor) -> TokenList:
        with self.d.uow() as uow:
            return TokenList(uow.api_tokens.list_live(actor.id), _ceiling(uow, actor.id))

    def create(
        self,
        actor: Actor,
        name: str,
        scopes: Collection[ApiScope],
        expires_in_days: int | None,
        client: ClientInfo,
    ) -> tuple[ApiToken, str]:
        """Returns the raw token once; only its hash is stored."""
        d, wanted = self.d, _scopes(scopes)
        raw, now = API_TOKEN_PREFIX + new_token(), d.clock.now()
        token = ApiToken(
            id=d.ids.new_id(),
            user_id=actor.id,
            name=name,
            token_hash=hash_token(raw),
            scopes=wanted,
            created_at=now,
            expires_at=None if expires_in_days is None else now + timedelta(days=expires_in_days),
        )
        with d.uow() as uow:
            uow.api_tokens.add(token)
            audit(
                d, uow, "api_token_created", client, actor.id,
                token_id=str(token.id), scopes=_join(wanted),
            )  # fmt: skip
            uow.commit()
        return token, raw

    def set_scopes(
        self, actor: Actor, token_id: UUID, scopes: Collection[ApiScope], client: ClientInfo
    ) -> ApiToken:
        wanted = _scopes(scopes)
        with self.d.uow() as uow:
            token = uow.api_tokens.get(actor.id, token_id)
            if token is None or token.revoked_at is not None:
                raise NotFoundError()
            token = replace(token, scopes=wanted)
            uow.api_tokens.update(token)
            audit(
                self.d, uow, "api_token_changed", client, actor.id,
                token_id=str(token.id), scopes=_join(wanted),
            )  # fmt: skip
            uow.commit()
            return token

    def revoke(self, actor: Actor, token_id: UUID, client: ClientInfo) -> None:
        with self.d.uow() as uow:
            token = uow.api_tokens.get(actor.id, token_id)
            if token is None:
                raise NotFoundError()
            if token.revoked_at is None:
                uow.api_tokens.update(replace(token, revoked_at=self.d.clock.now()))
                audit(self.d, uow, "api_token_revoked", client, actor.id, token_id=str(token.id))
                uow.commit()

    def get_ceiling(self, actor: Actor, user_id: UUID) -> frozenset[ApiScope]:
        require_admin(actor)
        with self.d.uow() as uow:
            if uow.users.get(user_id) is None:
                raise NotFoundError()
            return _ceiling(uow, user_id)

    def set_ceiling(
        self, actor: Actor, user_id: UUID, scopes: Collection[ApiScope], client: ClientInfo
    ) -> frozenset[ApiScope]:
        """An empty set blocks MCP for the user. The ceiling covers only `mcp:*` scopes."""
        require_admin(actor)
        wanted = frozenset(scopes) & MCP_SCOPES
        with self.d.uow() as uow:
            if uow.users.get(user_id) is None:
                raise NotFoundError()
            uow.api_tokens.set_ceiling(user_id, wanted)
            audit(
                self.d, uow, "mcp_ceiling_changed", client, actor.id,
                target=str(user_id), scopes=_join(wanted),
            )  # fmt: skip
            uow.commit()
        return wanted

    def authenticate(self, raw: str) -> McpAuth | None:
        """Read on every call, so revoking and narrowing take effect immediately."""
        now = self.d.clock.now()
        with self.d.uow() as uow:
            token = uow.api_tokens.get_by_hash(hash_token(raw))
            if token is None or not token.usable(now):
                return None
            user = uow.users.get(token.user_id)
            if user is None or not user.is_active:
                return None
            scopes = (token.scopes - MCP_SCOPES) | (token.scopes & _ceiling(uow, user.id))
            if not scopes:
                return None
            if token.last_used_at is None or now - token.last_used_at >= _TOUCH_EVERY:
                uow.api_tokens.update(replace(token, last_used_at=now))
                uow.commit()
            return McpAuth(Actor(user.id, user.role), token.id, scopes)

    def record_call(self, auth: McpAuth, tool: str, target: str, client: ClientInfo) -> None:
        with self.d.uow() as uow:
            audit(
                self.d, uow, "mcp_write", client, auth.actor.id,
                token_id=str(auth.token_id), tool=tool, target=target,
            )  # fmt: skip
            uow.commit()
