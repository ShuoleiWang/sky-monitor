"""The page's Settings: the file edited in place, the page's model of it, the API, and applying it."""

from __future__ import annotations

import contextlib
import http.client
import json
import logging
import socket
import threading
import time
import tomllib
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from skymonitor import tomledit
from skymonitor.alpaca import AlpacaServer, SafetyDevice
from skymonitor.cli import _Watch
from skymonitor.config import TEMPLATE, ConfigError, load_config, update_settings
from skymonitor.service import Monitor, SafetyHolder
from skymonitor.settings import apply_settings, parse_angle, read_settings
from skymonitor.synthetic import SkyScene
from skymonitor.web import ControlPanel
from skymonitor_helpers import Clock, FakeRequest, SkySource

FORM = "application/x-www-form-urlencoded"

TEXT = """# notes
[decision]
# interval_seconds = 60        # one look per interval
cloud_tolerance = "standard"   # how strict

[[camera]]
name = "a"
type = "file"
path = "a.png"
exclude = [
  [0.0, 0.0, 0.4, 0.1],   # timestamp
  [0.9, 0.9, 1.0, 1.0],
]
[camera.analysis]
min_stars = 20

# An example:
# [[camera]]
# rectangle = [0, 0, 1, 1]

[[camera]]
name = "b"
type = "file"
path = "b.png"

[output]
directory = "data"
"""
LOCAL, NEIGHBOUR = "127.0.0.1", "192.168.1.31"


def test_values_change_in_place_and_comments_stay() -> None:
    stricter = tomledit.set_value(TEXT, "decision", "cloud_tolerance", "strict")
    assert 'cloud_tolerance = "strict"     # how strict\n' in stricter
    faster = tomledit.set_value(TEXT, "decision", "interval_seconds", 30)
    assert "interval_seconds = 30        # one look per interval\n" in faster
    assert "# interval_seconds" not in faster

    # A key of the first camera goes after its multi-line array, not into the commented example.
    outlined = tomledit.set_value(TEXT, "camera", "rectangle", [0.0, 0.0, 1.0, 0.8], occurrence=0)
    data = tomllib.loads(outlined)
    assert data["camera"][0]["rectangle"] == [0.0, 0.0, 1.0, 0.8]
    assert len(data["camera"][0]["exclude"]) == 2 and data["camera"][0]["analysis"] == {"min_stars": 20}
    assert "# rectangle = [0, 0, 1, 1]" in outlined
    renamed = tomllib.loads(tomledit.set_value(TEXT, "camera", "name", "z", occurrence=1))
    assert [camera["name"] for camera in renamed["camera"]] == ["a", "z"]

    cleared = tomllib.loads(tomledit.delete_value(TEXT, "camera", "exclude", occurrence=0))
    assert "exclude" not in cleared["camera"][0] and cleared["camera"][0]["analysis"] == {"min_stars": 20}
    assert tomledit.count(TEXT, "camera") == 2


def test_camera_tables_are_added_and_removed_with_their_parts() -> None:
    removed = tomledit.remove_table(TEXT, "camera", 0)
    data = tomllib.loads(removed)
    assert [camera["name"] for camera in data["camera"]] == ["b"]
    assert "min_stars" not in removed and "# An example:" in removed and "# notes" in removed

    added = tomledit.add_table(TEXT, "camera", {"name": "c", "type": "snapshot", "url": "http://192.168.1.70/i.jpg"})
    data = tomllib.loads(added)
    assert [camera["name"] for camera in data["camera"]] == ["a", "b", "c"]
    assert data["output"] == {"directory": "data"}
    first = tomledit.add_table("[output]\n", "camera", {"name": "d"}, before="output")
    assert first.startswith('\n[[camera]]\nname = "d"\n[output]')
    with pytest.raises(IndexError):
        tomledit.set_value(TEXT, "camera", "name", "x", occurrence=2)


