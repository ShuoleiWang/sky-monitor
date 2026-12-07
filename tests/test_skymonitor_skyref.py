from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from skymonitor.skyref import SkyReference, sidereal_hours, teaches, twilight_factor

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
    _nights(reference, {"10-06": 300, "10-07": 520})
    two = reference.expected(EVENING + timedelta(minutes=5))
    _nights(reference, {"10-06": 300, "10-07": 520, "10-08": 480, "10-09": 150})
    four = reference.expected(EVENING + timedelta(minutes=5))

    assert one is None  # one night is no yardstick yet
    assert two == 520
    assert four == 480  # 520 is the best night, kept out so that one odd night does not set it
    assert reference.expected(EVENING + timedelta(hours=6)) is None
    assert reference.nights() == 4


def test_tonight_never_judges_itself() -> None:
    reference = SkyReference(LONGITUDE)
    _nights(reference, {"10-06": 150})
    # A hazy first night: its own looks would make it look clear.
    assert reference.expected(EVENING + timedelta(minutes=5), "10-06") is None

    _nights(reference, {"10-06": 150, "10-07": 500, "10-08": 480})

    assert reference.expected(EVENING + timedelta(minutes=5), "10-08") == 500
    assert reference.expected(EVENING + timedelta(minutes=5), "10-07") == 480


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

    assert second.restore() == "kept"
    assert second.expected(EVENING + timedelta(minutes=5)) == 410
    assert SkyReference(LONGITUDE, tmp_path / "absent.json").restore() == "none"
    (tmp_path / "damaged.json").write_bytes(b"\xff\xfe{")
    assert SkyReference(LONGITUDE, tmp_path / "damaged.json").restore() == "none"


def test_a_changed_camera_starts_again(tmp_path) -> None:
    path = tmp_path / "sky.reference.json"
    first = SkyReference(LONGITUDE, path, camera="a")
    _nights(first, {"10-06": 410, "10-07": 390})
    first.save()

    same, other = SkyReference(LONGITUDE, path, camera="a"), SkyReference(LONGITUDE, path, camera="b")

    assert same.restore() == "kept" and same.nights() == 2
    assert other.restore() == "changed" and other.nights() == 0
    other.save()
    assert SkyReference(LONGITUDE, path, camera="b").restore() == "kept"


def test_only_dark_moonless_looks_teach() -> None:
    assert teaches(-20.0, -5.0) and teaches(-18.0, None)
    assert not teaches(-15.0, -5.0) and not teaches(-25.0, 10.0) and not teaches(None, -5.0)


def test_learning_from_history_uses_the_right_camera_and_conditions() -> None:
    entries: list[object] = []
    for night in range(2):
        start = EVENING + timedelta(days=night) - timedelta(minutes=3.9344 * night)
        for minute in range(10):
            moment = start + timedelta(minutes=minute)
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
    twilight = {"altitudeDeg": -10}
    entries.append(
        {
            "updatedAt": EVENING.isoformat(),
            "sun": twilight,
            "cameras": [{"name": "nw", "verdict": "CLEAR", "starCount": 5}],
        }
    )
    # Damaged lines are passed over.
    entries += [
        ["not", "a", "look"],
        {
            "updatedAt": EVENING.isoformat(),
            "sun": {"altitudeDeg": -30},
            "cameras": [{"name": "nw", "verdict": "CLEAR", "starCount": "many"}],
        },
        {
            "updatedAt": "2026-10-06T14:00:00",
            "sun": {"altitudeDeg": -30},
            "cameras": [{"name": "nw", "verdict": "CLEAR", "starCount": 9}],
        },
        {
            "updatedAt": EVENING.isoformat(),
            "sun": {"altitudeDeg": "low"},
            "cameras": [{"name": "nw", "verdict": "CLEAR", "starCount": 9}],
        },
        {"updatedAt": EVENING.isoformat(), "cameras": "nw"},
    ]
    reference = SkyReference(LONGITUDE)

    taught = reference.learn_from_history(entries, "nw", lambda when: when.date().isoformat())

    assert taught == 20
    assert reference.expected(EVENING + timedelta(minutes=3)) == 420


def test_twilight_hides_the_faint_stars() -> None:
    assert twilight_factor(-25) == pytest.approx(1.0, abs=1e-3)
    assert twilight_factor(-15) == pytest.approx(0.95, abs=0.02)
    assert twilight_factor(-12) == pytest.approx(0.42, abs=0.03)
    assert twilight_factor(-10) < 0.1
