"""HTTP plumbing: cookies, client IP, CSRF. No routes here."""

from __future__ import annotations

import hmac
import ipaddress
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from fastapi import Request, Response
from starlette.exceptions import HTTPException

from stovie.modules.identity.application.dto import ClientInfo, IssuedTokens
from stovie.modules.identity.domain.model import new_token

_UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}
_SESSION_MAX_AGE = 15 * 60
_REFRESH_MAX_AGE = 30 * 24 * 3600
_Net = ipaddress.IPv4Network | ipaddress.IPv6Network


@dataclass(frozen=True)
class WebConfig:
    secure: bool
    session_cookie: str
    refresh_cookie: str
    csrf_cookie: str
    base_origin: str
    trusted_proxies: tuple[_Net, ...]


def web_config(settings: Any) -> WebConfig:
    # `__Host-` cookies need Secure, which plain http://localhost cannot do: APP_ENV=dev uses
    # `session`/`refresh` without Secure instead.
    prod = settings.app_env == "prod"
    base = urlsplit(settings.app_base_url)
    return WebConfig(
        secure=prod,
        session_cookie="__Host-session" if prod else "session",
        refresh_cookie="__Host-refresh" if prod else "refresh",
        csrf_cookie="csrf",
        base_origin=f"{base.scheme}://{base.netloc}",
        trusted_proxies=tuple(ipaddress.ip_network(p, strict=False) for p in settings.trusted_proxies),
    )


def _trusted(ip: str, nets: tuple[_Net, ...]) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in n for n in nets)


def client_info(request: Request, cfg: WebConfig) -> ClientInfo:
    """X-Forwarded-For counts only when the direct peer is a trusted proxy (rightmost untrusted hop)."""
    ip = request.client.host if request.client else "unknown"
    if _trusted(ip, cfg.trusted_proxies):
        for hop in reversed([h.strip() for h in request.headers.get("x-forwarded-for", "").split(",")]):
            if hop and not _trusted(hop, cfg.trusted_proxies):
                ip = hop
                break
    return ClientInfo(ip=ip[:64], user_agent=request.headers.get("user-agent", "")[:256])


def set_csrf_cookie(response: Response, cfg: WebConfig) -> None:
    response.set_cookie(
        cfg.csrf_cookie, new_token(), max_age=_REFRESH_MAX_AGE, secure=cfg.secure, samesite="lax", path="/"
    )  # readable by JS on purpose (double submit)


def set_auth_cookies(response: Response, cfg: WebConfig, tokens: IssuedTokens) -> None:
    response.set_cookie(
        cfg.session_cookie, tokens.session_token, max_age=_SESSION_MAX_AGE,
        httponly=True, secure=cfg.secure, samesite="lax", path="/",
    )  # fmt: skip
    response.set_cookie(
        cfg.refresh_cookie, tokens.refresh_token, max_age=_REFRESH_MAX_AGE if tokens.persistent else None,
        httponly=True, secure=cfg.secure, samesite="strict", path="/",
    )  # fmt: skip


def clear_auth_cookies(response: Response, cfg: WebConfig) -> None:
    for name, same_site in ((cfg.session_cookie, "lax"), (cfg.refresh_cookie, "strict")):
        response.delete_cookie(name, path="/", secure=cfg.secure, httponly=True, samesite=same_site)  # type: ignore[arg-type]


def check_csrf(request: Request, cfg: WebConfig) -> None:
    """Origin/Referer must match APP_BASE_URL, and header `X-CSRF-Token` must equal the `csrf` cookie."""
    if request.method not in _UNSAFE:
        return
    origin = request.headers.get("origin")
    if origin is None and (referer := request.headers.get("referer")):
        parts = urlsplit(referer)
        origin = f"{parts.scheme}://{parts.netloc}"
    cookie = request.cookies.get(cfg.csrf_cookie, "")
    header = request.headers.get("x-csrf-token", "")
    if origin != cfg.base_origin or not cookie or not hmac.compare_digest(cookie.encode(), header.encode()):
        raise HTTPException(403, "CSRF-Prüfung fehlgeschlagen")