def test_angles_are_read_in_the_usual_forms() -> None:
    assert parse_angle("26.7", "latitude") == 26.7
    assert parse_angle("+26°42'00.00\"", "latitude") == 26.7
    assert parse_angle("26 42 0 N", "latitude") == 26.7
    assert parse_angle("北纬26°42′", "latitude") == 26.7
    assert parse_angle("２６．７", "latitude") == 26.7  # a Chinese keyboard's full-width input
    assert parse_angle("\u2212100.03", "longitude") == -100.03
    assert parse_angle("S 33 51 36", "latitude") == -33.86
    assert parse_angle("-100°01'48\"", "longitude") == -100.03
    assert parse_angle("100°01′48″E", "longitude") == 100.03
    assert parse_angle(100.03, "longitude") == 100.03
    for text, kind in (("95", "latitude"), ("26 61", "latitude"), ("26 N", "longitude"), ("-26 S", "latitude")):
        with pytest.raises(ValueError):
            parse_angle(text, kind)


def test_the_page_fills_in_a_new_settings_file(tmp_path, monkeypatch) -> None:
    path = tmp_path / "sky-monitor.toml"
    path.write_text(TEMPLATE, encoding="utf-8")
    monkeypatch.setenv("SKY_TEST_CAMERA", "hunter2")
    camera = {
        "index": None,
        "name": "northwest",
        "type": "stream",
        "url": "rtsp://user:${SKY_TEST_CAMERA}@192.168.1.64:554/ch1",
        "rectangle": [0.0, 0.0, 1.0, 0.83],
        "exclude": [[0.0, 0.0, 0.42, 0.12]],
    }
    apply_settings(
        path,
        {
            "site": {"name": "Hill", "latitude": "26°42'00\"N", "longitude": "100.03"},
            "decision": {"cloud_tolerance": "strict"},
            "cameras": [camera],
            "reminders": {"on_clear": True, "on_clear_lost": False, "repeat_minutes": 45},
            "web": {"share": "lan"},
        },
    )
    config = load_config(path)
    assert (config.site.name, config.site.latitude, config.site.longitude) == ("Hill", 26.7, 100.03)
    assert config.cameras[0].address == "rtsp://user:hunter2@192.168.1.64:554/ch1"
    assert config.cameras[0].region.rectangle == (0.0, 0.0, 1.0, 0.83)
    assert config.decision.open_coverage == 0.85 and config.web.share == "lan"
    assert (config.reminders.on_clear_lost, config.reminders.repeat_minutes) == (False, 45.0)
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# Sky Monitor settings.") and "\nlatitude = 26.7\n" in text
    shown = read_settings(path)
    assert shown["cameras"][0]["url"] == camera["url"] and shown["cameras"][0]["other"] == []

    # Edit the first camera, add a second, then remove the first.
    edited = {**camera, "index": 0, "rectangle": None}
    allsky = {"index": None, "name": "allsky", "type": "snapshot", "url": "http://192.168.1.70/i.jpg"}
    apply_settings(path, {"cameras": [edited, {**allsky, "circle": [0.5, 0.5, 0.48]}]})
    config = load_config(path)
    assert [c.name for c in config.cameras] == ["northwest", "allsky"]
    assert config.cameras[0].region.rectangle is None and config.cameras[0].region.exclude
    apply_settings(path, {"cameras": [{**allsky, "index": 1}]})
    assert [c.name for c in load_config(path).cameras] == ["allsky"]

    before = path.read_text(encoding="utf-8")
    with pytest.raises(ConfigError, match="camera"):
        apply_settings(path, {"cameras": [{**allsky, "index": 0, "name": "a b"}]})
    with pytest.raises(ConfigError, match="list does not match"):
        apply_settings(path, {"cameras": [{**allsky, "index": 3}]})
    assert path.read_text(encoding="utf-8") == before


def test_the_mail_password_stays_unless_a_new_one_is_given(tmp_path) -> None:
    path = tmp_path / "sky-monitor.toml"
    path.write_text(TEMPLATE, encoding="utf-8")
    mail = {"enabled": True, "host": "smtp.qq.com", "port": 465, "security": "ssl", "username": "u@example.com"}
    mail.update({"from": "u@example.com", "to": "a@example.com, b@example.com"})

    apply_settings(path, {"email": {**mail, "password": "code1"}})
    apply_settings(path, {"email": {**mail, "password": ""}})
    config = load_config(path)

    assert config.email.password == "code1" and config.email.recipients == ("a@example.com", "b@example.com")
    assert read_settings(path)["email"]["password_set"] is True
    assert "code1" not in json.dumps(read_settings(path))
    # Mail turned off keeps the account for turning it on again.
    apply_settings(path, {"email": {**mail, "enabled": False, "host": ""}})
    assert not load_config(path).email.enabled and read_settings(path)["email"]["host"] == "smtp.qq.com"


