from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse

import pytest

from skymonitor import push as push_module
from skymonitor.config import ConfigError, load_config, parse_config
from skymonitor.mail import EmailError
from skymonitor.push import PushError, PushSettings, send_push
from skymonitor.service import Monitor, SafetyHolder
from skymonitor.synthetic import SkyScene, cloud_bank
from skymonitor.web import ControlPanel
from skymonitor_helpers import Clock, FakeRequest, SkySource

WX = PushSettings(enabled=True, service="wxpusher", token="SPT_secret123")
SC = PushSettings(enabled=True, service="serverchan", token="SCTsecret456")


class FakeResponse:
    def __init__(self, body: bytes) -> None:
        self.body = body

    def read(self, limit: int = -1) -> bytes:
        return self.body

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *args) -> bool:
        return False


@pytest.fixture
def service(monkeypatch):
    """Stands in for the push services: answers what a test says, keeps the requests."""

    calls: list = []
    state: dict = {"answer": {"code": 1000, "success": True}, "error": None}

    def urlopen(request, timeout=None):
        calls.append(request)
        if state["error"] is not None:
            raise state["error"]
        answer = state["answer"]
        return FakeResponse(answer if isinstance(answer, bytes) else json.dumps(answer).encode("utf-8"))

    monkeypatch.setattr(push_module.urllib.request, "urlopen", urlopen)
    return calls, state


def test_wxpusher_gets_the_token_a_short_summary_and_the_text(service) -> None:
    calls, _ = service

    send_push(WX, "远程台：可以开顶了，天空晴朗，云量很少很少很少", "正文")

    request = calls[0]
    payload = json.loads(request.data)
    assert request.full_url == "https://wxpusher.zjiecode.com/api/send/message/simple-push"
    assert request.get_method() == "POST"
    assert payload["spt"] == "SPT_secret123" and payload["contentType"] == 1
    assert len(payload["summary"]) == 20
    assert payload["content"].startswith("远程台：可以开顶了") and payload["content"].endswith("正文")


def test_serverchan_gets_the_sendkey_in_the_address(service) -> None:
    calls, state = service
    state["answer"] = {"code": 0, "message": ""}

    send_push(SC, "Site: the roof may open", "text")

    request = calls[0]
    form = urllib.parse.parse_qs(request.data.decode("utf-8"))
    assert request.full_url == "https://sctapi.ftqq.com/SCTsecret456.send"
    assert form == {"title": ["Site: the roof may open"], "desp": ["text"]}


@pytest.mark.parametrize(
    ("settings", "answer", "error", "expected"),
    [
        (WX, {"code": 1001, "msg": "SPT_secret123 不存在", "success": False}, None, "WxPusher refused it"),
        (SC, {"code": 40001, "message": "bad key SCTsecret456"}, None, "Server酱 refused it"),
        (WX, None, urllib.error.HTTPError("u", 500, "boom", None, None), "HTTP 500"),
        (SC, None, urllib.error.URLError("no route to sctapi.ftqq.com/SCTsecret456.send"), "cannot reach"),
        (WX, b"<html>not json</html>", None, "not JSON"),
    ],
)
def test_failures_say_why_without_the_token(service, settings, answer, error, expected) -> None:
    _, state = service
    state["answer"], state["error"] = answer, error

    with pytest.raises(PushError) as failure:
        send_push(settings, "t", "x")

    assert expected in str(failure.value)
    assert settings.token not in str(failure.value)


def test_no_token_or_an_unknown_service_is_refused() -> None:
    with pytest.raises(PushError):
        send_push(PushSettings(enabled=True), "t", "x")
    with pytest.raises(PushError):
        send_push(PushSettings(enabled=True, service="carrier-pigeon", token="x"), "t", "x")


def test_push_and_reminder_settings(tmp_path, monkeypatch) -> None:
    def parse(**sections):
        return parse_config(
            {"camera": [{"name": "sky", "type": "file", "path": "x.png"}], **sections}, tmp_path / "s.toml"
        )

    with pytest.raises(ConfigError, match="push: token is required"):
        parse(push={"enabled": True})
    with pytest.raises(ConfigError, match="push.service"):
        parse(push={"service": "pigeon"})
    monkeypatch.setenv("SKY_TEST_PUSH", "SPT_fromenv")
    assert parse(push={"enabled": True, "token": "${SKY_TEST_PUSH}"}).push.token == "SPT_fromenv"
    # The policy that used to live in [email] still applies, and [reminders] overrides it.
    assert parse(email={"repeat_minutes": 10}).reminders.repeat_minutes == 10
    assert parse(email={"repeat_minutes": 10}, reminders={"repeat_minutes": 45}).reminders.repeat_minutes == 45
    assert parse().reminders.repeat_minutes == 30


SETTINGS = """language = "zh"
[site]
name = "Test site"
latitude = 26.70
longitude = 100.03
[decision]
open_after_minutes = 2.0
[analysis]
fixed_window_minutes = 10.0
[forecast]
enabled = false
[[camera]]
name = "sky"
type = "file"
path = "unused.png"
[output]
directory = "data"
"""


class Recorder:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
        self.fail = False

    def __call__(self, settings, subject, text, attachments=()) -> None:
        if self.fail:
            raise (PushError if isinstance(settings, PushSettings) else EmailError)("down")
        self.sent.append((subject, text))

    def wait(self, count: int) -> None:
        deadline = time.monotonic() + 10
        while len(self.sent) < count and time.monotonic() < deadline:
            time.sleep(0.02)


