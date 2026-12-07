"""The seeing log: every new light frame of the imaging program, measured once, summed up by night.

Once a minute the image folder is listed. A frame is measured when its size and time
stamp held still between two listings and it is at least ten seconds old; frames older
than twelve hours before the monitor started are left alone (``sky-monitor seeing
--backfill`` measures those). The measurement runs in a separate process at a low
priority, so a slow frame never delays a look at the sky, and nothing here can change
the roof's answer.

Each light frame becomes one line of ``seeing/frames.jsonl``; once a day the lines of all but
the last 120 nights move to ``seeing/frames-archive.jsonl``. A night's seeing is the
median over its frames that count: a filter from ``[seeing] filters``, enough stars, no
coherent stretch (trailing, wind), the sky clear by this monitor's own cameras at the
time, and starlight within half of the night's best for that target and filter.
"""

from __future__ import annotations

import json
import logging
import math
import multiprocessing
import os
import threading
import time
from collections import defaultdict
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np

from . import fitsio, seeing
from .config import SeeingConfig
from .night import night_of

LOG = logging.getLogger(__name__)
FRAMES = "frames.jsonl"
ARCHIVE = "frames-archive.jsonl"
# Nights kept in the frames file; older ones are archived.
KEEP_NIGHTS = 120
SETTLE_SECONDS = 10.0
LOOKBACK_HOURS = 12.0
MEASURE_TIMEOUT_SECONDS = 300.0
_HEADER_KEYS = {
    "OBJECT": "object",
    "PIERSIDE": "pierSide",
    "FOCPOS": "focuser",
    "FOCTEMP": "focuserTempC",
    "AMBTEMP": "ambientTempC",
    "HUMIDITY": "humidity",
    "DEWPOINT": "dewPointC",
    "WINDSPD": "windSpeed",
    "CCD-TEMP": "sensorTempC",
}


def measure_path(path: str, optics_arcsec: float, outer_scale_m: float) -> dict[str, Any]:
    """One frame as a log line; ``{"skip": ...}`` for a frame that is not a light."""

    frame = Path(path)
    header = fitsio.read_header(frame)
    kind = str(header.get("IMAGETYP", "LIGHT")).upper()
    if "LIGHT" not in kind and "OBJECT" not in kind:
        return {"skip": kind or "unknown"}
    image, header = fitsio.read_frame(frame)
    record: dict[str, Any] = {
        "filter": str(header.get("FILTER", "")).strip() or None,
        "exposure": _number(header.get("EXPTIME", header.get("EXPOSURE"))),
        "airmass": seeing.airmass(header),
        "altitudeDeg": _number(header.get("CENTALT", header.get("OBJCTALT"))),
    }
    observed = _observed(header.get("DATE-OBS"), record["exposure"])
    record["at"] = (observed or datetime.fromtimestamp(os.path.getmtime(frame), UTC)).isoformat(timespec="seconds")
    for key, name in _HEADER_KEYS.items():
        value = header.get(key)
        if value is not None and value != "":
            record[name] = value if isinstance(value, str) else _number(value)
    measured = seeing.measure(image, header)
    instrument = seeing.Instrument.from_header(header)
    if measured is None or instrument is None:
        record["error"] = "no plate scale" if instrument is None else "too few stars"
        return record
    record.update(measured.to_json())
    wavelength = seeing.wavelength(record["filter"])
    floor = instrument.floor(wavelength, optics_arcsec)
    record.update(wavelengthNm=wavelength, floor=round(floor, 3))
    if record["airmass"] is not None:
        if measured.minor <= floor:
            # Sharper than the optics allow: the plate scale or the optics' blur is set wrong.
            record["error"] = "below the optics' floor"
            return record
        value = seeing.zenith_seeing(measured.minor, floor, record["airmass"], wavelength)
        record["seeing"] = round(value, 3)
        record["dimm"] = round(seeing.dimm_equivalent(value, outer_scale_m), 3)
    return record


def _observed(text: object, exposure: float | None) -> datetime | None:
    """The middle of the exposure (DATE-OBS is its start, in UTC)."""

    if not isinstance(text, str) or len(text) < 19:
        return None
    try:
        start = datetime.fromisoformat(text[:19]).replace(tzinfo=UTC)
    except ValueError:
        return None
    return start + timedelta(seconds=(exposure or 0.0) / 2.0)


