# Troubleshooting

This page goes from what you see to its cause and its fix: settings errors,
camera errors, verdicts that look wrong, the forecast, the seeing log,
reminders, the page, settings saves and the safety devices.

English · [中文](troubleshooting.zh-CN.md)

## Where to look first

- **The status page** (`http://127.0.0.1:11112/` on the observatory computer).
  A camera without a verdict shows *No verdict · CODE* on its picture and the
  error text below it; the picture itself is the last one that arrived. The
  forecast's source table shows each source's error, two rows near the bottom
  the last mail and push, and the bottom line where the settings file is.
- **`status.json`** in the data folder: per camera `verdict`, `reason` and
  `detail` (the error text). `history/<date>.jsonl` keeps the same for every
  look.
- **`sky-monitor doctor`**: ffmpeg, the Sun and the Moon now, one look through
  every camera, and whether the port is taken. Without a camera it reports a
  problem.
- **The Settings page** (*Settings* on the observatory computer's status
  page): *Look through the camera* tries a camera's address and shows its
  picture, or the error with a hint ([testing a camera
  address](#testing-a-camera-address)).
- **The log**, `sky-monitor.log` in the data folder: `sky-monitor-data` beside
  the settings file, so `%LOCALAPPDATA%\Sky Monitor\sky-monitor-data\sky-monitor.log`
  for the installed product. `run` and `tray` write it; it is kept to 2 MB
  with three older files (`.1` to `.3`), and `--verbose` adds detail. It
  records every answer, the port, mail and push failures, analysis faults with
  their traceback, and forecast and seeing problems. A camera's error text is
  not in it: that is on the page, in `status.json` and in `doctor`.
- **`sky-monitor analyze <address or file> --out test.jpg`** tries one camera
  address outside the monitor (see [testing a camera
  address](#testing-a-camera-address)).

Commands find the settings file the way the tray does ([where it
is](configuration.md#the-file)), so in the installed product's command window
(Start menu, *Sky Monitor 命令行 (console)*) `sky-monitor doctor` is enough;
`--config <file>` names another file.

## Reason codes

A camera's `reason`:

| Code | Verdict | Meaning |
|---|---|---|
| `CLEAR` | `CLEAR` | Stars over enough of the sky, and enough of them. |
| `PARTLY_CLOUDY` | `PARTLY` | Stars over part of the sky, or fewer stars than the minimum. |
| `THIN_CLOUD` | `PARTLY` | Stars everywhere, but fewer than a clear night shows now. |
| `FEW_STARS` | `CLOUDY` | Too few stars: under 40 % of the minimum, or under 35 % of a clear night's stars. |
| `LOW_COVERAGE` | `CLOUDY` | Stars over too little of the sky. |
| `CONFIRMING` | `UNKNOWN` | The first look after a start or a gap; the next look confirms the stars. |
| `WARMING_UP` | `UNKNOWN` | Learning the fixed bright spots, about 15 minutes after the first start. |
| `TOO_BRIGHT` | `UNKNOWN` | More than half of the sky is washed out. |
| `DAYLIGHT` | `UNKNOWN` | Not looked at: the Sun is too high. |
| `ROOF_OPENED` | `UNKNOWN` | Not looked at: the roof is marked open and the night is paused. |
| `NO_FFMPEG` | `UNKNOWN` | No ffmpeg program: `ffmpeg not found at <path>`, or `install ffmpeg and put it on PATH ...`. |
| `NO_FRAMES` | `UNKNOWN` | ffmpeg delivered no frame. The detail is the end of ffmpeg's own error output, or `ffmpeg exited with status N`. |
| `TIMEOUT` | `UNKNOWN` | `no frame within N s` (stream) or `no picture within N s` (snapshot). |
| `CANCELLED` | `UNKNOWN` | The monitor was stopping during the look. |
| `BAD_URL` | `UNKNOWN` | A snapshot address that does not start with `http://` or `https://`. |
| `HTTP_<code>` | `UNKNOWN` | The snapshot camera answered with an HTTP error: `HTTP_401` user or password, `HTTP_404` path. |
| `UNREACHABLE` | `UNKNOWN` | No connection to the snapshot camera. |
| `NOT_A_SNAPSHOT` | `UNKNOWN` | The address streams; use `type = "stream"`. |
| `TOO_LARGE` | `UNKNOWN` | The snapshot is larger than 64 MB. |
| `DECODE` | `UNKNOWN` | Not a readable picture, or smaller than 32 pixels. |
| `UNREADABLE` | `UNKNOWN` | The file or folder of a `file` camera cannot be read. |
| `NO_FILES` | `UNKNOWN` | The folder of a `file` camera holds no picture. |
| `STALE` | `UNKNOWN` | `the picture has not changed for N s`. |
| `ANALYSIS_ERROR` | `UNKNOWN` | A fault in the analysis; the log has its traceback. |

The site's `reason` in `status.json`, with the start of its message:

| Code | Message | Roof |
|---|---|---|
| `DAYLIGHT` | Not dark: the Sun is at ... | closed |
| `WAITING` | Watching for x of 10 min ... (with thin cloud: Thin cloud: ...) | closed |
| `RAIN_FORECAST` | The sky is good, but rain is forecast within ... | closed |
| `CLEAR` | Clear sky: the roof may open ... | may open |
| `PARTLY_CLOUDY` | Partly cloudy: keep the roof closed. (or Thin cloud: ...) | closed |
| `CLOUDY` | Not enough stars (cloud, fog or a wet camera) ... | closed |
| `NO_DATA` | No usable camera data ... (while every camera is still confirming or learning: Getting ready ...) | closed |
| `PARTLY_HOLDING` | Partly cloudy: the roof may stay open, imaging should pause. (or Thin cloud: ...) | open |
| `CLOUDY_HOLDING` | The stars are gone; the roof closes unless they are back at the next look. | open |
| `NO_DATA_HOLDING` | No camera data; the roof closes unless it returns shortly. | open |
| `ROOF_OPENED` | The roof is marked open: no more watching or mail tonight ... | not safe |
| `STOPPED` | The monitor is not running: keep the roof closed. | not safe |
| `NOT_SET_UP` | No camera is set up yet: add one under Settings on this page. | not safe |
| `MONITOR_ERROR` | The monitor failed in this cycle: keep the roof closed. | not safe |

In the message each camera without a verdict appears as `<name>: no data (<code>)`.

## The monitor does not start

### A settings error

The monitor prints `sky-monitor: settings: <what is wrong>` (the installed tray
shows it in a message box) and stops:

| Message | Cause and fix |
|---|---|
| `camera[0].url: the environment variable SKY_CAMERA_PASSWORD is not set` | The address takes its password from a variable that the program does not see, such as the template's example camera uncommented as it is. Set the variable for your account and start the program again, or write the password into the address ([settings reference](configuration.md#secrets-from-environment-variables)). |
| `sky-monitor.toml: Invalid hex value (at line N, column M)` or `Unescaped '\' in a string (at line N, column M)` | A Windows path with backslashes in double quotes. Use `/` or single quotes. Some pairs, such as `\t` and `\n`, give no error but change the path. |
| `sky-monitor.toml: <other TOML error> (at line N, column M)` | The file is not valid TOML there: a missing quote or `=`, a setting given twice. |
| `decision: unknown setting(s): open_after_minute` | A misspelt setting, or one in the wrong section. A top-level setting such as `ffmpeg` written below `[site]` belongs to `[site]`: `site: unknown setting(s): ffmpeg`. |
| `camera: expected a list` | `[camera]` with one bracket; write `[[camera]]`. |
| `analysis.clear_coverage: expected a number` | A number in quotes, or text. |
| `decision.interval_seconds: 5.0 is outside 10.0 .. 600.0`, `analysis.min_stars: 3 is below 5` | Out of range. |
| `camera[0].name: use letters, digits, '-' and '_' (it names files)` | A name with spaces, dots or Chinese characters. |
| `site: give both latitude and longitude, or neither` | Only one coordinate. |
| `email: host and to are required when enabled` / `push: token is required when enabled` | Mail or push switched on without its server, recipients or token. |
| `sky-monitor.toml: No such file or directory` | No settings file where the command looked ([where it is](configuration.md#the-file)): `--config` or `SKY_MONITOR_CONFIG` names a file that does not exist, or none has been written yet. Start the tray once, which writes one, or run `sky-monitor init`. |

### The port is busy

The log shows `port 127.0.0.1:11112 is busy (...); trying again` for 30
seconds, then `cannot serve on 127.0.0.1:11112: ... (is it already running?)`.
`sky-monitor doctor` says `Alpaca port 11112: in use (a running monitor holds
it)`.

- **Another instance runs**: the tray started with Windows, plus a
  `sky-monitor run` in a console, or two trays. Quit the other one (tray
  menu, *Quit*; Ctrl+C in a console).
- **Another program uses the port**: set another `port` under `[alpaca]`.

Right after a monitor stops, its port can stay taken for a moment; the 30
seconds of retries cover that.

## Camera errors

### NO_FRAMES: ffmpeg could not read the stream

The detail is the end of ffmpeg's own error output, with the password
replaced by `***`.

- **`method SETUP failed: 500 Internal Server Error`.** The camera or the
  recorder (NVR) accepted the address and the password, then refused to send
  the stream. Usually:
  - the channel is offline on the recorder: the camera has no power or no
    network, or lost its address. Check the recorder's own live view;
  - too many streams are open: cameras and recorders serve only a few at a
    time. Close the vendor's app, browser views and other programs reading the
    same channel, or read the camera's own address instead of the recorder's;
  - the recorder needs a restart: after a power cut or a long uptime some keep
    refusing until restarted.
- **`401 Unauthorized`.** Wrong user name or password, or the environment
  variable holds another value. Characters such as `@`, `/`, `:` and `#` in a
  password break an address: give the monitor its own view-only user on the
  camera or recorder, with a password of letters and digits. Some cameras
  lock an account for a while after several wrong passwords.
- **`404 Not Found`** or another 4xx after `DESCRIBE`: the path after the port
  is wrong for this camera; see its manual for the main-stream address.
- **`Connection refused`**: nothing listens on that port (RTSP switched off, or
  another port). **`Connection timed out`**, **`No route to host`**: wrong
  address, the camera is off, or the computer is on another network or a VPN.
  Windows builds of ffmpeg may report only an error number.
- **`TIMEOUT`, `no frame within 33 s`**: the stream opened but no frame came:
  a slow link, a long keyframe interval set on the camera, a stalled recorder.
  Lower the camera's keyframe (I-frame) interval, or raise `timeout_seconds`.

### Testing a camera address

```text
sky-monitor analyze "rtsp://viewer:PASSWORD@192.168.1.64:554/Streaming/Channels/101" --out test.jpg
```

This reads the address outside the monitor: two looks, 15 seconds between
them.
It prints what it measured as JSON and writes the marked-up picture to
`test.jpg`, which must not exist yet. When the address fails, it prints the
same code and text the monitor would show, such as
`sky-monitor: NO_FRAMES: ... method SETUP failed: 500 Internal Server Error`.

- The address is used as typed: `${NAME}` is replaced only in the settings
  file. In a Windows command prompt `%SKY_CAMERA_PASSWORD%` is replaced by the
  variable, in PowerShell `$env:SKY_CAMERA_PASSWORD`.
- By day only the picture means something; the verdict needs a night sky.
- `analyze` also reads a picture or a recording: try your clear and cloudy
  recordings before choosing thresholds.

On the Settings page, *Look through the camera* does a shorter test in a few
seconds: 8 frames over 4 s from a stream, or one picture from a snapshot or
file camera, shown 1280 pixels wide with the point sources found in it (in
both halves of a stream's frames), and how many of them lie in the sky
outline. For
a camera already in the file it uses the stored user name, password and
options. When it fails it shows the code with a hint, such as "The camera or
recorder refused the user name or password" or "Sky Monitor does not see this
environment variable". A point source is not yet a star: only the running
monitor tells which ones move with the sky.

### STALE: frozen pictures

`the picture has not changed for N s`: the camera delivered exactly the same
picture for longer than `stale_after_seconds` (300). A frozen picture would
look like a steady sky, so it reads as no data.

- A camera or recorder that keeps sending its last frame: restart it.
- An all-sky program that stopped writing its picture (`file`, `snapshot`):
  restart it. If it writes less often than every 5 minutes, raise
  `stale_after_seconds` above its period, and see the next section.
- Only identical pictures are caught: a picture that froze while its timestamp
  overlay still ticks counts as changing.

### Snapshot and file cameras

- `UNREACHABLE`: wrong address or the camera is off. Cameras are always reached
  directly, never through the system's proxy.
- `HTTP_401`: set `username` and `password`; `HTTP_404`: wrong path.
- `NOT_A_SNAPSHOT`: the address streams (MJPEG); use `type = "stream"`.
- `DECODE`: the address returns a web page or an error text instead of a
  picture: open it in a browser.
- `UNREADABLE`, `NO_FILES`: the path is wrong, the folder holds no `.jpg`,
  `.png`, `.bmp`, `.tif` or `.webp` picture, or the program writing it locks
  the file.
- Always `CONFIRMING`: the picture changes less often than every 5 minutes
  (max(4 × `interval_seconds`, 300 s)), so no star is ever confirmed. Make the
  all-sky program write more often.

### NO_FFMPEG

The installed product brings its own ffmpeg. From source, install the
`ffmpeg` extra (`python -m pip install ".[ffmpeg,tray]"`), put ffmpeg on
`PATH`, or name it: `ffmpeg = "C:/tools/ffmpeg.exe"` (forward slashes).

### ANALYSIS_ERROR

A fault in the analysis, not in the camera. The log has
`camera <name>: the analysis failed` with a traceback; report it with those
lines and, if you can, the camera's preview or an archived frame.

## Verdicts that look wrong

Open the preview first (on the page, or `preview/<camera>.jpg`): green circles
are counted stars, purple ones sources not confirmed, yellow squares fixed
sources; cells are green with stars, red without and grey when blinded.

### TOO_BRIGHT, and DAYLIGHT while it is dark

*The picture is too bright*: more than half of the sky is washed out, brighter
than 85 % of full scale, or near the Moon more than three times the sky's
median.

- Twilight or daylight with the camera's automatic exposure: normal.
- The camera's own infrared lamps lighting its dome cover, a wall or fog;
  switch them off and keep the camera in night (black-and-white) mode.
- A lamp, a lit window or the Moon in the sky region: exclude it
  (`exclude`), and check the grey cells.

*Not dark: the Sun is at ...* while it is dark outside:

- The site's longitude has the wrong sign: east is positive, and a site in
  China has a positive longitude.
- The computer's clock or time zone is wrong: the monitor takes the time from
  the computer. `sky-monitor doctor` prints the Sun's altitude now; compare it
  with a planetarium program.

### "Getting ready" for a long time

- `CONFIRMING` lasts one look after a start. If it stays, see the snapshot
  timing above.
- `WARMING_UP` lasts about 15 minutes after the first start, after the picture
  size changes, or after the learned state was deleted. The fixed sources are
  kept on disk, so later restarts skip it.

### A clear sky reads cloudy or partly cloudy

- **Few detections at all**: a low-bitrate sub-stream or heavy compression.
  Stars are the first thing a starved stream throws away; read the main stream
  at a generous bitrate.
- **Red cells along the edges**: the sky region includes trees, the roof, the
  ground or an overlay, which never show stars and keep the coverage low. Draw
  the sky outline and ignore boxes on the Settings page, or set `rectangle`,
  `circle`, `exclude` or `mask`.
- **Many purple marks**: stars move farther between two sightings than
  allowed, typically with a narrow lens. Raise `drift_px_per_minute`: at least
  0.25 × the picture's width in pixels ÷ its horizontal field in degrees
  ([settings reference](configuration.md)).
- **Stars as yellow squares**: stars near the celestial pole barely move and
  can be learned as fixed. Keep the pole out of a narrow view, or accept the
  few stars lost.
- **Enough coverage, too few stars** (`requiredStars` above `starCount` in
  `status.json`): the camera shows fewer than 50 stars on a clear night. On a
  clear, moonless night with the monitor running, run `sky-monitor calibrate`:
  it keeps the median star count of the last 30 minutes, and from then on a
  clear sky needs half of it. It refuses a count that varied by more than half
  around its median (`--force` accepts it) and warns when the Moon was up.
  Or lower `min_stars`.
- **Dew, frost or dirt on the camera** reads as cloud, as it should: the
  camera cannot see the stars either.

### THIN_CLOUD on a clear night

*Thin cloud: the sky shows only x % of a clear night's stars*. The camera
compares the stars it sees with what it learned on its clearest nights at this
sidereal time ([how it decides](how-it-works.md)).

- **A young reference**: while only two or three other nights saw a quarter
  hour, the best of them sets the bar, and an unusually transparent one sets
  it high. From four nights on the second best does; it settles as nights are
  added.
- **Twilight**: the allowance for twilight was measured on one camera; another
  may lose its stars at different Sun altitudes between -15° and -11°.
- **The Moon in the picture**: its halo is set aside, but the stars hidden
  there are still expected.
- **A changed camera or view**: a new address, type, `frames`, `seconds`,
  `max_width` or sky region starts the reference again by itself; the log says
  `its picture changed; the clear-night reference starts again`. A change the
  monitor cannot see, such as a new exposure, gain or bitrate set on the
  camera, a refocus or a moved camera, leaves the old reference, which adapts
  only over many nights. Give the camera a new `name`: its reference, fixed
  sources and calibration start afresh.
- **Too strict for your sky**: `cloud_tolerance = "lenient"` (55 % / 30 %), or
  lower `clear_transparency` and `cloudy_transparency` under `[analysis]`
  (down to 0.2 and 0.05).

**No transparency at all**: the page shows "*n* stars (needs *m*)" rather than
"*x* % of a clear night's stars". The reference does not know this quarter
hour yet (two other nights must have seen it in full darkness, with the Moon
down), it expects fewer than 60 stars there, or the site's longitude is
missing. Until then thin cloud is judged only by the minimum.

### The roof does not open although the sky is clear

The message says *Watching for x of 10 min: stars over y % of the sky on
average (70 % opens the roof)*. Here y is the average sky quality of the wait:
the coverage, lowered by thin cloud or by fewer stars than 1.6 times the
minimum ([how it decides](how-it-works.md#5-a-cameras-verdict)).

- **y stays below 70**: by this camera's cells the sky is partly cloudy, it
  shows too few stars, or there is thin cloud; see the sections above, or
  `cloud_tolerance = "lenient"`.
- **x keeps returning to 0**: a look that is cloudy, below 40 %, or without a
  verdict starts the wait again. A camera that fails every few looks (a
  timeout now and then) restarts it each time: check `history/` or the page's
  night chart for gaps.
- **"rain is forecast"**: the rain veto (`rain_veto_hours`) holds the roof
  while the forecast shows rain.
- **The Sun**: the roof waits until the Sun is at -8° (`sun_max_altitude_deg`),
  imaging until -12°.

## The forecast

The page's source table shows, per source, when it last answered, *out of
date* when that is more than three hours ago, and its error:

- `cannot reach the server: ...`: no internet, a name that does not resolve, a
  firewall, or a proxy. A system proxy that is set but dead (left behind by a
  VPN tool or a game accelerator on Windows) is bypassed automatically; a
  proxy that answers with an error is not. Switch it off in Windows'
  proxy settings, or repair it.
- `no answer within 20 s`: a slow or overloaded link.
- `HTTP 401` / `HTTP 403` and similar: the service refused the key, the key's
  plan, or (QWeather) the API host: set `qweather_host` to your account's
  host.
- `QWeather answered code N`, `Caiyun answered status ...`: the service's own
  error, usually about the key or its plan.

No forecast section on the page: the site's `latitude` and `longitude` are
missing, or `[forecast] enabled = false`. *No forecast for tonight yet*: no
source has answered for tonight's hours, for example right after a start.
Caiyun and QWeather need both their name in `providers` and their key. The
sources are asked once an hour, and ten minutes after a round in which none
answered; `sky-monitor forecast --refresh` asks now and prints each source's
time and error.

## The seeing log

The page's *Seeing* card says why the latest frame was not measured, as
*Latest frame <time>: not measured (<error>)*:

- `below the optics' floor`: the stars came out no wider than the
  telescope's own blur, which cannot be. The plate scale is wrong (from the
  frame's WCS, or `FOCALLEN` and `XPIXSZ` in its header), or
  `[seeing] optics_arcsec` is set too high.
- `no plate scale`: the header has neither a WCS nor `FOCALLEN` and `XPIXSZ`.
- `too few stars`: fewer than 20 stars could be measured. A measured frame
  still needs `[seeing] min_stars` stars to count for the night.
- `timeout`: the frame took longer than 5 minutes to measure.
- `unreadable`: the frame could not be read three times in a row.

*No light frame measured tonight yet*: `[seeing] images` names a folder that
does not exist (by default `Documents/N.I.N.A`), or the frames are not light
frames. Frames older than twelve hours when the monitor started are left
alone; `sky-monitor seeing --backfill <folder>` measures them.

## Reminders do not arrive

Reminders go out when the roof may open (not when imaging may run), repeat
every 30 minutes until *Read* or *Roof opened*, and end with one "no longer
clear enough" message. They stop once the roof is marked open, and nothing
goes out on a channel whose `enabled` is false.

Test every channel that is on with *Send a test reminder*, on the status page
or the Settings page, or with `sky-monitor test-email` and
`sky-monitor test-push`. The test uses the settings in use: save first, and
while saved settings wait (below) it still uses the previous ones. The page
shows *Last mail* and *Last WeChat push* with their errors; the log has
`mail not sent (...)` and `push not sent (...)`.

**Camera reminders** (`[reminders] on_camera_lost`). While it is dark and the
night is not paused, a camera that has delivered no usable picture for
30 minutes is reported once, *no picture from <camera>*, and again when it is
back. They count a missing, unreadable or frozen picture (`NO_FRAMES`,
`TIMEOUT`, `STALE`, `NO_FFMPEG`, `BAD_URL`, `NOT_A_SNAPSHOT`, `TOO_LARGE`,
`DECODE`, `UNREADABLE`, `NO_FILES`) and `ANALYSIS_ERROR`. A snapshot camera
that cannot be reached (`UNREACHABLE`) or answers with an HTTP error
(`HTTP_<code>`) is not reported: watch the page for those.

**Mail.**

- `the mail server refused the user name or password`: QQ, 163 and most
  Chinese providers need the SMTP authorisation code (授权码), generated in
  the mailbox's web settings after SMTP is switched on, not the mailbox
  password; the user name is the full address.
- An SSL or connection error at once: `port` and `security` do not match. Use
  465 with `"ssl"`, 587 with `"starttls"`.
- The sender is refused: many providers accept only the login as sender; leave
  `from` empty or set it to the same address.
- A timeout: the network blocks outgoing mail ports.
- The test mail arrives but reminders do not: look in the spam folder, and
  check `[reminders]`.

**WeChat push.**

- `WxPusher refused it: ...`: the token is wrong or no longer valid. Scan the
  QR code again and paste the new token (it starts with `SPT_`) under
  *WeChat push* on the Settings page, or with *Set up WeChat push* on the
  status page.
- `Server酱 refused it: ...`: check the SendKey.
- `cannot reach the service: ...`: no internet from the observatory computer.
- `no push token is set`: set one the same way.

## The page

### Not reachable from another computer

- Sharing must be on: switch on *Sharing* on the Settings page and save, or
  set `[web] share = "lan"`. Without it other computers get *this page is for
  the observatory computer only*.
- Use the address the observatory computer's own page shows
  (`http://192.168.1.20:11112/`, for example), not `127.0.0.1`, which is
  always the computer you sit at.
- The Windows firewall on the observatory computer must let the monitor in on
  the private network: allow it when Windows asks at the first start, or add
  an inbound rule for TCP port 11112. If the network is set as public, Windows
  is stricter; mark the observatory network as private.
- The page shows, the buttons do not work: they need the control code. *The
  buttons work on the observatory computer only: no control code is set*: set
  one on the observatory computer, under *Control code* on the Settings page
  or with *Set control code*. Five wrong codes lock that computer out for ten
  minutes.
- *Settings* is not offered on another computer, and its address answers
  *settings are changed on the observatory computer*: settings change only
  there.
- From outside the network, reach the observatory through a private network
  (VPN); the page is plain HTTP.

### Not reachable at all

The monitor is not running, `[alpaca] enabled = false` (which also removes the
page), or `port` is not 11112. With `[alpaca] host` set to the computer's own
network address, the server listens only there, and the observatory
computer's own browser counts as another computer; use `"0.0.0.0"` instead.

*open the page as http://127.0.0.1*: the browser on the observatory computer
reached the page under a name of your own that leads to `127.0.0.1`, such as
one set in the hosts file. Open it as `http://127.0.0.1:11112/` or
`http://localhost:11112/`: the page refuses other names, so that a web page
from elsewhere cannot reach it under a name of its own.

### "The answer is out of date"

- **At night**: the monitor stopped (its last answer, `STOPPED`, is out of
  date at once) or hangs, the computer slept, or one look through all cameras
  takes longer than 3 minutes (several slow cameras). Check the tray icon and
  the log. By day, and whenever the monitor idles, an answer stays valid for
  15 minutes, longer than the 5 minutes between looks.
- **On another computer only**: the page compares `validUntil` with that
  computer's clock. A clock that runs minutes ahead shows *out of date*; set
  both clocks from the internet.

## Settings that do not save or do not apply

The Settings page writes the file only when the result is valid settings;
otherwise it says *Not saved:* with the reason, and the file stays as it was.

- *Not saved: camera: the list does not match the settings file; reload the
  page*: the file's cameras changed after the page was opened, by hand or in
  another tab. Reload the page and make the change again.
- *Not saved:* followed by a settings message, the same as in [a settings
  error](#a-settings-error): the change, or something already in the file,
  is not valid. A `${NAME}` the program does not see stops a save as well.
- *Not saved: ... Access is denied* (Windows): another program, such as an
  editor, a sync tool or a virus scanner, holds the settings file. Close it
  and save again.
- *The settings cannot be read*: the file has an error, usually from a hand
  edit; the message below it names the error. Correct the file, then *Try
  again*.
- *Saved settings wait until the roof's answer is “closed”* (on the status
  page: *New settings are saved and wait ...*): a program such as N.I.N.A. is
  connected to the safety devices and the roof may be open. Starting over
  would make the devices read unsafe, so the new settings wait for "closed"
  ([N.I.N.A.](nina.md#saving-settings-while-nina-is-connected)).
- *Sky Monitor did not come back*: after a save the monitor did not answer
  within a minute. The start-over failed, for example because the port could
  not be had again when *Sharing* changed, and the program stopped; or the
  port or `host` was changed by hand, and the monitor now answers elsewhere.
  See `sky-monitor.log` in the data folder, and start the program again.

## The safety devices read unsafe

See [N.I.N.A. and other ASCOM software](nina.md). In short, a device reads
unsafe

- until a program has connected to it, and again after every restart of the
  program: connect again in N.I.N.A. A save on the Settings page keeps the
  connection;
- when the answer is out of date (above);
- for at least ten minutes after the monitor starts or starts over after a
  save on the Settings page, and after a *Roof opened* mark set while no
  program was connected;
- device 1 also until the Sun is at -12°, whenever a look is not `CLEAR`, and
  while a bright Moon is up if `imaging_moon_max_illumination` is below 1;
- from another computer, unless `[alpaca] host = "0.0.0.0"`: *the safety
  devices serve this computer only*.

A program that cannot connect, with *connect through 127.0.0.1 or localhost*,
addresses the devices under another name: use `127.0.0.1` or `localhost`
([connecting N.I.N.A.](nina.md#connecting-nina)).

## *Roof opened* does not pause the night

While a program is connected to the safety devices, *Roof opened* only ends
the reminders: a paused monitor would read unsafe and the program would close
the roof. With `[operator] pause_when_opened = false` the mark never pauses.
