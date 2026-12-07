# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/) (before 1.0, settings and outputs may
still change between minor versions).

## [0.1.0] — unreleased

The first release: sky cameras decide whether a remote observatory's roof may
open and whether imaging may run.

### Added

- **The answer.** Once a minute while it is dark, the cameras (RTSP/HTTP streams
  through ffmpeg, HTTP snapshots, image files) are read and the monitor publishes
  whether the roof may be open and whether imaging may run: on a status page, in
  `status.json`, and as two ASCOM Alpaca SafetyMonitor devices (with discovery)
  for N.I.N.A., Voyager, SGP, ACP and similar software. The evidence is stars:
  compact sources that are seen again where the sky carried them and that do not
  stay fixed in the frame, counted per sky cell. The roof opens on the average
  share of sky with stars over a ten-minute wait, so a few clouds do not block it
  (`cloud_tolerance`); cloud, missing or frozen pictures, daylight, a clock jump
  or a stopped monitor all read "not safe".
- **Thin cloud.** Each camera learns from its own dark, moonless looks how many
  stars a clear night shows at every quarter hour of sidereal time, judging
  tonight only by other nights (two at least); a look that shows fewer than 65 %
  of them (twilight and moonlight allowed for) reads `THIN_CLOUD` and keeps the
  roof closed. Coverage, star count and transparency share one quality scale, so
  a sky that reads clear also opens the roof. The reference starts again when a
  camera's picture, sky outline or stacking changes.
- **The Moon.** A bright Moon high up lowers the stars a clear sky must show and
  its halo's cells are set aside; imaging can wait for a Moon lit beyond a chosen
  fraction to set (the roof never does).
- **Settings on the page.** The first start opens Settings in the browser: the
  observatory's name and coordinates (decimal or degrees-minutes-seconds), the
  cameras — looked through once to see the picture and its stars, with the sky
  outlined and timestamps or roof edges boxed out on the picture itself — the
  cloud tolerance, reminders and sharing. They are written into the settings file
  in place, keeping its comments, and applied without restarting; while
  automation reads the safety devices and the roof may be open, they wait until
  the answer is "closed". The file stays the source of truth.
- **Reminders** by WeChat (WxPusher's simple push or Server酱) and mail when the
  roof may open, repeated every 30 minutes until *Read* or *Roof opened* is
  pressed, and when the sky closes again; *Roof opened* ends the night's watching
  and can be cancelled. A camera that has delivered no usable picture for half an
  hour while it is dark is reported, and so is its return.
- **The status page**, Apple style in light and dark: the answer, a sky gauge,
  the camera pictures with their cells and stars, the night's course, tonight's
  forecast and seeing. With `[web] share = "lan"` other computers on the network
  see it read-only; its buttons need a control code (five wrong codes lock a
  computer out for ten minutes).
- **Tonight's forecast** from Open-Meteo (five models), 7Timer's astronomy product
  and, with a key, Caiyun or QWeather, combined into a weighted median per hour;
  every source is scored each night against the cloud the cameras measured, and
  the scores set the weights. Its only effect on the answer is an optional rain
  veto that keeps a closed roof closed.
- **Seeing log.** Every new light frame in the imaging program's folder
  (N.I.N.A.'s by default) is measured once in a low-priority process (elliptical
  Moffat fits); the minor axis minus the telescope's own blur gives the seeing at
  the zenith and 500 nm. Nightly medians over clear, steady frames are shown with
  the last 30 nights; frames older than 120 nights move to an archive file, and a
  measurement that hangs is stopped after five minutes.
- **For Windows:** a per-user installer with an optional start with Windows, and a
  tray program whose icon shows the answer; `sky-monitor` commands (`run`,
  `status`, `doctor`, `analyze`, `calibrate`, `forecast`, `seeing`, `roof`,
  `test-email`, `test-push`), which find the installed settings without
  `--config`. Runs on Windows, macOS and Linux from source (Python 3.11 or
  later). Requests that fail through a dead system proxy (left
  behind by VPN tools) are retried directly.

### Validation

- The tests (synthetic skies, recorded forecast answers, fake mail and push
  services) run on Windows, macOS and Linux for every push; two of them go through
  a real video codec, and the suite passes in any time zone. Each push also builds
  the Windows installer on a clean machine, installs it, looks at a synthetic sky
  through the bundled ffmpeg, runs the monitor with its page, devices and seeing
  log, and uninstalls it.
- One real installation since October 2026, a Windows 11 observatory PC reading a
  2560×1440 HEVC surveillance camera at 2.7 Mb/s: overcast nights read cloudy
  throughout, and on a partly cloudy night it allowed the roof at 19:41 as
  twilight deepened (101 stars, 71 % of the sky on average), which the operator
  judged reasonable.
- Thin cloud, replayed against 406 frames of the main camera over six nights
  (each frame's stars against the clearest frame of the same target and filter):
  imaging pauses for 56 % of the frames that lost a quarter of their light (70 %
  of those that lost half) and for 11 % of the clear ones, against 12 % and 2 %
  before.
- Not yet checked: ASCOM ConformU, a N.I.N.A. session, real mail servers, a bright
  Moon, fog, other cameras. A camera does not measure wind, humidity or the first
  rain: keep a hardware rain sensor.
