# Cartridge verification

Build every release, then run the complete suite:

```sh
make releases
python tests/run.py --core /path/to/sameboy_libretro.so
```

Export `GBDK_HOME` for the subprocess builds. Use the Python environment with
PyBoy 2.8.1, Pillow and NumPy installed. `--jobs` sets concurrency. Each suite
has a timeout and a separate `build/verify-*.log`; `build/verification.json`
records exit statuses, the SHA-256 of each ROM, and any suites not run.
Without `--core` the SameBoy suites are listed as not run, and the run is not
a full verification. Every build receives the header, bank, symbol,
tile-budget, CRC and screen-text width checks.

The runner records each suite's pass in `build/verification-progress.json` as it
finishes. A run cut short, as by a restart of the machine, can continue with
`--resume`, which skips the suites that passed under the same ROMs, test and tool
sources, and SameBoy core and runs the rest. Any change to those starts a new
record, and a failed suite always runs again. `build/verification.json` lists the
suites it resumed rather than ran. Without `--resume` every suite runs.

The Verify workflow runs the whole suite on pull requests that change more than
Markdown or `LICENSE`, and from the Actions page, not on pushes to `main`. It
builds the ROMs and the SameBoy core once, then runs the suites in parallel
jobs: the fast ones in four slices (`--shard K/4`) and each slow suite alone.
`--list` prints the suites a run would start. The Verification job merges the
shards' `verification.json` files and fails unless every suite ran once and
passed, all on one set of ROM hashes. Each shard's logs are kept as an artifact
for 14 days. These are PyBoy and SameBoy results, not hardware.

Verify does not block a merge, so read its result on every pull request that
runs it before merging. A pull request that changes only Markdown files or
`LICENSE` skips it and merges without a run. Any other change, including one
under `assets/`, runs the whole suite.

SameBoy 26a56bd builds with `make libretro`, RGBDS and `hexdump`. Build it
with `make -j1`: the parallel build can race on a helper program.

## What the checks establish

