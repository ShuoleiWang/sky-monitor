# How Sky Monitor decides

This page explains how Sky Monitor turns camera pictures into its two answers,
*the roof may open* and *imaging may run*.

English · [中文](how-it-works.zh-CN.md)

The evidence is the one a person uses on a live view: **can stars be seen all
over the frame**. Cloud, fog, dew or rain on the camera all take stars away,
so each of them reads as "not clear". The settings named below are described
in the [settings reference](configuration.md); the evidence that the method
works, and its limits, are in [validation](validation.md).

## 1. One look

Once a minute while it is dark (`interval_seconds`), the monitor looks through
every camera at the same time.

- A **stream** camera gives a short capture: 16 frames over 8 s by default
  (`frames`, `seconds`). A frame that repeats the one before it (a camera
  slower than the capture) counts once. The distinct frames are split into a
  first and a second half, and each half is averaged. With fewer than four
  distinct frames only the newest is used.
- A **snapshot** or **file** camera gives one picture per look. A picture that
  has not changed since the last look gives the same verdict again.
- Pictures wider than `max_width` (1920 pixels) are scaled down.

## 2. Stars

A **source** is a compact point of light. The picture is filtered for
star-sized points (`psf_sigma`, 1.2 pixels); a peak must stand 4.5 times above
the local noise (`threshold_sigma`) and must be compact: its response at the
star's width at least 2.5 times its response at three times that width
(`point_ratio_min`). A cloud edge, a glow or a lamp is not that compact.

A **star** is a source that is

1. found in both halves of the look, within 2.5 pixels plus the sky's drift in
   the time between them (`drift_px_per_minute`, 8 pixels a minute);
2. found again at the next look where the sky has carried it: within
   2.5 pixels plus the drift since that look, if that look was at most
   5 minutes ago (four intervals, when the interval is longer than 75 s);
3. not at a fixed place in the frame (next section).

Noise does not come back. The first look after a start, or after a longer
silence, has nothing to compare with: the camera reads `UNKNOWN`
(`CONFIRMING`, "confirming the stars") until the next look.

## 3. Fixed sources

A hot pixel, a lamp or a timestamp overlay does not move. The monitor keeps
track of where in the frame sources appear, to within a few pixels; a place
that shows a source in half of the looks of the last 30 minutes
(`fixed_window_minutes`) is **fixed** and never counts as a star.

- Fixed sources are learned in the first 15 minutes (and at least five looks).
  Until then the camera reads `UNKNOWN` (`WARMING_UP`, "learning the fixed
  bright spots").
- They are kept on disk (`state/<camera>.fixed.npz`, every ten looks and when
  the monitor stops), so a restart does not learn them again: the time the
  monitor was off is skipped over.
- They are forgotten after 14 days without a look, and learned again when the
  picture size changes.
- A star close to the celestial pole barely moves. Within a few degrees of the
  pole, fewer with a narrow lens, it can be learned as fixed as well.

The preview marks fixed sources with yellow squares.

## 4. Sky cells and coverage

The sky region (`rectangle`, `circle`, `exclude`, `mask`) is divided into
square cells.

- Their number is chosen so that each cell holds **about five stars** of a
  clear sky: between 6 and 48 cells, based on the stars the clear-night
  reference or the calibration expects, else on the larger of the stars seen
  and `min_stars`. `grid_cells` fixes the number. A cell is at least 8 pixels
  wide.
- A cell that lies less than 30 % inside the sky region is ignored.
- A cell **holds stars** when it has at least a quarter of its share of the
  stars seen (the average density times its area), and at least one.
- A cell is **blinded** and set aside when half of it is brighter than 85 % of
  full scale (glare, lights) or, while the Moon is up, more than three times
  the sky's median background (the Moon's halo). When more than half of the
  sky is blinded the camera reads `UNKNOWN` (`TOO_BRIGHT`).
- The **coverage** is the share of the usable cells, by area, that hold stars.
  The page shows it for each camera as "sky with stars".

The preview draws cells with stars in green, cells without in red and blinded
cells in grey; counted stars are green circles, sources not confirmed purple.

## 5. A camera's verdict

**The minimum** is the number of stars a clear sky must show: 50 by default
(`min_stars`), or half of the camera's clear-night count once it has been
calibrated (`sky-monitor calibrate`, `min_star_ratio`). A bright Moon lowers it
(section 7); it is never below 5.

A camera reads `UNKNOWN` when it cannot tell: `TOO_BRIGHT` (a washed-out
picture), `CONFIRMING` (the first look), `WARMING_UP` (the learning phase), or
the code of what went wrong with the picture: no picture, a frozen picture
(`STALE`), a fault in the analysis. The codes are listed in
[troubleshooting](troubleshooting.md). Otherwise the verdict is the first row
that applies:

