# Emulator and test suites

A small instruction-level emulator for the Hotone Ampero Mini's Cortex-M7 firmware, and the
test suites that were used to verify every HSM STUDIO release **without a pedal**. They run
the real firmware code (Hotone's routines and ours, together), drive it like the pedal is
driven (real touches, footswitch events, the 1 ms periodic routines) and compare the result
with Hotone's official V2.2.

> **Hotone's firmware is not in this repository and never will be.** Everything here is
> our own code. You supply Hotone's official V2.2 yourself (see "Getting started"). The
> emulator reads it from your disk, builds HSM STUDIO from it with `firmware/build.py`, and
> runs both. Nothing it writes may be published: see "What you must not publish".

The background and the method are in [docs/05](../../docs/05-testing-and-emulator.md); this
file is the practical part. Comments and messages are in English. Tested on macOS only
(Python 3.14, Apple's clang and objdump); see "Requirements" for other systems.

## Getting started

1. Download Hotone's official **Ampero Mini firmware V2.2** package from Hotone (the `.zip`
   or the `.bin` inside it). It must be byte-for-byte the official file: the SHA-256 of the
   `.bin` is `2928e3ca297cce1759944418cb91ce73a936a6b35032219086b652c3708c6f7c`, and
   everything here checks it.
2. Tell the tools where it is, either with an environment variable

   ```bash
   export AMPERO_OFFICIAL="/path/to/Ampero Mini_firmware_V2.2.zip"   # or the .bin
   ```

   or by copying the file into `tools/emulator/official/` (that folder is git-ignored).
3. Run any suite, from this folder:

   ```bash
   cd tools/emulator
   python3 -B test_structure.py
   ```

The first run builds `firmware/HSM_AMPERO_MINI_v1.0.bin` with `firmware/build.py` (also
git-ignored). If you changed the sources, run `python3 firmware/assemble.py` first, then
delete the old `.bin` so that it is rebuilt.

## Requirements

* Python 3 (standard library only).
* `clang` with Thumb-2 support, and an `objdump` that understands Thumb-2 (LLVM's). On macOS the
  Xcode command line tools provide both. On other systems set `CLANG` and `OBJDUMP` to your
  LLVM tools (for example `OBJDUMP=llvm-objdump`). Untested outside macOS.
* ImageMagick (`magick`): only for the optional pictures (`screens.py`, and the preview parts of
  `test_theme.py` and `test_fields.py`). The suites do not need it.

## The suites

Run them **one at a time** (they share temporary disassembler files named after the process
id, so parallel runs from separate copies work too, but they slow each other down). Every suite
exits non-zero on a failure. The last column is the result on the released v1.0, built from the
official V2.2 (SHA-256 `e9151fff…97e3`).
The structure, LED, fields and features suites take seconds; the theme suite about a minute and a
half; the scene, pedal and navigation suites several minutes each (the navigation suite took about
14 minutes while five suites were running at once).

| Script | What it checks | v1.0 result |
|---|---|---|
| `test_structure.py` | Package length and checksum, segments, every changed byte is in the expected regions, every hook is a long jump into our code, About text and USB version | 76 checks, 0 failures |
| `test_leds.py` | The real LED routine against the official one; CTRL 2/3 states outside the EQ memory and cleared at every preset load | 178 checks, 0 failures |
| `test_features.py` | LATCH mode, global tap tempo, global EQ screens and limits, EXP/FS pages and the options word, the About screen, compared with the official V2.2 | 20,182 checks, 0 failures |
| `test_theme.py` | The HSM colour table and every repainted picture, byte-exact, there and back; the keyboard keys | ALL OK |
| `test_fields.py` | The lower fields of the home screen in the HSM theme; the other themes untouched | ALL OK |
| `test_scenes.py` | Scenes: buttons, footswitches, values per scene, the scene menu, save and reload against a simulated flash, LEDs, interface colour | 99 checks, 0 failures |
| `test_navigation.py` | Real touches on CTRL/EXP, DRUM, GLOBAL, EDIT and back, with the real stack size; editing a scene and saving. The test that reproduces the freeze described in the lessons | 45 ok, 0 failed |
| `test_bpm.py` | The BPM text as a tap-tempo button | 27 checks, 0 failures |
| `test_pedals.py` | SCENE SWITCH, SCENE TAP, FS2 HOLD, LED colours, ACTIVE LED and TAP LED through real touches on GLOBAL > EXP/FS, and what each footswitch does | 546 checks, 0 failures |

Optional pictures: `python3 -B screens.py` redraws the interface screens and the scene screens
from the built firmware (about 15 minutes, needs ImageMagick). They are renders of the
firmware's own drawing code, **not photographs of a pedal**; say so wherever you use one.

## How it works

| File | Role |
|---|---|
| `config.py` | Finds Hotone's file, verifies it, builds HSM STUDIO from it. Every other script imports it |
| `emu3.py` | The Thumb-2 interpreter. It takes instruction text from clang + objdump (`lib.py`) and executes it: registers, flags, IT blocks, memory in two regions plus stubs |
| `vfp.py` | The subset of VFP (single and double floats) that the firmware uses |
| `fast.py` | A faster variant: memory in blocks, instructions decoded once. The GUI and the pedal model use it |
| `lib.py` | Cuts a firmware image into program ROM and SDRAM, and disassembles ranges of it |
| `dtcm.py` | Unpacks the initial RAM values (the ARM scatter-load stream) the way the start-up code does |
| `scr.py`, `boot.py`, `demo.py` | Boot the firmware's GUI into an emulated 800x480 framebuffer, load factory settings and the theme, put a demonstration preset in memory, draw screens |
| `pedal.py` | The simulated pedal of the scene suites: touches, footswitches, time, flash, a recorder instead of the audio processor |
| `screens.py` | Draws the screens listed above |

Stubs are how the model replaces what has no meaning on a computer: the audio processor's
replies, the flash chip, delays, the pixel-painting routines when only text matters. A test
that calls an internal routine directly can pass where a user would fail; prefer driving the
real touch and footswitch paths (see `test_navigation.py`).

## Adding a test

1. Start from the suite closest to what you changed and copy its `check` helper.
2. Drive the firmware the way the pedal does; compare with the official firmware wherever
   behaviour must not change.
3. Run the whole set after any change to `emu3.py`, `fast.py` or `pedal.py`: a new emulator
   instruction can change old results.
4. State in your change what the test proves and what it does not. **An emulator pass is not
   proof for audio, real LEDs, flash writes or the USB editor.**

## What you must not publish

Anything that contains or is derived from Hotone's files:

* the official `.bin` or `.zip`, or `tools/emulator/work/official_V2.2.bin` (a copy that the
  tools write there);
* the built `HSM_AMPERO_MINI_v*.bin` (it contains Hotone's code);
* images of Hotone's interface artwork written to `tools/emulator/work/` (the theme contact sheet,
  the screens), memory dumps, disassembly listings of the stock firmware.

`work/`, `official/`, `*.bin` and `*.zip` are already in `.gitignore`. Check the file list
before every commit.
