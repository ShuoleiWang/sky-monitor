"""Seeing from the observatory's own light frames.

Each frame's stars are fitted with an elliptical Moffat profile (beta = 4, the profile
PixInsight's SubframeSelector uses), so every star gives a major- and a minor-axis FWHM.
The seeing estimate uses the minor axis: guiding errors and optical astigmatism usually
stretch stars along one axis, and the narrower one is closest to what the air delivered.
From it the instrument's own blur (diffraction, pixel sampling and a configurable optical
residual) is removed in quadrature, and the result is scaled to the zenith (airmass to the
power 0.6) and to 500 nm (wavelength to the power 0.2), the convention site monitors use.
A von Kármán outer scale makes a long exposure's FWHM smaller than the Kolmogorov seeing a
DIMM reports; ``dimm_equivalent`` undoes that (Tokovinin 2002, PASP 114, 1156).

The value includes whatever the telescope adds that does not scale with the optics: tube
currents, a primary warmer than the air, a dome. It is the seeing *at this telescope*, an
upper bound on the free air's.

Detection runs on a 2 × 2 binned copy (positions only); the fits use the full-resolution
pixels and are solved for all stars of one box size at once (Levenberg–Marquardt with
MINPACK's convergence tests).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

BETA = 4.0
_MOFFAT_FWHM = 2.0 * math.sqrt(2.0 ** (1.0 / BETA) - 1.0)  # FWHM per unit width parameter
_ARCSEC_PER_RADIAN = 206264.80624709636
_TOLERANCE = 1e-8
_ITERATIONS = 200
_CHUNK = 256

# Effective wavelengths (nm) by the start of a FILTER keyword, upper-cased.
DEFAULT_WAVELENGTHS: dict[str, float] = {
    "L": 550.0,
    "LUM": 550.0,
    "CLEAR": 550.0,
    "R": 640.0,
    "RED": 640.0,
    "G": 530.0,
    "GREEN": 530.0,
    "B": 450.0,
    "BLUE": 450.0,
    "HA": 656.0,
    "H-ALPHA": 656.0,
    "OIII": 501.0,
    "O": 501.0,
    "SII": 672.0,
    "S": 672.0,
}


@dataclass(frozen=True)
class FrameMeasurement:
    """One frame's stars, in arcseconds."""

    fwhm: float  # robust mean over the stars of the geometric-mean FWHM
    major: float  # median major-axis FWHM
    minor: float  # median minor-axis FWHM
    elongation: float  # |mean of (a - b)/(a + b)·e^{2iθ}|: a coherent stretch, 0 for round stars
    angle_deg: float  # direction of that stretch, degrees from the frame's x axis
    stars: int  # stars kept
    flux: float  # median flux of the brightest hundred stars (pixel units), a transparency proxy
    scale: float  # arcseconds per pixel

    def to_json(self) -> dict[str, float | int]:
        return {
            "fwhm": round(self.fwhm, 3),
            "major": round(self.major, 3),
            "minor": round(self.minor, 3),
            "elongation": round(self.elongation, 3),
            "angleDeg": round(self.angle_deg, 1),
            "stars": self.stars,
            "flux": round(self.flux, 1),
            "scale": round(self.scale, 4),
        }


@dataclass(frozen=True)
class Instrument:
    scale: float  # arcseconds per pixel
    aperture_m: float | None  # clear aperture, for the diffraction term

    @classmethod
    def from_header(cls, header: Mapping[str, Any]) -> Instrument | None:
        scale = plate_scale(header)
        if scale is None:
            return None
        focal = _number(header, "FOCALLEN")
        ratio = _number(header, "FOCRATIO")
        aperture = _number(header, "APTDIA")
        if aperture is None and focal and ratio:
            aperture = focal / ratio
        return cls(scale, aperture / 1000.0 if aperture else None)

    def floor(self, wavelength_nm: float, optics_arcsec: float) -> float:
        """The blur the telescope adds whatever the air: diffraction, pixels, optics (arcsec, quadrature)."""

        diffraction = 1.03 * wavelength_nm * 1e-9 / self.aperture_m * _ARCSEC_PER_RADIAN if self.aperture_m else 0.0
        # A uniform pixel's variance is 1/12 pixel²: a point-sampled fit of the
        # pixel-integrated profile widens by that much.
        pixel = 2.0 * math.sqrt(2.0 * math.log(2.0)) / math.sqrt(12.0) * self.scale
        return math.sqrt(diffraction**2 + pixel**2 + optics_arcsec**2)


