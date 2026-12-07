"""The seeing log: the star-profile measurement, the seeing model and the folder watch."""

from __future__ import annotations

import json
import math
import os
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest

from skymonitor import fitsio, seeing
from skymonitor.cli import main
from skymonitor.config import SeeingConfig, load_config
from skymonitor.seeinglog import SeeingLog, _Worker, measure_path
from skymonitor.service import Monitor, SafetyHolder
from skymonitor.synthetic import SkyScene
from skymonitor.web import ControlPanel
from skymonitor_helpers import Clock, FakeRequest, SkySource

SCALE = 206.26480624709636 * 3.76 / 1200.0
START = 1_791_300_000.0  # 2026-10-06 13:20 UTC: the evening of 2026-10-06 at 100 E


def render(*, major: float = 3.6, minor: float = 3.0, angle_deg: float = 30.0, seed: int = 1) -> np.ndarray:
    """A 900 × 700 frame of beta-4 Moffat stars with the given FWHM (pixels) and orientation."""

    rng = np.random.default_rng(seed)
    height, width = 700, 900
    image = np.full((height, width), 1500.0) + rng.normal(0.0, 8.0, (height, width))
    yy, xx = np.mgrid[0:height, 0:width]
    ax, ay = major / (2.0 * math.sqrt(2.0**0.25 - 1.0)), minor / (2.0 * math.sqrt(2.0**0.25 - 1.0))
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    for gy in range(12):
        for gx in range(15):
            x0 = 30 + gx * 60 + rng.uniform(-6, 6)
            y0 = 25 + gy * 56 + rng.uniform(-6, 6)
            peak = rng.uniform(2000.0, 20000.0)
            box = (slice(max(0, int(y0) - 25), int(y0) + 26), slice(max(0, int(x0) - 25), int(x0) + 26))
            dx, dy = xx[box] - x0, yy[box] - y0
            u, v = dx * c + dy * s, -dx * s + dy * c
            image[box] += peak * (1.0 + (u / ax) ** 2 + (v / ay) ** 2) ** -4.0
    return np.clip(np.round(image), 0, 65535)


def write_fits(path: Path, image: np.ndarray, **cards: object) -> Path:
    header = {
        "SIMPLE": True,
        "BITPIX": 16,
        "NAXIS": 2,
        "NAXIS1": image.shape[1],
        "NAXIS2": image.shape[0],
        "BZERO": 32768,
        "BSCALE": 1,
        "IMAGETYP": "LIGHT",
        "FILTER": "L",
        "OBJECT": "Test field",
        "DATE-OBS": "2026-10-06T14:30:00.000",
        "EXPTIME": 300.0,
        "FOCALLEN": 1200.0,
        "FOCRATIO": 4.0,
        "XPIXSZ": 3.76,
        "AIRMASS": 1.3,
        **cards,
    }
    lines = []
    for key, value in header.items():
        if isinstance(value, bool):
            text = "T" if value else "F"
        elif isinstance(value, str):
            text = f"'{value}'"
        else:
            text = repr(value)
        lines.append(f"{key:<8}= {text:>20}".ljust(80))
    lines.append("END".ljust(80))
    head = "".join(lines).encode("ascii")
    head += b" " * (-len(head) % 2880)
    data = (image.astype(np.int32) - 32768).astype(">i2").tobytes()
    data += b"\0" * (-len(data) % 2880)
    path.write_bytes(head + data)
    return path


def test_frames_are_read_with_their_keywords(tmp_path) -> None:
    image = render()
    frame = write_fits(tmp_path / "a.fits", image, FILTER="Ha 7nm")

    pixels, header = fitsio.read_frame(frame)

    assert pixels.dtype == np.float32 and pixels.shape == image.shape
    assert np.array_equal(pixels, image.astype(np.float32))
    assert header["FILTER"] == "Ha 7nm" and header["EXPTIME"] == 300.0 and header["SIMPLE"] is True
    assert fitsio.read_header(frame)["IMAGETYP"] == "LIGHT"


def test_the_star_profile_is_recovered() -> None:
    image = render(major=3.6, minor=3.0, angle_deg=30.0)
    header = {"FOCALLEN": 1200.0, "FOCRATIO": 4.0, "XPIXSZ": 3.76, "BITPIX": 16, "BZERO": 32768}

    measured = seeing.measure(image, header)

    assert measured is not None and measured.stars >= 100
    assert measured.major == pytest.approx(3.6 * SCALE, rel=0.03)
    assert measured.minor == pytest.approx(3.0 * SCALE, rel=0.03)
    assert measured.fwhm == pytest.approx(math.sqrt(3.6 * 3.0) * SCALE, rel=0.03)
    assert measured.elongation == pytest.approx((3.6 - 3.0) / (3.6 + 3.0), abs=0.015)
    assert measured.angle_deg == pytest.approx(30.0, abs=5.0)


