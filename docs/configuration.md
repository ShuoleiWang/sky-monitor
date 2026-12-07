# Settings reference

This page describes every setting of `sky-monitor.toml`: its type, its default,
the values it accepts and what it does.

> The common settings are easiest to set on the status page's *Settings*
> (below). The file remains the source of truth: the page writes into it, and
> every setting below can be written in it by hand.

Other guides: [how it decides](how-it-works.md) ·
[N.I.N.A. and other ASCOM software](nina.md) ·
[troubleshooting](troubleshooting.md) · [validation](validation.md).

## The file

**Where it is.** Every command that reads the settings, the tray program (the
installed product, or `sky-monitor tray`) among them, uses the file given with
`--config <file>`; without it:

1. the file named by the environment variable `SKY_MONITOR_CONFIG`;
2. else `sky-monitor.toml` in the current folder, when there is one;
3. else `%LOCALAPPDATA%\Sky Monitor\sky-monitor.toml`.

When that file does not exist yet, the tray writes the commented template
there, without a camera, and opens *Settings* in the browser.
`sky-monitor init [file]` writes the same template (by default
`sky-monitor.toml` in the current folder) and never overwrites an existing
file. On the observatory computer the status page
shows the file's path at the bottom.

**The Settings page.** The gear button *Settings* at the top of the status
page, the tray menu's *Settings…*, or `http://127.0.0.1:11112/settings` with
the default port; it opens on the observatory computer only. It edits:

- `[site]` `name`, `latitude` and `longitude`: decimal degrees, or degrees,
  minutes and seconds with N/S/E/W or 北纬/东经;
- `[decision]` `cloud_tolerance`;
- the cameras: each one's `name`, `type`, `url` or `path`, and the sky region
  drawn on its picture (`rectangle`, `circle`, `exclude`). *Look through the
  camera* takes a short look (8 frames over 4 s from a stream, one picture
  from a snapshot or file camera) and shows the picture with the point sources
  in it. A camera's other settings, `mask` among them, stay as written;
- `[reminders]`;
- `[email]`: `enabled`, `host`, `port`, `security`, `username`, `to` and
  `password`. A password left empty keeps the stored one; turning mail off
  writes only `enabled = false`, so the account stays for later; `from` stays
  as written;
- `[web] share`.

WeChat push (*Set up*) and the control code are saved at once; everything else
when *Save* is pressed. The page writes into the file in place: comments and
every setting it does not show stay as they are. It refuses a save that would
not give valid settings, with the messages below, and the file stays
unchanged.

**Format.** TOML: `name = value` lines under `[section]` headers. Text goes in
quotes; numbers and `true` / `false` do not; lists are written `[ ... ]`.
Top-level settings come before the first header. Each camera is a `[[camera]]`
block, with two brackets.

**Strict reading.** A misspelt or unknown setting, a value of the wrong type
and a value outside its range all stop the monitor with a message; nothing
falls back to a default silently:

```text
sky-monitor: settings: decision: unknown setting(s): open_after_minute
sky-monitor: settings: analysis.clear_coverage: expected a number
sky-monitor: settings: decision.interval_seconds: 5.0 is outside 10.0 .. 600.0
sky-monitor: settings: analysis.min_stars: 3 is below 5
```

The installed tray shows the same text in a message box. A *number* setting
takes a whole number (`60` for `60.0`); a *whole number* setting does not take
`2.5`; neither takes a number in quotes.

**Windows paths.** Inside double quotes a backslash starts an escape:
`"C:\Users\..."` fails with `Invalid hex value`, and `"C:\tools\ffmpeg.exe"`
silently turns `\t` into a tab. Write paths with forward slashes
(`"C:/tools/ffmpeg.exe"`) or in single quotes (`'C:\tools\ffmpeg.exe'`).

**Relative paths** (`[output] directory`, a camera's `path` and `mask`,
`[seeing] images`) are taken from the folder that holds the settings file.

