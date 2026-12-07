# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build of Sky Monitor: the console program and the tray program in one folder.

Run from the repository root through scripts/build-windows.ps1.  An
ffmpeg executable placed in packaging/ffmpeg/ is shipped next to the programs
with its licence, where the programs look for it; so is the icon, drawn from
``skymonitor.tray.app_icon``.
"""

from pathlib import Path

from skymonitor.tray import app_icon

here = Path(SPECPATH)
ffmpeg = here / "ffmpeg" / "ffmpeg.exe"
binaries = [(str(ffmpeg), ".")] if ffmpeg.is_file() else []
datas = [(str(path), ".") for path in (here / "ffmpeg").glob("ffmpeg-LICENSE*")] if ffmpeg.is_file() else []
hidden = ["pystray._win32", "PIL.ImageDraw", "PIL.ImageFont", "PIL.JpegImagePlugin", "PIL.PngImagePlugin"]
excludes = ["tkinter", "matplotlib", "IPython", "pytest", "scipy.io.matlab", "scipy.sparse.linalg"]

# The icon at every size Windows shows, each drawn at its size rather than scaled from the largest.
icon = Path(workpath) / "sky-monitor.ico"
icon.parent.mkdir(parents=True, exist_ok=True)
sizes = (16, 24, 32, 48, 64, 128, 256)
pictures = [app_icon(size) for size in sizes]
pictures[-1].save(icon, format="ICO", sizes=[(size, size) for size in sizes], append_images=pictures[:-1])
datas += [(str(icon), "."), (str(here.parent / "LICENSE"), ".")]

console = Analysis(
    [str(here / "sky_monitor_console.py")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    excludes=excludes,
)
tray = Analysis(
    [str(here / "sky_monitor_tray.py")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    excludes=excludes,
)

# contents_directory=".": everything in one folder, ffmpeg next to the programs (PyInstaller 6
# would otherwise move it into _internal, where they do not look).
console_exe = EXE(
    PYZ(console.pure),
    console.scripts,
    exclude_binaries=True,
    name="sky-monitor",
    icon=str(icon),
    console=True,
    contents_directory=".",
)
tray_exe = EXE(
    PYZ(tray.pure),
    tray.scripts,
    exclude_binaries=True,
    name="sky-monitor-tray",
    icon=str(icon),
    console=False,
    contents_directory=".",
)
COLLECT(
    console_exe,
    console.binaries,
    console.datas,
    tray_exe,
    tray.binaries,
    tray.datas,
    name="sky-monitor",
)