| Verdict | Reason | When |
|---|---|---|
| `CLOUDY` | `FEW_STARS` | fewer stars than 40 % of the minimum, or transparency below 35 % |
| `CLOUDY` | `LOW_COVERAGE` | coverage below 40 % |
| `PARTLY` | `PARTLY_CLOUDY` | coverage below 70 %, or fewer stars than the minimum |
| `PARTLY` | `THIN_CLOUD` | transparency below 65 % |
| `CLEAR` | `CLEAR` | none of the above |

The **transparency** is the share of a clear night's stars that shows. It is
known only where the camera has a clear-night reference (section 6); without
one, the rows that test it are left out. The thresholds follow
`cloud_tolerance`: 70 % / 40 % of coverage become 55 % / 30 % (lenient) or
85 % / 60 % (strict), and 65 % / 35 % of transparency become 55 % / 30 % or
75 % / 40 %.

A look's **quality** puts these measures on the coverage's scale and takes the
lowest of them:

- the coverage;
- the stars against the minimum: the minimum counts as 70 % and 40 % of it as
  40 %, along a straight line, so 1.6 times the minimum or more counts as
  100 %;
- with a reference, the transparency: 65 % counts as 70 % and 35 % as 40 %, so
  a transparency counts 5 points higher.

The verdict and the quality agree: a `CLEAR` look has a quality of 70 % or
more, a `PARTLY` look 40 % or more, a `CLOUDY` look less. The roof's decision
uses the quality (section 8). The page shows a camera's stars as "*n* stars
(needs *m*)", *m* being the minimum; with a reference it shows "*x* % of a
clear night's stars" instead.

## 6. Thin cloud

Thin cloud and haze leave stars everywhere but dim them all, so the faint ones
drop out first: the count falls long before any part of the sky looks empty.

**The clear-night reference.** A camera fixed to the ground sees the same
stars at the same sidereal time every night. So each camera learns, from its
own looks, how many stars a clear, dark night shows at every quarter hour of
local sidereal time:

- A look teaches when the Sun is at -18° or lower, the Moon is below the
  horizon and the camera gave a verdict.
- A night counts for a quarter hour once it has at least five such looks
  there, with their median.
- **Tonight never judges itself**: only other nights count, and a quarter hour
  is used once at least two of them saw it, so a hazy first night cannot
  become its own yardstick. The reference is the best of those nights while
  two or three saw the quarter hour, and the second best from four on, so that
  one odd night does not set it. The last 30 nights are kept. A quarter hour
  not known yet borrows a neighbouring one that is.
- It is kept in `state/<camera>.reference.json`, and rebuilt from the history
  files when that file is missing. It needs the site's longitude.
- It belongs to one camera setup. When the camera's address (apart from the
  user name and password in it), type, `frames`, `seconds`, `max_width` or sky
  region has changed, the reference starts again, empty, the next time the
  monitor starts, as it does after a save on the Settings page. The history
  holds the old picture's counts, so the reference is not rebuilt from them. A
  camera with a new name starts everything afresh.

From the third night on, the quarter hours seen on two earlier nights are
known; the rest of the sidereal day fills in as the season turns.

**Expected stars now** = the reference × the twilight factor × the moonlight
factor.

- Twilight: the share of the dark-sky stars that twilight leaves, a smooth
  curve that is 50 % at -12.3° and 95 % at -15°. It is based on counts
  measured on four clear evenings with a 2560x1440 surveillance camera
  (October 2026): 80 % of the dark-sky count at -14°, 63 % at -13°, 43 % at
  -12° and 20 % at -11°; the curve gives 87 %, 69 %, 42 % and 19 %.
- Moonlight: 1 - 0.7 × the Moon's strength (section 7).

Below 60 expected stars the reference is too noisy to judge by: the
transparency is left out, and the camera is judged on its coverage and the
minimum alone.

**Transparency** is the stars seen over the stars expected, at most 100 %. The
stars seen are the median of the last three looks within 5 minutes, so that
one noisy look does not make or break a clear sky; a look that on its own
shows fewer than 35 % of the stars expected counts at once. The page shows it
as "x % of a clear night's stars". The minimum of section 5 still applies:
with a reference, a clear sky must show the minimum and reach 65 %
transparency.

A thin-cloud look has a quality below 70 % (section 5), and it counts with
that quality in the ten-minute average: a sky that stays thin-clouded never
reaches the 70 %, and the roof does not open; imaging pauses, because it needs
`CLEAR`.

