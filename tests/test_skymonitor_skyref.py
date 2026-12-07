from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from skymonitor.skyref import SkyReference, sidereal_hours, teaches, transparency, twilight_factor

LONGITUDE = 100.03
EVENING = datetime(2026, 10, 6, 14, 0, tzinfo=UTC)


def _nights(reference: SkyReference, counts_by_night: dict[str, int], minutes: int = 20) -> None:
    """Teach one count per night at the same sidereal time (each night 3.94 min earlier by the clock)."""

    for index, (night, count) in enumerate(counts_by_night.items()):
        start = EVENING + timedelta(days=index) - timedelta(minutes=3.9344 * index)
        for minute in range(minutes):
            reference.add(start + timedelta(minutes=minute), night, count)


def test_sidereal_time_repeats_four_minutes_earlier_each_day() -> None:
    first = sidereal_hours(EVENING, LONGITUDE)
    next_day = sidereal_hours(EVENING + timedelta(days=1) - timedelta(minutes=3.9344), LONGITUDE)
    assert abs(first - next_day) < 0.001


def test_the_reference_is_the_second_best_night_once_four_nights_saw_the_bin() -> None:
    reference = SkyReference(LONGITUDE)

    _nights(reference, {"10-06": 300})
    one = reference.expected(EVENING + timedelta(minutes=5))
    _nights(reference, {"10-06": 300, "10-07": 520, "10-08": 480, "10-09": 150})
    four = reference.expected(EVENING + timedelta(minutes=5))

    assert one == 300
    assert four == 480  # 520 is the best night, kept out so that one odd night does not set it
    assert reference.expected(EVENING + timedelta(hours=6)) is None
    assert reference.nights() == 4


def test_a_night_with_too_few_looks_in_a_bin_does_not_count() -> None:
    reference = SkyReference(LONGITUDE)
    for minute in range(3):
        reference.add(EVENING + timedelta(minutes=minute), "10-06", 400)

    assert reference.expected(EVENING) is None


def test_the_reference_is_kept_between_runs(tmp_path) -> None:
    path = tmp_path / "sky.reference.json"
    first = SkyReference(LONGITUDE, path)
    _nights(first, {"10-06": 410, "10-07": 390})
    first.save()

    second = SkyReference(LONGITUDE, path)

    assert second.restore()
    assert second.expected(EVENING + timedelta(minutes=5)) == 410
    assert not SkyReference(LONGITUDE, tmp_path / "absent.json").restore()


def test_only_dark_moonless_looks_teach() -> None:
    assert teaches(-20.0, -5.0) and teaches(-18.0, None)
    assert not teaches(-15.0, -5.0) and not teaches(-25.0, 10.0) and not teaches(None, -5.0)


def test_learning_from_history_uses_the_right_camera_and_conditions() -> None:
    entries = []
    for minute in range(10):
        moment = EVENING + timedelta(minutes=minute)
        entries.append(
            {
                "updatedAt": moment.isoformat(),
                "sun": {"altitudeDeg": -30},
                "moon": {"altitudeDeg": -10},
                "cameras": [
                    {"name": "nw", "verdict": "CLEAR", "starCount": 420},
                    {"name": "s", "verdict": "CLEAR", "starCount": 90},
                ],
            }
        )
    entries.append(
        {
            "updatedAt": EVENING.isoformat(),
            "sun": {"altitudeDeg": -10},
            "moon": {"altitudeDeg": -10},
            "cameras": [{"name": "nw", "verdict": "CLEAR", "starCount": 5}],
        }
    )
    reference = SkyReference(LONGITUDE)

    taught = reference.learn_from_history(entries, "nw", lambda when: "10-06")

    assert taught == 10
    assert reference.expected(EVENING + timedelta(minutes=3)) == 420


def test_transparency_and_twilight() -> None:
    assert transparency(240, 400) == pytest.approx(0.6)
    assert transparency(500, 400) == 1.0
    assert transparency(100, None) is None
    assert transparency(140, 400, moon_factor=0.5) == pytest.approx(0.7)
    assert twilight_factor(-25) == pytest.approx(1.0, abs=1e-3)
    assert twilight_factor(-15) == pytest.approx(0.95, abs=0.02)
    assert twilight_factor(-12) == pytest.approx(0.42, abs=0.03)
    assert twilight_factor(-10) < 0.1
