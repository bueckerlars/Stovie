"""URL rules for the import: SSRF checks on addresses and ports, and URL normalisation. Stdlib only."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ALLOWED_PORTS = {80, 443}
_NUMERIC_HOST = re.compile(r"^(0x[0-9a-f]+|\d+)(\.(0x[0-9a-f]+|\d+))*$", re.IGNORECASE)
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_TRACKING = ("utm_", "fbclid", "gclid", "mc_", "ref", "igshid", "_ga")


class UrlNotAllowed(ValueError):
    """The target must not be fetched (scheme, port, host form or address)."""


def is_public_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address):
        # Embedded IPv4 forms are judged by the IPv4 address they carry.
        inner = ip.ipv4_mapped or ip.sixtofour or (ip.teredo[1] if ip.teredo else None)
        if inner is None and ip in _NAT64:
            inner = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
        if inner is not None:
            return is_public_ip(inner)
    return ip.is_global and not ip.is_multicast


def check_url(url: str) -> tuple[str, str, int]:
    """Returns (scheme, host, port) of an acceptable URL, else raises UrlNotAllowed. No DNS here."""
    try:
        parts = urlsplit(url)
        port = parts.port
        host = (parts.hostname or "").rstrip(".").lower()
    except ValueError as e:
        raise UrlNotAllowed("invalid url") from e
    if parts.scheme not in ("http", "https") or not host:
        raise UrlNotAllowed("scheme")
    if parts.username is not None or parts.password is not None:
        raise UrlNotAllowed("userinfo")
    port = port or (443 if parts.scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        raise UrlNotAllowed("port")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        # Decimal/octal/hex IPv4 spellings are resolved by libc; refuse anything that is not a real name.
        if _NUMERIC_HOST.match(host):
            raise UrlNotAllowed("numeric host") from None
    return parts.scheme, host, port


def normalise_url(url: str) -> str:
    """Drops fragment and tracking params, lowercases scheme/host. Used for the duplicate lookup."""
    p = urlsplit(url.strip())
    query = [
        (k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not k.lower().startswith(_TRACKING)
    ]
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path, urlencode(query), ""))