**When a change takes effect.**

- *Save* on the Settings page starts the monitor over with the whole file, in
  the same program: the server, and the connections of N.I.N.A. or a dome
  driver to the safety devices, stay. Like any start, it begins from "closed",
  and the roof needs a new wait. While software is connected to the safety
  devices and the roof's answer is "may open", the start-over waits until the
  answer is "closed", and the page says so.
- WeChat push and the control code, set on the Settings page or with the
  status page's *Set up WeChat push* and *Set control code*, take effect at
  once. The page writes the value itself, replacing a `${NAME}` reference that
  stood there.
- An edit by hand is read at the next start (the tray menu's *Quit*, then
  start it again) or at the next save on the Settings page, which reads the
  whole file again.
- A change of an environment variable needs the program to be started again:
  a running program does not see it.
- `sky-monitor calibrate` writes `reference.json` in the data folder, which a
  running monitor picks up at its next look.

### Secrets from environment variables

`${NAME}` in these settings is replaced by the environment variable `NAME`
when the file is read:

- a camera's `url`, its `password` and every item of its `input_options`;
- `[web] control_code`, `[email] password`, `[push] token`,
  `[forecast] caiyun_token` and `[forecast] qweather_key`.

Nowhere else: user names, servers, mail addresses, paths and commands are taken
as written. `NAME` is letters, digits and `_`, not starting with a digit; a `$`
that is not followed by such a `{NAME}` stays as it is. A variable that exists
but is empty inserts nothing. A variable that is not set stops the monitor:

```text
sky-monitor: settings: camera[0].url: the environment variable SKY_CAMERA_PASSWORD is not set
```

This is what the template's example camera gives when its lines are
uncommented as they are, because its address contains `${SKY_CAMERA_PASSWORD}`;
on the Settings page, *Look through the camera* says that Sky Monitor does not
see the variable. Set the variable for your Windows account
(`setx SKY_CAMERA_PASSWORD "..."` in a command prompt, or *Edit environment
variables for your account*) and start the program again: a program that was
already running does not see the change. Or write the password into the
address. The Settings page writes what is typed: an address or mail password
typed with `${NAME}` keeps the reference.

## Top level

| Setting | Type | Default | Meaning |
|---|---|---|---|
| `language` | text | `"auto"` | `"zh"`, `"en"` or `"auto"`: the language of the page, the status message, mails, pushes and the tray menu. `"auto"` follows `LC_ALL`, `LC_MESSAGES` or `LANG` when one is set, then the Windows display language, then the system locale. |
| `ffmpeg` | text | `""` | The ffmpeg program for `stream` cameras. Empty: the environment variable `SKY_MONITOR_FFMPEG`, then the copy next to the installed program, then `ffmpeg` on `PATH`, then the one the `ffmpeg` extra installed. A name or path that cannot be found makes every stream camera fail with `NO_FFMPEG`. |

## [site]

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `name` | text | `"Observatory"` | any | Shown on the page, in mails and pushes, and in the safety devices' descriptions. The template sets `"My observatory"`. |
| `latitude` | number | none | -90 to 90 | Degrees, north positive. |
| `longitude` | number | none | -180 to 360 | Degrees, east positive: a site in China has a positive longitude. |

Give both coordinates or neither (`site: give both latitude and longitude, or
neither`). With them the monitor follows the Sun and the Moon: the roof waits
for darkness and imaging for deeper darkness, the Moon's allowance and halo
apply, thin cloud can be judged (the clear-night reference is kept by sidereal
time, which needs the longitude), tonight's forecast works, and daylight looks
are idle. Without them it relies on the stars alone: no daylight test, no Moon,
no thin-cloud test, no forecast, and a look every `interval_seconds` all day.
Two decimals are plenty.

