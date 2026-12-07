# Validation

This page lists what has been checked about Sky Monitor and how, and what has
not been checked yet.

English · [中文](validation.zh-CN.md)

Sky Monitor is alpha: it has run at **one real observatory since October
2026**, reading one camera, and its thin-cloud rule was replayed on six nights
of that camera. Until your own nights agree with it, treat its answer as
advice and watch the previews.
How the answer is reached is described in [how it decides](how-it-works.md).

## Checked

**The Sun and the Moon.** Their positions agree with Astropy within
0.011 degrees on eight dates and sites (`tests/test_skymonitor_ephemeris.py`
holds the reference values).

**Automated tests.** The tests cover the analysis and star detection, the
decision, the camera sources, thin cloud and the clear-night reference, the
Moon, the forecast and its sources, mail and WeChat push, the seeing log, the
status page and the Settings page and who may use them, the proxy fallback,
the Alpaca interface, the running monitor and the commands. Every push runs
ruff and the tests on Windows. A version tag `v<version>` builds the Windows
installer with `scripts/build-windows.ps1` and drafts a release with the
installer and a portable zip.

- The cameras are tested on synthetic skies (`skymonitor/synthetic.py`): a
  clear sky, an overcast one with more hot pixels than a clear sky needs stars,
  cloud banks, frozen pictures, failing cameras, daylight, clock jumps, a
  monitor stopped in the middle of a look.
- Two tests go through a real video codec with ffmpeg: stars survive it, and
  its artifacts on a textured overcast are not counted as stars.
- The forecast adapters are tested against answers recorded once from
  Open-Meteo and 7Timer (for a public place near Lijiang) and against answers
  written from Caiyun's and QWeather's documentation, including their failures
  (HTTP errors, timeouts, broken answers; no key or token in any message).

**A rehearsal** on a simulated live H.264 stream.

**One real installation, since October 2026.** A Windows 11 observatory PC
running the tray from source (Python 3.12) as a log-on task, reading a
2560x1440 HEVC surveillance camera at 2.7 Mb/s that faces north-west.

- On its first, overcast night every look after the learning phase read cloudy
  (0–1 stars, 0–11 % of the sky), which matched the pictures. The status page,
  the Alpaca devices, the forecast sources (Open-Meteo 3.3 s, 7Timer 3.8 s
  from there) and a restart that keeps the learned fixed sources all worked.
- On its second night, partly cloudy with clouds over the western third, the
  camera showed 16 stars at dusk rising to 131 as twilight deepened. The roof
  was allowed at 19:41 local time (Sun at −11.6°, stars over 71 % of the sky
  on average over the ten-minute wait, 101 stars in that look) and imaging two
  minutes later, and the operator judged the opening reasonable.

**Thin cloud, replayed on six nights.** Six nights (Oct 7–12, 2026) of that
camera were compared with the main camera's own frames of M31: 406 frames,
each frame's stars compared with the clearest frame of the same panel and
filter across nights. Replayed through the thin-cloud rule, with each night's
clear-night reference learned from the other nights, the monitor paused
imaging for 56 % of the frames that lost a quarter of their light (70 % of
those that lost half) and for 11 % of the clear ones; the previous rule paused
12 % and 2 %. Its limits:

- The camera looks north-west while the telescope was on M31, so part of the
  disagreement is two different skies.
- One camera and six nights, none under a bright Moon.
- The 65 % threshold was chosen on these same six nights, so the replay is not
  an independent test of it.
- 44 % of the frames that lost a quarter of their light would still have been
  imaged.

**The seeing log.** On recorded frames its fits agree with a
PixInsight-equivalent measurement within 1–2 % per frame. It does not affect
the roof's answer.

## Not yet checked

- **More nights and more cameras.** The thresholds have seen six nights on one
  camera, none under a bright Moon. Fully dark clear skies, fog, thin high
  cloud, a bright Moon and other cameras are still to be recorded; until then
  treat the answer as advice and watch the previews.
- **The Windows installer.** It is built only for a release tag and is not
  tested automatically; the real installation runs from source.
  `sky-monitor autostart` has not been tried either.
- **Real mail servers.** The SMTP code is tested against a fake server only.
- **ASCOM conformance.** ASCOM's ConformU conformance tool, and a session with
  N.I.N.A. (see [N.I.N.A. and other ASCOM software](nina.md)).
- **Screen capture** (`gdigrab`).
- **Daylight.** Twilight flats or a daytime cloud estimate: in daylight the
  answer is simply "not safe".
- **Caiyun and QWeather** against their live services (no keys were at hand),
  and **the forecast scores**: they need nights with the cameras running
  before any source earns a weight.