| Diagnostic | Automated evidence | Remaining hardware check |
| --- | --- | --- |
| Platform | Probe observations, evidence pages, register signatures, summary restoration, upstream classifier suite; the mode-3 write probe fails in PyBoy, which lets the writes through, and passes in SameBoy, which drops them, where its port must show the passed mark | Classification on a real console; signatures identify observed behavior, not emulator authenticity |
| Link cable | Original features and paired stress suites on standalone and banked ROMs; an interrupt during a graphics-bank switch must queue the byte it read; two benches on a free-running cable at both CPU speeds on each end, with a flipped bit, a dropped edge and a 40-frame unplug | Two consoles and a cable for electrical timing, connectors and sustained operation |
| Rumble | Compiled assembly timing, output transitions in SameBoy, retained settings and output cleanup | Motor response, strength and cartridge compatibility |
| Audio | Compiled APU calls and ordinary UI inputs; frequencies, clocks, waveform bytes, levels, stereo samples, mute, bursts and input responsiveness | Speaker/headphone response and audible artifacts |
| Buttons | Counts, short presses, hold durations, diagonals, opposing inputs, confirmations, live D-pad graphics, retained counters, on-screen hints, the loop's poll rate, and staged or simultaneous return chords on every page | Contacts, physical bounce and combinations the emulator filters |
| Display | All seven default patterns checked as pixels, including checker parity, stripe spacing, scroll columns and ramp bands; preparation preserves font tiles on every sampled frame; flicker phases of 1, 2 and 30 frames measured frame by frame on the screen and in the palette registers, with no phase change inside a frame; controls during the full view | Panel faults, response time, color accuracy and motion appearance |
| SRAM | All patterns, 1 to 16 banks, confirmation defaults, bank limits, power cycling, no pass before the ROM starts again, injected data errors, copied bank tags and damaged records | Cartridge retention, banking and electrical reliability |
| Burn in | Complete ROM checksums, an altered ROM, retained first-error details, duration, CPU switching and cleanup; work RAM and SRAM paths run in the cartridge; motor pulse width and spacing at every load from SameBoy's rumble output; RTC watch and redraw cadence at every load | Sustained hardware stability under load |
| Clock (MBC3) | Live tick, held latch, halt, rollover, confirmation, journal recovery and restoration in PyBoy; halt/restore in SameBoy; displayed change counters | Battery-backed accuracy and long-term retention |
| Cart LED (MBC5) | Actual compiled 24-bit command order, idle output, primary-color commands and OFF cleanup | Compatible cartridge protocol and visible light output |
| Infrared | Compiled edge-cycle counts, burst count, presets, receiver controls, mode-switch text and cleanup; two benches in one harness, one sending each transmit preset and the other counting every pulse at three frame offsets | Optical transmission and reception between real devices: receiver response, range and ambient light |
| Flicker | Every-frame phase cadence, duty, movement, pause/step, reference stability, OAM DMA and cleanup in both emulators | Panel blending and perceived flicker |
| Slowdown | Every update's burn length, and the lag frames counted by the VBlank handler, by the gaps between wakes and by the HALT test at the VBlank vector, against a table from the cycle arithmetic: Steady from 75% to 200%, Pulse, Ramp, double speed and DMG; the lag thresholds; the readout handler's cycles with any counts, inside VBlank; each burn's cycles; presets, row limits, the frame limit and cleanup after every exit; SameBoy's two counts against the same table | The counts on a console, where the cycle arithmetic should hold but has not been checked; a host's own dropped frames, which the cartridge cannot see |
| Report | Its answers on made-up cartridges: a damaged ROM bank, ROM past the end that repeats, differs, or differs only outside the sample, 8 to 128 KiB of save memory, separate banks that hold the same bytes, blank, nearly blank, nearly equal and unsteady banks, and clocks that stand still, run, or aren't there. A log of every write that reaches the cartridge shows none above `$5FFF`, no motor bit, and save memory unchanged; the same log catches the SRAM test. SameBoy reads the same amounts | What a real cartridge answers past its ROM and its save memory, and how a flash cartridge treats the save when it loads the ROM |
| Big ROM | Every bank of both large ROMs; each address line stuck low and high; chips that hold 16 to 256 banks; swapped, blank and damaged banks; a bad byte that Numbers misses and All data finds; stop and the way out | Whether a real cartridge loads and banks a file this large |
| Printer | Every packet's order, the strip pauses and data-byte spacing as sent, other packets at full rate, the sheet strip by strip on PyBoy's printer, error, stop and no-printer readings, CPU Double sending every byte at double speed with 200 ms pauses kept, CPU speed restored, no result or version left from the last run while bytes go out, and the Init check pages: no Init before its data packet, the wait for two idle replies, 200 ms of quiet or one 00 byte 20 ms before it, replies of 14, 08, 10 and none shown as the status byte and Refused, and part failures and stop | A printer's timeouts, reset and replies, which PyBoy's printer does not model, whether a printer refuses data after a print with no Init, after a quiet reset or after a 00 byte, and whether it takes the double-speed clock |

`worn_buttons` runs every card with each of the eight buttons dead and then
stuck. Each test must open, run and give the menu back. On the Buttons page it
requires the counts to match the presses made, and that testing diagonals, holds
and taps never leaves the page. `erase_questions` fills every byte of every save
bank, moves each question that erases, sets or restores the clock to Yes, and
compares all of it afterward, as a CGB and as a DMG. It presses every pair of
buttons in the same frame, and the four that leave a test in every order, close
together and far apart, with one or two missing, and follows them with a
one-frame press of A or Start. It sends presses of one to five frames alone and
in rows, and holds a stuck or chattering button over each question. Only A or
Start alone, down for six frames and let go, may answer, and it still must with
any one button dead or stuck. The Report's question takes a tap and never
writes. `way_out` leaves every card with the D-pad alone from each page and row,
at rest and running, with taps of two frames (four in Link), and requires the
settings to be as they were. It puts each other button into the sequence at each
place, and a result between two presses; neither may leave. `what_screens_say`
reads the text a person decides by: the warnings before a save is erased or
changed, what SRAM and Burn In claim after each ending, the Clock's recovery
prompt, the settings that must survive leaving Link and Rumble, the version on
the menu and on each result, and what each release and an original Game Boy are
offered. It also requires SRAM's mode and its warning to change in the same
frame. All four run on all five releases.

