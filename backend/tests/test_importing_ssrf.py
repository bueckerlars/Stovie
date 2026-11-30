import httpx
import pytest

from stovie.modules.importing.adapters.outbound.fetcher import HttpxFetcher
from stovie.modules.importing.application.ports import FetchFailed, UrlNotAllowedError
from stovie.modules.importing.domain.urls import normalise_url

DNS = {
    "good.example": ["93.184.216.34"],
    "evil.example": ["10.0.0.5"],
    "mixed.example": ["93.184.216.34", "127.0.0.1"],
}


def resolver(host, port):
    if host not in DNS:
        raise OSError("nxdomain")
    return DNS[host]


def fetcher(handler=None, **kw):
    handler = handler or (
        lambda r: httpx.Response(200, headers={"content-type": "text/html"}, text="<p>ok</p>")
    )
    return HttpxFetcher(resolver=resolver, transport=httpx.MockTransport(handler), **kw)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://10.1.2.3/",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://[2002:7f00:1::]/",  # 6to4 of 127.0.0.1
        "http://[64:ff9b::7f00:1]/",  # NAT64 of 127.0.0.1
        "http://2130706433/",
        "http://0177.0.0.1/",
        "http://0x7f.1/",
        "http://0.0.0.0/",
        "http://100.64.0.1/",
        "http://224.0.0.1/",
        "ftp://good.example/",
        "file:///etc/passwd",
        "http://good.example:22/",
        "http://u:p@good.example/",
        "http://evil.example/",
        "http://mixed.example/",
    ],
)
def test_blocked(url):
    with pytest.raises(UrlNotAllowedError):
        fetcher().fetch_html(url)


def test_unresolvable_is_fetch_failed():
    with pytest.raises(FetchFailed):
        fetcher().fetch_html("http://nowhere.example/")


def test_connects_to_pinned_ip_with_host_header_and_sni():
    seen = []

    def h(r):
        seen.append(r)
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, text="Käse")

    page = fetcher(h).fetch_html("https://good.example/a?b=1")
    r = seen[0]
    assert str(r.url) == "https://93.184.216.34/a?b=1"
    assert r.headers["host"] == "good.example"
    assert r.extensions["sni_hostname"] == "good.example"
    assert r.headers["user-agent"].startswith("Stovie/0.1")
    assert "cookie" not in r.headers
    assert page.html == "Käse"


def test_redirect_to_internal_is_blocked():
    def h(r):
        return httpx.Response(302, headers={"location": "http://169.254.169.254/"})

    with pytest.raises(UrlNotAllowedError):
        fetcher(h).fetch_html("http://good.example/")


def test_redirect_followed_and_limited():
    def h(r):
        if r.headers["host"] == "good.example" and r.url.path == "/a":
            return httpx.Response(302, headers={"location": "/b"})
        return httpx.Response(200, headers={"content-type": "text/html"}, text="done")

    p = fetcher(h).fetch_html("http://good.example/a")
    assert p.url == "http://good.example/b"

    loop = lambda r: httpx.Response(302, headers={"location": "/again"})  # noqa: E731
    with pytest.raises(FetchFailed):
        fetcher(loop).fetch_html("http://good.example/")


def test_size_limit_and_content_type():
    big = lambda r: httpx.Response(200, headers={"content-type": "text/html"}, content=b"x" * 6_000_000)  # noqa: E731
    with pytest.raises(FetchFailed):
        fetcher(big).fetch_html("http://good.example/")
    pdf = lambda r: httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"x")  # noqa: E731
    with pytest.raises(FetchFailed):
        fetcher(pdf).fetch_html("http://good.example/")


def test_allowlist_permits_internal_host():
    DNS["nas.lan"] = ["192.168.1.10"]
    assert fetcher(allowed_hosts=frozenset({"nas.lan"})).fetch_html("http://nas.lan/").html == "<p>ok</p>"


def test_normalise_url():
    assert (
        normalise_url("HTTPS://Koch.example/r?id=3&utm_source=x&fbclid=1#top")
        == "https://koch.example/r?id=3"
    )