## [decision]

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `interval_seconds` | number | `60` | 10–600 | Time between looks while it is dark. It also sets how long an answer stays valid, max(3 × interval, interval + 90 s), 180 s by default, and the silence between two looks after which the decision starts over from "closed", max(300 s, 4 × interval). |
| `idle_interval_seconds` | number | `300` | 60–3600 | Time between looks while there is nothing to watch and the roof's answer is "closed": daylight (the Sun above `sun_max_altitude_deg`), the roof marked open with the night paused, every camera too bright, or no camera set up. An answer given then stays valid for max(3 × this, this + 90 s), 900 s by default. |
| `open_after_minutes` | number | `10` | 1–120 | How long the sky must stay good, over at least three looks, before the roof may open. |
| `cloud_tolerance` | text | `"standard"` | `"lenient"`, `"standard"`, `"strict"` | Sets the four thresholds of `[analysis]` at once (table below). |
| `close_after_cycles` | whole number | `2` | 1–10 | Cloudy looks in a row that close an open roof. |
| `partly_close_minutes` | number | `30` | 0–600 | An open roof closes once no look has been clear for this long; `0`: never for this reason. |
| `unknown_grace_seconds` | number | `120` | 0–900 | An open roof closes after this long without any sign of stars: cloudy looks, or looks without a verdict. |
| `min_cameras` | whole number | `1` | 1 to the number of cameras | Cameras that must deliver a verdict for the site to have one; with fewer, the answer is "no data". With several cameras and `1`, a camera that fails is left out and the others decide; set it to the number of cameras to make any camera's failure count as no data. |
| `sun_max_altitude_deg` | number | `-8` | -18 to 0 | The Sun must be this low (degrees) or lower for the roof. |
| `imaging_sun_altitude_deg` | number | `-12` | -18 to 0, not above `sun_max_altitude_deg` | The Sun must be this low or lower for imaging. |
| `imaging_moon_max_illumination` | number | `1.0` | 0–1 | Below 1, *imaging may run* waits while a Moon lit beyond this fraction is above the horizon; the roof is never affected. `1.0`: no limit. |

The Sun and Moon settings need the site's coordinates.

`cloud_tolerance` sets the shares of sky cells with stars (coverage) and of a
clear night's stars (transparency) that count as clear and as cloudy:

| `cloud_tolerance` | `clear_coverage` | `cloudy_coverage` | `clear_transparency` | `cloudy_transparency` |
|---|---|---|---|---|
| `"lenient"` | 0.55 | 0.30 | 0.55 | 0.30 |
| `"standard"` | 0.70 | 0.40 | 0.65 | 0.35 |
| `"strict"` | 0.85 | 0.60 | 0.75 | 0.40 |

A value written in `[analysis]` replaces the preset's.

## [analysis]

Defaults for every camera. What the numbers mean in practice is explained in
[how it decides](how-it-works.md).

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `clear_coverage` | number | `0.70` (from `cloud_tolerance`) | 0.3–1.0 | Share of a camera's usable sky cells that must hold stars for `CLEAR`. The top-level value is also the average sky quality the roof's wait must reach. |
| `cloudy_coverage` | number | `0.40` | 0.1–0.9, below `clear_coverage` | Below this share the camera reads `CLOUDY`. The top-level value is also the least sky quality every look of the wait must have. |
| `clear_transparency` | number | `0.65` | 0.2–1.0 | With a clear-night reference: the share of the expected stars that is clear; a sky with stars everywhere but fewer than this reads `THIN_CLOUD`. |
| `cloudy_transparency` | number | `0.35` | 0.05–0.9, below `clear_transparency` | With a reference: below this share the camera reads `CLOUDY`. |
| `min_stars` | whole number | `50` | 5 or more | Stars a clear sky must show while the camera has no calibrated count. |
| `min_star_ratio` | number | `0.5` | 0.1–1.0 | With a calibrated count: the share of it a clear sky must show. |
| `reference_star_count` | whole number | `0` | 0 or more | Stars the camera shows on a clear, moonless night. Above 0 it replaces the count that `sky-monitor calibrate` stored; `0` uses the stored count, if any. |
| `threshold_sigma` | number | `4.5` | 3–20 | Detection threshold over the local noise of the filtered picture. Lower finds fainter stars and more noise. |
| `psf_sigma` | number | `1.2` | 0.6–4 | Width (Gaussian sigma, in pixels) of the star the detector looks for. |
| `point_ratio_min` | number | `2.5` | 1.5–6 | Compactness test: a source's response at the star's width over its response at three times that width. A star gives 3 to 7; glows, cloud edges and lamps give less. |
| `grid_cells` | whole number | `0` | 0–400 | Number of sky cells; `0` sizes them to hold about five stars each (6 to 48 cells). |
| `drift_px_per_minute` | number | `8` | 0–60 | How far a star may move per minute between two sightings, on top of 2.5 pixels. Raise it for a narrow lens. |
| `fixed_window_minutes` | number | `30` | 10–240 | A place that shows a source in half of the looks of this window is a fixed source (a hot pixel, a lamp, an overlay). They are learned in half the window, so after its first start a camera gives no verdict for that long. |