`smoke`, `variants` and `graphical_ui` cover entry routes and safe initial
states. Their broad checks supplement the diagnostic-specific suites.
`boot_frames` requires the header to appear whole on its first frame after power-on.
`view_changes` requires every frame between two screens of Platform, Link,
Rumble, SRAM, Display and Flicker to show the old screen, a blank body or the
finished new one.
`live_digits` watches Report, Clock and Burn In in every release and requires
that no letter shows half old and half new as a reading changes.
`modal_regression`, `sameboy` and `rumble_return` cover dialog restoration,
consumed input and shared-memory cleanup. `modal_regression` also presses
Start a frame ahead of the rest of the chord in Link setup; the dialog must
open and Link must not start. `preset_bounce` picks Flicker's,
Infrared's and Slowdown's presets with an A press that reads released for one
frame, as a bouncing button can; no instrument may start from the held button. `lettering`, `menu_alignment`,
`menu_art`, `ui_spacing` and `ui_transitions` cover glyphs, layout, animation,
focus changes and counter formatting. `ui_transitions` also requires the cards
below the header to stay visible on every frame of a focus move, and A, B,
Select and Start to fill on the live Buttons page while each is held.

The build regenerates `assets/font.png` from `tools/lettering.py`, so `lettering`
also compares the font with a SHA-256 digest pinned in `FONT_SHA256` at the top
of `tests/lettering.py`. A damaged glyph fails there even though the sheet, the
ROM and the other suites all follow the same data. To change the font on purpose,
edit `tools/lettering.py`, rebuild, review the regenerated `assets/font.png`,
and set `FONT_SHA256` to the digest the failing assertion prints. Commit the
three files together.

`screen_text` walks the settings pages and checks that no label touches its
value, including every button name on both Buttons count pages, along with the
Buttons timing status, the Link timer, Infrared after a mode
switch, the Audio frequency unit and the Clock counters. `tools/check_build.py`
enforces the same eight-column limit on every settings label and value in the
source, including the entries of string tables indexed in the call, such as
the button names. `display_timing`, `buttons_chord`, `buttons_poll`, `burn_cadence` and
`burn_rumble` cover flicker phase lengths, the Buttons return chord, hints and
clear confirmation, how often the Buttons loop reads the pad, and Burn In timing.
`sram_burn` covers browser Up/Down order through every card, SRAM cycle passes, a stopped write,
and Burn In's SRAM watch passing and then catching a flipped bit.
The cartridge verifies SRAM with the generator it writes with, so
`sram_patterns` also compares every written byte with each pattern's definition.
`report` writes the header's save size, the checksums and the save memory of a
copy of the ROM to make each cartridge it needs, and runs its write log on the
pure-Python PyBoy in `tests/two_consoles.py`, where every write can be seen.
`report_clocks` stands in for clocks PyBoy doesn't have. `sram128` writes all
sixteen banks of the 128 KiB release, compares every byte with the pattern's
definition, carries the save file through a power cycle, and changes one byte
at the edges of the first, middle and last banks. It also requires the check to
fail on 8, 32 and 64 KiB, and to pass there with Banks set to match.
`mbc3_2m` and `mbc5_8m` reorder a large ROM's file into what a broken cartridge
would answer, and take the expected bank and line from the bank number. Their
`_all_data` suites read every byte.
`readings` covers results the instruments must not claim: a clock that never
answers, a Burn In that stopped before reading the whole ROM, a damaged SRAM
record and an SRAM check stopped in its pause. It also checks the Cart LED
interval on every step, the order of its colors past 255 steps, Display's colors
in monochrome, titles and names that must fit or follow their page, Burn In's
run time up to 1,000 hours, held buttons on number settings, and Grid's
narrowest width.
`readings_sameboy` changes the wave voice's level at several pitches and requires
wave RAM to keep its shape, because a trigger on a running wave channel corrupts
it on a monochrome Game Boy and PyBoy doesn't model that. It also requires
Platform to name both Super Game Boys, and B in the return dialog to stay in
Flicker 60 times over, since SameBoy's buttons bounce as they come up. A Super Game Boy answers a cartridge only
when its header asks for one, so the build sets that flag. `--build` points either
suite at another build folder.
`rtc` and `hardware_sameboy` reopen the clock after each run that changes it and
require exit to have restored it. `rumble_return` holds B, Select and Start in
turn ahead of the rest of the return chord. `burn_faults` runs the Output load
preset and requires Stop to turn the APU off.

