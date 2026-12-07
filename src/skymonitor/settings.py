"""What the page's Settings edit: read from the settings file as written, and written back in place.

Only the observatory computer sees or changes these: camera addresses can carry passwords.  Values
come back as the file has them, ``${VARIABLE}`` unexpanded; the mail password only as whether it
is set.  The file stays the source of truth; nothing is written unless the result is valid.
"""

from __future__ import annotations

import base64
import io
import re
import time
import tomllib
import unicodedata
from collections.abc import Mapping
from pathlib import Path

import numpy as np
from PIL import Image

from .analysis import AnalysisParams, _near
from .config import CLOUD_TOLERANCE, Config, ConfigError, parse_camera, parse_config, update_settings
from .service import build_source
from .sources import SourceError
from .stars import detect_stars

# The camera settings the page shows and writes; any other key of a camera stays as it is.
CAMERA_KEYS = ("name", "type", "url", "path", "rectangle", "circle", "exclude")
# A look through a camera being set up: short, so that the page answers within seconds.
TEST_FRAMES = 8
TEST_SECONDS = 4.0
TEST_WIDTH = 1280
MAX_SOURCES = 3000

_HEMISPHERE = (("北纬", "N"), ("南纬", "S"), ("东经", "E"), ("西经", "W"))


def parse_angle(text: object, kind: str) -> float:
    """Degrees, north and east positive, from "26.7", "-100.03", "26°42'", "26 42 0 N" or "北纬26°42′";
    full-width characters and the minus sign "−" as from a Chinese keyboard are read too."""

    if isinstance(text, int | float) and not isinstance(text, bool):
        value = float(text)
    else:
        raw = unicodedata.normalize("NFKC", str(text or "")).replace("\u2212", "-").strip().upper()
        for word, letter in _HEMISPHERE:
            raw = raw.replace(word, f" {letter} ")
        letters = set(re.findall(r"[A-Z]", raw))
        allowed = {"N", "S"} if kind == "latitude" else {"E", "W"}
        if not letters <= allowed or len(letters) > 1:
            raise ValueError(f"{kind}: use {' or '.join(sorted(allowed))} for the hemisphere")
        numbers = re.findall(r"\d+(?:\.\d+)?", raw)
        if not 1 <= len(numbers) <= 3:
            raise ValueError(f"{kind}: expected degrees, or degrees minutes seconds")
        parts = [float(number) for number in numbers]
        if any(part >= 60.0 for part in parts[1:]) or (len(parts) > 1 and not parts[0].is_integer()):
            raise ValueError(f"{kind}: minutes and seconds go below 60, after whole degrees")
        value = sum(part / 60.0**power for power, part in enumerate(parts))
        negative = raw.lstrip().startswith("-")
        if negative and letters:
            raise ValueError(f"{kind}: give a minus sign or a hemisphere, not both")
        if negative or letters & {"S", "W"}:
            value = -value
    limit = 90.0 if kind == "latitude" else 180.0
    if not -limit <= value <= limit:
        raise ValueError(f"{kind}: {value:g} is outside -{limit:g} .. {limit:g}")
    return round(value, 6)


def read_settings(path: Path | str) -> dict[str, object]:
    """The settings the page edits, as the file has them."""

    path = Path(path)
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    config = parse_config(raw, path.resolve())
    cameras = []
    for index, entry in enumerate(raw.get("camera", [])):
        camera: dict[str, object] = {"index": index}
        camera.update({key: entry.get(key) for key in CAMERA_KEYS})
        camera["other"] = sorted(key for key in entry if key not in CAMERA_KEYS)
        cameras.append(camera)
    email = raw.get("email", {})
    return {
        "site": {"name": config.site.name, "latitude": config.site.latitude, "longitude": config.site.longitude},
        "decision": {"cloud_tolerance": raw.get("decision", {}).get("cloud_tolerance", "standard")},
        "cameras": cameras,
        "reminders": {
            "on_clear": config.reminders.on_clear,
            "on_clear_lost": config.reminders.on_clear_lost,
            "repeat_minutes": config.reminders.repeat_minutes,
            "on_camera_lost": config.reminders.on_camera_lost,
        },
        "email": {
            "enabled": config.email.enabled,
            "host": email.get("host", ""),
            "port": config.email.port,
            "security": config.email.security,
            "username": email.get("username", ""),
            "from": email.get("from", ""),
            "to": list(config.email.recipients),
            "password_set": bool(email.get("password")),
        },
        "push": {"enabled": config.push.enabled, "service": config.push.service, "token_set": bool(config.push.token)},
        "web": {"share": config.web.share, "code_set": bool(config.web.control_code)},
        "path": str(path),
    }