**The required stars.** `min_stars`, or `min_star_ratio` × the calibrated
count, is the minimum a clear sky must show. It is lowered by up to 70 % under
a bright Moon high in the sky, and is never below 5. Once the camera's
clear-night reference knows the current quarter hour of sidereal time (and
expects at least 60 stars), the minimum still applies, and a clear sky must
also reach `clear_transparency` of the stars expected; `requiredStars` in
`status.json` is then the larger of the two counts.

**Choosing `drift_px_per_minute`.** The sky turns 0.25° a minute. Set the
drift to at least 0.25 × the picture's width in pixels (after `max_width`)
÷ its horizontal field of view in degrees. 1920 pixels over 90° need 5.3, so the
default 8 covers fields wider than about 60° at that width. Too low a value
leaves stars unconfirmed (purple marks in the preview); a much larger one lets
unrelated detections match by chance.

### Per camera: [camera.analysis]

A `[camera.analysis]` table placed after a `[[camera]]` block takes the same
settings as `[analysis]` and applies to that camera only. The camera starts
from the top-level `[analysis]` (which starts from `cloud_tolerance`) and
replaces only what it names; the ranges and the "cloudy below clear" checks
apply to the result:

```toml
[[camera]]
name = "allsky"
type = "snapshot"
url = "http://192.168.1.70/current/tmp/image.jpg"

[camera.analysis]
drift_px_per_minute = 4
min_stars = 200
```

A camera's `clear_coverage` and `cloudy_coverage` decide that camera's verdict.
The roof's opening average and the least share of every look of the wait always
come from the top-level `[analysis]` (or `cloud_tolerance`). An error names the
camera: `camera[0].analysis: cloudy_coverage must be below clear_coverage`.

## [[camera]]

One `[[camera]]` block per camera; the Settings page adds, edits and removes
them. Without any camera the monitor runs, answers "not safe" (`NOT_SET_UP`)
and points to Settings. A single `[camera]` with one bracket gives
`camera: expected a list`.

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `name` | text | required | 1–40 letters, digits, `-` and `_`, starting with a letter or digit; unique | Names the camera on the page and its files: `preview/<name>.jpg`, `state/<name>.fixed.npz`, `state/<name>.reference.json`, its count in `reference.json`, `archive/<name>/`. A new name starts all of them afresh. |
| `type` | text | required | `"stream"`, `"snapshot"`, `"file"` | How the picture is read (below). |
| `url` | text | required for `stream` and `snapshot` | | The camera's address. `${NAME}` is replaced. |
| `path` | text | required for `file` | | A picture, or a folder whose newest picture is used. |
| `max_width` | whole number | `1920` | 0–8192 | Wider pictures are scaled down before analysis; `0` keeps the full size. |
| `timeout_seconds` | number | `0` | 0–300 | How long a look waits for the picture. `0`: `seconds` + 25 s for a stream (33 s by default), 20 s for a snapshot. Not used for files. |
| `stale_after_seconds` | number | `300` | 30 or more | A picture that has not changed for longer than this makes the camera fail with `STALE`. |
| `rectangle`, `circle`, `exclude`, `mask` | | the whole frame | | Where the sky is (below). |