`printer` runs the Printer instrument against PyBoy's printer, which prints
at once, takes data after a print and answers each packet with the status from
before it. SameBoy's own printer has no packet-error rules either. So the Init
check never sees a refusal in either: the suite puts a reply of 14, 08, 10 or
none in at the check's data packet to cover the screens and what the check does
next, and a physical printer is where the refusal shows. The
maintainer reported on 2026-10-29 that a physical Game Boy Printer on a ModRetro
Chromatic, model unknown, answered a data packet sent after a completed Print
with no Init, in a game's two-part print, with status 14 every time, and printed
both parts when an Init came before the second; a one-part print always worked.
That was the game's print, not the Init check, which has not yet run on a
printer. The firmware reading is that 200 ms of quiet or a 00 byte resets an
idle printer as an Init does, and Press Any's emulated printer takes the data
on pages 3 and 4 accordingly; no physical printer has been checked for it.
Two commercial Color games print at double speed, so a printer is expected to
take 16,384 Hz, but CPU Double has not yet run on one either.

`slowdown` checks Slowdown against a table the suite builds from the cycle
arithmetic, not from the cartridge's schedule: 28 cycles an iteration,
round(2508 x L / 100) iterations for a load of L percent, doubled at double
speed, and the overhead and interrupt cost pinned at the top of the suite. At
every update it requires the burn the table gives, and the same lag frames from
three counts: the cartridge's VBlank handler, its gaps between wakes and the
suite's own HALT test at the VBlank vector. Frames must equal updates plus lag,
Run must clear on the waking VBlank, Max and the 64-frame block must match the
HALT test, and the readout must show the counts as of the VBlank before.
Updates that end within one instruction of a VBlank read as on time to the
handler and as lag to the other two, so every case keeps at least 56 cycles
from a frame boundary and the suite stops if the pinned figures would put one
closer. Forced burns must first lag at 2,388 iterations at normal speed, 4,896
at double speed and with counts that carry through every digit, and lag twice
from 4,815. On a pure-Python PyBoy stepped one instruction at a time, the
readout handler must take 1,044 cycles at every VBlank, busy or idle, at a
block end and with counts that carry, and end inside VBlank; every Pulse
update must take the same cycles from its VBlank to its burn; and each burn
must take 28 cycles an iteration. `slowdown_sameboy` runs Steady 75% and 125%
and Pulse in SameBoy on Color and monochrome, where there are no hooks, and
compares the two cartridge counts with the table after each run. These are
emulator results; no console has run Slowdown yet.

`stack_depth` fills the WRAM between static data and the stack with `$A5`,
opens and runs every instrument in each build and model, and requires the
lowest changed byte to stay above the static RAM limit in
`tools/check_build.py`. It writes the measured depths to
`build/stack-depth.json`.

`screen_tour` walks every screen of a build in SameBoy, as one suite a release, in color and
monochrome, and judges each frame as shown. It rejects a font slot showing
anything but its glyph, a cell that blinks off and back within four frames, a
change that takes more than three frames to land, a blank body longer than
18 frames, and a header that differs from the browser's on any frame outside
the Display and Flicker full views or more than seven frames after the B press
that leaves one, and any frame where the cover window is up over a wrong
header. Punctuation slots may hold label pieces only while the browser is shown, and the blink check skips only the Audio waveform's cells while a tone
plays and Slowdown's Run digit while it runs, which reads 1 and 0 on
alternate frames at 125%. A step that cannot reach its test or opens the wrong screen stops the
tour. `--frames` keeps every other frame for review.