**The gauge.** The page's gauge shows the site's quality, the lowest among the
cameras that gave a verdict. With a reference it is labelled "clear sky" and
names the lowest share of a clear night's stars; without one it is labelled
"sky with stars" and gives "about x % cloud", one minus the quality. It is
green from the roof's opening average (70 % by default), orange from 40 % and
red below.

## 7. The Moon

Moonlight hides faint stars the way thin cloud does. The Moon's **strength**
is its illuminated fraction, scaled down below 30° of altitude and zero below
the horizon: a full Moon 30° or more above the horizon has strength 1.

- The stars a clear sky must show, and the stars the reference expects, are
  multiplied by 1 - 0.7 × the strength: a bright Moon high up lowers them by up
  to 70 %, for both the default and the calibrated requirement.
- While the Moon is up (strength above 0.05), cells more than three times
  brighter than the sky's median, its halo, are set aside.
- `imaging_moon_max_illumination` keeps *imaging may run* off while a Moon lit
  beyond that fraction is above the horizon; the roof is never affected.
- The page shows the Moon's altitude, illumination and the next moonrise or
  moonset. Hours under a bright Moon (strength above 0.3) do not count when
  the forecast sources are scored.

## 8. The roof and imaging

**The worst camera decides**, among the cameras that gave a verdict; at least
`min_cameras` (1) must have given one, else the site has none. The site's
quality is the lowest quality among them.

**Opening.** The roof may open when all of this holds:

- it is dark enough: the Sun at -8° or lower (`sun_max_altitude_deg`; not
  checked without the site's coordinates);
- every look of the wait is `CLEAR` or `PARTLY` with a quality of at least
  40 %;
- the wait spans 10 minutes (`open_after_minutes`) and at least three looks;
- the average quality over the wait is at least 70 %.

So a few clouds drifting through do not start the wait again, but a cloudy
look, a look below 40 % or a look without a verdict does. The wait slides: the
average covers the last ten minutes, so an early poor patch drops out. With
`rain_veto_hours` set, a closed roof stays closed while rain is forecast; the
wait keeps counting, so the roof may open as soon as the rain leaves the
forecast. The 70 % and 40 % follow `cloud_tolerance` as in section 5.

**Closing.** An open roof closes

- after two cloudy looks in a row (`close_after_cycles`);
- after 2 minutes without any sign of stars, cloudy or without a verdict
  (`unknown_grace_seconds`);
- after 30 minutes without a clear look (`partly_close_minutes`);
- in daylight: the Sun above -8°;
- when the monitor's own clock jumps: more than 5 minutes between two looks
  (four intervals, when longer), or the clock running backwards. The computer
  slept or the monitor stalled; the decision starts over from closed.

Until then a partly cloudy or thin-cloud look keeps an open roof open ("the
roof may stay open, imaging should pause"). Opening is slow and closing is
fast.

**Imaging may run** when the roof may open and, in addition, the site's
verdict is `CLEAR` in this look, the Sun is at -12° or lower
(`imaging_sun_altitude_deg`), and the Moon is below the horizon or lit no more
than `imaging_moon_max_illumination`.

## 9. Everything that goes wrong reads as not safe

- A camera that cannot be reached, a picture that has not changed for
  5 minutes (`stale_after_seconds`: a frozen stream is not a quiet sky), a
  washed-out picture or a fault in the analysis gives that camera no verdict.
  Without a verdict the roof does not open, and an open roof closes after
  2 minutes.
- With several cameras and `min_cameras = 1`, a camera without a verdict is
  left out and the others decide. Set `min_cameras` to the number of cameras
  to make every camera's failure count.
- Every answer carries a `validUntil` time, max(3 × interval, interval + 90 s)
  after its look: by default 3 minutes while the monitor watches, and
  15 minutes while it idles, with nothing to watch and the roof's answer
  "closed" (below). Past it the Alpaca devices read unsafe, the page says the
  answer is out of date, and `sky-monitor status` exits with 2. A monitor that
  stops publishes "not safe" that is out of date at once (`STOPPED`); one that
  hangs runs out.
- A monitor that starts, or starts over after a silence or after a save on the
  Settings page, begins closed: the roof needs a whole new wait.
- Without any camera the answer is "not safe" (`NOT_SET_UP`), and the page
  shows the way to Settings.
- The safety devices read unsafe until a program has connected to them.
- After *Roof opened* (with `pause_when_opened = true`, and while no program
  reads the safety devices) the monitor stops watching for the night and the
  answer reads not safe.
- In daylight the answer is simply "not safe", and the monitor looks only every
  5 minutes (`idle_interval_seconds`). It idles the same way while the night
  is paused, while every camera is too bright, and without a camera.

A camera does not measure wind, humidity or the first drops of rain. Keep a
hardware rain sensor on the roof controller: Sky Monitor decides when opening
is worth it, the sensor protects the equipment.