**`type = "stream"`** reads anything ffmpeg opens: `rtsp://`, `http://`
(MJPEG, HLS, FLV), a video file, a screen region.

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `frames` | whole number | `16` | 1–120 | Frames taken per look ... |
| `seconds` | number | `8` | 0.5–60 | ... evenly over this many seconds. |
| `input_options` | list of text | `[]` | | ffmpeg options placed before `-i`, such as a screen capture. `${NAME}` is replaced in each item. |

An `rtsp://` address is read over TCP (`-rtsp_transport tcp`) unless
`input_options` names another `-rtsp_transport`. The user name and password of
a stream go in its address. Use the camera's main stream at a generous bitrate:
compression removes faint stars first. Reading the screen on Windows, from the
template:

```toml
[[camera]]
name = "screen"
type = "stream"
url = "desktop"
input_options = ["-f", "gdigrab", "-framerate", "5", "-offset_x", "100", "-offset_y", "200", "-video_size", "1280x720"]
```

**`type = "snapshot"`** reads an `http://` or `https://` address that returns
one picture, such as an all-sky camera's `image.jpg`. An address that streams
(`multipart`) fails with `NOT_A_SNAPSHOT`, a response over 64 MB with
`TOO_LARGE`. Cameras are always reached directly, never through a proxy.

| Setting | Type | Default | Meaning |
|---|---|---|---|
| `username` | text | `""` | User for HTTP basic or digest authentication. Empty: the user in the address, if any. |
| `password` | text | `""` | Its password; empty: the one in the address. `${NAME}` is replaced. |
| `insecure_tls` | true/false | `false` | Accept an HTTPS certificate that cannot be verified, such as a camera's self-signed one. |

**`type = "file"`** reads a picture that another program keeps up to date, or
the newest picture of a folder: `.jpg`, `.jpeg`, `.png`, `.bmp`, `.tif`,
`.tiff`, `.webp`, 8 or 16 bits. A picture that cannot be decoded is read once
more after half a second, in case it was being written.

`frames`, `seconds` and `input_options` are used by stream cameras only;
`username`, `password` and `insecure_tls` by snapshot cameras only.

**Timing of snapshot and file cameras.** Each look reads one picture, and only
a new picture counts. A star is confirmed against the previous new picture,
which must be at most max(4 × `interval_seconds`, 300 s) old: a picture that
changes less often than that (every 5 minutes by default) is never confirmed,
and the camera keeps reading `CONFIRMING`. Keep `stale_after_seconds` above
the picture's update period.

### Where the sky is

Fractions of the frame's width (x) and height (y), from the top-left corner:

| Setting | Form | Meaning |
|---|---|---|
| `rectangle` | `[x0, y0, x1, y1]` | Only this box is sky: its left, top, right and bottom edges. |
| `circle` | `[x, y, r]` | Only this circle is sky: its centre, and its radius as a fraction of the frame's shorter side. For an all-sky lens. |
| `exclude` | `[[x0, y0, x1, y1], ...]` | These boxes are not sky: timestamps, logos, roof edges, lamps. |
| `mask` | file name | A picture, white (grey 128 or more) where the frame shows sky, stretched to the frame. It must exist when the monitor starts (`camera[0].mask: no such file`). |

They combine: the sky is what lies inside every given rectangle, circle and
mask, minus the excluded boxes. Without any of them the whole frame is sky.
Check the result in the preview, where cells are drawn only on the sky.

