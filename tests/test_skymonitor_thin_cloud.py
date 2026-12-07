from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from skymonitor.analysis import AnalysisParams, CameraAnalyzer, Verdict
from skymonitor.config import load_config
from skymonitor.service import Monitor, SafetyHolder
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


def test_one_poor_look_does_not_flip_the_verdict() -> None:
    scene = SkyScene()
    analyzer = CameraAnalyzer(PARAMS)
    looks = [analyzer.assess(sky_burst(scene, minute), expected_stars=450) for minute in range(4)]
    dim = analyzer.assess(sky_burst(SkyScene(stars=120), 4), expected_stars=450)

    assert looks[-1].verdict is Verdict.CLEAR
    # The median of the last three looks still holds two clear ones.
    assert dim.transparency > 0.7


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


def test_the_monitor_keeps_the_roof_closed_under_thin_cloud(tmp_path) -> None:
    path = tmp_path / "sky-monitor.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    config = load_config(path)
    # Two earlier nights showed 700 stars at this sidereal time.
    reference = SkyReference(100.03, config.output.directory / "state" / "sky.reference.json")
    for night in (1, 2):
        start = NIGHT - timedelta(days=night) + timedelta(minutes=3.9344 * night)
        for minute in range(-30, 40):
            reference.add(start + timedelta(minutes=minute), f"10-0{6 - night}", 700)
    reference.save()
    clock = Clock()
    monitor = Monitor(config, sources={"sky": SkySource(SkyScene(), clock)}, clock=clock, holder=SafetyHolder())

    statuses = []
    for _ in range(9):
        statuses.append(monitor.cycle())
        clock.advance(60)

    last = statuses[-1]
    camera = last["cameras"][0]
    assert camera["reason"] == "THIN_CLOUD" and camera["expectedStars"] == 700
    assert not last["safe"] and last["coverage"] == pytest.approx(camera["transparency"], abs=0.01)
    assert last["message"].startswith("有薄云：星光只有晴夜的")
    monitor.close()
    # Dark looks of this night taught the reference too.
    learned = SkyReference(100.03, config.output.directory / "state" / "sky.reference.json")
    assert learned.restore() and learned.nights() == 3