`raster_transitions` compares the displayed header on every frame during
navigation, diagnostic entry, settings-page changes and return, in CGB/DMG
and every release. It retains inputs, ROM identities and review frames.
`display_font` checks resident glyph bytes on every sampled preparation frame
and the restored header map after each full-screen pattern.
These checks detect a temporarily erased heading and display patterns replacing
live letters; settled screenshots alone miss those failures.

The display assertions compare actual framebuffer pixels with independent
geometric expectations. A color-count check alone cannot distinguish a
checkerboard from stripes. Audio navigation is bounded and reports a missed
input instead of waiting indefinitely.

## Harnesses and evidence

`ir_pair` runs two benches in `tests/two_consoles.py`, a pure-Python copy of
PyBoy that steps two consoles a few cycles at a time on one clock, with their
infrared ports facing each other. PyBoy's own infrared port reads as idle.
The receiver must count every pulse the sender's LED makes, read the port
at least every 56 cycles, and stop for no more than 3,000 cycles a frame
outside its redraw after a burst. That redraw must end within two frames.
`ir_cycles` requires every pulse of the compiled burst to write the LED on
and then off with reading enabled. The ON 1 width is not covered: its pulse
is shorter than the gap between reads.

`link_pair` runs two benches in Link on the same harness with a cable that
behaves as the hardware's does: the host's clock never waits, and an edge that
finds the peer unarmed is lost. Clean runs at each pairing of CPU speeds, with
the peer's frames half a frame apart and under all stress, must lose no edge
and count no error. A bit flipped in a packet's payload must count as one CRC
error and no SEQ error, a dropped edge must recover without a two-second gap, and a 40-frame
unplug must count one host dropout and packets missing at the peer.

`link_marks` runs two linked consoles in SameBoy, on Color and on monochrome,
with the host's role on each console in turn and the test switched on late on
each. On every frame it reads the markers on both drawn Game Boys from the
pixels and requires them where the count of accepted steps puts them, worked
out in the suite. A console that is alone must show none, both consoles must
pass through the same steps, and a stop must leave rings. SameBoy's linked
core gives each side a perfect cable, so faults are left to the other suites.

`link_use` covers one end waiting, wrong settings and leaving. It also compares
the live, held, stopped and failed screens of two linked consoles, before and
after ten minutes: each must look different, and holding one must not disturb
the other. It requires the
wait before the first packet to stay out of the run clock, the longest reply
and the late count, the return chord to open the dialog over a running and a
stopped test, and the host to read Stalled, not Pass, when packets flow without
agreement. It checks every frame of a Busy game run for a broken cable, and
that no interrupt returns in the middle of a tile write.

`link_order` makes the serial interrupt's change to the packet queue at each
instruction of `refill` before the packet is built, and requires the waiting
packets to stay in order. A wrong order reads as Sequence errors on a good
cable, and the cable suites reach those few cycles too rarely to depend on.

`link_times` unplugs the free-running cable three times, for 40, 170 and 90
frames, with the run clock moved on before each. The times of the longest
reply, gap, recovery and first late reply, and the count and list of replies
over 75% of the budget, must match the suite's own log of the run and the text
on the Timing page. It also requires a lone ring while no packets come, balls
again after recovery, crosses at the end that finds a changed state bit, and
rings at the other after ten seconds.