A new sky region changes how many stars the camera shows. So does a new
address, type, `frames`, `seconds` or `max_width`: after any of these the
camera's clear-night reference starts again, empty, when the monitor next
starts or the Settings page saves; a new user name or password in the address
does not count. A count stored by `sky-monitor calibrate` stays: run it again
on the next clear, moonless night. A new `name` starts everything afresh.

## [output]

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `directory` | text | `"sky-monitor-data"` | | The data folder, relative to the settings file: `status.json`, previews, history, learned state, the log. |
| `preview` | true/false | `true` | | Write `preview/<camera>.jpg` after every look. The page shows them, and the "may open" mails attach them. |
| `history_days` | whole number | `60` | 1 or more | Days of `history/` kept. |
| `archive_minutes` | number | `0` | 0–1440 | Above 0: keep each camera's stacked frame as a 16-bit PNG in `archive/<camera>/` this often and whenever its verdict changes, for tuning thresholds with `sky-monitor analyze`. |
| `archive_days` | whole number | `7` | 1 or more | Days the archive keeps. |

Forecast answers (`forecast/snapshots/`) are kept for 60 days whatever
`history_days` says.

## [web]

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `share` | text | `"local"` | `"local"`, `"lan"` | `"local"`: only the observatory computer opens the status page. `"lan"`: other computers on the network may open it, read-only, at `http://<the computer's address>:<port>/`. The safety devices stay for this computer either way. The Settings page's *Sharing* switch sets it. |
| `control_code` | text | `""` | 4–32 letters or digits | Lets other computers use the page's buttons. Empty: the buttons work on the observatory computer only. Easiest set on the observatory computer: *Control code* on the Settings page, or *Set control code* on the status page. `${NAME}` is replaced. |

Five wrong codes from one computer lock it out for ten minutes. The page is
plain HTTP, so the code crosses the network unencrypted.

## [alpaca]

The monitor's server: the status page and the two ASCOM Alpaca SafetyMonitor
devices, 0 "the roof may open" and 1 "imaging may run". See
[N.I.N.A. and other ASCOM software](nina.md).

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `enabled` | true/false | `true` | | `false` switches off the whole server: the safety devices, the status page and its Settings. |
| `host` | text | `"127.0.0.1"` | | Where the server listens. `"127.0.0.1"`: this computer only. `"0.0.0.0"`: every network interface; the safety devices and their discovery then answer other computers too, and the page follows `[web] share`. Do not use the computer's own network address: the server then listens only there, and the observatory computer's browser counts as another computer. |
| `port` | whole number | `11112` | 1–65535 | TCP port of the page and the devices. |
| `discovery` | true/false | `true` | | Answer ASCOM Alpaca discovery on UDP port 32227: from this computer only, unless the devices are served to the network. |

## [email]

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `enabled` | true/false | `false` | | Send reminders by mail; needs `host` and `to` (`email: host and to are required when enabled`). |
| `host` | text | `""` | | SMTP server, such as `"smtp.qq.com"`. |
| `port` | whole number | `465` | 1–65535 | |
| `security` | text | `"ssl"` | `"ssl"`, `"starttls"`, `"none"` | `"ssl"` for port 465, `"starttls"` for port 587; `"none"` sends unencrypted. |
| `username` | text | `""` | | Login, usually the full mail address; empty: no login. |
| `password` | text | `""` | | For QQ, 163 and most other Chinese providers the SMTP authorisation code (授权码), not the mailbox password. `${NAME}` is replaced. |
| `from` | text | `""` | | Sender address; empty: `username`. Many providers refuse a sender other than the login. |
| `to` | list of text | `[]` | addresses containing `@` | Recipients. |
| `subject_prefix` | text | `"[Sky Monitor]"` | | Put before every subject. |
| `on_clear`, `on_clear_lost`, `repeat_minutes` | | | | The former place of the `[reminders]` settings: still read, and used as their defaults. |

A mail has 30 seconds to go out. Test with `sky-monitor test-email` or the
page's *Send a test reminder*.

