# N.I.N.A. and other ASCOM software

This guide connects N.I.N.A., and other programs that read an ASCOM
SafetyMonitor, to Sky Monitor's two safety devices.

English · [中文](nina.zh-CN.md)

While it runs, Sky Monitor serves two ASCOM Alpaca SafetyMonitor devices on
`127.0.0.1:11112`, for the observatory computer only by default. A program
connects to one of them and then keeps asking it whether it is safe.

## The two devices

| Device | Name | Safe when | Use it for |
|---|---|---|---|
| 0 | Sky Monitor - roof may open | the sky has stayed clear long enough for the roof to be open: the ten-minute wait has passed and nothing has closed the roof since | the roof: opening it, keeping it open, closing it |
| 1 | Sky Monitor - imaging may run | device 0 is safe, the sky is clear in this look, the Sun is at -12° or lower, and the Moon allows it (`imaging_moon_max_illumination`) | the exposures: pausing them while the roof stays open |

Device 1 is never safe when device 0 is not. Through a passing cloud or thin
cloud device 0 stays safe, for up to 30 minutes without a clear look; device 1
turns unsafe at once. The rules are in [how it decides](how-it-works.md).
Once a program is connected, device 0 reads safe exactly when the status page's
headline says *May open* or *May open and image*, and device 1 when it says
*May open and image*.

**Which one N.I.N.A. should use.** N.I.N.A. uses one safety monitor at a time.

- If N.I.N.A. opens and closes the roof, choose device 0. The roof then
  follows Sky Monitor's slow-open, fast-close rules, and imaging goes on
  through a passing cloud.
- If something else opens the roof (its controller reads device 0, or you do),
  choose device 1, so that the exposures pause whenever the sky is not clear.
- Do not let device 1 drive the roof: the roof would close and open again with
  every passing cloud, and stay closed in twilight until the Sun is at -12°.

**Both devices read unsafe**

- until a program has connected to them. Each device has one connected state,
  shared by every program that uses it. It starts disconnected whenever the
  program starts; a start-over after a save on the Settings page keeps it;
- when the monitor's answer is out of date: not renewed within 3 minutes
  (max(3 × `interval_seconds`, `interval_seconds` + 90 s)), because the
  monitor hangs or its looks take too long;
- when the monitor stops: it publishes "not safe" at once, and then the devices
  stop answering;
- after the monitor starts or starts over, until the sky has passed a new
  ten-minute wait (device 0): the monitor always starts closed.

## Connecting N.I.N.A.

Start Sky Monitor first (the tray program, or `sky-monitor run`): the devices
exist only while it runs.

1. In N.I.N.A.'s *Equipment* tab, open *Safety Monitor*.
2. Choose the device from the list of devices:
   - **Found by discovery** (N.I.N.A. 3.0 and later). N.I.N.A. searches for
     ASCOM Alpaca devices itself and lists the ones it finds; look for the
     names in the table above. If they are missing, press the refresh button
     next to the list. The discovery settings are under *Options > Equipment >
     ASCOM Alpaca Discovery*.
   - **Entered by hand.** N.I.N.A. 3.3 adds an entry for each device type in
     which you type the address of an Alpaca device: `127.0.0.1`, port
     `11112`, device number `0` or `1`. With an earlier version, create an
     ASCOM Alpaca dynamic driver for the same address, port and device number
     with the ASCOM Platform's Chooser (its *Alpaca* menu has *Enable
     Discovery* to search and *Create* to enter an address by hand; creating
     the driver asks for administrator approval), then choose that driver in
     N.I.N.A.'s list.
3. Connect.

On the observatory computer, give the address as `127.0.0.1` or `localhost`.
Under a name of your own that leads to `127.0.0.1`, such as one set in the
hosts file, the devices still answer questions but refuse commands such as
connecting, with "connect through 127.0.0.1 or localhost": this keeps a web
page from driving them.

The devices answer discovery only from this computer unless they are served to
the network (below). N.I.N.A.'s menus are quoted here in English; a translated
N.I.N.A. shows them in its own words.

## In the advanced sequencer

N.I.N.A.'s safety-monitor items, as its documentation and release notes name
them:

- *Wait Until Safe* (instruction) waits until the safety monitor reads safe.
  From N.I.N.A. 3.3 a disconnected safety monitor counts as unsafe here.
- *Loop While Safe* (loop condition) repeats an instruction set while the
  safety monitor reads safe; when it turns unsafe, the running instruction is
  cancelled. *Loop While Unsafe* is its opposite.
- *Trigger On Unsafe* (trigger, N.I.N.A. 3.3): when the safety monitor turns
  unsafe or disconnects, it interrupts the running instruction, runs the
  instructions in *Before Waiting For Safety*, waits until safe, then runs
  *After Waiting For Safety*. On earlier versions the Sequencer Powerups
  plugin's *When Becomes Unsafe* trigger does a similar job.
