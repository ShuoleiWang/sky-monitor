"""A tray icon with the monitor behind it: green when the roof may open, red when not.

Needs ``pystray`` (``pip install sky-monitor[tray]``); the Windows build ships it.
"""

from __future__ import annotations

import threading
import time
import webbrowser
from collections.abc import Callable
from typing import TYPE_CHECKING

from PIL import Image, ImageDraw

if TYPE_CHECKING:
    from .service import Monitor

_COLOURS = {
    "IMAGING": (34, 197, 94),
    "OPEN": (34, 197, 94),
    "CLOSED": (220, 38, 38),
    "IDLE": (120, 130, 140),
}
_TEXTS = {
    "en": {
        "page": "Open the status page",
        "opened": "Roof opened",
        "cancel": "Cancel 'roof opened'",
        "read": "Reminder read",
        "settings": "Settings…",
        "quit": "Quit",
    },
    "zh": {
        "page": "打开状态页",
        "opened": "已开顶",
        "cancel": "取消已开顶",
        "read": "提醒已读",
        "settings": "设置…",
        "quit": "退出",
    },
}


def _dome(draw: ImageDraw.ImageDraw, centre: float, base: float, radius: float, colour, slit) -> None:
    """An observatory dome: a half disc on a short drum, its slit open to the sky."""

    draw.pieslice([centre - radius, base - radius, centre + radius, base + radius], 180, 360, fill=colour)
    draw.rectangle([centre - radius, base, centre + radius, base + radius * 0.32], fill=colour)
    width = radius * 0.26
    draw.rectangle([centre - width / 2, base - radius * 0.97, centre + width / 2, base - radius * 0.12], fill=slit)


def icon_image(state: str, size: int = 64) -> Image.Image:
    """The tray icon: a disc in the colour of ``state`` with a white dome."""

    scale = 4
    big = size * scale
    picture = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(picture)
    colour = _COLOURS.get(state, _COLOURS["IDLE"])
    draw.ellipse([0, 0, big - 1, big - 1], fill=colour + (255,))
    _dome(draw, big / 2, big * 0.60, big * 0.30, (255, 255, 255, 255), colour + (255,))
    return picture.resize((size, size), Image.Resampling.LANCZOS)


def app_icon(size: int = 256) -> Image.Image:
    """The program's icon: a dome under a starry sky, on a rounded square."""

    scale = 4
    big = size * scale
    sky = Image.new("RGBA", (big, big))
    top, bottom = (10, 22, 52), (34, 66, 120)
    for row in range(big):
        mix = row / (big - 1)
        colour = tuple(round(a + (b - a) * mix) for a, b in zip(top, bottom, strict=True))
        sky.paste(colour + (255,), (0, row, big, row + 1))
    draw = ImageDraw.Draw(sky)
    for x, y, radius in (
        (0.22, 0.20, 0.012),
        (0.36, 0.33, 0.008),
        (0.62, 0.17, 0.010),
        (0.80, 0.30, 0.014),
        (0.14, 0.42, 0.007),
        (0.88, 0.48, 0.008),
        (0.50, 0.08, 0.006),
        (0.70, 0.40, 0.006),
    ):
        draw.ellipse(
            [(x - radius) * big, (y - radius) * big, (x + radius) * big, (y + radius) * big], fill=(255, 255, 255, 235)
        )
    # One bright star, a four-point sparkle.
    cx, cy, arm, waist = 0.30 * big, 0.27 * big, 0.075 * big, 0.016 * big
    draw.polygon(
        [
            (cx, cy - arm),
            (cx + waist, cy - waist),
            (cx + arm, cy),
            (cx + waist, cy + waist),
            (cx, cy + arm),
            (cx - waist, cy + waist),
            (cx - arm, cy),
            (cx - waist, cy - waist),
        ],
        fill=(255, 255, 255, 255),
    )
    draw.rectangle([0, 0.80 * big, big, big], fill=(12, 20, 38, 255))
    _dome(draw, big * 0.56, big * 0.64, big * 0.25, (232, 237, 245, 255), (34, 66, 120, 255))
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, big - 1, big - 1], radius=0.22 * big, fill=255)
    sky.putalpha(mask)
    return sky.resize((size, size), Image.Resampling.LANCZOS)


def state_of(status: dict | None) -> str:
    """The tray colour for a status: IMAGING, OPEN, CLOSED or IDLE."""

    if not status:
        return "IDLE"
    if status.get("imagingOk"):
        return "IMAGING"
    if status.get("safe"):
        return "OPEN"
    if status.get("reason") in ("DAYLIGHT", "ROOF_OPENED", "STOPPED"):
        return "IDLE"
    return "CLOSED"


def run_tray(
    monitor: Monitor,
    stop: threading.Event,
    *,
    language: str,
    url: str,
    run: Callable[[threading.Event], None] | None = None,
) -> int:
    """Show the icon and watch (``run``, by default the monitor's own) until Quit; returns the exit code."""

    try:
        import pystray
    except ImportError:
        print("sky-monitor: the tray needs pystray: pip install sky-monitor[tray]")
        return 2
    texts = _TEXTS.get(language, _TEXTS["en"])

    def open_page(icon, item) -> None:
        webbrowser.open(url)

    def open_settings(icon, item) -> None:
        webbrowser.open(url + "settings")

    def toggle_roof(icon, item) -> None:
        monitor.set_roof_opened(not monitor.night_state().roof_opened)
        icon.update_menu()

    def quit_monitor(icon, item) -> None:
        stop.set()
        icon.stop()

    def roof_label(item) -> str:
        return texts["cancel"] if monitor.night_state().roof_opened else texts["opened"]

    def acknowledge(icon, item) -> None:
        monitor.set_acknowledged(True)
        icon.update_menu()

    def can_acknowledge(item) -> bool:
        night = monitor.night_state()
        return bool(night.notified_at) and not night.acknowledged and not night.roof_opened

    menu = pystray.Menu(
        pystray.MenuItem(texts["page"], open_page, default=True),
        pystray.MenuItem(roof_label, toggle_roof),
        pystray.MenuItem(texts["read"], acknowledge, enabled=can_acknowledge),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(texts["settings"], open_settings),
        pystray.MenuItem(texts["quit"], quit_monitor),
    )
    icon = pystray.Icon("sky-monitor", icon_image("IDLE"), "Sky Monitor", menu)

    def follow(icon) -> None:
        icon.visible = True
        worker = threading.Thread(target=run or monitor.run, args=(stop,), name="monitor", daemon=True)
        worker.start()
        shown = None
        while not stop.is_set():
            status = monitor.latest_status()
            state = state_of(status)
            if state != shown:
                icon.icon = icon_image(state)
                shown = state
            if status:
                icon.title = str(status.get("message", "Sky Monitor"))[:120]
            time.sleep(3.0)
        icon.stop()

    icon.run(setup=follow)
    stop.set()
    return 0
