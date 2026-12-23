"""Outbound requests: no redirects, fixed hosts, hard size and time limits."""
import json
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = build_opener(_NoRedirect)


class TooLarge(Exception):
    pass


def same_origin(url: str, base: str) -> bool:
    a, b = urlsplit(url), urlsplit(base)
    return (a.scheme, a.hostname, a.port) == (b.scheme, b.hostname, b.port) and not a.username


def fetch(url: str, *, limit: int, headers: dict | None = None, data: bytes | None = None, timeout: float = 20) -> bytes:
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Unsupported address")
    with _opener.open(Request(url, data=data, headers=headers or {}), timeout=timeout) as response:
        body = response.read(limit + 1)
    if len(body) > limit:
        raise TooLarge()
    return body


def fetch_json(url: str, **kwargs):
    return json.loads(fetch(url, **kwargs))
