"""PageFetcher on httpx with SSRF protection.

Every hop is checked (scheme, port, host form), resolved once, vetted and then connected to by IP, so there is
no second DNS lookup (rebinding). Host header and SNI keep the original name. Redirects are followed by hand.
"""

from __future__ import annotations

import ipaddress
import socket
import time
from collections.abc import Callable
from urllib.parse import urljoin, urlsplit

import httpx

from stovie.modules.importing.application.ports import (
    FetchedPage,
    FetchFailed,
    FetchTimeout,
    UrlNotAllowedError,
)
from stovie.modules.importing.domain.urls import UrlNotAllowed, check_url, is_public_ip

USER_AGENT = "Stovie/0.1 (+self-hosted recipe app)"
TOTAL_TIMEOUT = 10.0
MAX_REDIRECTS = 5
MAX_HTML_BYTES = 5 * 1024 * 1024
_HTML_TYPES = ("text/html", "application/xhtml+xml", "application/json", "application/ld+json")

Resolver = Callable[[str, int], list[str]]


def system_resolver(host: str, port: int) -> list[str]:
    return [str(i[4][0]) for i in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]


class HttpxFetcher:
    def __init__(
        self,
        allowed_hosts: frozenset[str] = frozenset(),
        resolver: Resolver = system_resolver,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._allowed = frozenset(h.lower() for h in allowed_hosts)
        self._resolve = resolver
        self._transport = transport

    def fetch_html(self, url: str) -> FetchedPage:
        final, body, charset = self._get(url, MAX_HTML_BYTES, _HTML_TYPES)
        return FetchedPage(final, body.decode(charset or "utf-8", errors="replace"))

    def fetch_image(self, url: str, max_bytes: int) -> bytes:
        return self._get(url, max_bytes, ("image/",))[1]

    def _vet(self, url: str) -> tuple[str, str, int, str]:
        """Returns (scheme, host, port, ip to connect to)."""
        try:
            scheme, host, port = check_url(url)
        except UrlNotAllowed as e:
            raise UrlNotAllowedError from e
        try:
            ips = [ipaddress.ip_address(host)]
        except ValueError:
            try:
                ips = [ipaddress.ip_address(a.split("%")[0]) for a in self._resolve(host, port)]
            except (OSError, ValueError) as e:
                raise FetchFailed("Der Servername konnte nicht aufgelöst werden.") from e
        if not ips:
            raise FetchFailed("Der Servername konnte nicht aufgelöst werden.")
        if host not in self._allowed and not all(is_public_ip(i) for i in ips):
            raise UrlNotAllowedError
        return scheme, host, port, str(ips[0])

    def _get(self, url: str, max_bytes: int, types: tuple[str, ...]) -> tuple[str, bytes, str | None]:
        deadline = time.monotonic() + TOTAL_TIMEOUT
        for _ in range(MAX_REDIRECTS + 1):
            scheme, host, port, ip = self._vet(url)
            parts = urlsplit(url)
            netloc_ip = f"[{ip}]" if ":" in ip else ip
            default = 443 if scheme == "https" else 80
            target = f"{scheme}://{netloc_ip}{'' if port == default else f':{port}'}{parts.path or '/'}"
            if parts.query:
                target += f"?{parts.query}"
            host_header = host if port == default else f"{host}:{port}"
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise FetchTimeout
            try:
                with (
                    httpx.Client(
                        transport=self._transport, timeout=remaining, trust_env=False, follow_redirects=False
                    ) as client,
                    client.stream(
                        "GET",
                        target,
                        headers={
                            "Host": host_header,
                            "User-Agent": USER_AGENT,
                        },
                        extensions={"sni_hostname": host},
                    ) as r,
                ):
                    if r.is_redirect and (loc := r.headers.get("location")):
                        url = urljoin(url, loc)
                        continue
                    if r.status_code != 200:
                        raise FetchFailed(f"Die Seite antwortete mit Status {r.status_code}.")
                    ctype = r.headers.get("content-type", "").split(";")[0].strip().lower()
                    if not ctype.startswith(types):
                        raise FetchFailed("Die Adresse liefert keine passende Datei.")
                    buf = bytearray()
                    for chunk in r.iter_bytes():
                        buf += chunk
                        if len(buf) > max_bytes:
                            raise FetchFailed("Die Datei ist zu groß.")
                        if time.monotonic() > deadline:
                            raise FetchTimeout
                    return url, bytes(buf), r.charset_encoding
            except httpx.TimeoutException as e:
                raise FetchTimeout from e
            except httpx.HTTPError as e:
                raise FetchFailed from e
        raise FetchFailed("Zu viele Weiterleitungen.")
