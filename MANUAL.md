# Controls and tests

Loading any ROM onto a flash cartridge can erase the save that is in the
cartridge. Read [what loading a ROM does to a save](#before-you-load-a-rom)
first.

A or Start opens a browser card. The bottom line of the menu shows the version
and the page. A plus sign after it means a build made after that release. The
results of Platform, Report, Link, SRAM, Burn In, Clock, Infrared, Printer,
Slowdown and Big ROM show it too. For a settings page or any other test,
photograph the menu along with the result. The fourth card shows which release
is running: Rumble on MBC5, Clock on MBC3 or Audio on MBC5 128K SRAM. The two
large ROMs also have Big ROM on the last page. Settings use Up/Down to select a
field, Left/Right to change it, and Select to change pages. Changing a setting
rewrites it in place; a new screen appears once it is fully drawn. A starts an
activity; B stops it or returns. Presets configure a test without starting it.
Continue preserves custom settings, which last until the console is switched
off. Outside Link, holding Left or Right on a number keeps changing it, slowly
and then quickly.

A question starts on No. Up or Down moves to Yes. To answer Yes, let every
button go, press A or Start alone, and let it go. Where Yes changes the
cartridge, hold that button for a tenth of a second; a shorter press does
nothing, and the bottom line says Hold A or Start. Two buttons at once, or Left,
Right or Select, put the cursor back on No. A button that is stuck down or
chatters doesn't answer. A worn one that closes by itself for a tenth of a second
while Yes is chosen looks the same as a person pressing it.

Each test page is a box. Its title and page count sit in the top border, and
what the test is doing, such as Stopped or Running, sits in the bottom border.
A line under the box adds one more reading, or on Buttons' count and timing pages a hint.

Platform, Link, Rumble, Buttons, Flicker and Slowdown use A+B+Start+Select
to open a return dialog. Continue is selected first; Test menu returns to the browser.
The chord stops a running test first. Buttons requires it to be held
for at least 60 frames so each of its buttons can be tested separately.

### With a broken button

Every test can also be left with the D-pad alone: press Up, Up, Down, Down,
Left, Right, Left, Right, with less than two seconds between presses. In
Buttons, Link and Rumble it opens the return dialog, and everywhere else it
returns to the browser. In the dialog, Up or Down chooses, and Right answers
once the D-pad has been still for a third of a second.

The presses still do what they normally do on the way, and Up ends a Slowdown
run. Whatever settings they changed are put back at the end, and the Buttons
page keeps its counts of them. Any other button in between starts the sequence over, and so
does a test that finishes. A tap of two frames is long enough in every test but
Link, which reads the buttons between packets and needs four, about a fifteenth
of a second.

A stuck button counts as released once it has been held for a second across a
change of screen, until it comes up. Start does what A does on the menu, in
lists, in questions and to begin or stop a test, so either one is enough. Two
tests give Start work of its own:

- Buttons: Start clears the counts. Without A, the units stay as the preset set
  them.
- Rumble: Start plays and stops the pattern. Without A, a preset can be picked
  and played, but the pattern can't be edited.

After a Slowdown run, Start returns to settings and A does nothing. Opening a
card takes A or Start, so with both dead nothing opens. Open Buttons to see
which button is stuck or dead: its live page always shows what the console
reads.

## Platform

The chip diagram shows the thirteen captured probe results. Filled ports
passed; a crossed port failed. The summary reports hardware class and any
matching emulator signature. 0 found means that no sign of an emulator was seen,
which is what a console should show. A or Select opens the evidence.

Left/Right chooses a probe. A switches between failed probes and all thirteen.
Select switches to name evidence, and B returns to the diagram. Each probe
shows expected bytes, captured reads, and what it checks. KEY1 compares its
unused-bit mask. RP accepts three documented signatures. The thirteenth, the
port over the chip, writes to VRAM and to palette RAM while a line is drawn
and reads both back: a console drops the writes, so each read is 00, and 01
means the write landed. Monochrome hardware reports that the CGB probes do
not apply.

The classification follows Platform Detect v1.5's ordered rules. A named host
can pass all thirteen probes, and an unknown signature can still fail probes.
These register signatures do not guarantee host identity.

## Link

Five profiles cover sustained packets, scene waits, unequal CPU load, shared
state, and combined stress. Settings select host/peer, profile, pacing, wire
clock, CPU speed, and lines masked each frame. Fast wire clock and double CPU
speed require CGB hardware, and an original Game Boy isn't offered them.

Link opens on four presets, each setting everything but the role, which each
console still picks. Soak runs All load in 4-byte bursts on the normal wire,
as at power-on. Packets only runs the Sustain profile at one byte a frame.
Full speed runs All load without frame waits on the CGB fast wire at double
CPU speed, or on the normal wire on DMG. Busy game is Soak with 8 lines masked
each frame on both ends, a game's load that a healthy link carries
cleanly. Manual, then Continue, keeps the settings as they were.

The rate presets are Paced (one byte a frame), Burst (four bytes a frame) and
Full (no frame wait), each with 2 ms after every byte. Custom sets its own
pacing on the second settings page: Burst sends 1 to 16 bytes before waiting
for the next frame, or All for no wait, and Idle waits 0 us to 4 ms after each
byte. Changing Burst or Idle under a preset switches Rate to Custom, starting
from that preset's values. The host's pacing applies to both ends, so the peer
shows By host. Masked runs a number of scanlines with interrupts off each
frame, from 1 to 64, on whichever end sets it. Masked lines on the peer that
outlast the time between bytes leave bytes the peer is not ready for, and the
run fails; the test's own work already spaces bytes a few milliseconds apart,
so Idle alone rarely does. The timing page's last view shows the wire's bit
rate on the host.

A or Start begins the test, and Select turns the settings page. While it runs,
B holds the picture: the top border reads Link held, and the page says Photo both
or Photo both first. The test keeps running underneath, so the other console sees nothing
wrong. B again stops the test, and the border reads Link stopped; Start then
returns to settings. The line under the box keeps the result in every state.
Select also holds the picture, and resumes a held one. Left/Right changes
between the traffic, shared-state and timing pages. A or Up/Down changes the
detail page. Link takes a button reading once two frames
agree, so a return chord whose buttons land a frame apart opens the dialog
instead of acting on Start alone. The chord stops a running test first.

The test opens on the traffic page's drawing of the two consoles, this one on
the left. The squares on its cable advance with accepted packets. The ball on
the two drawn screens is the last step of the shared state that both consoles
checked and agreed on, so it moves once for each accepted step, about every
second and a half at Burst on the normal CPU. It isn't a clock: two consoles
show the same step, but one can show it a moment before the other while the
answer travels. The screens stay empty until a first step is accepted, and
always under Sustain, which has no shared state.

| Drawn screens | Meaning |
| --- | --- |
| A ball on both | The last agreed step, with the test running |
| A ring on both | The last agreed step, with the test stopped or no new step for ten seconds |
| A ring on this console only | No packets for two seconds |
| A cross on both | The last check failed: wrong state, command or step |

A mismatch shows as crosses on the console that finds it. The other one gets no
further answer, so its ball stops, then turns to a ring after ten seconds.

Detailed pages retain CRC, sequence, payload, overflow, underrun, timeout,
barrier, state, and order errors. Sequence counts packets that went missing without being rejected, so a
packet that failed its CRC counts once, under CRC. Timing's first view has
the longest reply, gap and recovery in frames, and the reply budget. The second
has the run clock's time, as under the box, when each of those was recorded and
when the first failure opened. The third counts replies over 75% of the budget
and late updates, with the time of the first late one. The fourth lists the
last four replies over 75% of the budget, newest first, as the time each
arrived and its length. An update counts as late when its budget runs out, so
its time comes before the reply's. A reply still missing isn't in the list.
Only the host times replies; on the peer those readings stay at 0 or None. The
last view shows the CPU speed, wire and rate, and counts dropouts: runs of
16 or more $FF bytes after the first packet, which is what an end reads when
the other stops driving the wire. Only the host sees a dropout; the peer sees
a gap. The reply budget depends only on the rate, and for Custom only on the
burst, so a slower CPU, a heavier profile or a long idle can make most updates
late with no fault on the wire. Compare late updates only between runs with
the same settings. The first failure keeps its
expected and received values. No peer is Wait, and a clean run needs ten
minutes before reporting Pass. Waiting for the other console, however long,
is not a failure; the first packet ends the wait, starts the run clock at 0:00
and starts the time of the first reply. Stalled in place of Running or Pass
means that packets arrive but no step has been accepted for ten seconds.

Hold both consoles, photograph both, and only then stop them. An end can't tell a stopped
partner from an unplugged cable, so the one left running reports No sync or
CRC/frame and Fail, also after a Pass. Role or test means that the packets come
from an end with the same role, or from one that runs Sustain while this one
runs another test.

The traffic page's last four views keep the state when the first failure
opened, until the next test starts: SB, SC, IF, IE, KEY1 and LY, read one
after another rather than at one instant; the receive ring's in and out
positions, the transmit packet and byte, and any reply still pending; the
settings in use; and the rejected packet's 16 bytes, when a packet was
rejected.

## Rumble (MBC5)

Start plays or stops. B changes between pattern, on sweep, off sweep, and
preset modes. In the pattern editor, Left/Right chooses a bit and A flips it.
Up/Down changes bit length; in preset mode it chooses among ten presets.
A imports a preset into the editable pattern.

The pattern, sweeps and timing are kept until the console is switched off.

Hold Select to see timing settings. Select+A switches frame/millisecond units;
Select+B changes prespin. Select+Up/Down changes burst length, and
Select+Right/Left changes the gap. A zero burst length runs continuously;
a zero gap produces one burst. The instrument previews the pattern and its
nominal period in milliseconds. An on/off sweep retains its Felt at reading.
In the pattern editor, a bar under the waveform marks the selected bit.
Rendering occurs outside the original motor-delay sections.

The frame range is 1-16; millisecond mode offers 1-99. Sweep steps cover 1-32
bits. Prespin, burst length, and gaps can be adjusted independently. The motor
is commanded off on return. Its physical response requires observation.

## Clock (MBC3)

Halt check and Day rollover overwrite 16 bytes of save memory, at offset 8,176
of its first 8 KiB bank, and those bytes stay changed. A game that keeps data
there can lose its save. Both ask first. Back up the save before running them.

Presets cover live observation, a held latch, temporary halt, and day rollover.
Live and latch tests leave clock registers and save memory unchanged. Select opens mode,
observation window, seed day/time, halt, and carry settings. The window is
1-120 seconds; seed fields cover the RTC's complete documented ranges.

A starts or stops observation. Halt and rollover tests require confirmation.
Halt checks whether the captured time stays fixed. Rollover starts from the
configured seed, initially day 511 at 23:59:58, and observes the day carry.
The display separates a tick observation from latch or halt changes. Latch
held needs the clock to have moved while the latch hid it, so a stopped clock
ends with No tick yet or RTC halted. Halt held needs the halt bit to read back
as set, and Halt not set means it didn't. A clock that stores its registers
but never counts can still pass Halt, so run Live first. The last settings
page counts Changed readings: in Latch mode, reads that differed while the
latch was held; in Halt mode, reads that moved while the clock was halted.

Before a clock-changing test, the ROM saves a recovery record. Stopping or
returning restores the saved clock with elapsed software time added, unless
the original clock was halted. This has whole-second resolution. A power cut
leaves a recovery prompt on the next visit. Yes restores the saved
snapshot; elapsed time during that interruption is unknown. No keeps the
record and opens Live, which writes nothing. The settings show Restore Pending
until the clock is restored, and the tests that change it ask again first.

Invalid RTC reads remain read-only. This test does not establish oscillator
accuracy or battery retention.

## Audio

The waveform preview shows the selected shape, not measured sound. Up/Down
moves the cursor among voice, frequency/clock, level, and stereo output.
Left/Right changes that setting. Select opens shape, fine/preset stepping,
on frames, and gap frames. A toggles playback. B silences the APU and returns.

Presets are low end, pulse pair, stereo check, and burst check. Low end uses
a 32 Hz sine at full wave level. Pulse pair starts at 440 Hz and 50 percent
duty; either pulse voice can be selected. Stereo starts on the left output.
Burst check uses a triangle with 30-frame on and gap intervals.

Both pulse voices offer 12.5/25/50/75 percent duty. Wave offers sine, square,
triangle, ascending saw, descending saw, and 25 percent pulse. Noise offers
15-bit and 7-bit LFSR modes. Sweep and volume envelopes are disabled.

Pulse spans 64-131,072 Hz and wave spans 32-65,536 Hz. The front page shows
the frequency to 0.1 Hz below 1 kHz, in whole hertz up to 99,999 Hz, and in kHz
above that. Preset offers 34 steps,
with more near the low end. Fine changes the 11-bit register through all 2,048
settings. Pulse and noise have levels 0-15; wave has mute, quarter, half, and
full. Output selects both stereo outputs, left, or right.

Noise has all 60 distinct running clocks, from 4.57 to 524,288 Hz. The clock
is the LFSR shift rate. Its lowest setting can take seconds to change output.
Settings above hearing range remain available for comparisons.

Playback can hold continuously or run for 1-120 frames, with gaps of 0-120
frames. A nonzero gap repeats;
zero gap ends after one burst. Changing a sound setting restarts its burst.
Gates follow the polling loop, with the configured intervals as minimums.
Listening on hardware is needed to judge low-frequency audibility.

## Buttons

Presets cover live buttons, short events, hold timing, and diagonals. Select
changes between live, press-count, timing, and diagonal views. Left/Right
chooses a button on the count and timing pages. Taps (short presses) and gaps
(short releases) have separate counters; Up/Down changes their threshold from
1-8 frames. A changes hold units between frames and milliseconds. Start opens
the clear-counts confirmation on the count, timing and diagonal pages. On the
live page Start is only a tested button, so checking it opens nothing. The
live page draws all eight buttons, and each turns red while it is held.

Select, A and Start act when the button is released, and only when no other
button was held with it. Holding combinations, or the return chord, leaves the
page, units and counters as they were. On the count and timing pages the D-pad
also moves the selection, and those presses count as D-pad tests too; check
the D-pad on the live or diagonal page.

To leave, hold A+B+Select+Start for about a second, or use the D-pad: Up, Up,
Down, Down, Left, Right, Left, Right. The live page shows both in turn in the
bottom border. The count and timing pages show a hint line under the box that
cycles through Select: next page, Start: zero counts, Hold A+B+Sel+Start and
the D-pad way out, starting from the first each time the page opens. The diagonals page uses that
line for its Opposites reading, so it has no hint.

The D-pad diagram marks the current corner. Each of the four corners has an
entry count and longest hold. A changes between counts, hold frames, and hold
milliseconds. Opposite-direction reports have a separate counter. Large corner
readings display 99K+ while the underlying counters remain intact. Other
counters use K/M/G units when a full number would cross the right margin.

Presets preserve counters. Control inputs are sampled too. This software test
cannot measure electrical contact bounce or events shorter than its polling
interval. A diagonal report describes the button states the ROM received.

## Display

Presets cover pixel, color, motion, and flicker checks. Settings offer six
colors, widths of 1/2/4/8/16 pixels (Grid starts at 2), either axis, scrolling
at 1-8 pixels per frame, inversion, and a 1-60-frame flicker interval. Each
flicker phase lasts exactly the set number of frames. A opens the full LCD
pattern, Left/Right changes patterns, Select inverts, and B restores settings.

The ramp covers all 32 component levels within 128 vertical pixels. Monochrome
hardware shows its four shades and offers White, Black and Gray. Test patterns use the
complete LCD so the interface does not obscure pixels being checked.

## Flicker

Flicker compares temporal effects with a static dither reference. Its original
patterns cover four techniques:

- Layers alternates two background planes behind a solid moving probe.
- Shadows keeps the scene and probe solid while alternating a small shadow.
- Fine detail swaps checker phases at cell widths from 1 to 8 pixels.
- Color mix swaps two large fields, with gray, gold/sky, or red/blue endpoints.

These demonstrate techniques used in games such as ZAS and Shantae. They do
not reproduce either game's artwork or rendering engine. The overview is a
fixed illustration of alternating layers and spatial dithering; A opens the
selected pattern over the full display.

Each preset opens stopped. Select cycles through the overview, cadence,
motion, and color pages. Phase A and B each last 1-60 LCD frames. Lead chooses
the first phase. Duty is A's share of the cycle; the displayed cycle rate uses
the Game Boy's approximately 59.7275 Hz LCD refresh. A 1/1 cycle is about
29.86 Hz. Unequal lengths help compare visible flicker at different duties.

Motion can advance every frame or once per complete B-to-A cycle, at 0-8
pixels per step, horizontally, vertically, or diagonally. The probe wraps
within the test area. Fine detail hides it so the checker remains unobstructed.
Choose Compare Split to retain a fixed dither patch and both endpoints along
the bottom edge, or Off to use the full height. The reference never scrolls.
It remains 50/50 spatial dithering even when the temporal duty is unequal.

On color hardware each endpoint has 32 brightness settings. Monochrome uses
four shades and the Gray pair. Color mix defaults to gold and sky on color
hardware, or white and black in monochrome. Equal endpoints intentionally
remove the difference between phases.

In full view, A pauses or resumes, Right advances exactly one frame while
paused, and B stops and restores settings. Settings persist through Continue.
The return chord stops the test before opening the usual Continue/Test menu
dialog; Continue returns to stopped settings.

Both phase maps are prepared before timed playback. During playback, the
background map switches in VBlank and the probe uses at most six sprites.
The emulator suites measure consecutive raw frames, phase durations, static
references, movement, pause/step, and cleanup in both display modes and both
mapper builds. These checks cannot establish physical panel response,
persistence, or a frontend's frame-blending appearance. Those comparisons
require viewing the output with the relevant display or blending setting.

## SRAM

Every test here except Verify erases the save in the cartridge, and nothing in
the ROM can bring it back. Back up the save first.

Presets cover a power cycle, a 32 KiB bank check, walking bits, and retention
intervals. The first only reads. The other three erase, and the note under each
says so. Verify starts read-only. Write and Cycle require confirmation and
erase the selected banks. Retention at its own settings reads the memory 100
times and takes more than an hour; Pass 3/100 shows how far it is. Choose 1/2/4 banks in any release, 8 in either
MBC5 release or 16 in MBC5 128K SRAM, eight patterns, a seed, 1/10/100/continuous
passes, and a 0-30-second pause.
The 32 KiB bank preset suits the insideGadgets RGB cartridge; its actual FRAM
capacity is four banks. The MBC5 release can also test eight-bank cartridges.
In MBC5 128K SRAM the bank check covers all sixteen banks, 128 KiB. A
cartridge that holds less repeats its banks, so the check fails at bank 0,
offset 0. The check passes again with Banks set to what the cartridge has.

Write writes once and verifies; Cycle writes and verifies each pass. Patterns
are zero, ones, 55, AA, walking one/zero, address, and seeded data. Sixteen bytes
per bank contain distinct tags to expose aliasing. Results retain the first
failing bank, decimal offset, expected byte, and read byte. While a test runs,
the window in the drawn memory chip has a mark for each selected bank: filled
once done, red for the bank in use, and crossed for the first bank that failed.

Bank 0's final 32 bytes are reserved. Sixteen hold the last completed pattern
configuration; the other sixteen hold RTC recovery. A power-cycle Verify uses
the checked pattern record. It can pass only after the ROM has started again
since the record was written, and then reads After a restart in the bottom
border. Until then a good record reads No cycle, with Turn off and on in the
border, however often SRAM is opened. A Pass without After a restart comes from
Write or Cycle: the bytes read back while the console stayed on. The ROM sees
only that it started. A reset, or a flash cartridge that loads the ROM again,
looks the same to it as a power-off, and so does power that was gone for only a
moment. For a battery check, switch the console off and leave it off for as
long as the save should last. A flash cartridge's menu may put the save back
from its memory card, and Pass then says nothing about the battery either.
Missing or invalid records report Unknown, with Write first in the border.
Sixteen banks cover 131,040 pattern
bytes; eight cover 65,504; four cover 32,736. The pause falls between passes,
not after the last one. Stopping a test reports Stopped, or Unknown when it
left no complete record, and never Pass. Part erased in the border means that
the stop came after some of the save was already gone. The second page lists
the first failure, or None. Emulator saved-file persistence does
not establish physical battery retention.

## Burn In

Presets cover a quick check, long soak, output load, and read-only SRAM watch.
Choose 1/5/10/30/60 minutes or continuous operation, three loads, normal/double
CPU speed, and stop/continue on failure. The instrument shows elapsed time
(minutes and seconds, then hours and minutes after the first hour, and whole
hours from 100), completed
cycles, error count, and the ROM bank being checked.

Burn In compares CRC-16 checksums across all eight ROM banks and writes/reads
256 bytes of work RAM. The CRC table and cartridge global checksum are
excluded from those CRCs. The other bytes of work RAM aren't tested. Audio
and rumble pulses, or a read-only RTC watch in MBC3, are optional and start
off. SRAM verification is read-only. The SRAM watch preset doesn't start
without a record from SRAM, and says Write SRAM first. Once
the record has been read, losing or changing it counts as an SRAM failure. The
first failure remains available while later cycles continue. The summary reads
Partial until all eight ROM banks have been checked once, and No error after
that. At Light, one pass over the ROM takes longer than the one-minute
setting. A ROM CRC failure identifies a complete bank. SRAM and work RAM faults
include a byte offset. An invalid RTC read records the register, its limit,
and its value.

Motor fr sets how many frames the motor runs at the start of each second,
from 0 to 6. The pulse is timed from VBlank, so it keeps its length at every
load. MBC5 128K SRAM has no motor, so that row reads None there. The MBC3 RTC
watch reads the clock every 64 frames.

B stops and switches outputs off. Select opens first-failure details, or a
summary of cycles and seconds when nothing failed.
Finished means that the set time ran out, and Stopped that B ended the run. A
or Start then returns to settings. Elapsed time follows VBlank
at either CPU speed.

## Cart LED (MBC5)

Every MBC5 release supports the [insideGadgets MBC5 RGB cartridge](https://shop.insidegadgets.com/product/gameboy-2mb-32kb-fram-flash-cart-ultra-low-power/).
Presets cover primary colors, white levels, a color cycle, and pulses.
A starts or stops output, Select opens settings, and B sends off and returns.
Each RGB component has 256 settings; the interval is 1-255 software frames.
Manual color changes replace the automatic sequence.

The stopped page shows configured RGB values. During output, the lamp and
values preview the last command. Command sent means a write occurred. There is
no LED readback, so
appearance, brightness, and hardware support require observation.
Primary colors shows R, G, B in turn. The MBC3 releases leave this test out,
because the same writes control their clock.

## Infrared (CGB)

Presets cover receive-only observation, short bursts, a slow beacon, and dense
bursts. A starts or stops. Left/Right changes receive/transmit mode; Select
opens ON/OFF width, pulse count, and repetition interval. B disables the IR
port, restores CPU speed, and returns. DMG and GBA report no CGB IR port.

Receive mode reads the port every 40 to 56 CPU cycles with interrupts held
off and counts each time light arrives. It counts every pulse when ON and OFF
are each at least 2 steps; at ON 1 it misses some. It stops reading once a
frame, for about 0.7 ms of VBlank work, and for up to two frames while the
screen shows a new count. A burst that arrives then loses the pulses sent
during it. Transmit mode counts the bursts it sends. Counts are not protocol
decoding or a peer acknowledgement.
A constant IR source can become ambient to the receiver, so transmit mode
uses bursts.

Bursts use the normal-speed CPU. The width controls step by 16 CPU cycles,
about 3.815 microseconds. ON ranges from 7.63-125.89 microseconds and OFF
from 11.44-129.70. The common preset is approximately 11.44 ON / 19.07 OFF,
with 32 pulses. Choose 1-64 pulses and 1-240 frames between bursts. Individual
widths are cycle-counted; repetition follows the UI polling loop. Receiver
sensitivity and physical transmission require hardware observation.

RTC and IR register behavior follows [Pan Docs](https://gbdev.io/pandocs/).

## Printer

Printer sends a test sheet to a Game Boy Printer with set waits between strips
and between bytes, to find the timing at which a console and a printer stop
agreeing. Steady sends four strips back to back. Paused 100 ms and Paused
200 ms wait that long before each strip after the first, and Slow bytes spaces
each strip's bytes 6 ms apart. Up/Down select Strips (1-9), Pause ms (0-250 in
steps of 10), Byte ms (1-8) and CPU, and Left/Right change them. A prints. B
while the border reads Printing sends Break and stops; otherwise B returns.
Select steps through the four pages, 1/4 and the Init checks on 2/4 to 4/4,
and shows Ready in the border. The instrument runs at normal CPU speed, which
gives the printer its 8,192 Hz clock, and restores the previous speed on
return. CPU Double, on a Color only, sends a print from page 1 at double speed,
which clocks the link at 16,384 Hz; Pause ms and Byte ms keep their length.

Strip k carries k tiles of black from the left edge below a light grey top
row, so the paper shows which strips the printer still held when it printed.
Kept, under the box, counts those strips from the printer's replies: a data packet answered
without the unprocessed-data bit (08), after the first, means the printer
reset and dropped the strips before it. Byte ms runs from the start of one
byte to the next inside a data packet. Init, the empty data packet, Print and
the status polls go at full rate.

The bottom border shows the result: Printed; Error with the status byte in
hex; No printer when the first reply is not 81; No reply when a later one is
not; Still busy after 20 seconds; or Stopped. Its corner shows the last two
reply bytes, 81 and the status. The status bits are 01 checksum, 02 busy,
04 image full, 08 unprocessed data, 10 packet error, 20 paper jam, 40 other
error and 80 low battery.

The printer's firmware, as Raphaël Boichot's
[Game-Boy-Printer-disassembly](https://github.com/Raphael-Boichot/Game-Boy-Printer-disassembly)
documents it, drops a packet whose bytes come more than 5.12 ms apart, and
clears what it holds after about 125 ms with no byte while it is idle. On a
printer, Slow bytes should end in No reply, and Paused 200 ms in a print of the
last strip with Kept 1 of 4. Paused 100 ms stays inside the limit. Emulated
printers differ: PyBoy's accepts any timing.

### Init check

Page 2 shows whether a printer needs an Init between the parts of a print.
A prints one strip, waits until the printer has gone idle (two status polls in
a row after it was busy), sends one data packet with no Init and keeps the
status the printer answers it with, then sends Init and a second strip and
prints that. The firmware reading is that the next data packet after a print
starts a new image by itself; a printer may instead answer it with a packet
error. B between packets sends Break and stops. The check sends its data bytes
at full rate, whatever Byte ms says.

Part 1 and Init read Printed, Failed, or Stopped when B ended the check. No
Init is the status byte of the reply to the data packet sent with no Init, in
hex. Refused is Yes when that status has the packet-error bit (10) set, as 14
does (packet error and image full), and No otherwise, whatever else the status
holds. Under the box, Init needed or Init not needed gives the verdict once the
check finished, and Did not finish says it stopped early. The border and its
corner read as on page 1. The paper has the first strip one tile wide and the
second two tiles wide; the data packet sent with no Init carries a two-tile
strip that the Init that follows discards.

Pages 3 and 4 run the same check with something between the print and the data
packet sent with no Init. On 3/4 nothing is sent for 200 ms, past the 125 ms
after which the firmware resets an idle printer as an Init does. On 4/4 one 00
byte goes out 20 ms before the data packet; the firmware answers a packet that
starts with anything but 88 with FF, and resets an idle printer as an Init
does. Their second reading is named Quiet or 00 byte in place of No Init. A
printer that refuses the data on page 2 and takes it on page 3 or 4 resets
after a print as the firmware reading says. Changing pages clears the readings.

On a physical printer, report the printer's model, the console, the No Init,
Quiet and 00 byte bytes and what the paper shows, and whether a print with CPU
Double came out whole. The printers PyBoy and SameBoy emulate take the data,
so Refused Yes needs a printer that refuses it.

## Slowdown

Slowdown spends a set share of each frame on every game-logic update and
counts its own lag frames. That gives an emulator, a flash cart or a
frame-time overlay a known amount of game-side lag to be checked against. A
lag frame is a VBlank that arrives while an update is still working instead
of waiting for it.

It measures the game side only. The cartridge runs in emulated time: when the
host emulator runs slowly, or drops or repeats frames on its screen, every
VBlank still arrives on time as far as the cartridge can tell. Slowdown cannot
see a slow host. Its counts are what an outside tool should report for the
game, and a host that shows more lag than this adds its own.

Each update waits for the next VBlank, reads the pad, then burns its load in
a loop of 28 cycles an iteration. A frame is 70,224 cycles, so 2,508
iterations fill one, and a load of L percent runs round(2508 x L / 100)
iterations. At double speed a frame is 140,448 cycles and the count doubles,
so a load keeps its share of the frame. An update that overruns waits for the
following VBlank, as a game that waits with GBDK's `vsync` does, and the loop
runs at a half or a third of the frame rate.

Settings, page 1/2:

- Load, 5% to 200% in steps of 5: the burn in each update, as a share of a
  frame.
- Pattern: Steady runs every update at Load. Pulse runs Heavy updates at
  Load, then Light updates at Base, and repeats. Ramp steps from Base to Load
  over Steps updates, both ends included, then starts again at Base.
- CPU: Normal or, on a Color, Double.
- Base, 5% to 200%: the light load for Pulse and the start of Ramp. It shows
  `-` for Steady.

The line under the box predicts an update at Load: its busy share and the lag
frames it should cost, as in `Busy 130%: 1 in 2`. The busy share adds the
3,374 cycles each update spends besides its burn, about 4.8% of a frame at
normal speed.

Page 2/2 sets Heavy and Light, 1 to 60 updates, and Steps, 2 to 60. Wait
reads VBlank and does not change. The line under the box says which rows the
pattern uses.

The presets are Under budget (Steady 75%), Over budget (Steady 125%), Pulse
(4 updates at 125%, then 4 at 50%) and Ramp (25% to 150% over 60 updates).
Each sets CPU to Normal. Manual, then Continue, keeps the settings.

A or Start starts. The border shows the pattern and the load. The VBlank marker moves
one pixel at each VBlank and the Update marker one pixel at each update, so
with lag the Update marker falls behind. Frames counts the VBlanks since the
start and Lag fr those that found an update still working. The bottom border
reads Running, or Running x2 at double speed, and at its right the lag frames
in the last complete block of 64 VBlanks. Under the box, Run is the number of
lag frames in a row so far and Max the longest run. Load stops at 200%, so
neither goes past 2. The VBlank handler draws the readings before it counts,
so they trail the counts by one frame, and shows each with all its digits so
that drawing them always costs the same.

B or Up stops the run and shows Share, Lag fr divided by Frames to 0.1%, with Max.
B again returns to the browser, and Start returns to settings. The return
chord stops a run before the dialog opens. A run stops by itself before Frames
passes 999,999, about 4 hours 39 minutes.

The cartridge counts lag twice, and the counts agree at every update. The
VBlank handler counts a VBlank as lag when the update's busy flag is still
set; the update sets it when it wakes and clears it just before it halts. The
update also adds the gap since its last wake, less one, from GBDK's frame
counter. The emulator suites add a third count of their own (see
[TESTING.md](TESTING.md)).

Each update costs 3,361 to 3,388 cycles besides its burn, at either speed: the
VBlank interrupt, GBDK's handler with its sprite copy, Slowdown's readout and
the update's own work. The readout takes 1,044 cycles at every VBlank, whatever
the counts hold. So updates lag from 2,388 iterations, 95.2% at normal speed. A
VBlank that interrupts a burn costs about 2,268 cycles more, and two lag
frames start at 4,815 iterations, 192%. An update that finishes within one
instruction of a VBlank can read as on time to the handler and as one lag
frame to the gap count.

These figures come from PyBoy and SameBoy. The cycle counts are a property of
the code, so the arithmetic should hold on a console, but none has been
checked yet.

## Cart report

### Before you load a ROM

Loading a ROM onto a flash cartridge can erase the save that is in it. The
cartridge's own menu does this, before the ROM starts, so nothing in a ROM can
prevent it. Many menus copy the last game's save to the memory card first, but
some do so only when a setting is on, and may not say when it is off. For a
game with a battery, the menu then clears the save memory and fills it with
that game's own save, if it has one. Every release asks for a battery.

So, before loading this or any other ROM:

1. Check that the menu's setting for backing up saves is on.
2. Back up the last game's save, open the memory card on a computer and check
   that the save file is new, has the right size and isn't blank.
3. Then load the ROM.

### What it shows

The report shows how the cartridge runs this ROM, found by reading alone. It
writes nothing to save memory, the clock or the flash. The only writes it makes
to the cartridge are the ones any game makes to choose a bank and to turn save
memory on and off. It never shows or keeps a byte of a save.

The ROM check starts when the report opens and takes about six seconds. A then
asks before reading save memory, which takes up to nine more. B stops either
one, and A starts it again. Select changes pages. For a full result, take a
photo of pages 1/3 and 2/3 after the bottom border reads Nothing written. The
line under the box names the cartridge that this ROM asks for: mapper, save
memory, and a motor or a clock.

| Row | Reading | Meaning |
| --- | --- | --- |
| ROM | 8/8 good | All eight 16 KiB banks match their checksums |
| | 7/8 good | One bank doesn't match. The line under the box names the first one |
| Past ROM | Similar | A sample of every bank number past the ROM's own matched the ROM, as on a cartridge that gives a game only the space it asks for |
| | Bank 8 | Something else shows at that bank number. The check stops there |
| | None | A large ROM fills every bank number its mapper has |
| Save RAM | All 64K | Every bank this ROM asks for holds different bytes, so the cartridge has at least that. Nothing was written, so this doesn't show that a game can save there |
| | 32 KB+ | That much holds different bytes, so the cartridge has at least that. It may have more |
| | Unknown | Every bank is blank. Blank save memory looks the same as none |
| | Unsteady | A bank read differently the second time |
| Clock (MBC3) | Running | The time changed while the report watched |
| | Found | The clock registers hold a time that didn't change. A real MBC3 shows a stored time until a write tells it to update, and the report doesn't write |
| | Unknown | Every register reads the same, as after power-on |
| | No reply | The registers don't hold a time |
| Motor (MBC5) | By feel | No cartridge reports its motor. Feel for it with Rumble |

Past ROM is a sample: 32 bytes from each bank number, 64 bytes apart, all within
2 KiB of the bank's 16. Something that differs only in the other bytes still
reads Similar. Neither answer gives the size of the flash chip.

Save RAM counts what was seen to differ. It is the least there can be, never a size, and says nothing about writing. Reading alone can't tell
one bank that shows up twice from two banks that hold the same bytes, so banks
that match count once and blank banks don't count. A full 32 KiB cartridge reads
32 KB+ in a ROM that asks for 64 KiB, and so does a 64 KiB cartridge whose halves
match. Banks whose checksums agree are compared byte by byte before they share
a letter. To find the real size, run SRAM's bank check, which erases save memory.
Lower Banks until it passes.

Page 2/3 draws a letter for each 8 KiB bank of save memory. Banks with the same
letter hold the same bytes, a dash is a blank bank, and a question mark is one
that read differently the second time. A game that asks for 32 KiB may be given
more than that; this ROM can count only as far as its own size, so choose the
release that asks for as much as you want to check.

Save memory is often blank right after a flash cartridge loads a ROM, so
Unknown is a normal answer there. For the clock, run Clock first.

Page 3/3 lists what a game can't read: the size of the flash chip, the flash
cartridge's menu, its own registers, and the battery. To check a battery, use
SRAM's power cycle preset.

MBC5 128K SRAM reaches banks 8 to 15 with the bit that runs the motor on a
rumble cartridge. If your cartridge has a motor, use the MBC5 release instead,
since this one may run the motor while it reads.

## Big ROM

This test is in the two large ROMs: 8 MiB for MBC5 and 2 MiB for MBC3, the most
each mapper can reach. The other releases use only the first 128 KiB of a
cartridge, so a fault above that never shows there.

The program fills the first eight banks. Each bank after them holds made-up test
data that differs from bank to bank, with the bank's own number at its start, at
its middle and near its end. Big ROM only reads. Loading any ROM can still cost
a save: see Before you load a ROM.

A starts a read and B stops it. Left or Right chooses the check, and clears the
last result:

- **Numbers** reads the three numbers in every bank, in order. That takes about
  three seconds.
- **All data** also checksums every byte. That takes about one minute for 2 MiB
  and four for 8 MiB.

Both end with jumps between banks far apart. Each jump changes one address line,
from the lowest and from the highest bank, 16 times.

| Row | Reading | Meaning |
| --- | --- | --- |
| Banks | 504/504 | Banks that read as themselves. The program's eight aren't counted |
| Jumps | 18/18 | Pairs of banks that read right at every jump |
| Result | Pass | Every bank and every jump was right |
| | Fail | At least one was wrong. Select shows the first |
| | Stopped | The read didn't finish, so it says nothing about the rest |

Page 2/2 keeps the first wrong bank:

| Row | Reading | Meaning |
| --- | --- | --- |
| Bank | 128 | The bank that was asked for |
| Shows | Bank 0 | The bank that answered |
| | No tag | Neither a bank number nor the program answered, as with blank or damaged memory |
| | Bad data | The right bank answered, but its bytes don't match their checksum |
| Line | A21 | The one address line that separates the two banks |
| | - | No single line explains it |

A bank that shows another one can mean a bad address line, or a cartridge that
holds less than the ROM. A cartridge that holds 2 MiB and loads the 8 MiB ROM
shows bank 0 at bank 128. Numbers can pass with a bad byte somewhere else in a
bank, so use All data before calling a cartridge good. A cartridge may also
refuse a file larger than it can hold. The ROM can't show that.