@pytest.fixture
def panel(tmp_path):
    picture = tmp_path / "sky.png"
    image = SkyScene(shape=(360, 640)).frame(frames=8)
    Image.fromarray((np.clip(image, 0, 1) * 255).astype(np.uint8)).save(picture)
    path = tmp_path / "sky-monitor.toml"
    path.write_text(TEMPLATE + '\n[[camera]]\nname = "sky"\ntype = "file"\npath = "sky.png"\n', encoding="utf-8")
    config = load_config(path)
    clock = Clock()
    monitor = Monitor(config, sources={"sky": SkySource(SkyScene(), clock)}, clock=clock, holder=SafetyHolder())
    saved: list[str] = []

    def on_saved() -> str:
        saved.append("saved")
        return "now"

    control = ControlPanel(
        monitor,
        language="en",
        config_path=path,
        preview_dir=config.output.directory / "preview",
        site="Hill",
        email_enabled=False,
        share="lan",
        on_settings_saved=on_saved,
    )
    server = AlpacaServer([SafetyDevice("roof", "roof", "id", lambda: True)], port=0, discovery=False, panel=control)

    def ask(method: str, route: str, client: str = LOCAL, payload: object = None, header: bool = True):
        headers = {"X-Sky-Monitor": "1"} if header else {}
        request = FakeRequest(method, route, client, payload, headers)
        server._serve(request, method)
        return request

    yield ask, path, saved
    server.stop()
    monitor.close()


def test_settings_are_for_the_observatory_computer_only(panel) -> None:
    ask, path, saved = panel

    assert ask("GET", "/settings", NEIGHBOUR).status == 403
    assert ask("GET", "/api/settings", NEIGHBOUR).status == 403
    assert ask("POST", "/api/settings", NEIGHBOUR, {"decision": {"cloud_tolerance": "lenient"}}).status == 403
    assert ask("POST", "/api/settings/camera", NEIGHBOUR, {"type": "file", "path": "sky.png"}).status == 403
    assert ask("POST", "/api/settings", LOCAL, {"web": {"share": "local"}}, header=False).status == 403
    assert ask("GET", "/settings").status == 200
    assert ask("GET", "/api/settings").json()["cameras"][0]["path"] == "sky.png"
    assert saved == [] and 'share = "lan"' not in path.read_text(encoding="utf-8")


def test_saving_writes_the_file_and_asks_for_a_start_over(panel) -> None:
    ask, path, saved = panel

    answer = ask("POST", "/api/settings", LOCAL, {"decision": {"cloud_tolerance": "lenient"}})
    refused = ask("POST", "/api/settings", LOCAL, {"decision": {"cloud_tolerance": "loose"}})

    assert answer.status == 200 and answer.json() == {"ok": True, "applied": "now"}
    assert load_config(path).decision.open_coverage == 0.55
    assert refused.status == 400 and "cloud_tolerance" in refused.json()["error"]
    assert saved == ["saved"]


def test_a_camera_is_tried_before_it_is_saved(panel) -> None:
    ask, _, _ = panel

    look = ask("POST", "/api/settings/camera", LOCAL, {"type": "file", "path": "sky.png"}).json()
    missing = ask("POST", "/api/settings/camera", LOCAL, {"type": "file", "path": "absent.png"}).json()

    assert look["ok"] and look["count"] > 150 and (look["width"], look["height"]) == (640, 360)
    assert look["image"].startswith("data:image/jpeg;base64,")
    assert all(0.0 <= x <= 1.0 and 0.0 <= y <= 1.0 for x, y in look["sources"])
    assert missing["ok"] is False and missing["error"]


def test_a_camera_in_the_file_is_tried_with_its_own_options(panel) -> None:
    ask, path, _ = panel
    update_settings(path, cameras=[{"index": 0, "max_width": 320}])

    look = ask("POST", "/api/settings/camera", LOCAL, {"type": "file", "path": "sky.png", "index": 0}).json()

    assert look["ok"] and (look["width"], look["height"]) == (320, 180)


class _Server:
    def __init__(self, connected: bool) -> None:
        self.connected = connected

    def any_connected(self) -> bool:
        return self.connected


