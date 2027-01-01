"""Identity routes under /api/v1: /auth (public), /me and /admin. Thin: parse, call use case."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, UploadFile
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    computed_field,
)

from stovie.modules.identity.adapters.inbound import web
from stovie.modules.identity.adapters.inbound.web import WebConfig
from stovie.modules.identity.application.dto import AuthContext, ClientInfo
from stovie.modules.identity.application.use_cases import IdentityServices
from stovie.modules.identity.application.use_cases.profile import MAX_AVATAR_BYTES
from stovie.modules.identity.domain.model import Actor, ApiScope, ApiToken, RegistrationMode, Role
from stovie.platform.http.app import API_PREFIX
from stovie.platform.http.auth import PublicRouter
from stovie.platform.http.paging import Page, PageParams, decode_cursor, encode_cursor, page_params
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.errors import UnauthenticatedError, ValidationFailed

Email = Annotated[str, StringConstraints(min_length=3, max_length=254)]
Password = Annotated[str, StringConstraints(min_length=1, max_length=256)]
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Token = Annotated[str, StringConstraints(min_length=1, max_length=128)]


def _credential_size(value: dict[str, Any]) -> dict[str, Any]:
    if len(json.dumps(value)) > 16_384:
        raise ValueError("credential too large")
    return value


# What `PublicKeyCredential.toJSON()` returns. Browsers add fields of their own, so only the size is checked
# here; the WebAuthn library parses it.
Credential = Annotated[dict[str, Any], AfterValidator(_credential_size)]


class Req(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SetupIn(Req):
    email: Email
    password: Password
    display_name: DisplayName


class RegisterIn(SetupIn):
    invite_token: Token | None = None


class LoginIn(Req):
    email: Email
    password: Password
    remember_me: bool = False


class PasskeyLoginIn(Req):
    credential: Credential
    remember_me: bool = False


class PasskeyOptionsIn(Req):
    current_password: Password


class PasskeyIn(Req):
    name: DisplayName
    credential: Credential


class ResetIn(Req):
    reset_token: Token
    new_password: Password


class ProfileIn(Req):
    display_name: DisplayName


class PasswordIn(Req):
    current_password: Password
    new_password: Password


class UserPatchIn(Req):
    role: Role | None = None
    is_active: bool | None = None


class InviteIn(Req):
    role: Role = Role.MEMBER
    email: Email | None = None
    expires_in_days: int = Field(7, ge=1, le=90)


class SettingsIn(Req):
    registration_mode: RegistrationMode


class ApiTokenIn(Req):
    name: DisplayName
    scopes: set[ApiScope] = Field(min_length=1)
    expires_in_days: Literal[30, 90, 365] | None = 90  # null: never


class ScopesIn(Req):
    scopes: set[ApiScope]


class ScopesOut(BaseModel):
    scopes: list[ApiScope]


class ApiTokenOut(Out):
    id: UUID
    name: str
    scopes: list[ApiScope]
    created_at: datetime
    expires_at: datetime | None
    last_used_at: datetime | None

    @classmethod
    def of(cls, t: ApiToken) -> ApiTokenOut:
        return cls(
            id=t.id, name=t.name, scopes=sorted(t.scopes), created_at=t.created_at,
            expires_at=t.expires_at, last_used_at=t.last_used_at,
        )  # fmt: skip


class PasskeyOut(Out):
    id: UUID
    name: str
    created_at: datetime
    last_used_at: datetime | None


class ApiTokenCreatedOut(ApiTokenOut):
    token: str  # shown once


class ApiTokensOut(BaseModel):
    items: list[ApiTokenOut]
    allowed_scopes: list[ApiScope]  # the admin's ceiling
    endpoint: str


class UserOut(Out):
    id: UUID
    email: str
    display_name: str
    role: Role
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None
    avatar_key: str | None = Field(None, exclude=True)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def avatar_url(self) -> str | None:
        """Changes with the picture, so it can be cached for good."""
        if self.avatar_key is None:
            return None
        return f"{API_PREFIX}/users/{self.id}/avatar?v={self.avatar_key[3:11]}"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def avatar_thumb_url(self) -> str | None:
        """For small avatars."""
        return self.avatar_url and f"{self.avatar_url}&size=thumb"


class StatusOut(BaseModel):
    setup_required: bool
    registration_mode: RegistrationMode
    user: UserOut | None
    passkeys: bool


class OkOut(BaseModel):
    ok: bool = True


class SessionOut(BaseModel):
    id: UUID  # the login (token family), pass it to DELETE /me/sessions/{id}
    user_agent: str
    ip: str
    last_used_at: datetime
    current: bool


class InviteOut(Out):
    id: UUID
    role: Role
    email: str | None
    expires_at: datetime
    used_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime


class InviteCreatedOut(InviteOut):
    link: str  # shown once


class ResetLinkOut(BaseModel):
    link: str  # shown once
    expires_at: datetime


class SettingsOut(BaseModel):
    registration_mode: RegistrationMode


class AuditOut(Out):
    id: UUID
    type: str
    user_id: UUID | None
    ip: str
    user_agent: str
    details: dict[str, str]
    created_at: datetime


def _container(request: Request) -> Container:
    c: Container = request.app.state.container
    return c


def _services(c: Annotated[Container, Depends(_container)]) -> IdentityServices:
    return c.get(IdentityServices)


def _web(c: Annotated[Container, Depends(_container)]) -> WebConfig:
    return c.get(WebConfig)


Services = Annotated[IdentityServices, Depends(_services)]
Cfg = Annotated[WebConfig, Depends(_web)]


TOKEN_SCOPE = "x-token-scope"  # noqa: S105  not a secret
"""`openapi_extra` key of a route that accepts an API token with that scope (ADR-0024)."""


def _bearer(request: Request) -> str | None:
    kind, _, raw = request.headers.get("authorization", "").partition(" ")
    return raw.strip() if kind.lower() == "bearer" else None


def _token_scope(request: Request) -> str | None:
    extra = getattr(request.scope.get("route"), "openapi_extra", None) or {}
    scope: str | None = extra.get(TOKEN_SCOPE)
    return scope


def csrf_dependency(request: Request, cfg: Cfg) -> None:
    """Runs on every /api/v1 route. A bearer request is refused unless the route names a token scope;
    there it skips CSRF (spec 8.1: it carries no cookie to ride on), and only the token counts."""
    if _bearer(request) is not None:
        if _token_scope(request) is None:
            raise UnauthenticatedError()
        return
    web.check_csrf(request, cfg)


def _client(request: Request, cfg: Cfg) -> ClientInfo:
    return web.client_info(request, cfg)


Client = Annotated[ClientInfo, Depends(_client)]


def auth_context(request: Request, services: Services, cfg: Cfg) -> AuthContext:
    """The cookie session. Never for a bearer request, even if it also sends cookies."""
    ctx = (
        None
        if _bearer(request) is not None
        else services.authenticate.execute(request.cookies.get(cfg.session_cookie))
    )
    if ctx is None:
        raise UnauthenticatedError()
    return ctx


Ctx = Annotated[AuthContext, Depends(auth_context)]


def actor_dependency(request: Request, services: Services, cfg: Cfg) -> Actor:
    """Replaces `platform.http.auth.require_actor`. A bearer token counts only on a route that names a
    scope the token holds; cookies are then ignored."""
    raw = _bearer(request)
    if raw is None:
        return auth_context(request, services, cfg).actor
    scope = _token_scope(request)
    auth = services.api_tokens.authenticate(raw) if raw and scope else None
    if auth is None or scope not in auth.scopes:
        raise UnauthenticatedError()
    return auth.actor


def _after(params: PageParams) -> UUID | None:
    data = decode_cursor(params.cursor)
    try:
        return UUID(data["id"]) if data else None
    except (KeyError, ValueError, TypeError):
        raise ValidationFailed("Invalid cursor", code="invalid_cursor") from None


def _page[R, O](rows: list[R], limit: int, to_out: Any) -> Page[O]:
    """`rows` holds limit + 1 entries when another page exists."""
    items = [to_out(r) for r in rows[:limit]]
    more = len(rows) > limit
    return Page[O](items=items, next_cursor=encode_cursor({"id": rows[limit - 1].id.hex}) if more else None)  # type: ignore[attr-defined]


def optional_actor_dependency(request: Request, services: Services, cfg: Cfg) -> Actor | None:
    """Replaces `platform.http.auth.optional_actor`."""
    ctx = services.authenticate.execute(request.cookies.get(cfg.session_cookie))
    return None if ctx is None else ctx.actor


def client_ip_dependency(client: Client) -> str:
    return client.ip


def public_router() -> PublicRouter:
    r = PublicRouter(prefix="/auth", tags=["auth"])

    @r.get("/status")
    def status(request: Request, response: Response, services: Services, cfg: Cfg) -> StatusOut:
        """Bootstrap call of the frontend. Also hands out the `csrf` cookie if the browser has none."""
        if not request.cookies.get(cfg.csrf_cookie):
            web.set_csrf_cookie(response, cfg)
        s = services.status.execute(request.cookies.get(cfg.session_cookie))
        return StatusOut(
            setup_required=s.setup_required,
            registration_mode=s.registration_mode,
            user=UserOut.model_validate(s.user) if s.user else None,
            passkeys=s.passkeys,
        )

    @r.post("/setup", status_code=201)
    def setup(body: SetupIn, services: Services, client: Client) -> OkOut:
        services.setup.execute(body.email, body.password, body.display_name, client)
        return OkOut()

    @r.post("/register", status_code=202)
    def register(body: RegisterIn, services: Services, client: Client) -> OkOut:
        services.register.execute(body.email, body.password, body.display_name, body.invite_token, client)
        return OkOut()  # same answer whether or not the email already exists

    @r.post("/login")
    def login(body: LoginIn, response: Response, services: Services, cfg: Cfg, client: Client) -> UserOut:
        result = services.login.execute(body.email, body.password, body.remember_me, client)
        web.set_auth_cookies(response, cfg, result.tokens)
        web.set_csrf_cookie(response, cfg)
        return UserOut.model_validate(result.user)

    @r.post("/passkey/options")
    def passkey_options(services: Services, client: Client) -> dict[str, Any]:
        """`PublicKeyCredentialRequestOptionsJSON`. Names no account, so it reveals none."""
        return services.passkeys.login_options(client)

    @r.post("/passkey/login")
    def passkey_login(
        body: PasskeyLoginIn, response: Response, services: Services, cfg: Cfg, client: Client
    ) -> UserOut:
        result = services.passkeys.login(body.credential, body.remember_me, client)
        web.set_auth_cookies(response, cfg, result.tokens)
        web.set_csrf_cookie(response, cfg)
        return UserOut.model_validate(result.user)

    @r.post("/refresh", status_code=204)
    def refresh(request: Request, services: Services, cfg: Cfg, client: Client) -> Response:
        token = request.cookies.get(cfg.refresh_cookie)
        if not token:
            raise UnauthenticatedError()
        out = Response(status_code=204)
        try:
            tokens = services.refresh.execute(token, client)
        except UnauthenticatedError:
            web.clear_auth_cookies(out, cfg)  # reuse revokes the family: drop the dead cookies
            raise
        web.set_auth_cookies(out, cfg, tokens)
        return out

    @r.post("/logout", status_code=204)
    def logout(request: Request, services: Services, cfg: Cfg) -> Response:
        services.logout.execute(
            request.cookies.get(cfg.session_cookie), request.cookies.get(cfg.refresh_cookie)
        )
        out = Response(status_code=204)
        web.clear_auth_cookies(out, cfg)
        return out

    @r.post("/reset", status_code=204)
    def reset(body: ResetIn, services: Services, client: Client) -> Response:
        services.reset_password.execute(body.reset_token, body.new_password, client)
        return Response(status_code=204)

    return r


def private_router() -> APIRouter:
    r = APIRouter(tags=["identity"])

    @r.post("/auth/logout-all", status_code=204)
    def logout_all(ctx: Ctx, services: Services, cfg: Cfg) -> Response:
        services.logout_all.execute(ctx)
        out = Response(status_code=204)
        web.clear_auth_cookies(out, cfg)
        return out

    @r.get("/me")
    def me(ctx: Ctx, services: Services) -> UserOut:
        return UserOut.model_validate(services.get_me.execute(ctx))

    @r.patch("/me")
    def update_me(body: ProfileIn, ctx: Ctx, services: Services) -> UserOut:
        return UserOut.model_validate(services.update_profile.execute(ctx, body.display_name))

    @r.put("/me/avatar")
    def set_avatar(file: UploadFile, ctx: Ctx, services: Services) -> UserOut:
        data = file.file.read(MAX_AVATAR_BYTES + 1)
        return UserOut.model_validate(services.set_avatar.execute(ctx, data))

    @r.delete("/me/avatar")
    def delete_avatar(ctx: Ctx, services: Services) -> UserOut:
        return UserOut.model_validate(services.delete_avatar.execute(ctx))

    @r.get("/users/{user_id}/avatar")
    def avatar(user_id: UUID, ctx: Ctx, services: Services, size: Literal["thumb"] | None = None) -> Response:
        return Response(
            services.get_avatar.execute(user_id, thumb=size == "thumb"),
            media_type="image/webp",
            headers={
                "Content-Disposition": "inline",
                "Cache-Control": "private, max-age=31536000, immutable",  # a new picture has a new url
            },
        )

    @r.post("/me/password", status_code=204)
    def change_password(body: PasswordIn, ctx: Ctx, services: Services, client: Client) -> Response:
        services.change_password.execute(ctx, body.current_password, body.new_password, client)
        return Response(status_code=204)

    @r.get("/me/sessions")
    def sessions(ctx: Ctx, services: Services) -> list[SessionOut]:
        return [
            SessionOut(
                id=i.family_id, user_agent=i.user_agent, ip=i.ip, last_used_at=i.last_used_at,
                current=i.family_id == ctx.family_id,
            )
            for i in services.list_sessions.execute(ctx)
        ]  # fmt: skip

    @r.delete("/me/sessions/{session_id}", status_code=204)
    def revoke_session(session_id: UUID, ctx: Ctx, services: Services, cfg: Cfg) -> Response:
        services.revoke_session.execute(ctx, session_id)
        out = Response(status_code=204)
        if session_id == ctx.family_id:
            web.clear_auth_cookies(out, cfg)
        return out

    @r.get("/me/passkeys")
    def passkeys(ctx: Ctx, services: Services) -> list[PasskeyOut]:
        return [PasskeyOut.model_validate(p) for p in services.passkeys.list(ctx.actor)]

    @r.post("/me/passkeys/options")
    def new_passkey_options(body: PasskeyOptionsIn, ctx: Ctx, services: Services) -> dict[str, Any]:
        """`PublicKeyCredentialCreationOptionsJSON`. Needs the password; adding then needs its challenge."""
        return services.passkeys.creation_options(ctx.actor, body.current_password)

    @r.post("/me/passkeys", status_code=201)
    def add_passkey(body: PasskeyIn, ctx: Ctx, services: Services, client: Client) -> PasskeyOut:
        return PasskeyOut.model_validate(services.passkeys.add(ctx.actor, body.name, body.credential, client))

    @r.delete("/me/passkeys/{passkey_id}", status_code=204)
    def delete_passkey(passkey_id: UUID, ctx: Ctx, services: Services, client: Client) -> Response:
        services.passkeys.delete(ctx.actor, passkey_id, client)
        return Response(status_code=204)

    @r.get("/me/tokens")
    def tokens(ctx: Ctx, services: Services, c: Annotated[Container, Depends(_container)]) -> ApiTokensOut:
        listed = services.api_tokens.list(ctx.actor)
        return ApiTokensOut(
            items=[ApiTokenOut.of(t) for t in listed.tokens],
            allowed_scopes=sorted(listed.allowed),
            endpoint=f"{c.settings.app_base_url.rstrip('/')}/mcp",
        )

    @r.post("/me/tokens", status_code=201)
    def create_token(body: ApiTokenIn, ctx: Ctx, services: Services, client: Client) -> ApiTokenCreatedOut:
        token, raw = services.api_tokens.create(
            ctx.actor, body.name, body.scopes, body.expires_in_days, client
        )
        return ApiTokenCreatedOut(**ApiTokenOut.of(token).model_dump(), token=raw)

    @r.patch("/me/tokens/{token_id}")
    def update_token(
        token_id: UUID, body: ScopesIn, ctx: Ctx, services: Services, client: Client
    ) -> ApiTokenOut:
        return ApiTokenOut.of(services.api_tokens.set_scopes(ctx.actor, token_id, body.scopes, client))

    @r.delete("/me/tokens/{token_id}", status_code=204)
    def revoke_token(token_id: UUID, ctx: Ctx, services: Services, client: Client) -> Response:
        services.api_tokens.revoke(ctx.actor, token_id, client)
        return Response(status_code=204)

    @r.get("/admin/users/{user_id}/mcp")
    def get_mcp_ceiling(user_id: UUID, ctx: Ctx, services: Services) -> ScopesOut:
        return ScopesOut(scopes=sorted(services.api_tokens.get_ceiling(ctx.actor, user_id)))

    @r.put("/admin/users/{user_id}/mcp")
    def set_mcp_ceiling(
        user_id: UUID, body: ScopesIn, ctx: Ctx, services: Services, client: Client
    ) -> ScopesOut:
        scopes = services.api_tokens.set_ceiling(ctx.actor, user_id, body.scopes, client)
        return ScopesOut(scopes=sorted(scopes))

    @r.get("/admin/users")
    def users(
        ctx: Ctx, services: Services, params: Annotated[PageParams, Depends(page_params)]
    ) -> Page[UserOut]:
        rows = services.list_users.execute(ctx.actor, params.limit, _after(params))
        return _page(rows, params.limit, UserOut.model_validate)

    @r.patch("/admin/users/{user_id}")
    def update_user(
        user_id: UUID, body: UserPatchIn, ctx: Ctx, services: Services, client: Client
    ) -> UserOut:
        user = services.update_user.execute(ctx.actor, user_id, body.role, body.is_active, client)
        return UserOut.model_validate(user)

    @r.post("/admin/users/{user_id}/reset-link", status_code=201)
    def reset_link(user_id: UUID, ctx: Ctx, services: Services, client: Client) -> ResetLinkOut:
        created = services.create_reset_link.execute(ctx.actor, user_id, client)
        return ResetLinkOut(link=created.link, expires_at=created.invite.expires_at)

    @r.get("/admin/invites")
    def invites(
        ctx: Ctx, services: Services, params: Annotated[PageParams, Depends(page_params)]
    ) -> Page[InviteOut]:
        rows = services.list_invites.execute(ctx.actor, params.limit, _after(params))
        return _page(rows, params.limit, InviteOut.model_validate)

    @r.post("/admin/invites", status_code=201)
    def create_invite(body: InviteIn, ctx: Ctx, services: Services, client: Client) -> InviteCreatedOut:
        created = services.create_invite.execute(
            ctx.actor, body.role, body.email, body.expires_in_days, client
        )
        return InviteCreatedOut(**InviteOut.model_validate(created.invite).model_dump(), link=created.link)

    @r.delete("/admin/invites/{invite_id}", status_code=204)
    def revoke_invite(invite_id: UUID, ctx: Ctx, services: Services) -> Response:
        services.revoke_invite.execute(ctx.actor, invite_id)
        return Response(status_code=204)

    @r.get("/admin/settings")
    def get_settings(ctx: Ctx, services: Services) -> SettingsOut:
        return SettingsOut(registration_mode=services.get_mode.execute(ctx.actor))

    @r.patch("/admin/settings")
    def patch_settings(body: SettingsIn, ctx: Ctx, services: Services, client: Client) -> SettingsOut:
        return SettingsOut(
            registration_mode=services.update_mode.execute(ctx.actor, body.registration_mode, client)
        )

    @r.get("/admin/audit")
    def audit(
        ctx: Ctx, services: Services, params: Annotated[PageParams, Depends(page_params)]
    ) -> Page[AuditOut]:
        rows = services.list_audit.execute(ctx.actor, params.limit, _after(params))
        return _page(rows, params.limit, AuditOut.model_validate)

    return r