def plate_scale(header: Mapping[str, Any]) -> float | None:
    """Arcseconds per pixel from a WCS, or from FOCALLEN (mm) and XPIXSZ (µm)."""

    cd11, cd21 = _number(header, "CD1_1"), _number(header, "CD2_1")
    if cd11 is not None and cd21 is not None and (cd11 or cd21):
        return math.hypot(cd11, cd21) * 3600.0
    delt = _number(header, "CDELT1")
    if delt:
        return abs(delt) * 3600.0
    focal, pixel = _number(header, "FOCALLEN"), _number(header, "XPIXSZ")
    if focal and pixel:
        return 206.26480624709636 * pixel / focal
    return None


def saturation_level(header: Mapping[str, Any], image: np.ndarray) -> float:
    for key in ("SATURATE", "DATAMAX"):
        value = _number(header, key)
        if value and value > 0:
            return value
    bitpix = int(_number(header, "BITPIX") or -32)
    if bitpix == 8:  # unsigned bytes
        return 255.0 + (_number(header, "BZERO") or 0.0)
    if bitpix > 0:
        zero = _number(header, "BZERO") or 0.0
        return (2.0 ** (bitpix - 1) - 1.0 + zero) if zero else 2.0 ** (bitpix - 1) - 1.0
    return float(np.max(image))


def airmass(header: Mapping[str, Any]) -> float | None:
    value = _number(header, "AIRMASS")
    if value and 1.0 <= value < 40.0:
        return value
    altitude = _number(header, "CENTALT") or _number(header, "OBJCTALT")
    if altitude is None or altitude <= 3.0:
        return None
    # Pickering (2002): good to the horizon.
    return 1.0 / math.sin(math.radians(altitude + 244.0 / (165.0 + 47.0 * altitude**1.1)))


def wavelength(filter_name: str | None, table: Mapping[str, float] = DEFAULT_WAVELENGTHS) -> float:
    key = (filter_name or "").strip().upper()
    if key in table:
        return table[key]
    for name in sorted(table, key=len, reverse=True):
        if key.startswith(name):
            return table[name]
    return 550.0


def zenith_seeing(minor: float, floor: float, mass: float, wavelength_nm: float) -> float:
    """The air's FWHM at the zenith and 500 nm, from a minor-axis FWHM and the instrument floor."""

    air = math.sqrt(max(minor * minor - floor * floor, 0.01))
    return air * mass**-0.6 * (wavelength_nm / 500.0) ** 0.2


def dimm_equivalent(seeing: float, outer_scale_m: float = 25.0) -> float:
    """The Kolmogorov seeing a DIMM would report for a long-exposure FWHM ``seeing`` (500 nm)."""

    kolmogorov = seeing
    for _ in range(4):
        r0 = 0.98 * 500e-9 / (kolmogorov / _ARCSEC_PER_RADIAN)
        factor = 1.0 - 2.183 * (r0 / outer_scale_m) ** 0.356
        if factor <= 0.1:
            return seeing
        kolmogorov = seeing / math.sqrt(factor)
    return kolmogorov


