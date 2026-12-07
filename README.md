<p align="center">
  <img src="docs/images/app-icon.png" width="112" alt="">
</p>

<h1 align="center">Sky Monitor</h1>

<p align="center">
  <b>The sky camera decides when the roof may open.</b><br>
  Sky Monitor watches a remote observatory's sky cameras, counts the stars, and tells
  you — and N.I.N.A. — when the roof may open and when imaging may run.
</p>

<p align="center">
  <a href="https://github.com/ShuoleiWang/sky-monitor/actions/workflows/ci.yml"><img src="https://github.com/ShuoleiWang/sky-monitor/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/ShuoleiWang/sky-monitor/releases"><img src="https://img.shields.io/github/v/release/ShuoleiWang/sky-monitor?include_prereleases&sort=semver" alt="Release"></a>
  <img src="https://img.shields.io/badge/platform-Windows-informational" alt="Windows">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT licence"></a>
  <br>
  <a href="README.zh-CN.md">中文说明</a>
</p>

![The status page on a clear night (a synthetic sky)](docs/images/status-page-en.jpg)

## What it does

- **Judges by stars, the way you would on a live view.** It counts the stars that move
  with the sky in every part of the picture. A few passing clouds do not block the roof;
  thin cloud that dims every star does.
- **Fails closed.** No picture, a frozen camera, daylight, a fault or a stopped computer:
  every path that cannot see the sky answers "keep the roof closed".
- **Works with your software.** Two ASCOM Alpaca SafetyMonitor devices, *roof may open*
  and *imaging may run*, for N.I.N.A., Voyager, SGP, ACP and anything else that reads one.
- **Reminds you.** A WeChat message or a mail when the roof may open, repeated every half
  hour until you press *Read* or *Roof opened*; another when the sky closes again, and when
  a camera stops delivering pictures.
- **Set up in the browser.** Paste the camera's address, look through it, draw the sky on
  its picture, save. No file to edit.
- **Tonight's forecast, checked at your site.** Five weather models and 7Timer, each scored
  every night against what your camera actually saw.
- **A seeing log** measured in your own light frames, night by night.
- **Light on small machines.** About 0.15 s of analysis per look at a 1080p camera; it idles
  by day, so an industrial PC is enough.

## Install

**Windows 10 and 11.** Download `SkyMonitor-Setup-<version>.exe` from
[Releases](https://github.com/ShuoleiWang/sky-monitor/releases) and run it; no
administrator rights are needed. The installer is not code-signed yet, so Windows
SmartScreen may warn: choose *More info*, then *Run anyway*.

On its first start Sky Monitor opens **Settings** in your browser:

1. **Observatory:** a name and the coordinates (`26.70` and `26°42′N` both work).
2. **Camera:** paste its address — for most surveillance cameras an RTSP address such as
   `rtsp://user:password@192.168.1.64:554/Streaming/Channels/101` — and press *Look through
   the camera*. Draw the part of the picture that shows sky and box out timestamps and roof
   edges.
3. **Reminders:** scan a QR code for WeChat push, or enter a mail account.

<p align="center">
  <img src="docs/images/settings-en.jpg" width="640" alt="Settings: a camera's picture with the sky outlined and its timestamp boxed out (a synthetic sky)">
</p>

Save, and it watches from dusk. The tray icon is green while the roof may open and red
while it should stay closed; it is grey by day, while starting, after *Roof opened* and when
stopped. Its menu opens the status page and Settings.

**From source** (Python 3.11 or later):

```bash
python -m pip install "sky-monitor[ffmpeg,tray] @ git+https://github.com/ShuoleiWang/sky-monitor"
sky-monitor run
```

Then open <http://127.0.0.1:11112/settings>. The `ffmpeg` extra brings an ffmpeg
executable; leave it out when `ffmpeg` is on `PATH`.

## Connect N.I.N.A.

Sky Monitor serves its devices on `127.0.0.1:11112`. In N.I.N.A.'s equipment tab choose a
safety monitor through ASCOM Alpaca discovery: **Sky Monitor - roof may open** for the roof,
or **Sky Monitor - imaging may run** to pause imaging under cloud. Use them with the
sequencer's *Wait until safe* and *Loop while safe*. A device reads unsafe until a client
connects and whenever the monitor's answer is out of date. Details, and other software:
[docs/nina.md](docs/nina.md).

## How it decides

One look is a short capture, stacked in two halves. A star is a compact source found in
both halves, found again at the next look where the sky carried it, and not fixed in the
frame (hot pixels, lamps and timestamps are learned and ignored). The picture's sky is cut
into cells of about five stars each, and the share of cells with stars is the *coverage*.
A look's *sky quality* is the lowest of its coverage, its stars against the minimum, and
its transparency (its stars against a clear night's, below).

- The roof may open once the sky quality has averaged 70 % over ten minutes with no look
  below 40 % (`cloud_tolerance` lenient 55 %, strict 85 %). It closes after two cloudy looks,
  two minutes without a usable picture, half an hour without a clear look, in daylight, or
  when the computer's clock jumps.
- Each camera learns from its other clear, dark nights (two at least; tonight never counts)
  how many stars it shows at each quarter hour of sidereal time. A look below 65 % of that
  (twilight and moonlight allowed for; lenient 55 %, strict 75 %) is thin cloud: the roof
  stays closed and imaging pauses.
- Imaging also needs a clear look now and the Sun below −12°; a bright Moon lowers the
  stars a clear sky must show.

More, with every number: [docs/how-it-works.md](docs/how-it-works.md).

## Documentation

| Guide | What it covers |
|---|---|
| [How it works](docs/how-it-works.md) | Stars, sky cells, the wait, thin cloud, the Moon, failing closed |
| [N.I.N.A. and other software](docs/nina.md) | The safety devices, discovery, sequencer instructions |
| [Settings file](docs/configuration.md) | Every setting of `sky-monitor.toml`, with examples |
| [Troubleshooting](docs/troubleshooting.md) | Symptom, cause and fix, from camera errors to missing reminders |
| [Validation](docs/validation.md) | What has been checked on real nights, and what has not |
| [Architecture](docs/architecture.md) | Modules, contracts and the road ahead |

The command line, for scripts and servers:

```bash
sky-monitor run                 # watch until stopped; the page is on 127.0.0.1:11112
sky-monitor status              # the running monitor's answer; exit 0 safe, 1 not safe, 2 no fresh answer
sky-monitor doctor              # ffmpeg, the Sun and Moon, one look through every camera
sky-monitor analyze <picture, video or rtsp://...> --out marked.jpg   # what one look sees
sky-monitor roof opened|cancel|read|status   # tonight's marks
sky-monitor forecast | seeing | calibrate | test-email | test-push
```

## Status

Alpha (0.1.0). It has run at one remote observatory since October 2026, reading a
surveillance camera that faces north-west, and its thin-cloud rule was replayed against six
nights of the main telescope's frames ([validation](docs/validation.md)). Until more skies
and cameras have been recorded, treat the answer as advice and look at the camera pictures
on the page.

A camera sees cloud, fog and a wet lens; it does not measure wind, humidity or the first
drops of rain. Keep a hardware rain sensor on the roof controller: Sky Monitor decides when
opening is worth it, the sensor protects the equipment.

## Contributing

Bug reports with the page's camera pictures, and recordings of clear, cloudy, hazy or
moonlit nights, help most. See [CONTRIBUTING.md](CONTRIBUTING.md); security issues go to
[SECURITY.md](SECURITY.md). MIT licence.