## [push]

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `enabled` | true/false | `false` | | Send reminders to WeChat; needs `token` (`push: token is required when enabled`). |
| `service` | text | `"wxpusher"` | `"wxpusher"`, `"serverchan"` | WxPusher's simple push (a token starting with `SPT_`) or Server酱 (a SendKey). |
| `token` | text | `""` | | The token. `${NAME}` is replaced. |

*WeChat push* on the Settings page, or *Set up WeChat push* on the status
page, writes all three settings and takes effect at once; an empty token
turns push off. Test with
`sky-monitor test-push` or the page's *Send a test reminder*.

## [reminders]

When mail and WeChat push remind the operator; the defaults come from the same
settings in `[email]`, else the values below.

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `on_clear` | true/false | `true` | | Remind when the roof may open; these mails carry the camera pictures. |
| `on_clear_lost` | true/false | `true` | | Remind once when the sky is no longer good enough, after a "may open" reminder. |
| `repeat_minutes` | number | `30` | 0–1440 | Repeat the "may open" reminder this often until *Read* or *Roof opened* is pressed; `0`: once. |
| `on_camera_lost` | true/false | `true` | | Remind when a camera has delivered no usable picture for 30 minutes while it is dark, and again when it is back. |

The "may open" and "no longer clear" reminders stop once the roof is marked
open. A "may open" reminder that reached no channel is tried again at the next
look. The camera reminders count only looks taken in the dark while the night
is not paused, and `on_camera_lost` has no older place in `[email]`.

## [operator]

| Setting | Type | Default | Meaning |
|---|---|---|---|
| `pause_when_opened` | true/false | `true` | After *Roof opened* is marked, stop watching for the rest of the night: the answer reads not safe and looks are idle. `false`: keep watching and only end the reminders. While a program is connected to the safety devices, the mark never pauses, whatever this says. |

## [forecast]

The forecast needs the site's coordinates; without them it is off.

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `enabled` | true/false | `true` | | |
| `providers` | list of text | `["open-meteo", "7timer"]` | `"open-meteo"`, `"7timer"`, `"caiyun"`, `"qweather"` | The sources asked. Caiyun and QWeather also need their key below; a key alone adds nothing. |
| `open_meteo_models` | list of text | `["best_match", "ecmwf_ifs025", "gfs_global", "icon_global", "cma_grapes_global"]` | Open-Meteo model names | Each model is a source of its own. The names are checked by Open-Meteo, not here: a wrong one shows as an error in the page's source table. |
| `refresh_minutes` | number | `60` | 15–720 | How often the sources are asked; after a round in which none answered, again after 10 minutes. |
| `caiyun_token` | text | `""` | | Caiyun API token. `${NAME}` is replaced. |
| `qweather_key` | text | `""` | | QWeather API key. `${NAME}` is replaced. |
| `qweather_host` | text | `"devapi.qweather.com"` | | QWeather's API host; accounts with their own API host set it here. |
| `rain_veto_hours` | number | `0` | 0–24 | Above 0: a closed roof stays closed while the sources' consensus forecasts rain within this many hours. The wait keeps counting, so the roof may open as soon as the rain leaves the forecast. |
| `rain_veto_probability` | number | `0.5` | 0.05–1 | Rain means a probability of at least this in an hour (0.5 is 50 %) ... |
| `rain_veto_mm` | number | `0.2` | 0–50 | ... or at least this many millimetres in an hour. |
| `coordinate_precision` | whole number | `2` | 0–4 | Decimals of the coordinates sent to the sources; 2 is about a kilometre. |

Each request has 20 seconds. A source that fails shows its error in the page's
source table; the others still count.

## [seeing]

