"""Reminders straight into WeChat, through WxPusher's simple push (SPT) or Server酱 (SendKey)."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .net import urlopen

SERVICES = ("wxpusher", "serverchan")
_WXPUSHER = "https://wxpusher.zjiecode.com/api/send/message/simple-push"
_SERVERCHAN = "https://sctapi.ftqq.com/{token}.send"


class PushError(Exception):
    pass


@dataclass(frozen=True)
class PushSettings:
    enabled: bool = False
    # "wxpusher": a token starting with SPT_, from scanning WxPusher's QR code with WeChat;
    # "serverchan": a Server酱 SendKey.
    service: str = "wxpusher"
    token: str = ""
    timeout_seconds: float = 20.0


def _post(settings: PushSettings, url: str, data: bytes, kind: str) -> dict[str, object]:
    request = urllib.request.Request(
        url, data=data, method="POST", headers={"Content-Type": kind, "User-Agent": "sky-monitor"}
    )
    try:
        with urlopen(request, timeout=settings.timeout_seconds) as response:
            body = response.read(1_000_000)
    except urllib.error.HTTPError as error:
        raise PushError(f"the service answered HTTP {error.code}") from None
    except (urllib.error.URLError, OSError) as error:
        reason = getattr(error, "reason", error)
        raise PushError(f"cannot reach the service: {str(reason).replace(settings.token, '***')}") from None
    try:
        answer = json.loads(body.decode("utf-8"))
    except ValueError:
        raise PushError("the service answered with something that is not JSON") from None
    if not isinstance(answer, dict):
        raise PushError("the service answered with something unexpected")
    return answer


def send_push(settings: PushSettings, title: str, text: str) -> None:
    """Deliver one reminder, or raise PushError with a reason that carries no token."""

    if not settings.token:
        raise PushError("no push token is set")
    if settings.service == "wxpusher":
        # WeChat shows at most 20 characters of the summary.
        payload = {"spt": settings.token, "summary": title[:20], "content": f"{title}\n\n{text}", "contentType": 1}
        answer = _post(settings, _WXPUSHER, json.dumps(payload).encode("utf-8"), "application/json")
        if answer.get("success") is True or answer.get("code") == 1000:
            return
        raise PushError(
            f"WxPusher refused it: {str(answer.get('msg') or answer.get('code')).replace(settings.token, '***')}"
        )
    if settings.service == "serverchan":
        form = urllib.parse.urlencode({"title": title[:32], "desp": text}).encode("utf-8")
        url = _SERVERCHAN.format(token=urllib.parse.quote(settings.token, safe=""))
        answer = _post(settings, url, form, "application/x-www-form-urlencoded")
        if answer.get("code") == 0:
            return
        raise PushError(
            f"Server酱 refused it: {str(answer.get('message') or answer.get('code')).replace(settings.token, '***')}"
        )
    raise PushError(f"unknown push service {settings.service!r}")