def test_round_stars_show_no_stretch() -> None:
    measured = seeing.measure(render(major=3.2, minor=3.2), {"FOCALLEN": 1200.0, "XPIXSZ": 3.76, "BITPIX": 16})

    assert measured is not None and measured.elongation < 0.02


def test_too_few_stars_or_no_scale_give_no_measurement() -> None:
    blank = np.full((300, 400), 1000.0) + np.random.default_rng(2).normal(0, 5, (300, 400))

    assert seeing.measure(blank, {"FOCALLEN": 1200.0, "XPIXSZ": 3.76}) is None
    assert seeing.measure(render(), {"BITPIX": 16}) is None


def test_the_seeing_model() -> None:
    instrument = seeing.Instrument.from_header({"FOCALLEN": 1200.0, "FOCRATIO": 4.0, "XPIXSZ": 3.76})
    assert instrument is not None and instrument.scale == pytest.approx(SCALE) and instrument.aperture_m == 0.3
    floor = instrument.floor(550.0, 0.4)
    assert floor == pytest.approx(math.sqrt(0.389**2 + 0.4397**2 + 0.4**2), abs=0.01)

    value = seeing.zenith_seeing(2.0, floor, 1.3, 550.0)
    assert value == pytest.approx(math.sqrt(4.0 - floor**2) * 1.3**-0.6 * 1.1**0.2, rel=1e-9)
    # A long exposure is sharper than a DIMM's Kolmogorov value, the more so the better the seeing (larger r0).
    assert 1.05 * value < seeing.dimm_equivalent(value) < 1.25 * value
    assert seeing.dimm_equivalent(1.0) / 1.0 > seeing.dimm_equivalent(3.0) / 3.0

    assert seeing.airmass({"CENTALT": 30.0}) == pytest.approx(1.99, abs=0.02)
    assert seeing.airmass({"AIRMASS": 1.25}) == 1.25 and seeing.airmass({}) is None
    assert seeing.wavelength("R") == 640.0 and seeing.wavelength("Ha 7nm") == 656.0 and seeing.wavelength(None) == 550.0


def _log(tmp_path: Path, now: list[float], **settings: object) -> tuple[SeeingLog, Path]:
    images = tmp_path / "images"
    images.mkdir(exist_ok=True)
    config = SeeingConfig(images=images, **settings)  # type: ignore[arg-type]
    log = SeeingLog(config, tmp_path / "data" / "seeing", longitude=100.03, inline=True, clock=lambda: now[0])
    return log, images


def _place(folder: Path, name: str, when: float, **cards: object) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    frame = write_fits(folder / name, render(seed=len(name)), **cards)
    os.utime(frame, (when, when))
    return frame


def test_new_frames_are_measured_once_when_they_hold_still(tmp_path) -> None:
    now = [START]
    log, images = _log(tmp_path, now)
    _place(images / "Field_2026-10-06" / "LIGHT" / "L", "light1.fits", START - 60)
    _place(images / "Field_2026-10-06" / "FLAT" / "L", "flat1.fits", START - 60, IMAGETYP="FLAT")

    assert log.scan() == 0  # seen once: not yet known to be finished
    assert log.scan() == 1
    assert log.scan() == 0
    records = log.records()
    assert [r["file"] for r in records] == ["Field_2026-10-06/LIGHT/L/light1.fits"]
    assert records[0]["night"] == "2026-10-06" and records[0]["filter"] == "L" and records[0]["seeing"] > 0

    again, _ = _log(tmp_path, now)  # a restart keeps what was measured
    assert again.scan() == 0 and again.scan() == 0


def test_old_frames_wait_for_the_backfill(tmp_path) -> None:
    now = [START]
    log, images = _log(tmp_path, now)
    _place(images / "Old" / "LIGHT", "old.fits", START - 2 * 86400)

    assert log.scan() == 0 and log.scan() == 0
    assert log.scan(everything=True) == 1


def test_a_night_counts_only_clear_steady_frames_of_the_chosen_filters(tmp_path) -> None:
    now = [START]
    images = tmp_path / "images"
    skies = {"light-a.fits": 0.9, "light-b.fits": 0.9, "light-cloud.fits": 0.2, "light-g.fits": 0.9}
    config = SeeingConfig(images=images, filters=("L",))
    folder = images / "Field" / "LIGHT"
    for name in skies:
        _place(folder, name, START - 60, FILTER="G" if name == "light-g.fits" else "L")
    answers = iter([skies[name] for name in sorted(skies)])
    log = SeeingLog(
        config,
        tmp_path / "data" / "seeing",
        longitude=100.03,
        quality_at=lambda moment: next(answers),
        inline=True,
        clock=lambda: now[0],
    )
    log.scan()
    assert log.scan() == 4

    night = log.nights()[-1]
    assert night["night"] == "2026-10-06" and night["frames"] == 4 and night["used"] == 2
    assert night["filters"] == ["L"] and night["p10"] <= night["median"] <= night["p90"]
    block = log.status_block(now=datetime(2026, 10, 6, 16, 0, tzinfo=UTC))
    assert block["tonight"]["used"] == 2 and block["last"]["filter"] in ("L", "G")