| Setting | Type | Default | Allowed | Meaning |
|---|---|---|---|---|
| `enabled` | true/false | `true` | | |
| `images` | text | `""` | | The imaging program's image folder, with its subfolders. Empty: `Documents/N.I.N.A` in the user's home folder, when it exists. `~` and paths relative to the settings file work. Nothing is measured while the folder does not exist. |
| `filters` | list of text | `["L", "R"]` | | Light frames whose `FILTER` keyword starts with one of these, in any case, count for a night's seeing; `[]`: every filter. |
| `optics_arcsec` | number | `0.4` | 0–3 | The optics' own blur on the stars' minor axis, in arcseconds; removed together with diffraction and the pixels. A frame whose stars are no wider than that floor is recorded with the error "below the optics' floor". |
| `outer_scale_m` | number | `25` | 5–200 | Turbulence outer scale in metres, for the DIMM-equivalent value. |
| `min_stars` | whole number | `50` | 5 or more | Fitted stars a frame needs to count. |
| `max_elongation` | number | `0.2` | 0.02–1 | A frame whose stars are stretched one way more than this (trailing, wind) does not count. |
| `min_sky` | number | `0.6` | 0–1 | A frame taken while the cameras saw less clear sky than this does not count. |
| `scan_seconds` | number | `60` | 10–3600 | How often the folder is listed. |

The log reads FITS (`.fits`, `.fit`, `.fts`) and XISF light frames. They are
measured in a separate process at a low priority; a frame that takes longer
than 5 minutes is recorded with the error `timeout`. Each frame is one line of
`seeing/frames.jsonl` in the data folder; once a day the lines of all but the
last 120 nights move to `seeing/frames-archive.jsonl`. Nothing in the log
changes the roof's answer.

## [notify]

| Setting | Type | Default | Meaning |
|---|---|---|---|
| `command` | list of text | `[]` | A program and its arguments, run whenever the answer changes between `CLOSED`, `OPEN` and `IMAGING`. In every argument `{state}`, `{message}` and `{message_url}` (the message, URL-encoded) are replaced; the environment also carries `SKY_MONITOR_STATE` and `SKY_MONITOR_MESSAGE`. It runs without a window, its output is discarded, and it is stopped after 30 seconds. |

## Examples

### A surveillance camera

One camera on the observatory network, read from its main stream; mail to the
operator; a rain veto. All of it but the rain veto can be set on the Settings
page, which draws the sky region on the camera's picture.

```toml
language = "zh"

[site]
name = "My observatory"
latitude = 26.70
longitude = 100.03

[decision]
cloud_tolerance = "standard"

[[camera]]
name = "northwest"
type = "stream"
# Main stream. A view-only user; its password is in the environment variable.
url = "rtsp://viewer:${SKY_CAMERA_PASSWORD}@192.168.1.64:554/Streaming/Channels/101"
rectangle = [0.0, 0.0, 1.0, 0.85]       # the bottom 15 % shows the roof
exclude = [[0.0, 0.0, 0.40, 0.06]]      # the timestamp

[email]
enabled = true
host = "smtp.qq.com"
port = 465
security = "ssl"
username = "you@qq.com"
password = "${SKY_MONITOR_MAIL_PASSWORD}"   # the SMTP authorisation code
to = ["you@example.com"]

[forecast]
rain_veto_hours = 2
```

### An all-sky camera

An all-sky camera that publishes its latest picture on the network, as the
template shows. Its program must write a new picture at least every 5 minutes
(with `interval_seconds = 60`), or no star is ever confirmed.

```toml
[site]
name = "My observatory"
latitude = 26.70
longitude = 100.03

[[camera]]
name = "allsky"
type = "snapshot"
url = "http://192.168.1.70/current/tmp/image.jpg"
stale_after_seconds = 300            # longer than the picture's update period
circle = [0.5, 0.5, 0.48]            # the sky inside the fisheye's horizon
exclude = [[0.0, 0.0, 0.35, 0.08]]   # the text in the top-left corner

[camera.analysis]
drift_px_per_minute = 4

[web]
share = "lan"
```

When the all-sky program runs on the observatory computer itself, read its
file instead: `type = "file"` and `path = "C:/allsky/latest.jpg"`.
