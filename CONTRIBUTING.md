# Contributing to HSM STUDIO

Thank you for wanting to help. This project changes the firmware of a real pedal, so
the rules are stricter than usual: a mistake can leave someone's pedal unable to
start. Please read this page and [AGENTS.md](AGENTS.md) (the rules there apply to
people too) before you open an issue or a pull request.

## What kind of help is useful

* **Hardware reports.** The author's pedal runs v1.0 and the scenes were approved on
  it, but some features still wait for specific confirmation on hardware: LATCH mode
  and SCENE SWITCH with a real external footswitch, the global tap tempo and the
  global EQ ([testing status](docs/05-testing-and-emulator.md#55-what-has-been-confirmed-on-a-real-pedal)).
  If you try them, tell us what you did and what happened, including when it works.
* **Bugs**, with the exact steps, the firmware version (GLOBAL › About) and, if you
  built it yourself, the SHA-256 of your `.bin`.
* **Ideas and features.** Open an issue first; see [the roadmap](docs/09-roadmap-and-open-questions.md)
  for what is already planned, dropped or known to be impossible.
* **Documentation**, translations and clearer explanations.
* **Code**: new patches, fixes, better tools.

## What we will not accept

* Any firmware file of Hotone's, or any build of it (see rule 1 of [AGENTS.md](AGENTS.md)).
* Code, data or bytes taken from another community mod.
* Patches that do not check the original bytes they overwrite.
* Changes that move, add or renumber effect model IDs (the stock Ampero Editor
  closes when it meets an ID it does not know).
* Anything that makes the project commercial, or that adds tracking or network code.
* Screenshots from the emulator presented as photos of a pedal.
* Anything the emulator wrote under `tools/emulator/work/` (it holds a copy of Hotone's file
  and pictures of their interface), or any other file derived from Hotone's firmware.

## Setting up

You need only Python 3 and Hotone's official V2.2 firmware, which you download yourself
from Hotone. To change the C or assembly you also need a `clang` that can target ARM
(the one that ships with Xcode on macOS works; on Linux install `clang`. No linker is
needed: `assemble.py` links the code itself).

```bash
python3 firmware/build.py "Ampero Mini_firmware_V2.2.zip"     # or the .bin inside it
shasum -a 256 firmware/HSM_AMPERO_MINI_v1.0.bin
# e9151fff5d83114e4ee8d9a737b56c2767afbe2aff06e18fb2cb5f8e7dce97e3  <- unchanged sources
```

If the hash differs on unchanged sources, stop: your input is not the official V2.2, or
your Python differs in some way that matters. Say so in an issue.

## Making a change

1. Read [docs/01-architecture.md](docs/01-architecture.md) and the part of
   [docs/04-features-and-design.md](docs/04-features-and-design.md) about the area you touch.
2. Make the change **small and reasoned**. Prefer reusing the stock routines (their
   addresses are in [docs/03-reverse-engineering-notes.md](docs/03-reverse-engineering-notes.md))
   over rewriting behaviour.
3. Run `python3 firmware/assemble.py` (after C/assembly changes) and then
   `python3 firmware/build.py …`. `-Werror` is on: warnings are errors.
4. **Test.** Run the suites in [`tools/emulator/`](tools/emulator/README.md) (they read Hotone's
   official file from your disk) and say in the pull request exactly what you verified and how:
   * in the emulator or another harness (what it compared with the official file),
   * on a real pedal (which version, which steps, what you saw),
   * or "not tested". "Not tested" is an acceptable answer; a vague "works" is not.
5. Update the documents that describe the behaviour: `README.md` (what users see),
   `CHANGES.md` (every change against V2.2), `TECHNICAL.md` (addresses and storage),
   and `docs/` when the design changes. If the output changed, update the SHA-256 values.
6. Do **not** commit the generated `.bin`. `hsm_bin.py` and `patcher.html` are generated
   files that *are* committed: regenerate them, do not edit them.

### Code style

* C: C11, freestanding, `-Os`, no standard library, no floating point. The code is
  linked at a fixed address (`BASE` in `assemble.py`, 0x80093000) and the whole program
  must fit before `LIMIT` (0x80099000), where the theme tables start; `assemble.py`
  stops if it does not.
* Every address of the stock firmware is a named `#define` (`FW(type, address)` for
  functions, which also sets the Thumb bit) with a comment saying what it is.
* Comments explain *why* (what the stock code does, what is shared with what), not
  *what* the next line does.
* Assembly in `hsm.s` is kept to the minimum: a hook redoes the instructions it
  overwrote, calls a C function, and jumps back with `jump 0xADDRESS`.
* Python: standard library only, readable first. `build.py` must stay runnable on a
  clean Windows, macOS or Linux machine with Python 3.

### Commit and pull request messages

Short, plain, imperative English: what changed and why in the first line, detail below
if needed. Do not put personal data in them.

## Reporting a problem you found in the firmware itself

If you find a bug in Hotone's own firmware, report it to Hotone through their
repository. Do not fix it silently here unless the fix is part of a feature of ours; if
it is, say so in [CHANGES.md](CHANGES.md).

## Safety reminder for testers

Flashing erases user presets. Export your presets first, set the global EQ to OFF before
going back to another firmware, flash only files you built yourself from Hotone's
official download, and keep Hotone's official firmware at hand. Flashing is at your own
risk ([NOTICE.md](NOTICE.md)).