def measure(image: np.ndarray, header: Mapping[str, Any], *, max_stars: int = 300) -> FrameMeasurement | None:
    """The frame's star profile, or None when it holds too few measurable stars."""

    instrument = Instrument.from_header(header)
    if instrument is None:
        return None
    image = np.ascontiguousarray(image, dtype=np.float32)
    saturation = saturation_level(header, image)
    candidates = _candidates(image, saturation, 3 * max_stars)
    if len(candidates) < 20:
        return None
    fits = _fit_all(image, candidates)
    good = [p for p in fits if p is not None]
    if len(good) < 20:
        return None
    good.sort(key=lambda p: -p[1] * p[4] * p[5])
    good = good[:max_stars]
    widths = np.array([[p[4], p[5], p[6]] for p in good])
    fwhm = _MOFFAT_FWHM * np.sqrt(widths[:, 0] * widths[:, 1])
    kept = _clipped(fwhm)
    widths, fwhm = widths[kept], fwhm[kept]
    q = widths[:, 1] / widths[:, 0]
    epsilon = np.mean((1.0 - q) / (1.0 + q) * np.exp(2j * widths[:, 2]))
    flux = np.sort(np.array([p[1] * math.pi * p[4] * p[5] / (BETA - 1.0) for p in good]))[::-1]
    s = instrument.scale
    return FrameMeasurement(
        fwhm=float(np.mean(fwhm)) * s,
        major=float(np.median(_MOFFAT_FWHM * widths[:, 0])) * s,
        minor=float(np.median(_MOFFAT_FWHM * widths[:, 1])) * s,
        elongation=float(abs(epsilon)),
        angle_deg=float(np.degrees(np.angle(epsilon) / 2.0)),
        stars=int(kept.sum()),
        flux=float(np.median(flux[:100])),
        scale=s,
    )


def _clipped(values: np.ndarray, sigma: float = 3.0) -> np.ndarray:
    keep = np.ones(values.size, dtype=bool)
    for _ in range(5):
        centre = np.median(values[keep])
        spread = 1.4826 * np.median(np.abs(values[keep] - centre))
        new = np.abs(values - centre) <= sigma * max(spread, 1e-6)
        if (new == keep).all():
            break
        keep = new
    return keep