def _monitor(tmp_path, extra: str = ""):
    path = tmp_path / "sky-monitor.toml"
    path.write_text(SETTINGS + extra, encoding="utf-8")
    config = load_config(path)
    clock = Clock()
    camera = SkySource(SkyScene(), clock)
    mail, pushed = Recorder(), Recorder()
    monitor = Monitor(config, sources={"sky": camera}, clock=clock, holder=SafetyHolder(), mailer=mail, pusher=pushed)
    return monitor, clock, camera, mail, pushed


def _minutes(monitor, clock, count):
    statuses = []
    for _ in range(count):
        statuses.append(monitor.cycle())
        clock.advance(60)
    return statuses


def test_wechat_alone_reminds_and_repeats(tmp_path) -> None:
    monitor, clock, camera, mail, pushed = _monitor(
        tmp_path, '[push]\nenabled = true\ntoken = "SPT_x"\n[reminders]\nrepeat_minutes = 5\n'
    )

    _minutes(monitor, clock, 8)
    pushed.wait(1)
    _minutes(monitor, clock, 10)
    pushed.wait(3)
    camera.cloud = cloud_bank(camera.scene.shape, 1.0)
    _minutes(monitor, clock, 2)
    pushed.wait(4)

    assert [subject for subject, _ in pushed.sent] == ["Test site：可以开顶了"] * 3 + [
        "Test site：天空不再满足开顶条件"
    ]
    assert mail.sent == []
    assert monitor.last_push()["ok"] is True and monitor.last_email() is None
    monitor.close()


def test_one_channel_that_gets_through_is_enough(tmp_path) -> None:
    monitor, clock, _, mail, pushed = _monitor(
        tmp_path,
        '[email]\nenabled = true\nhost = "smtp.example.test"\nto = ["a@example.test"]\n[push]\nenabled = true\ntoken = "SPT_x"\n',
    )
    pushed.fail = True

    _minutes(monitor, clock, 8)
    mail.wait(1)
    time.sleep(0.2)
    _minutes(monitor, clock, 3)
    time.sleep(0.2)

    # The mail went out: no retry for the failed push until the half hour is over.
    assert len(mail.sent) == 1 and pushed.sent == []
    assert monitor.last_push()["ok"] is False and monitor.last_email()["ok"] is True
    assert monitor.night_state().notified_at is not None
    monitor.close()


def test_the_push_token_is_set_on_the_page_without_a_restart(tmp_path) -> None:
    monitor, _, _, _, pushed = _monitor(tmp_path)
    panel = ControlPanel(
        monitor,
        language="zh",
        config_path=monitor._config.path,
        preview_dir=tmp_path,
        site="Test site",
        email_enabled=False,
        share="lan",
        control_code="star42",
    )

    def post(path, payload, client="127.0.0.1", **headers):
        request = FakeRequest("POST", path, client, payload, {"X-Sky-Monitor": "1", **headers})
        panel.handle(request, "POST", path, request.rfile.read(), client=client)
        return request

    remote = post("/api/push", {"token": "SPT_evil"}, client="192.168.1.31", **{"X-Control-Code": "star42"})
    saved = post("/api/push", {"token": "SPT_abc123"})
    tested = post("/api/notify/test", {})
    off = post("/api/push", {"token": ""})

    assert remote.status == 403 and remote.json()["error"] == "local-only"
    assert saved.status == 200 and saved.json()["ok"] is True
    assert saved.json()["notices"] == {"mail": False, "push": True, "pushService": "wxpusher"}
    assert pushed.sent[0][0] == "测试推送"
    assert tested.json() == {"ok": True, "results": {"push": None}}
    assert off.json()["notices"]["push"] is False
    stored = load_config(monitor._config.path).push
    assert (stored.enabled, stored.token) == (False, "")
    assert post("/api/push", {"token": "has space"}).status == 400
    monitor.close()


@pytest.mark.parametrize("failure", ["NO_FRAMES", "UNREACHABLE", "HTTP_401"])
def test_a_camera_without_pictures_for_half_an_hour_is_reported_and_so_is_its_return(tmp_path, failure) -> None:
    monitor, clock, camera, mail, pushed = _monitor(tmp_path, '[push]\nenabled = true\ntoken = "SPT_x"\n')
    camera.failure = failure

    _minutes(monitor, clock, 30)
    time.sleep(0.2)
    reported_early = list(pushed.sent)
    _minutes(monitor, clock, 10)
    pushed.wait(1)
    camera.failure = None
    _minutes(monitor, clock, 2)
    pushed.wait(2)

    assert reported_early == []
    assert [subject for subject, _ in pushed.sent] == ["Test site：相机 sky 没有画面", "Test site：相机 sky 恢复了"]
    assert "30 分钟" in pushed.sent[0][1] and failure in pushed.sent[0][1]
    monitor.close()

    quiet, clock, camera, _, pushed = _monitor(
        tmp_path, '[push]\nenabled = true\ntoken = "SPT_x"\n[reminders]\non_camera_lost = false\n'
    )
    camera.failure = "NO_FRAMES"
    _minutes(quiet, clock, 40)
    time.sleep(0.2)
    assert pushed.sent == []
    quiet.close()