- N.I.N.A.'s dome options can close the shutter as soon as the safety monitor
  reports unsafe.

In outline, a night in which N.I.N.A. runs a roll-off roof with device 0 (the
loop conditions belong to the instruction sets they repeat):

```text
Loop Until Time (dawn)
    Wait Until Safe              device 0: the sky has been good for ten minutes
    Open Dome Shutter
    Unpark Scope
    ... slew, centre, start guiding ...
    Loop While Safe
        ... exposures ...
    Park Scope
    Close Dome Shutter
```

After a closing, the outer loop waits for the next ten-minute wait and opens
the roof again. With device 1 and a roof that someone else opens, leave out
the shutter and park steps: *Wait Until Safe* holds the exposures until the
sky is clear, and *Loop While Safe* stops them when it is not.

## The roof mark while N.I.N.A. is connected

*Roof opened* on the page or in the tray menu normally ends the night's
watching (`[operator] pause_when_opened`). A paused monitor reads not safe,
and N.I.N.A. would close the roof. So while any program is connected to either
device, the mark only ends the reminders and the watching goes on: the devices
keep giving the real answer.

If the mark was set while no program was connected, watching paused and the
decision started over. When N.I.N.A. then connects, watching resumes at the
next look, up to 5 minutes later (`idle_interval_seconds`), and device 0 stays
unsafe until the sky has passed a new ten-minute wait. Connect N.I.N.A. before
marking the roof open, or cancel the mark. With `pause_when_opened = false`
the mark only ends the reminders in every case.

## Restarting the monitor during the night

From the moment the monitor stops, the devices read not safe and then stop
answering. After the restart they start disconnected, and device 0 waits ten
minutes again. N.I.N.A. sees unsafe conditions, and closes the roof if the
sequence or its dome options say so. Restart in daylight or with the roof
closed.

After a restart, disconnect and connect the safety monitor in N.I.N.A. again:
the monitor forgets connections when it stops, and a device reads unsafe until
a program connects to it.

## Saving settings while N.I.N.A. is connected

*Save* on the Settings page is not a restart. The monitor starts over in the
same program with the new settings; the devices go on answering and keep their
connected state, so N.I.N.A. stays connected. With the default `host`, a change
of *Sharing* makes the server listen anew on the same port, again keeping the
connected state.

Like any start, the start-over begins closed: device 0 reads unsafe until the
sky has passed a new ten-minute wait. So while a program is connected and the
roof's answer is "may open", the saved settings wait until the answer is
"closed": the Settings page says "the new settings apply once the roof's
answer is “closed”", and the status page shows that new settings wait. To use
them sooner, save in daylight or with the roof closed.

## Serving the devices to another computer

When N.I.N.A. runs on another computer than Sky Monitor:

1. Set `host = "0.0.0.0"` under `[alpaca]` in the settings file (it is not on
   the Settings page) and restart the monitor. The devices and their
   discovery then answer every computer on the network, at the observatory
   computer's address (say `192.168.1.20`), port `11112`.
2. On the observatory computer, let the monitor through the Windows firewall:
   TCP port 11112, and UDP port 32227 for discovery.
3. On the other computer, connect as above, by discovery or with that address.

Do not put the computer's own address in `host` (`"192.168.1.20"`): the server
then listens only there, and the observatory computer's own browser counts as
another computer. Anyone on the network can read the devices and connect or
disconnect them, so serve them only on a network you trust.

Sharing the status page (*Sharing* on the Settings page, `[web] share =
"lan"`) does not share the devices: a device asked from another computer
answers "the safety devices serve this computer only".

## Voyager, SGP, ACP and other software

Any program that reads an ASCOM SafetyMonitor can use the devices. A program
that speaks Alpaca connects to `127.0.0.1`, port `11112`, device `0` or `1`;
the others use an ASCOM Alpaca dynamic driver made with the ASCOM Chooser, as
above. Roof drivers and observatory managers that read a safety monitor
themselves can use device 0 the same way. The menus of these programs have not
been checked.

Two programs that use the same device share its connected state: when one
disconnects, the device reads unsafe for the other as well.

Scripts can read the answer without ASCOM: `sky-monitor status` exits with 0
when the roof may open, 1 when it may not and 2 when there is no fresh answer
(`--imaging` answers for device 1), and `status.json` in the data folder
carries the same with its `validUntil` time.

## What has not been checked

No session with N.I.N.A. and no run of ASCOM's ConformU tool has been made yet
(see [validation](validation.md)). The N.I.N.A. names on this page come from
its online documentation and release notes, not from a session; *Trigger On
Unsafe*, the hand-entered Alpaca devices and the treatment of a disconnected
safety monitor were in N.I.N.A.'s 3.3 nightly builds when this was written.
