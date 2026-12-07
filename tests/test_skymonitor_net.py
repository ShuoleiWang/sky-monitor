from __future__ import annotations

import urllib.error
import urllib.request

import pytest

from skymonitor import net


@pytest.fixture
def dead_proxy(monkeypatch):
    """A system proxy is configured, but nothing answers there; the direct route works."""

    monkeypatch.setattr(urllib.request, "getproxies", lambda: {"https": "http://127.0.0.1:7877"})
    monkeypatch.setattr(urllib.request, "proxy_bypass", lambda host: False)
    calls: list[str] = []

    def through_proxy(request, timeout=None):
        calls.append("proxy")
        # What urllib's ProxyHandler does to the request on its way to the proxy.
        request.set_proxy("127.0.0.1:7877", "http")
        raise urllib.error.URLError(ConnectionRefusedError(10061, "refused"))

    def direct(request, timeout):
        calls.append(f"direct to {request.host}")
        return "answer"

    monkeypatch.setattr(urllib.request, "urlopen", through_proxy)
    monkeypatch.setattr(net, "_open_direct", direct)
    return calls


def test_a_dead_proxy_is_bypassed(dead_proxy) -> None:
    assert net.urlopen(urllib.request.Request("https://api.example.test/x"), timeout=5) == "answer"
    assert dead_proxy == ["proxy", "direct to api.example.test"]


def test_an_answer_from_the_server_is_not_retried(dead_proxy, monkeypatch) -> None:
    def refused(request, timeout=None):
        dead_proxy.append("proxy")
        raise urllib.error.HTTPError("https://api.example.test/x", 401, "no", None, None)

    monkeypatch.setattr(urllib.request, "urlopen", refused)

    with pytest.raises(urllib.error.HTTPError):
        net.urlopen(urllib.request.Request("https://api.example.test/x"), timeout=5)
    assert dead_proxy == ["proxy"]


def test_without_a_proxy_a_failure_is_final(monkeypatch) -> None:
    def refused(request, timeout=None):
        raise urllib.error.URLError(ConnectionRefusedError(61, "refused"))

    monkeypatch.setattr(urllib.request, "urlopen", refused)
    monkeypatch.setattr(net, "_open_direct", lambda request, timeout: pytest.fail("no direct retry without a proxy"))

    with pytest.raises(urllib.error.URLError):
        net.urlopen(urllib.request.Request("https://api.example.test/x"), timeout=5)
