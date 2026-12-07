"""Outgoing HTTP that survives a dead system proxy.

Windows keeps a per-user proxy setting that VPN clients and game accelerators switch on and
sometimes leave behind when they stop.  Python follows it, so while nothing listens there every
request is refused.  A request that fails on the way to a configured proxy is tried once more
directly; a server's own answer (an HTTP error) is never retried.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from urllib.parse import urlsplit


def _uses_proxy(url: str) -> bool:
    parts = urlsplit(url)
    proxies = urllib.request.getproxies()
    if not proxies.get(parts.scheme):
        return False
    return not urllib.request.proxy_bypass(parts.hostname or "")


def _open_direct(request: urllib.request.Request, timeout: float):
    return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=timeout)


def _fresh(request: urllib.request.Request) -> urllib.request.Request:
    """The same request again: a proxy attempt rewrites the original's host to the proxy's."""

    return urllib.request.Request(
        request.full_url, data=request.data, headers=dict(request.header_items()), method=request.get_method()
    )


def urlopen(request: urllib.request.Request, timeout: float):
    """``urllib.request.urlopen``, with one direct retry when a configured proxy cannot be reached."""

    retry = _fresh(request)
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError:
        raise
    except (urllib.error.URLError, OSError):
        if not _uses_proxy(retry.full_url):
            raise
    return _open_direct(retry, timeout)
