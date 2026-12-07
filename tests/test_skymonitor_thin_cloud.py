from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta

import pytest

from skymonitor.analysis import AnalysisParams, CameraAnalyzer, Verdict
from skymonitor.config import load_config
from skymonitor.service import Monitor, SafetyHolder, sky_quality
from skymonitor.skyref import SkyReference
from skymonitor.synthetic import SkyScene
from skymonitor_helpers import NIGHT, Clock, SkySource, sky_burst

PARAMS = replace(AnalysisParams(), require_mature=False)


def _second_look(expected: float | None, scene: SkyScene = SkyScene()):
    analyzer = CameraAnalyzer(PARAMS)
    analyzer.assess(sky_burst(scene, 0), expected_stars=expected)
    return analyzer.assess(sky_burst(scene, 1), expected_stars=expected)


def test_stars_everywhere_but_too_few_are_thin_cloud() -> None:
    clear, thin, thick, unknown = _second_look(450), _second_look(700), _second_look(1500), _second_look(None)
    stars = clear.star_count

    assert (clear.verdict, clear.reason) == (Verdict.CLEAR, "CLEAR")
    assert (thin.verdict, thin.reason) == (Verdict.PARTLY, "THIN_CLOUD")
    assert thin.coverage > 0.9 and thin.transparency == pytest.approx(stars / 700, abs=0.01)
    assert thin.quality == pytest.approx(thin.transparency)
    assert thin.required_stars == 490
    assert (thick.verdict, thick.reason) == (Verdict.CLOUDY, "FEW_STARS")
    # Without a reference the old rules apply.
    assert (unknown.verdict, unknown.transparency, unknown.expected_stars) == (Verdict.CLEAR, None, None)
    assert thin.to_json()["transparency"] == round(thin.transparency, 3) and thin.to_json()["expectedStars"] == 700


def test_a_reference_too_small_to_judge_by_is_ignored() -> None:
    few = _second_look(40, SkyScene(stars=30))

    assert few.transparency is None


def test_one_poor_look_does_not_flip_the_verdict_but_a_cloudy_one_does() -> None:
    def after_clear_looks(last: SkyScene):
        analyzer = CameraAnalyzer(PARAMS)
        looks = [analyzer.assess(sky_burst(SkyScene(), minute), expected_stars=450) for minute in range(4)]
        assert looks[-1].verdict is Verdict.CLEAR
        return analyzer.assess(sky_burst(last, 4), expected_stars=450)

    # More noise hides the faint stars of the same field.
    poor, cloudy = after_clear_looks(SkyScene(noise=0.06)), after_clear_looks(SkyScene(noise=0.1))

    # The median of the last three looks still holds two clear ones ...
    assert 0.4 * 450 < poor.star_count < 0.7 * 450
    assert poor.verdict is Verdict.CLEAR and poor.transparency > 0.7
    # ... but a look that is cloudy on its own counts at once.
    assert cloudy.star_count < 0.4 * 450
    assert (cloudy.verdict, cloudy.reason) == (Verdict.CLOUDY, "FEW_STARS")
    assert cloudy.transparency == pytest.approx(cloudy.star_count / 450)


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


def _night_with_reference(tmp_path, stars: int) -> tuple[list[dict], SkyReference]:
    """Nine looks at the synthetic sky (about 330 stars) after two nights that showed ``stars``."""

    path = tmp_path / "sky-monitor.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    config = load_config(path)
    stored = config.output.directory / "state" / "sky.reference.json"
    reference = SkyReference(100.03, stored)
    for night in (1, 2):
        start = NIGHT - timedelta(days=night) + timedelta(minutes=3.9344 * night)
        for minute in range(-30, 40):
            reference.add(start + timedelta(minutes=minute), f"10-0{6 - night}", stars)
    reference.save()
    clock = Clock()
    monitor = Monitor(config, sources={"sky": SkySource(SkyScene(), clock)}, clock=clock, holder=SafetyHolder())
    statuses = []
    for _ in range(9):
        statuses.append(monitor.cycle())
        clock.advance(60)
    monitor.close()
    learned = SkyReference(100.03, stored)
    learned.restore()
    return statuses, learned


def test_the_monitor_keeps_the_roof_closed_under_thin_cloud(tmp_path) -> None:
    statuses, learned = _night_with_reference(tmp_path, 700)

    last = statuses[-1]
    camera = last["cameras"][0]
    assert camera["reason"] == "THIN_CLOUD" and camera["expectedStars"] == 700
    # Standard tolerance: transparency 0.65 and 0.35 sit where coverage 0.70 and 0.40 do.
    assert camera["quality"] == pytest.approx(camera["transparency"] + 0.05, abs=0.002)
    assert not last["safe"] and last["coverage"] == camera["quality"]
    assert last["message"].startswith("有薄云：星光只有晴夜的")
    # Dark looks of this night taught the reference too.
    assert learned.nights() == 3


def test_a_clear_sky_just_above_the_thin_cloud_threshold_opens_the_roof(tmp_path) -> None:
    statuses, _ = _night_with_reference(tmp_path, 480)

    judged = [status["cameras"][0] for status in statuses if status["cameras"][0]["verdict"] != "UNKNOWN"]
    assert judged and all(camera["reason"] == "CLEAR" for camera in judged)
    assert all(0.65 <= camera["transparency"] < 0.70 for camera in judged)
    assert statuses[-1]["safe"]


def test_damaged_history_does_not_stop_the_monitor(tmp_path) -> None:
    path = tmp_path / "sky-monitor.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    config = load_config(path)
    history = config.output.directory / "history"
    history.mkdir(parents=True)
    look = {"name": "sky", "verdict": "CLEAR", "starCount": 400}
    good = {"updatedAt": "2026-10-06T14:40:00+00:00", "coverage": 0.8, "cameras": [look]}
    lines = [b"\xff\xfe", b"[1]", b'{"cameras": 5}', json.dumps({"updatedAt": 3, "cameras": [look]}).encode()]
    (history / "2026-10-06.jsonl").write_bytes(b"\n".join([*lines, json.dumps(good).encode()]) + b"\n")
    clock = Clock()

    monitor = Monitor(config, sources={"sky": SkySource(SkyScene(), clock)}, clock=clock, holder=SafetyHolder())
    status = monitor.cycle()
    monitor.close()

    assert status["cameras"][0]["reason"] == "CONFIRMING"
    assert sky_quality(history, NIGHT) == 0.8