def _number(value: object) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _group(record: Mapping[str, Any]) -> tuple[str, str, str]:
    """A night's frames of one target through one filter."""

    return str(record.get("night")), str(record.get("object")), str(record.get("filter"))


def _lower_priority() -> None:
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    try:
        if os.name == "nt":
            import ctypes

            below_normal = 0x00004000
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), below_normal)
        else:
            os.nice(10)
    except (OSError, AttributeError):
        pass


def _serve(connection: Any, function: Callable[..., Any]) -> None:
    """The measuring process: arguments in, ("ok", result) or ("error", text) out, until the pipe closes."""

    _lower_priority()
    while True:
        try:
            arguments = connection.recv()
        except (EOFError, OSError):
            return
        try:
            answer: tuple[str, Any] = ("ok", function(*arguments))
        except Exception as error:
            answer = ("error", f"{type(error).__name__}: {error}")
        try:
            connection.send(answer)
        except OSError:
            return


class _Worker:
    """A process of its own that runs ``function``; one that hangs is stopped outright."""

    def __init__(self, function: Callable[..., Any]) -> None:
        context = multiprocessing.get_context("spawn")
        self._connection, child = context.Pipe()
        self._process = context.Process(target=_serve, args=(child, function), name="seeing", daemon=True)
        self._process.start()
        child.close()

    def call(self, arguments: tuple[Any, ...], timeout: float) -> Any:
        """The result; TimeoutError when it takes longer, RuntimeError when the function fails,
        EOFError or OSError when the process is gone."""

        self._connection.send(arguments)
        if not self._connection.poll(timeout):
            raise TimeoutError
        kind, value = self._connection.recv()
        if kind == "error":
            raise RuntimeError(value)
        return value

    def alive(self) -> bool:
        return self._process.is_alive()

    def stop(self) -> None:
        self._process.terminate()
        self._process.join(2.0)
        if self._process.is_alive():
            self._process.kill()
            self._process.join(1.0)
        self._connection.close()


