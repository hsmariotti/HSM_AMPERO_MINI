# History of HSM STUDIO

Everything that was done to reach v1.0 (December 2026), including what was tried
and left out. It all grew out of one question: what else can this pedal do?

## 1. Research

* Studied the source that Hotone published for the Ampero Mini and the layout of the
  V2.2 update file: a package with a checksum and four segments, the first one
  holding the main processor's program and data.
* Disassembled the relevant parts of the main program.
* Wrote a small emulator that runs the firmware's own routines on a computer, with
  screen, hardware and audio processor replaced by recorders, so that every change
  could be checked before touching a pedal.

## 2. Private builds

The first builds, for the author's own pedal, were made on top of another community
mod for the Ampero Mini. **Nothing from that mod is part of this release:** none of
its code is in this repository or in the firmware it produces, and its features are
not described here as ours. What was developed on those builds:

* an HSM Studio boot animation drawn from the studio logo, with the firmware
  version in the corner, and the name `HSM STUDIO v1.0` on the About screen;
* new footswitch LED colours;
* a fix for CTRL 2 and CTRL 3, whose on/off states lived in the same memory as the
  global EQ;
* **LATCH mode** (first called AMP mode) on the EXP/FS jack for a latching amp
  footswitch;
* an optional **global tap tempo**;
* **global EQ** screens;
* the **HSM** screen theme, built from the colours of the boot animation, and a
  later restyle of the lower fields of the home screen, because white text on the
  bright yellow was hard to read;
* some adjustments to features of that other mod.

The first of these builds was flashed and worked; a later one was flashed and the
HSM theme approved on the real screen. Several of the newer functions still had no
hardware confirmation.

## 3. Tried and dropped

* **All ten Sound Clone slots in the AMP block.** It was built into the firmware,
  but Ampero Editor makes its model lists from its own files and, from reading the
  program, version 1.6.0 closes while synchronising a preset that uses a model it
  does not list. Keeping the change would have required a modified editor on every
  computer, so Hotone's arrangement was restored. *If you mod this firmware, keep in
  mind: do not move or add model IDs the stock editor does not know.*
* **Putting every effect in FX1, FX2 and FX3:** not a simple change.
* **More IR slots in the CAB block:** the stock editor offers only ten on the Mini.
* **Sending model lists from the pedal to the editor:** the editor only reads its
  own files.
* A custom editor for macOS and Linux, and a Linux setup for the official editor,
  were looked into and set aside. Neither is part of this project.

## 4. First public beta

For publication, HSM STUDIO was **rebuilt directly on Hotone's official V2.2**, so
that anyone can reproduce it from Hotone's own download:

* our functions were ported to the official program and hooked at Hotone's own code;
* the program area, which has no free space, is extended by 128 bytes to hold long
  jumps, and the room for the new code comes from replacing Hotone's boot animation
  with a much smaller one;
* the LED routine, preset loading and GLOBAL screens were re-examined on the
  official code;
* the result was checked in the emulator against the official firmware, with more
  than 20,000 automated checks;
* an offline web patcher and a Python build script were written, so that no
  firmware file has to be distributed.

This beta was published without having been flashed on a real pedal.

## 5. Last adjustments before the public beta

* the three quick access parameters of the home screen lost their boxes: only the
  value bar keeps a background and a border;
* the emulator learned to run the pedal's whole graphics library, so the screens in
  this repository are drawn by the firmware itself;
* on the author's private build (not part of this release), each scene got the
  colour of its footswitch LED and the interface follows the current scene.

SHA-256 of that beta's `HSM_AMPERO_MINI_v1.0.bin`:
`b5850f855a1e675618449383becdefdbff4d0cb7bab8fb06d1d463f9f0552f73`

An earlier upload of the beta produced `47189302…`; it differs only in the boxes
around the quick access parameters.

## 6. Downloads paused

* HSM STUDIO will always come with scenes, so the earlier beta without them was
  withdrawn;
* downloads stayed paused while the project's own scene system was written.

## 7. Our own scenes

* The scenes were written from scratch on Hotone's official V2.2, from the behaviour
  wanted on stage. No code from any other mod is used.
* Each scene got its own parameter values, a menu to name, colour, copy and clear
  it, the footswitches, the LEDs and the colour of the whole interface.
