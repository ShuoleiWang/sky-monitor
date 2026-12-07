"""What a clear, dark night looks like to a camera, by sidereal time.

A camera fixed to the ground sees the same stars at the same sidereal time every night, so the
number of stars it shows there on its clearest nights is the yardstick for every other night.
Thin cloud and haze dim all stars; the faint ones drop out long before any part of the sky looks
empty, which is why the count says more about thin cloud than where the stars are.

The reference is learned from the monitor's own looks, without a calibration step: for every
15-minute bin of local sidereal time each night contributes the median star count of its dark,
moonless looks in that bin, and the reference is the second-highest of those nightly values over
the last 30 nights (the highest while fewer than four nights saw the bin), so that one odd night
does not set it. Tonight never judges itself: a bin needs two other nights before it is used, so
a hazy first night cannot become its own yardstick.
"""

from __future__ import annotations

import json
import math
import os
from collections.abc import Iterable, Mapping
from datetime import datetime
from pathlib import Path

BIN_MINUTES = 15
KEEP_NIGHTS = 30
# Looks a night needs in a bin before its median counts.
MIN_LOOKS = 5
# Nights other than tonight that must have seen a bin before it judges thin cloud.
MIN_NIGHTS = 2
# Only fully dark, moonless looks teach the reference.
DARK_SUN_DEG = -18.0


def sidereal_hours(when: datetime, longitude_deg: float) -> float:
    """Local mean sidereal time in hours."""

    jd = when.timestamp() / 86400.0 + 2440587.5
    return (280.46061837 + 360.98564736629 * (jd - 2451545.0) + longitude_deg) % 360.0 / 15.0


def teaches(sun_altitude_deg: float | None, moon_altitude_deg: float | None) -> bool:
    """Whether a look was taken in conditions the reference describes."""

    return (
        sun_altitude_deg is not None
        and sun_altitude_deg <= DARK_SUN_DEG
        and (moon_altitude_deg is None or moon_altitude_deg < 0.0)
    )


class SkyReference:
    def __init__(self, longitude_deg: float, path: Path | None = None, camera: str = "") -> None:
        self._longitude = float(longitude_deg)
        self._path = path
        # What the counts depend on (the camera's picture, cut and stacking); a change starts again.
        self._camera = camera
        # bin -> night -> star counts of that night's looks in the bin
        self._bins: dict[int, dict[str, list[int]]] = {}
        self._changed = 0

    def _bin(self, when: datetime) -> int:
        return int(sidereal_hours(when, self._longitude) * 60.0 // BIN_MINUTES)

    def add(self, when: datetime, night: str, stars: int) -> None:
        """One look's star count, taken when ``teaches`` said yes."""

        counts = self._bins.setdefault(self._bin(when), {}).setdefault(night, [])
        if len(counts) < 4 * BIN_MINUTES:
            counts.append(int(stars))
            self._changed += 1
        if len({n for nights in self._bins.values() for n in nights}) > KEEP_NIGHTS + 5:
            self._prune()

    def _prune(self) -> None:
        nights = sorted({n for nights in self._bins.values() for n in nights})
        keep = set(nights[-KEEP_NIGHTS:])
        for nights_in_bin in self._bins.values():
            for night in [n for n in nights_in_bin if n not in keep]:
                del nights_in_bin[night]

    def _nightly(self, bin_: int, tonight: str | None = None) -> list[float]:
        values = []
        for night, counts in self._bins.get(bin_, {}).items():
            if night != tonight and len(counts) >= MIN_LOOKS:
                ordered = sorted(counts)
                values.append(float(ordered[len(ordered) // 2]))
        return sorted(values, reverse=True)

    def expected(self, when: datetime, tonight: str | None = None) -> float | None:
        """Stars a clear, dark, moonless sky shows at that sidereal time, from nights other than
        ``tonight``; None while fewer than ``MIN_NIGHTS`` of them saw it or a neighbouring bin."""

        bin_ = self._bin(when)
        bins = 24 * 60 // BIN_MINUTES
        for candidate in (bin_, (bin_ - 1) % bins, (bin_ + 1) % bins):
            values = self._nightly(candidate, tonight)
            if len(values) >= MIN_NIGHTS:
                return values[1] if len(values) >= 4 else values[0]
        return None

    def nights(self) -> int:
        return len({n for nights in self._bins.values() for n in nights})

    def coverage_hours(self) -> float:
        """How much of the sidereal day the reference already knows."""

        return sum(1 for b in self._bins if len(self._nightly(b)) >= MIN_NIGHTS) * BIN_MINUTES / 60.0

    def clear(self) -> None:
        """Forget everything learned."""

        self._bins = {}
        self._changed += 1

    def learn_from_history(self, entries: Iterable[Mapping[str, object]], camera: str, night_of) -> int:
        """Rebuild from the monitor's history; returns the looks that taught it."""

        taught = 0
        for entry in entries:
            if not isinstance(entry, Mapping):
                continue
            cameras = entry.get("cameras")
            if not isinstance(cameras, list):
                continue
            look = next((c for c in cameras if isinstance(c, Mapping) and c.get("name") == camera), None)
            if not look or look.get("verdict") in (None, "UNKNOWN"):
                continue
            sun, moon = entry.get("sun"), entry.get("moon")
            sun = sun.get("altitudeDeg") if isinstance(sun, Mapping) else None
            moon = moon.get("altitudeDeg") if isinstance(moon, Mapping) else None
            try:
                if not teaches(sun, moon):
                    continue
                stars = look["starCount"]
                when = datetime.fromisoformat(str(entry["updatedAt"]).replace("Z", "+00:00"))
                if isinstance(stars, bool) or not isinstance(stars, int) or when.tzinfo is None:
                    continue
            except (KeyError, ValueError, TypeError):
                continue
            self.add(when, night_of(when), stars)
            taught += 1
        return taught

    def save(self) -> None:
        if self._path is None or not self._changed:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_name(self._path.name + ".tmp")
        payload = {
            "binMinutes": BIN_MINUTES,
            "camera": self._camera,
            "bins": {str(b): nights for b, nights in self._bins.items()},
        }
        temporary.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
        os.replace(temporary, self._path)
        self._changed = 0

    def restore(self) -> str:
        """Read what was kept: "kept"; "changed" when it was learned for another camera setup (the
        reference then starts empty); "none" when there is nothing readable."""

        if self._path is None:
            return "none"
        try:
            stored = json.loads(self._path.read_text(encoding="utf-8", errors="replace"))
            if stored.get("binMinutes") != BIN_MINUTES:
                return "none"
            # A reference kept without a setup (before setups were recorded) is taken as this one.
            if stored.get("camera") and self._camera and stored["camera"] != self._camera:
                self.clear()
                return "changed"
            self._bins = {
                int(b): {str(n): [int(v) for v in counts] for n, counts in nights.items()}
                for b, nights in stored["bins"].items()
            }
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self._bins = {}
            return "none"
        return "kept"


def twilight_factor(sun_altitude_deg: float | None) -> float:
    """Share of the dark-sky stars that twilight leaves visible.

    Measured on four clear evenings with a 2560x1440 surveillance camera (Oct 2026): the count
    levels off at -15 degrees and was 80 % of it at -14, 63 % at -13, 43 % at -12 and 20 % at -11;
    the curve fitted to them gives 87, 69, 42 and 19 %.
    """

    if sun_altitude_deg is None:
        return 1.0
    return 1.0 / (1.0 + math.exp((sun_altitude_deg + 12.3) / 0.9))