class SeeingLog:
    """The image folder watched, its light frames measured and kept by night."""

    def __init__(
        self,
        settings: SeeingConfig,
        directory: Path,
        *,
        longitude: float | None = None,
        quality_at: Callable[[datetime], float | None] | None = None,
        inline: bool = False,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._settings = settings
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._frames = self._directory / FRAMES
        self._longitude = longitude
        self._quality_at = quality_at
        self._inline = inline
        self._clock = clock
        self._lock = threading.Lock()
        self._cutoff = clock() - LOOKBACK_HOURS * 3600.0
        self._seen: dict[str, tuple[int, float]] = {}
        self._skipped: set[str] = set()
        # Frames older than the cutoff: left to the backfill, and not looked at again.
        self._old: set[str] = set()
        self._failures: dict[str, int] = {}
        self._worker_lock = threading.Lock()
        self._worker: _Worker | None = None
        self._closed = False
        self._cache: tuple[int, list[dict[str, Any]]] = (-1, [])
        self._archive()
        self._done = {str(record.get("file")) for record in self.records()} | self._archived()

    # --- the watch -------------------------------------------------------------------

    def run(self, stop: threading.Event) -> None:
        LOG.info("seeing log: watching %s", self._settings.images)
        archived_on = date.today()
        try:
            while not stop.is_set() and not self._closed:
                try:
                    if date.today() != archived_on:
                        archived_on = date.today()
                        self._archive()
                    self.scan()
                except Exception:  # the log must never stop the monitor
                    LOG.exception("seeing log: scan failed")
                stop.wait(self._settings.scan_seconds)
        finally:
            self.close()

    def scan(self, *, folder: Path | None = None, everything: bool = False) -> int:
        """Measure the frames that are ready (under ``folder``, by default the image folder); the number recorded.

        ``everything`` takes every frame at once, however old: the backfill.
        """

        root = folder or self._settings.images
        if root is None or not Path(root).is_dir():
            return 0
        now = self._clock()
        found: list[tuple[float, int, str]] = []
        for directory, _, names in os.walk(root):
            for name in names:
                if not fitsio.is_frame(Path(name)):
                    continue
                path = os.path.join(directory, name)
                key = self._key(path)
                if key in self._done or key in self._skipped or (key in self._old and not everything):
                    continue
                try:
                    status = os.stat(path)
                except OSError:
                    continue
                if not everything and status.st_mtime <= self._cutoff:
                    self._old.add(key)
                    continue
                found.append((status.st_mtime, status.st_size, path))
        ready: list[str] = []
        seen: dict[str, tuple[int, float]] = {}
        for mtime, size, path in sorted(found):
            if everything or (self._seen.get(path) == (size, mtime) and now - mtime >= SETTLE_SECONDS):
                ready.append(path)
            else:
                seen[path] = (size, mtime)
        self._seen = seen
        recorded = 0
        for path in ready:
            if self._closed:
                break
            record = self._measure(path)
            key = self._key(path)
            if record is None:
                # Half written or locked: try again at the next listing, three times at most.
                self._failures[key] = self._failures.get(key, 0) + 1
                if self._failures[key] < 3:
                    continue
                record = {"error": "unreadable", "at": datetime.fromtimestamp(os.path.getmtime(path), UTC).isoformat()}
            if "skip" in record:
                self._skipped.add(key)
                continue
            record["file"] = key
            at = datetime.fromisoformat(record["at"])
            record["night"] = night_of(at, self._longitude)
            if self._quality_at is not None:
                quality = self._quality_at(at)
                record["sky"] = None if quality is None else round(quality, 3)
            self._append(record)
            self._done.add(key)
            recorded += 1
        return recorded

    def _key(self, path: str) -> str:
        root = self._settings.images
        try:
            return Path(path).relative_to(root).as_posix() if root is not None else Path(path).name
        except ValueError:
            return Path(path).name

    def _measure(self, path: str) -> dict[str, Any] | None:
        arguments = (path, self._settings.optics_arcsec, self._settings.outer_scale_m)
        if self._inline:
            try:
                return measure_path(*arguments)
            except Exception as error:  # an unreadable or half-written file
                LOG.warning("seeing log: %s: %s", path, error)
                return None
        with self._worker_lock:
            if self._closed:
                return None
            if self._worker is None:
                os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
                self._worker = _Worker(measure_path)
            worker = self._worker
        try:
            return worker.call(arguments, MEASURE_TIMEOUT_SECONDS)
        except TimeoutError:
            LOG.warning("seeing log: %s took too long; the worker is restarted", path)
            self._stop_worker()
            return {"error": "timeout", "at": datetime.fromtimestamp(os.path.getmtime(path), UTC).isoformat()}
        except RuntimeError as error:  # an unreadable or half-written file
            LOG.warning("seeing log: %s: %s", path, error)
            return None
        except (EOFError, OSError) as error:  # the worker died, or close() stopped it
            if not self._closed:
                LOG.warning("seeing log: %s: the worker stopped (%s)", path, type(error).__name__)
            self._stop_worker()
            return None

    def _append(self, record: Mapping[str, Any]) -> None:
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        with self._lock, self._frames.open("a", encoding="utf-8") as stream:
            stream.write(line + "\n")

    def _stop_worker(self) -> None:
        with self._worker_lock:
            worker, self._worker = self._worker, None
        if worker is not None:
            worker.stop()

    def close(self) -> None:
        """Stop measuring for good; a frame being measured is given up."""

        self._closed = True
        self._stop_worker()

    def _archive(self) -> None:
        """Move the lines of all but the last ``KEEP_NIGHTS`` nights to the archive file, so that
        the log read for the page stays small; nothing is deleted."""

        with self._lock:
            try:
                with self._frames.open(encoding="utf-8", errors="replace") as stream:
                    lines = stream.readlines()
            except OSError:
                return
            nights = []
            for line in lines:
                try:
                    record = json.loads(line)
                except ValueError:
                    record = None
                nights.append(str(record.get("night") or "") if isinstance(record, dict) else "")
            known = sorted({night for night in nights if night})
            if len(known) <= KEEP_NIGHTS:
                return
            cutoff = known[-KEEP_NIGHTS]
            try:
                with (self._directory / ARCHIVE).open("a", encoding="utf-8") as stream:
                    stream.writelines(line for line, night in zip(lines, nights, strict=True) if night < cutoff)
                temporary = self._frames.with_name(FRAMES + ".tmp")
                kept = (line for line, night in zip(lines, nights, strict=True) if night >= cutoff)
                temporary.write_text("".join(kept), encoding="utf-8")
                os.replace(temporary, self._frames)
            except OSError as error:
                LOG.warning("seeing log: old nights not archived: %s", error)
            self._cache = (-1, [])

    def _archived(self) -> set[str]:
        """The frames in the archive, so that a backfill does not measure them again."""

        files: set[str] = set()
        try:
            with (self._directory / ARCHIVE).open(encoding="utf-8", errors="replace") as stream:
                for line in stream:
                    try:
                        record = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(record, dict) and record.get("file"):
                        files.add(str(record["file"]))
        except OSError:
            pass
        return files

    # --- what the log says -----------------------------------------------------------

    def records(self) -> list[dict[str, Any]]:
        try:
            stamp = self._frames.stat().st_mtime_ns
        except OSError:
            return []
        with self._lock:
            if self._cache[0] == stamp:
                return self._cache[1]
            records = []
            try:
                with self._frames.open(encoding="utf-8", errors="replace") as stream:
                    for line in stream:
                        try:
                            record = json.loads(line)
                        except ValueError:
                            continue
                        if isinstance(record, dict):
                            records.append(record)
            except OSError:
                return []
            self._cache = (stamp, records)
            return records

    def counts(self, records: list[dict[str, Any]]) -> list[bool]:
        """Whether each frame counts for its night's seeing."""

        settings = self._settings
        fluxes: dict[tuple[str, str, str], list[float]] = defaultdict(list)
        for record in records:
            flux = _number(record.get("flux"))
            if flux is not None:
                fluxes[_group(record)].append(flux)
        reference = {key: float(np.percentile(values, 80)) for key, values in fluxes.items()}
        wanted = tuple(name.upper() for name in settings.filters)
        flags = []
        for record in records:
            name = str(record.get("filter") or "").upper()
            sky = _number(record.get("sky"))
            flags.append(
                all(_number(record.get(key)) is not None for key in ("seeing", "dimm", "fwhm"))
                and isinstance(record.get("at"), str)
                and (not wanted or any(name == w or name.startswith(w) for w in wanted))
                and (_number(record.get("stars")) or 0.0) >= settings.min_stars
                and (_number(record.get("elongation")) or 0.0) <= settings.max_elongation
                and (sky is None or sky >= settings.min_sky)
                and (_number(record.get("flux")) or 0.0) >= 0.5 * reference.get(_group(record), 0.0)
            )
        return flags

    def nights(self, count: int = 30) -> list[dict[str, Any]]:
        """A summary per night, the latest last."""

        records = self.records()
        latest = set(sorted({str(record.get("night")) for record in records})[-count:])
        records = [record for record in records if str(record.get("night")) in latest]
        flags = self.counts(records)
        by_night: dict[str, list[tuple[dict[str, Any], bool]]] = {}
        for record, used in zip(records, flags, strict=True):
            by_night.setdefault(str(record.get("night")), []).append((record, used))
        summaries = []
        for night in sorted(by_night)[-count:]:
            entries = by_night[night]
            used = [record for record, ok in entries if ok]
            summary: dict[str, Any] = {"night": night, "frames": len(entries), "used": len(used)}
            if used:
                values = np.array([_number(record["seeing"]) for record in used])
                summary.update(
                    median=round(float(np.median(values)), 2),
                    p10=round(float(np.percentile(values, 10)), 2),
                    p90=round(float(np.percentile(values, 90)), 2),
                    dimm=round(float(np.median([_number(record["dimm"]) for record in used])), 2),
                    fwhm=round(float(np.median([_number(record["fwhm"]) for record in used])), 2),
                    first=min(record["at"] for record in used),
                    last=max(record["at"] for record in used),
                    filters=sorted({str(record.get("filter")) for record in used}),
                )
            summaries.append(summary)
        return summaries

    def status_block(self, now: datetime | None = None) -> dict[str, Any]:
        """Tonight so far, the night before and the latest frame, for ``status.json``."""

        moment = now or datetime.fromtimestamp(self._clock(), UTC)
        tonight = night_of(moment, self._longitude)
        nights = self.nights(count=2 + 1)
        current = next((n for n in nights if n["night"] == tonight), None)
        previous = next((n for n in reversed(nights) if n["night"] < tonight and n.get("used")), None)
        records = self.records()
        last = None
        if records:
            latest = max(records, key=lambda record: str(record.get("at", "")))
            last = {
                key: latest.get(key)
                for key in ("at", "filter", "seeing", "dimm", "fwhm", "minor", "major", "elongation", "stars", "error")
                if latest.get(key) is not None
            }
        return {"tonight": current, "previous": previous, "last": last}