* One test build **froze the real pedal** when leaving the home screen: our code
  kept using the window after it had been deleted. Power cycling recovered the
  pedal. The error was fixed, and the emulator now changes screens by touching the
  buttons, as a player does, which reproduces that failure.
* After a few rounds on the names and on what the screen shows on each scene, the
  author flashed a build and approved it as the first **v1.0**.

SHA-256 of `HSM_AMPERO_MINI_v1.0.bin`:
`9b4f0a339cffbb0116c23ebdf10ebaac4b422f240fc243c3614516d0038eba9b`

## 8. Final v1.0

A last round before closing v1.0, after the author tried that build:

* the **BPM** text of the home screen became a button, so the tempo can be tapped
  with a finger as well as with the footswitch;
* the preset number is no longer written in presets with scenes, so the preset and
  scene names are bigger;
* the scene names were reworked to 14 names of up to five letters: CLEAN, DRIVE,
  DIST, BGMFF, FUZZ, 8FUZZ, SOLO, 8CTVE, CHRUS, PHASR, FLNGR, TREML, DELAY, RVERB;
* AMP mode was renamed **LATCH**;
* the boot animation was redrawn from a new logo file (`hsm_logo_800x480.svg`), and
  is smaller (about 14 KB). The emulator ran Hotone's own animation player on it and
  all 33 frames came out as expected.

The author flashed this build and approved it as the final **v1.0**. It replaces
the build above, which is no longer the one this repository makes.

SHA-256 of `HSM_AMPERO_MINI_v1.0.bin`:
`27858253758d5c9f205848be00b6498581d46718965dd01607816f6b47fb4536`

## 9. The last round of v1.0

Before closing v1.0 for good, the author asked for more control over the footswitches
and their LEDs. All of it sits in **GLOBAL › EXP/FS**, which grew to four pages:

* **SCENE SWITCH**, to reach scenes 1 to 4 straight from the footswitches, with a
  **SCENE TAP** choice (scene 3 or 4) for the external pedal in SINGLE FS and LATCH;
* **FS2 HOLD**: what a click on FS2 does in the layer that holding it opens (TAP TEMPO, CTRL 1,
  CTRL 2 or CTRL 3). A CTRL 4 was planned and dropped, because Ampero Editor does not
  know it;
* the scene LEDs: FS1 and FS2 show BASE and scene 2 and the active one pulses at the tap
  tempo; on scenes 3 and 4 they stay in the colours of scenes 1 and 2;
* **FS1 LED**, **FS2 LED** and **GLOBAL LED**: the colours of the LEDs outside the scenes;
* **ACTIVE LED**: PULSE 1, PULSE 2, STATIC or BLINK. The first version of this option
  was a list of intensities from 20 to BLINK; the author kept changing the values
  and the final list has four.

The LEDs of the pedal are only on or off, so the pulse is made in software with a very
fast on/off, hooked at the start of the LED scan. The emulator, taught the extra
instructions this needed, checks the LED output millisecond by millisecond.

The author tried this build and approved it as the final **v1.0**. It replaces the
build above, which is no longer the one this repository makes.

SHA-256 of `HSM_AMPERO_MINI_v1.0.bin`:
`9dcb6072c5c13637ae92a5f57177fcc740e1f70b22548afbb49932cbb3f686e2`

## 10. TAP LED

After the last round the author asked for one more option: to choose how the **tap tempo
light** looks, with the same four looks as ACTIVE LED. It became a second row on page 4 of
GLOBAL › EXP/FS, **TAP LED**: PULSE 1, PULSE 2, STATIC or BLINK, with BLINK, Hotone's own
flash, as the default so that nothing changes until the author picks another one.

The stock LED driver had no use for it, but it ignores every state above 2, so the tap tempo
light got a state of its own (4) next to the "active" one (3), drawn by the same software pulse.
The options word had no free bits, so TAP LED has a word of its own in the same unused part of
the settings. The emulator checks it millisecond by millisecond, as it does for ACTIVE LED.

The author asked to release it as v1.0 (the name did not change; the hash did). It replaces
the build above, which is no longer the one this repository makes.

SHA-256 of `HSM_AMPERO_MINI_v1.0.bin`:
`e9151fff5d83114e4ee8d9a737b56c2767afbe2aff06e18fb2cb5f8e7dce97e3`
