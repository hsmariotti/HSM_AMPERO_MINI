# 8. Timeline: from the first question to v1.0

The project in the order it happened, with *how* each step was done and where to look in the
sources. [HISTORY.md](../HISTORY.md) is the shorter narrative with the hashes of every build;
this document adds the method. Dates are December 2026.

---

## Step 1. The question

*What else can this pedal do?* The Ampero Mini is a small, good pedal with a fixed feature set.
Hotone had published its source under a non-commercial licence and ships firmware updates that
the pedal flashes from a file, so a modification looked possible. The first goal was personal:
scenes (several sounds inside a preset, switched from the footswitches), better LEDs, a screen
theme and a few conveniences.

## Step 2. Understanding the update file

**What:** open Hotone's V2.2 `.bin` and learn the format. **How:** examine the file as bytes
(with Hotone's published source for orientation) and work out the structure: a header with the
file length and an 8-bit checksum, four `(offset, size)` pairs, and in segment 0 a program that
runs from address 0 followed by a data image copied to SDRAM. **Result:** [docs/02 § 2.1](02-build-system.md#21-the-update-file).

## Step 3. A way to look inside: disassembly and an emulator

**What:** read the program without a debugger on the pedal. **How:** a disassembly script
(clang + objdump over the raw bytes) to read routines; then an emulator, in layers: an interpreter
for the Thumb-2 integer instructions, a floating-point subset, a faster execution mode, a
decompressor for the initial RAM image, and finally enough of the hardware (as recorders) to run
the firmware's own graphics library into an emulated framebuffer. The emulator grew with every
need and became the test bench for everything below ([docs/05](05-testing-and-emulator.md)).
**Result:** the ability to run any routine with chosen inputs, watch every memory write and see
the screens.

## Step 4. Private builds (the author's own pedal)

The first builds, for the author's own pedal, were made on top of another community mod for the
Ampero Mini; **nothing from that mod is part of this release** (see HISTORY § 2). What was
developed in those builds and later redone on the official file:

1. **A new boot animation** from the studio logo (a GIF the firmware's own player draws), and
   the name `HSM STUDIO v1.0` on the About screen (the string table has nine language pointers
   per id; all pointed at one new string).
2. **LED colours.** The LED scan and the routines that choose colours were studied (Hotone's
   source and the emulator) until it was clear that each LED is three on/off channels behind a
   shift register ([docs/03 § 3.7](03-reverse-engineering-notes.md#37-the-led-driver)).
3. **CTRL 2 / CTRL 3 states moved out of the EQ memory**, once it was understood that they
   overlap the global EQ's low gain and mid frequency.
4. **LATCH mode** (first called AMP mode): the author's amp footswitch is a latching one that
   gives "pressed" on closing and "released" on opening, so the stock filter made it act every
   second click. The external-switch scan was hooked to count both edges, with a bounce guard.
5. **Global tap tempo:** the callers of the routine that sets the tap tempo were found by
   searching the ROM for calls, and the return address of the caller is used to decide whether the
   request is a default, a preset load or a user tap.
6. **Global EQ screens:** the EQ was already processed but had no screen; rows, ranges and
   formatting were written from the stock getters and setters.
7. **The HSM theme:** an eighth colour row, repainting of the dark pictures in memory with
   reversible colour swaps, keyboard keys and the lower fields of the home screen (white text on
   bright yellow was hard to read, so the field was restyled).

The first of these builds was flashed and worked; a later one was flashed and the HSM theme
approved on the real screen.

## Step 5. Two dangers found by analysis

* **The editor closes on unknown model IDs.** A plan to put ten Sound Clone slots in the AMP block
  was reviewed independently; reading the editor's disassembly showed it would close when the
  current preset used a model it does not list. The change was dropped before it reached any
  other machine ([lessons](07-lessons-and-pitfalls.md#the-editor-closes-on-unknown-model-ids)).
* **The global EQ hazard.** With the EQ screens, a mistake could switch on an EQ with invalid
  values, and firmware without the screens cannot switch it off. The screens validate every value
  and the documents tell users to set the EQ to OFF before any rollback.

## Step 6. Rebuilding on the official file (Dec 4–5)

**Why:** to publish, anyone must be able to reproduce the result from Hotone's own download.
**How:**

1. Every function was ported to the official V2.2 and its hook found again at Hotone's own code,
   with the original bytes recorded for the guard.
2. The program area has no free space, so it was extended by 128 bytes (later 192) for 8-byte
   long jumps.
3. Room for the code came from replacing Hotone's 608,828-byte boot animation with ours.
4. The LED routine, the preset loader and the GLOBAL screens were re-examined on the official
   code.
5. A Python builder (`build.py`) and a standalone offline page (`patcher.html`) were written, so
   that no firmware file ever has to be distributed.
6. The result was compared with the official firmware in the emulator with more than 20,000
   automated checks.

**Result:** the **first public beta**, which had not been flashed on a real pedal and was published
with that warning. It had no scenes.

## Step 7. Scenes become a requirement (Dec 5)

The author's rule: **HSM STUDIO always comes with scenes, and is always built from the official
file.** The beta was withdrawn and downloads were paused while a scene system was written from
scratch for the official firmware, from the behaviour wanted on stage.

**Design decisions** ([docs/04](04-features-and-design.md#scenes)):

* BASE plus three scenes; blocks on/off and parameter values per scene; models per preset;
* BASE is the preset; other scenes store only differences;
* the record travels inside the preset (the unused drum/looper/tuner parameter rows), the values
  in a flash sector the stock firmware does not use;
* the home screen: preset name bar plus **+ SCENE**; with scenes, four buttons; hold for the menu;
* LEDs and the whole interface follow the scene's colour.

**Iterations on the pedal** (each with emulator checks first, and screens shown to the tester before
any flash):

1. test build 1: scenes with blocks on/off and the first home screen;
2. test build 2 added parameter values per scene, the hold menu, 14 names and 7 colours, and
   **froze the pedal** leaving the home screen: the window-handle bug
   ([lessons](07-lessons-and-pitfalls.md#a-test-build-froze-the-real-pedal)); the navigation test
   by real touches was created, which fails on build 2;
3. test build 3 fixed it; test build 4 refined the text of the home screen ("MS8 / SOLO"), the
   names (a SOLO name, tapping a marked name again removes it) and the colours; the tester approved
   it as the **first v1.0** (`9b4f0a33…`), released the same day.

## Step 8. The final round of v1.0 (Dec 6)

After flashing the first v1.0, the author asked for a last round:

* the **BPM** text became a tap-tempo button (its widget swallows touches, so its callback is
  replaced);
* the preset number was removed from the scene screen (bigger names);
* 14 scene names of up to five letters;
* AMP mode renamed **LATCH**;
* the boot animation redrawn from a new logo file (smaller, 33 frames, verified in the firmware's
  own animation player).

Flashed and approved: final v1.0 `27858253…`, released.

## Step 9. The last round: footswitches and LEDs (Dec 6, late)

The author asked for more control of the footswitches and LEDs, all in GLOBAL › EXP/FS (which
grew from one page to four): **SCENE SWITCH** (all scenes straight from the footswitches, with
**SCENE TAP** for the external pedal), **FS2 HOLD**, **FS1 LED / FS2 LED / GLOBAL LED** colours and
**ACTIVE LED** (PULSE 1, PULSE 2, STATIC, BLINK). A CTRL 4 option was planned and dropped because
Ampero Editor does not know it. The pulse needed a new technique, because the LEDs are only on or
off: a software PWM (sigma-delta) hooked at the start of the LED scan
([docs/04](04-features-and-design.md#led-pulse-active-led)); the emulator was taught the extra
instructions this needed. The tester changed the pulse depths four times; the final set is
PULSE 1 (100 → 20 %), PULSE 2 (100 → 40 %), STATIC, BLINK.

Flashed and approved as the **final v1.0**: `9dcb6072c5c13637ae92a5f57177fcc740e1f70b22548afbb49932cbb3f686e2`
(GitHub commit `499f355`).

## Step 10. Release and documentation (Dec 6–7)

* The public builder reproduces `9dcb6072…` byte for byte; `patcher.html` was tested with Hotone's
  `.zip` and with the `.bin`; the repository's 49 public files were verified against the commit
  ([release process](06-release-process.md)).
* This documentation set was added so that anyone can continue the work.

## Step 11. TAP LED (Dec 11)

The author asked to choose how the tap tempo light looks: PULSE 1, PULSE 2, STATIC or BLINK, as
for ACTIVE LED. It became the second row of page 4 of GLOBAL › EXP/FS. The tap tempo light got
its own LED state (4) next to the "active" one, the options word got a companion word because
it had no free bit, and the default, BLINK, is Hotone's own flash so nothing changes by
default ([docs/04](04-features-and-design.md#led-pulse-active-led)). The pedal suite grew from
434 to 546 checks. Released under the same version name: `e9151fff5d83114e4ee8d9a737b56c2767afbe2aff06e18fb2cb5f8e7dce97e3`.

## Builds, in order

| SHA-256 (start) | What | State |
|---|---|---|
| `b5850f85…` (earlier upload `47189302…`) | first public beta, no scenes | never flashed; withdrawn |
| `9b4f0a33…` | first v1.0, own scenes | released, superseded |
| `27858253…` | final round: BPM button, names, LATCH, new animation | released, superseded |
| `9dcb6072…` | final v1.0: SCENE SWITCH, SCENE TAP, FS2 HOLD, LED options | released, superseded |
| **`e9151fff…`** | **final v1.0 + TAP LED** | **current** |
