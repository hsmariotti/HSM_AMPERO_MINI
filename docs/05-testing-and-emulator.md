# 5. Testing and the emulator

A firmware mistake can leave a pedal that will not start, so nothing in this project was
flashed on the strength of "it compiles". This document describes the verification method that
was used for v1.0, how it works, and, honestly, what it can and cannot prove.

> **The emulator and the main test suites are in [`tools/emulator/`](../tools/emulator/README.md).**
> They run the real firmware, so they need Hotone's official file, which you supply: it is not in
> this repository, and neither is anything generated from it. The README there is the practical
> guide (setup, how to run each suite, what you must never publish); this chapter explains the
> method and its limits. If you extend the tools, publish only code, never a firmware image.

## 5.1 Principles

1. **Run the real code.** The strongest evidence that a patch works is executing the patched
   `.bin` in an instruction-level emulator: the *stock* routines and ours, together.
2. **Compare with the official file.** For everything we did *not* intend to change, the result
   must be identical to Hotone's. A patch that is "mostly right" shows up here.
3. **Drive it like the pedal is driven.** Real touches on the real buttons, real footswitch
   events, the periodic routines called once per millisecond. Calling an internal function
   directly can pass a test that a user would fail (this exact mistake froze a real pedal,
   see [lessons](07-lessons-and-pitfalls.md#a-test-build-froze-the-real-pedal)).
4. **Look at the screens before anybody flashes.** The firmware draws into a framebuffer; dump it
   to a picture and look.
5. **Say what was and was not checked.** The audio, the LED electronics, the flash chip and
   the USB editor are not emulated.

## 5.2 The emulator

A Thumb-2 interpreter for the Cortex-M7 program in Python, built in layers. The pieces, each a
short file, are described by what they must do:

| Piece | What it does |
|---|---|
| **Core** | Loads the segment-0 program at `0x00000000` and the data image at `0x80000000` from a `.bin`; RAM at `0x20000000` and `0x20200000`; implements the integer Thumb-2 instructions the firmware uses (data processing, loads and stores, branches, `it` blocks, …; the first time the firmware needs one you lack, the interpreter stops and names it). `call(address, args)` sets `lr` to a sentinel address and runs until the routine returns to it |
| **VFP subset** | The single/double-precision floating-point instructions the firmware really uses |
| **Fast mode** | Memory in blocks instead of per-byte, instructions decoded once: needed because the GUI draws millions of instructions per screen |
| **Initial RAM** | The start-up code of the firmware decompresses its initial variable values (an ARM scatter-load stream) into RAM; the emulator does the same, so variables start as on a real boot |
| **Disassembler** | Wrap bytes as `.inst.n 0x…`, assemble with clang, print with `objdump` (see [docs/03](03-reverse-engineering-notes.md)). Used constantly while reading code and writing hooks |
| **Hooks on addresses** | A table `stubs[address] = python_function` replaces any stock routine at its entry: the audio-processor transfer, the flash writer, the loader of IR/clone files, the routine that switches a block (when a test wants it out of the way), the firmware's own `_assert_` (so a failed assertion becomes a recorded event instead of a hang) |
| **GUI** | Call the GUI initialisation (`GUI_Init`, `0x109D4`), set the factory settings and the theme, create the home screen, and let emWin draw into the framebuffer at `0x81D00000`. A converter writes the RGB framebuffer to PNG (ImageMagick) |
| **Pedal model** | A Python object that boots the `.bin`, keeps a preset, advances time (the 1 ms ticks of the timer interrupt, so the LED scan and our pulse run), turns "touch at x,y" into the firmware's real touch events, "press FS1" into the real key message, records LED pin writes and audio-processor sends, and simulates flash writes into a byte array |

Design notes that cost time:

* **The stack must be the real size** (about 19 KB at `0x20004C00` downwards) and a run has an
  instruction budget (tens of millions): exceeding it is how a freeze or an endless loop shows
  up as a failure.
* **The periodic routine of the current screen must run every millisecond of simulated time**,
  as on the pedal. Skipping it hides ordering bugs.
* **Touches must go through the stock touch dispatcher**, which sends the messages to windows
  in the real order, including the extra messages a window gets while it is being deleted.
* **Interrupt-driven code** (the LED scan) is run by calling the scan routine once per simulated
  millisecond after advancing the system time.

## 5.3 The test suites (what each one checked in v1.0)

All run the final `.bin` and exit non-zero on a failure. Run them **one at a time**: they share
temporary files. The script names, how to run them and the v1.0 results are in the
[tools README](../tools/emulator/README.md#the-suites).

Two differences between the private set used for the v1.0 release and the one published here:
the structure suite has 76 checks instead of 80, because the check for third-party code (below)
needs another community mod's file, and one expected value of the home-screen fields suite (the
width of the preset box, which now stops before the `+ SCENE` button) was brought up to date.

| Suite | Checks |
|---|---|
| **Structure** | Package length and checksum; segment sizes and offsets; the bytes that differ from the official file are in the expected regions only; every hook is a long jump into our code; **no third-party code** (private set only): several thousand characteristic byte sequences of another community mod's firmware are searched for in our build, and none may be found |
| **LEDs** | The real LED routine against the official one; CTRL 2/3 states outside the EQ memory and cleared on every preset load; the LED output of the pulse options checked millisecond by millisecond from the pin writes |
| **Features** (≈ 20,000 checks) | LATCH mode, global tap tempo, the global EQ screens and their limits, the EXP/FS pages and the options word, the About screen, all compared with the official V2.2 where behaviour should not change |
| **Theme** | Colour table and every repainted picture swapped to HSM and back **byte-exact**; the keyboard keys; other themes identical to the official file |
| **Home-screen fields** | The lower fields in the HSM theme; the other themes untouched |
| **Scenes** | Buttons and gestures; footswitches; per-scene values; the menu (name, colour, copy, clear); save and reload against a simulated flash; LEDs and interface colour; presets without scenes unchanged |
| **Pedals** (≈ 430 checks) | SCENE SWITCH, SCENE TAP and FS2 HOLD through **real touches** on GLOBAL › EXP/FS page 2, and what each footswitch does with and without scenes, in each jack mode |
| **Navigation** | Real touches on CTRL/EXP, DRUM, GLOBAL and EDIT and back, with and without scenes, with the real stack size and the per-millisecond periodic routine; editing a scene and saving from the screen. This is the test that reproduces the freeze |
| **BPM button** | Touches on the BPM text through the stock dispatcher → exactly one tap-tempo call per touch |
| **Real block switch** (private set only) | Scene changes using Hotone's own block-on/off routine instead of a stand-in |
| **Screens** (`screens.py`) | Every picture in `images/screens/` is redrawn from the final `.bin`, with demonstration presets (names such as MS800 and HSM CLEAN); the pictures are reproducible pixel for pixel (the PNG files can differ in their metadata) |

The pictures are renders of the firmware's own drawing code; they are labelled as such everywhere.

## 5.4 What the emulator cannot prove

* **Audio.** There is no audio processor: its replies are simulated, so tone, volume, clicks or
  a crash *inside the audio processor* are not seen. A scene change calls `block_switch` and
  `set_param`; that these are enough *sonically* was confirmed only on hardware.
* **The LED electronics.** The pulse is a software PWM at 1 kHz; whether it is visible, uniform or
  flickers depends on the real LED and the real scan timing. STATIC and BLINK avoid PWM.
* **Flash behaviour.** Writes are simulated into an array: erase timing, endurance and a power
  loss during a write are not.
* **The USB editor.** The editor protocol is not exercised.
* **Timing under load,** real touch noise, and anything that depends on silicon.

So every hardware-visible claim needs a person with a pedal.

## 5.5 What has been confirmed on a real pedal

* The **author flashed the previous final v1.0** (`9dcb6072…`) on an Ampero Mini and approved it,
  scenes included. The current build (`e9151fff…`) only adds **TAP LED**; the author approved
  its release, but TAP LED has been checked in the emulator only.
* An earlier build flashed on the author's pedal had its HSM theme approved on the real screen,
  and one test build **froze** the pedal; that was fixed and the navigation test was added.
* **Still waiting for specific confirmation on hardware:** LATCH mode and SCENE SWITCH with a
  real external footswitch, the global tap tempo, and the global EQ. Reports are welcome
  ([CONTRIBUTING.md](../CONTRIBUTING.md)).

## 5.6 Procedure before any build goes to a pedal

1. Run the suites above (or your own equivalent) on the exact `.bin` that will be flashed.
2. Redraw the screens and **look at them**; compare names and layout with what you expect.
3. Check the SHA-256 of the output against the documents.
4. Tell the tester precisely what was verified and how, and what was not.
5. The tester **exports their presets**, sets the global EQ to **OFF**, keeps Hotone's official
   firmware at hand, flashes (hold FS1 while connecting power, then USB, then Ampero Editor ›
   Update; this erases user presets), power cycles and tries the new features, with the amp at
   a low volume.
6. If something is wrong, flash the official file again and report what happened.

## 5.7 Porting or rebuilding the harness: a suggested order

You do not have to write the emulator again: it is in `tools/emulator/`. The order below is why
its pieces exist, and the way to extend it, or to port it to a different firmware version.

1. Parse the package (docs/02) and map the segments into a flat memory. Run the first simple
   routines (a string length, a checksum) to validate the interpreter.
2. Add instructions as the firmware demands them (an "undefined instruction" error names the
   next one). Run the start-up code up to the point where RAM is initialised; add the
   scatter-load decompressor.
3. Boot the GUI and dump the framebuffer. When you can see the home screen, you can see
   everything.
4. Build the pedal model: time, touches, footswitches, LED pin recorder, audio and flash stand-ins.
5. Write the structure suite first (it needs no GUI) and the LED suite (it needs the timer
   scan), then features.
6. Add a regression screen set. Keep it deterministic.