def _candidates(image: np.ndarray, saturation: float, limit: int) -> list[tuple[float, float, int]]:
    """(x, y, box half-size) of isolated, unsaturated stars, brightest first, at full resolution."""

    height, width = image.shape
    binned = image[: height // 2 * 2, : width // 2 * 2].reshape(height // 2, 2, width // 2, 2).mean(axis=(1, 3))
    background = _background(binned, 64)
    residual = binned - background
    smooth = ndimage.gaussian_filter(residual, 1.0)
    sample = smooth[::3, ::3]
    noise = 1.4826 * float(np.median(np.abs(sample - np.median(sample))))
    labels, count = ndimage.label(smooth > 5.0 * max(noise, 1e-6), structure=np.ones((3, 3)))
    if count == 0:
        return []
    index = np.arange(1, count + 1)
    area = ndimage.sum_labels(np.ones_like(smooth), labels, index)
    flux = ndimage.sum_labels(residual, labels, index)
    peaks = np.array(ndimage.maximum_position(smooth, labels, index), dtype=np.float64)
    usable = area >= 3
    peaks, area, flux = peaks[usable], area[usable], flux[usable]
    if peaks.size == 0:
        return []
    radius = 2.0 * np.sqrt(area / math.pi)  # full-resolution pixels
    half = np.clip(np.round(1.5 * radius + 3.0), 5, 15).astype(int)
    xs, ys = 2.0 * peaks[:, 1] + 0.5, 2.0 * peaks[:, 0] + 0.5
    tree = cKDTree(np.column_stack((xs, ys)))
    nearest, _ = tree.query(np.column_stack((xs, ys)), k=2)
    order = np.argsort(-flux)
    stars: list[tuple[float, float, int]] = []
    for i in order:
        h = int(half[i])
        if nearest[i, 1] < 2.0 * h + 2.0:
            continue  # a neighbour inside the fitting box
        x, y = xs[i], ys[i]
        if x < h + 2 or y < h + 2 or x > width - h - 3 or y > height - h - 3:
            continue
        x0, y0 = int(round(x)), int(round(y))
        if float(image[y0 - h : y0 + h + 1, x0 - h : x0 + h + 1].max()) >= 0.9 * saturation:
            continue
        stars.append((x, y, h))
        if len(stars) >= limit:
            break
    return stars


def _background(image: np.ndarray, tile: int) -> np.ndarray:
    height, width = image.shape
    ny, nx = max(1, height // tile), max(1, width // tile)
    grid = image[: ny * tile, : nx * tile].reshape(ny, tile, nx, tile)
    grid = np.median(grid[:, ::2, :, ::2], axis=(1, 3))
    if ny >= 3 and nx >= 3:
        grid = ndimage.median_filter(grid, size=3, mode="nearest")
    return ndimage.zoom(grid, (height / ny, width / nx), order=1, mode="nearest", grid_mode=True).astype(np.float32)


def _fit_all(image: np.ndarray, stars: Sequence[tuple[float, float, int]]) -> list[tuple[float, ...] | None]:
    """(background, amplitude, x, y, major width, minor width, angle) per star, or None."""

    results: list[tuple[float, ...] | None] = [None] * len(stars)
    groups: dict[int, list[int]] = {}
    for i, (_, _, h) in enumerate(stars):
        groups.setdefault(h, []).append(i)
    for h, members in groups.items():
        for start in range(0, len(members), _CHUNK):
            chunk = members[start : start + _CHUNK]
            for i, fitted in zip(chunk, _fit_group(image, [stars[i] for i in chunk], h), strict=True):
                results[i] = fitted
    return results


def _fit_group(image: np.ndarray, stars: Sequence[tuple[float, float, int]], h: int) -> list[tuple[float, ...] | None]:
    side = 2 * h + 1
    cx = np.array([int(round(x)) for x, _, _ in stars])
    cy = np.array([int(round(y)) for _, y, _ in stars])
    rows = (cy - h)[:, None, None] + np.arange(side)[None, :, None]
    columns = (cx - h)[:, None, None] + np.arange(side)[None, None, :]
    values = image[rows, columns].astype(np.float64).reshape(len(stars), -1)
    yy = np.broadcast_to(rows, (len(stars), side, side)).reshape(len(stars), -1).astype(np.float64)
    xx = np.broadcast_to(columns, (len(stars), side, side)).reshape(len(stars), -1).astype(np.float64)
    median = np.median(values, axis=1)
    spread = 2.0 * 1.4826 * np.median(np.abs(values - median[:, None]), axis=1)
    low = np.where(values - median[:, None] < spread[:, None], values, np.nan)
    with np.errstate(all="ignore"):
        background = np.where(np.sum(np.isfinite(low), axis=1) >= 3, np.nanmedian(low, axis=1), median)
    start = np.column_stack(
        (
            background,
            values.max(axis=1) - background,
            [x for x, _, _ in stars],
            [y for _, y, _ in stars],
            np.full(len(stars), 0.15 * side),
            np.full(len(stars), 0.15 * side),
            np.zeros(len(stars)),
        )
    )
    parameters, converged = _levenberg_marquardt(start, xx, yy, values)
    out: list[tuple[float, ...] | None] = []
    for (x, y, _), p, ok in zip(stars, parameters, converged, strict=True):
        out.append(_accepted(p, ok, x, y, side))
    return out


def _accepted(p: np.ndarray, converged: bool, x: float, y: float, side: int) -> tuple[float, ...] | None:
    if not converged or not np.all(np.isfinite(p)):
        return None
    b, a, cx, cy, sx, sy, theta = (float(v) for v in p)
    sx, sy = abs(sx), abs(sy)
    if a <= 0 or min(sx, sy) < 0.3:
        return None
    if sx < sy:
        sx, sy = sy, sx
        theta += math.pi / 2.0
    if _MOFFAT_FWHM * sx > side or math.hypot(cx - x, cy - y) > 2.5:
        return None
    return (b, a, cx, cy, sx, sy, theta)


def _model(p: np.ndarray, xx: np.ndarray, yy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Every star's Moffat (beta 4) at its pixels and the Jacobian (stars, 7, pixels)."""

    b, a, cx, cy, sx, sy, theta = (p[:, k : k + 1] for k in range(7))
    c, s = np.cos(theta), np.sin(theta)
    dx, dy = xx - cx, yy - cy
    u = dx * c + dy * s
    v = -dx * s + dy * c
    ix, iy = 1.0 / (sx * sx), 1.0 / (sy * sy)
    d = 1.0 + u * u * ix + v * v * iy
    inverse_squared = 1.0 / (d * d)
    power = inverse_squared * inverse_squared
    model = b + a * power
    g = -BETA * a * power / d
    du, dv = 2.0 * u * ix, 2.0 * v * iy
    columns = (
        np.ones_like(d),
        power,
        g * (-du * c + dv * s),
        g * (-du * s - dv * c),
        g * (-2.0 * u * u / (sx * sx * sx)),
        g * (-2.0 * v * v / (sy * sy * sy)),
        g * 2.0 * u * v * (ix - iy),
    )
    return model, np.stack(columns, axis=1)


def _levenberg_marquardt(
    start: np.ndarray, xx: np.ndarray, yy: np.ndarray, values: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    p = start.copy()
    count = len(p)
    damping = np.full(count, 1e-3)
    converged = np.zeros(count, dtype=bool)

    def evaluate(rows: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        model, jacobian = _model(q, xx[rows], yy[rows])
        r = model - values[rows]
        return np.einsum("ij,ij->i", r, r), jacobian @ jacobian.transpose(0, 2, 1), (jacobian @ r[:, :, None])[:, :, 0]

    with np.errstate(all="ignore"):
        cost, normal, gradient = evaluate(np.arange(count), p)
        active = np.flatnonzero(np.isfinite(cost) & np.isfinite(gradient).all(axis=1))
        for _ in range(_ITERATIONS):
            if active.size == 0:
                break
            here = cost[active]
            scale = np.einsum("kii->ki", normal[active])
            scale = np.maximum(scale, 1e-12 * np.maximum(scale.max(axis=1, keepdims=True), 1e-300))
            cosine = np.abs(gradient[active]) / np.sqrt(scale * here[:, None])
            stationary = ~(np.nan_to_num(cosine, nan=0.0).max(axis=1) > _TOLERANCE)
            lam = damping[active]
            step = _solve(normal[active] + (lam[:, None] * scale)[:, :, None] * np.eye(7), -gradient[active])
            trial = p[active] + step
            trial_cost, trial_normal, trial_gradient = evaluate(active, trial)
            better = np.isfinite(trial_cost) & (trial_cost < here) & np.isfinite(trial_gradient).all(axis=1)
            actual = (here - np.where(np.isfinite(trial_cost), trial_cost, np.inf)) / here
            predicted = (
                np.einsum("ki,kij,kj->k", step, normal[active], step)
                + 2.0 * lam * np.einsum("ki,ki->k", scale, step * step)
            ) / here
            ratio = np.where(predicted > 0, actual / predicted, 0.0)
            reduced = (np.abs(actual) <= _TOLERANCE) & (predicted <= _TOLERANCE) & (ratio <= 2.0)
            root = np.sqrt(scale)
            small = np.linalg.norm(root * step, axis=1) <= _TOLERANCE * np.linalg.norm(root * p[active], axis=1)
            moved = active[better]
            p[moved] = trial[better]
            cost[moved], normal[moved], gradient[moved] = (
                trial_cost[better],
                trial_normal[better],
                trial_gradient[better],
            )
            damping[active] = np.where(better, np.maximum(lam * 0.1, 1e-12), lam * 10.0)
            done = stationary | reduced | small | (damping[active] > 1e16)
            converged[active[done]] = True
            active = active[~done]
    return p, converged


def _solve(system: np.ndarray, right: np.ndarray) -> np.ndarray:
    try:
        return np.linalg.solve(system, right[:, :, None])[:, :, 0]
    except np.linalg.LinAlgError:
        return np.stack([np.linalg.lstsq(m, v, rcond=None)[0] for m, v in zip(system, right, strict=True)])


def _number(header: Mapping[str, Any], key: str) -> float | None:
    value = header.get(key)
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None