SETTINGS = """language = "zh"
[site]
name = "Test site"
latitude = 26.70
longitude = 100.03

[forecast]
enabled = false

[[camera]]
name = "sky"
type = "file"
path = "unused.png"

[output]
directory = "data"

[seeing]
images = "images"
"""


def test_the_status_and_the_page_carry_the_seeing(tmp_path) -> None:
    path = tmp_path / "sky-monitor.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    config = load_config(path)
    assert config.seeing.images == (tmp_path / "images").resolve()
    now = [START]
    _place(tmp_path / "images" / "Field" / "LIGHT", "light.fits", START - 60)
    log = SeeingLog(
        config.seeing, config.output.directory / "seeing", longitude=100.03, inline=True, clock=lambda: now[0]
    )
    log.scan()
    log.scan()
    clock = Clock()
    monitor = Monitor(
        config,
        sources={"sky": SkySource(SkyScene(), clock)},
        clock=clock,
        holder=SafetyHolder(),
        mailer=lambda *a: None,
        seeing=log,
    )
    try:
        status = monitor.cycle()
        assert status["seeing"]["last"]["filter"] == "L"
        panel = ControlPanel(
            monitor, language="zh", config_path=path, preview_dir=tmp_path, site="Test site", email_enabled=False
        )
        request = FakeRequest("GET", "/api/seeing?nights=7", "127.0.0.1")
        assert panel.handle(request, "GET", request.path, b"")
        assert request.json()["nights"][-1]["used"] == 1
        page = FakeRequest("GET", "/", "127.0.0.1")
        panel.handle(page, "GET", "/", b"")
        assert "seeingBlock" in page.text() and "seNote" in page.text()
    finally:
        monitor.close()


def test_the_command_line_measures_frames(tmp_path, capsys, monkeypatch) -> None:
    path = tmp_path / "sky-monitor.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    frame = _place(tmp_path / "images" / "Field" / "LIGHT", "light.fits", START - 60)

    assert main(["seeing", "--config", str(path), str(frame)]) == 0
    out = capsys.readouterr().out
    assert "FWHM" in out and "seeing" in out and "light.fits" in out

    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)  # no settings file here: measuring pictures still works
    assert main(["seeing", str(frame)]) == 0
    assert "light.fits" in capsys.readouterr().out

    assert main(["seeing", "--config", str(path), "--backfill", str(tmp_path / "images")]) == 0
    assert main(["seeing", "--config", str(path)]) == 0
    assert "2026-10-06" in capsys.readouterr().out


def test_the_measuring_process_is_stopped_when_it_hangs() -> None:
    worker = _Worker(math.sqrt)
    try:
        assert worker.call((16.0,), 60.0) == 4.0
        with pytest.raises(RuntimeError, match="ValueError"):
            worker.call((-1.0,), 60.0)
    finally:
        worker.stop()
    hung = _Worker(time.sleep)
    with pytest.raises(TimeoutError):
        hung.call((600.0,), 0.5)
    hung.stop()

    assert not worker.alive() and not hung.alive()


def test_a_frame_sharper_than_the_optics_gets_no_seeing(tmp_path) -> None:
    frame = write_fits(tmp_path / "light.fits", render())

    record = measure_path(str(frame), 20.0, 25.0)

    assert record["error"] == "below the optics' floor" and "seeing" not in record


def test_old_nights_are_archived_and_a_damaged_log_is_read(tmp_path) -> None:
    folder = tmp_path / "data" / "seeing"
    folder.mkdir(parents=True)
    nights = [f"2026-{1 + day // 28:02d}-{1 + day % 28:02d}" for day in range(125)]
    lines = [
        json.dumps({"file": f"n{day}.fits", "night": night, "at": f"{night}T15:00:00+00:00", "seeing": 2.0})
        for day, night in enumerate(nights)
    ]
    damaged = ["� broken", "[1, 2]", json.dumps({"night": nights[-1], "seeing": "abc", "dimm": 1, "fwhm": 1})]
    (folder / "frames.jsonl").write_bytes(
        "\n".join(lines + damaged).encode("utf-8").replace(b"\xef\xbf\xbd", b"\xff") + b"\n"
    )
    now = [START]

    log, images = _log(tmp_path, now)

    assert {record["night"] for record in log.records()} == set(nights[5:])
    assert len((folder / "frames-archive.jsonl").read_text(encoding="utf-8").splitlines()) == 7
    assert log.nights(count=3)[-1]["night"] == nights[-1] and log.status_block()["last"] is not None
    # A backfill measures neither the archived frames nor the kept ones again.
    _place(images, "n0.fits", START - 300 * 86400)
    _place(images, "new.fits", START - 300 * 86400)
    assert log.scan(everything=True) == 1