def _table(payload: Mapping[str, object], key: str) -> Mapping[str, object] | None:
    value = payload.get(key)
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise ConfigError(f"{key}: expected an object")
    return value


def _text(value: object, where: str, limit: int = 300) -> str | None:
    """Text, or None for empty (the key is then removed)."""

    if value is None:
        return None
    if not isinstance(value, str):
        raise ConfigError(f"{where}: expected text")
    value = value.strip()
    if len(value) > limit:
        raise ConfigError(f"{where}: longer than {limit} characters")
    return value or None


def _flag(value: object, where: str) -> bool:
    if not isinstance(value, bool):
        raise ConfigError(f"{where}: expected true or false")
    return value


def _number(value: object, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        raise ConfigError(f"{where}: expected a number")
    try:
        return float(value)
    except ValueError:
        raise ConfigError(f"{where}: expected a number") from None


def _box(value: object, count: int, where: str) -> list[float] | None:
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != count:
        raise ConfigError(f"{where}: expected {count} numbers")
    return [round(_number(item, where), 4) for item in value]


def _camera(entry: object, where: str) -> dict[str, object]:
    if not isinstance(entry, Mapping):
        raise ConfigError(f"{where}: expected an object")
    index = entry.get("index")
    if index is not None and (isinstance(index, bool) or not isinstance(index, int)):
        raise ConfigError(f"{where}.index: expected a whole number")
    kind = entry.get("type")
    if kind not in ("stream", "snapshot", "file"):
        raise ConfigError(f"{where}.type: expected stream, snapshot or file")
    address = _text(entry.get("path" if kind == "file" else "url"), f"{where}.address", 2000)
    if address is None:
        raise ConfigError(f"{where}: the camera's address is missing")
    exclude = entry.get("exclude")
    if exclude is not None and not isinstance(exclude, list):
        raise ConfigError(f"{where}.exclude: expected a list of boxes")
    boxes = [_box(box, 4, f"{where}.exclude") for box in exclude or []]
    return {
        "index": index,
        "name": _text(entry.get("name"), f"{where}.name", 40),
        "type": kind,
        "url": None if kind == "file" else address,
        "path": address if kind == "file" else None,
        "rectangle": _box(entry.get("rectangle"), 4, f"{where}.rectangle"),
        "circle": _box(entry.get("circle"), 3, f"{where}.circle"),
        "exclude": boxes or None,
    }


def apply_settings(path: Path | str, payload: Mapping[str, object]) -> Config:
    """Write what the page sent; sections it leaves out stay as they are.  Returns the new settings."""

    tables: dict[str, dict[str, object]] = {}
    site = _table(payload, "site")
    if site is not None:
        located = {}
        for kind in ("latitude", "longitude"):
            value = site.get(kind)
            try:
                located[kind] = None if value in (None, "") else parse_angle(value, kind)
            except ValueError as error:
                raise ConfigError(f"site.{error}") from None
        tables["site"] = {"name": _text(site.get("name"), "site.name", 60), **located}
    decision = _table(payload, "decision")
    if decision is not None:
        tolerance = decision.get("cloud_tolerance")
        if tolerance not in CLOUD_TOLERANCE:
            raise ConfigError(f"decision.cloud_tolerance: expected one of {', '.join(CLOUD_TOLERANCE)}")
        tables["decision"] = {"cloud_tolerance": tolerance}
    reminders = _table(payload, "reminders")
    if reminders is not None:
        tables["reminders"] = {
            "on_clear": _flag(reminders.get("on_clear"), "reminders.on_clear"),
            "on_clear_lost": _flag(reminders.get("on_clear_lost"), "reminders.on_clear_lost"),
            "repeat_minutes": _number(reminders.get("repeat_minutes"), "reminders.repeat_minutes"),
            "on_camera_lost": _flag(reminders.get("on_camera_lost", True), "reminders.on_camera_lost"),
        }
    email = _table(payload, "email")
    if email is not None:
        recipients = email.get("to") or []
        if isinstance(recipients, str):
            recipients = [part for part in re.split(r"[,;\s]+", recipients) if part]
        if not isinstance(recipients, list) or any(not isinstance(item, str) for item in recipients):
            raise ConfigError("email.to: expected addresses")
        enabled = _flag(email.get("enabled"), "email.enabled")
        mail: dict[str, object] = {
            "enabled": enabled,
            "host": _text(email.get("host"), "email.host"),
            "port": int(_number(email.get("port", 465), "email.port")),
            "security": email.get("security") if email.get("security") in ("ssl", "starttls", "none") else "ssl",
            "username": _text(email.get("username"), "email.username"),
            "from": _text(email.get("from"), "email.from"),
            "to": [item.strip() for item in recipients] or None,
        }
        password = email.get("password")
        if isinstance(password, str) and password:
            # Left empty on the page: the stored password stays.
            mail["password"] = password
        # Mail turned off leaves the account in the file as it was, for turning it on again.
        tables["email"] = mail if enabled else {"enabled": False}
    web = _table(payload, "web")
    if web is not None:
        if web.get("share") not in ("local", "lan"):
            raise ConfigError("web.share: expected local or lan")
        tables["web"] = {"share": web["share"]}
    cameras = payload.get("cameras")
    entries = None
    if cameras is not None:
        if not isinstance(cameras, list):
            raise ConfigError("cameras: expected a list")
        entries = [_camera(entry, f"camera[{number}]") for number, entry in enumerate(cameras)]
    return update_settings(path, tables, entries)


def _jpeg(image: np.ndarray) -> str:
    low, high = np.percentile(image[::4, ::4], (1.0, 99.8))
    stretched = np.clip((image - low) / max(float(high - low), 1e-4), 0.0, 1.0) ** 0.6
    picture = Image.fromarray((stretched * 255).astype(np.uint8))
    if picture.width > TEST_WIDTH:
        picture = picture.resize((TEST_WIDTH, round(picture.height * TEST_WIDTH / picture.width)), Image.BILINEAR)
    buffer = io.BytesIO()
    picture.save(buffer, format="JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


# What a camera in the file may have beyond the page's fields, and a look through it needs too.
_PROBE_KEYS = ("username", "password", "input_options", "insecure_tls", "timeout_seconds", "max_width")


def stored_camera(path: Path | str, index: object) -> Mapping[str, object] | None:
    """The ``[[camera]]`` numbered ``index`` in the settings file as written; None without one."""

    if isinstance(index, bool) or not isinstance(index, int):
        return None
    try:
        cameras = tomllib.loads(Path(path).read_text(encoding="utf-8")).get("camera", [])
    except (OSError, ValueError):
        return None
    entry = cameras[index] if isinstance(cameras, list) and 0 <= index < len(cameras) else None
    return entry if isinstance(entry, dict) else None


def probe_camera(
    spec: Mapping[str, object], *, ffmpeg: str = "", root: Path, stored: Mapping[str, object] | None = None
) -> dict[str, object]:
    """One short look through a camera being set up: its picture and the point sources in it.

    ``stored`` is the camera as the file has it, when it is there already: its credentials and
    options are used too. The sources are found in both halves of the look; whether they are
    stars (they move with the sky, they are not hot pixels) only the running monitor tells.
    """

    started = time.monotonic()
    kind = spec.get("type")
    entry: dict[str, object] = {"name": "test", "type": kind, "frames": TEST_FRAMES, "seconds": TEST_SECONDS}
    entry["path" if kind == "file" else "url"] = spec.get("path" if kind == "file" else "url") or ""
    entry.update({key: stored[key] for key in _PROBE_KEYS if stored is not None and key in stored})
    try:
        camera = parse_camera(entry, root)
        burst = build_source(camera, ffmpeg).grab()
    except ConfigError as error:
        return {"ok": False, "error": str(error)}
    except SourceError as error:
        return {"ok": False, "error": error.code, "detail": error.detail}
    image = burst.images[-1]
    params = AnalysisParams()
    found = detect_stars(image, None, params.detection).xy
    if len(burst.images) > 1:
        earlier = detect_stars(burst.images[0], None, params.detection).xy
        radius = params.match_radius_px + params.drift_px_per_minute * burst.seconds_apart / 60.0
        found = found[_near(found, earlier, radius)]
    height, width = image.shape
    sources = [[round(float(x) / width, 4), round(float(y) / height, 4)] for x, y in found[:MAX_SOURCES]]
    return {
        "ok": True,
        "width": width,
        "height": height,
        "frames": burst.frames,
        "sources": sources,
        "count": len(found),
        "image": _jpeg(image),
        "seconds": round(time.monotonic() - started, 1),
    }