class _Monitor:
    def __init__(self, safe: bool) -> None:
        self.safe = safe

    def latest_status(self) -> dict:
        return {"safe": self.safe}


def test_settings_wait_while_automation_reads_an_open_roof(tmp_path) -> None:
    watch = _Watch(tmp_path / "unused.toml", verbose=False, console=False)

    for connected, safe, applied in ((True, True, "deferred"), (True, False, "now"), (False, True, "now")):
        watch.server, watch.monitor = _Server(connected), _Monitor(safe)  # type: ignore[assignment]
        assert watch.request_reload() == applied


@contextlib.contextmanager
def _watching(path: Path):
    """A watch on the settings file, run in a thread; the root logger is left as it was."""

    handlers = logging.getLogger().handlers[:]
    watch = _Watch(path, verbose=False, console=False)
    assert watch.start(load_config(path))
    stop = threading.Event()
    runner = threading.Thread(target=watch.run, args=(stop,), daemon=True)
    runner.start()
    try:
        yield watch
    finally:
        stop.set()
        runner.join(10.0)
        watch.close()
        for handler in logging.getLogger().handlers:
            if handler not in handlers:
                logging.getLogger().removeHandler(handler)
                handler.close()
        for handler in handlers:
            logging.getLogger().addHandler(handler)
    assert not runner.is_alive()


def _until(condition, seconds: float = 20.0) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline and not condition():
        time.sleep(0.1)
    assert condition()


def test_saved_settings_are_applied_without_a_restart(tmp_path) -> None:
    image = SkyScene(shape=(360, 640)).frame(frames=8)
    Image.fromarray((np.clip(image, 0, 1) * 255).astype(np.uint8)).save(tmp_path / "sky.png")
    path = tmp_path / "sky-monitor.toml"
    # No server in this test: the start-over is asked for directly.
    path.write_text(tomledit.set_value(TEMPLATE, "alpaca", "enabled", False), encoding="utf-8")
    with _watching(path) as watch:
        first = watch.monitor
        assert first.latest_status() is None or first.latest_status()["reason"] == "NOT_SET_UP"
        update_settings(path, cameras=[{"index": None, "name": "sky", "type": "file", "path": "sky.png"}])
        assert watch.request_reload() == "now"
        _until(lambda: watch.monitor is not first and not watch.pending())
        assert [c.name for c in watch.config.cameras] == ["sky"]
    status = json.loads((tmp_path / "sky-monitor-data" / "status.json").read_text(encoding="utf-8"))
    assert status["reason"] == "STOPPED" and status["safe"] is False


def test_a_start_over_keeps_the_server_and_its_connected_clients(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("skymonitor.cli.PORT_WAIT_SECONDS", 3.0)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    path = tmp_path / "sky-monitor.toml"
    text = tomledit.set_value(TEMPLATE, "alpaca", "port", port)
    path.write_text(tomledit.set_value(text, "alpaca", "discovery", False), encoding="utf-8")
    with _watching(path) as watch:
        server = watch.server
        client = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        client.request("PUT", "/api/v1/safetymonitor/0/connected", "Connected=True", {"Content-Type": FORM})
        assert client.getresponse().read()

        update_settings(path, {"site": {"name": "Hill top"}})
        assert watch.request_reload() == "now"
        _until(lambda: watch.config.site.name == "Hill top" and not watch.pending())

        assert watch.server is server
        for member, value in (("connected", True), ("description", "Hill top: ")):
            client.request("GET", f"/api/v1/safetymonitor/0/{member}")
            answer = json.loads(client.getresponse().read())["Value"]
            assert answer is True if value is True else answer.startswith(value)
        client.close()

        # Settings that cannot start (a port another program holds) give way to the previous ones.
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            text = tomledit.set_value(path.read_text(encoding="utf-8"), "alpaca", "port", busy.getsockname()[1])
            path.write_text(text, encoding="utf-8")
            before = watch.monitor
            assert watch.request_reload() == "now"
            _until(lambda: watch.monitor is not before and not watch.pending())
        assert watch.config.alpaca.port == port
        again = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        again.request("GET", "/api/v1/safetymonitor/0/connected")
        assert json.loads(again.getresponse().read())["Value"] is True
        again.close()