`link_stress` runs the same cable with the rate settings at both CPU speeds.
Paced, Burst, Full and Full on the fast wire must stay clean and move the
bytes in the suite's table: Paced and Burst within 1%, Full within 3%. A redraw
takes its time from the traffic, so those figures change with the page on
screen: Sustain moves 3% to 13% more than in v1.3.0, whose traffic page took
about four times as long to redraw and whose refill searched the queue. Compare runs made with one version. All
load at Burst and Full must move at least what it moved in v1.3.0, which opened
on another page. The loop's work, not the wire, limits Full, so the fast wire
moves no more bytes; the host must clock the wire at 16 cycles a bit on it
and 512 otherwise, halved at double speed. Each case must also find the Burst,
Idle and masked-lines steps it set held on each end. Custom bursts of 8 bytes
with 488 us between them must stay clean and move at least 1.2 times the
Burst preset's bytes. With 8 lines masked each frame on both ends, Burst must
stay clean. The loop's own work spaces bytes about 6 ms apart even with no
idle, so Custom All with no idle fails only once the peer masks 64 lines
(7.3 ms) and loses edges. 64 masked lines on the host must stay clean and
move fewer bytes than Full.

`link_snapshot` starts the peer 150 frames before the host. That wait must
not count as a failure, a gap or a recovery, and the first packet must clear
it. A bit then flipped in a payload byte must leave the peer a snapshot of the
rejected packet byte for byte as the cable delivered it, with a CRC that
fails over those bytes and holds once the flipped bit is restored, CRC bytes
as the CRC view reports them, the settings in use and the serial registers.
The snapshot must not change through recovery, page and view changes, or a
stop. Its cost, timed on one console stepped an instruction at a time, is
about 2000 cycles once a test and must stay under 2500.

`link_long` runs two benches under All stress with their frame counters
starting just short of the 65536-frame wrap, so ordinary intervals cross
it and must not read as gaps. It then unplugs the cable and moves each
counter forward 100000 frames in steps, as 28 minutes of silence would, more
than 65536 of them after no sync has latched. The gap, the recovery and the
host's reply wait must each count all 100000 frames, and the first failure
must survive the recovery. A build that kept these intervals in 16 bits, or
one that sampled its 32-bit clock only while packets flowed, reads about
34500, the part past the wrap.

`upstream` rebuilds and runs every vendored standalone suite. `link_combined`
uses a separate autorun build and synthetic paired byte transport.
`rumble_combined` runs the compiled motor/delay/input bytes in the timing
interpreter, substituting its supported standalone renderer at draw calls.
Neither proves physical serial timing or motor performance.

PyBoy reads the sound registers as zero unless it emulates sound, so every
suite that checks the APU is off afterwards runs with sound emulated.
`audio_backend` redirects startup to a call stub; `audio_ui`, `audio_shapes`
and `audio_sameboy` additionally exercise ordinary cartridge inputs.
`audio_dacs` reads all four DAC enables on every frame, and before every
instruction of `tone_stop`, `tone_power` and `tone_apply`, through bursts, voice
changes, frequency steps, level 0 and stop/start, since a DAC switched off and
on pops on hardware and PyBoy does not reproduce the pop. Only loading wave RAM may turn a
DAC off, and the suite requires exactly one load. `audio_shapes` requires
silent samples in each burst's gap.
`audio_responsiveness` taps Right for one frame at twelve animation phases and
requires each tap to step the frequency. It also requires the scrolling graph's
map copy to finish before line 48, where the graph starts. Frequency
measurements find the strongest spectral peak above 10 Hz before comparing it
with the requested frequency; they do not restrict the search to that frequency.
`audio_ui` checks every pulse and wave step against a list of frequencies kept in
`audio_expected`, which also holds the expected wave RAM bytes, and
`audio_backend` measures the 440 Hz step.
`cart`, `libretro`, `audio_navigation`, `audio_expected` and
`display_assertions` are helpers, not standalone test suites. `capture_review`
and `capture_flicker` generate review media and do not establish a pass by
themselves. They record each image's ROM hashes, the commit it was built from
and the emulator in `assets/media.json`.

When adding a regression, retain the prior ROM and matching symbols. Reproduce
the failure there first, then run the same inputs against the fixed build.
Fault cases should reject corrupted output as well as accept the normal result.
The suite does not substitute emulator output for physical-device evidence.
