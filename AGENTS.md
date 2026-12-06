# Guide for AI agents (and anyone in a hurry)

Read this file first. It is the short version of everything in [`docs/`](docs/README.md).
If you are about to change something, read the document named in the table at the end
before you do.

## What this repository is

**HSM STUDIO** is an unofficial, free, non-commercial custom firmware for the **Hotone
Ampero Mini** guitar pedal. It is **not a fork** of Hotone's source tree and it does
**not contain Hotone's firmware**. It is a *patch set*:

```
Hotone's official V2.2 package ──► firmware/build.py ──► HSM_AMPERO_MINI_v1.0.bin
(the user's own download)            ▲     ▲     ▲
                                     │     │     └─ hsm_boot_v1.0.gif   (our boot animation)
                                     │     └─────── theme.py            (HSM screen theme data)
                                     └───────────── hsm_bin.py          (our compiled code,
                                                      made from hsm.s + hsm.c + scenes.c)
```

`build.py` checks that its input is byte-for-byte Hotone's official V2.2 file (SHA-256
`2928e3ca297cce1759944418cb91ce73a936a6b35032219086b652c3708c6f7c`), asserts the
original bytes at every place it patches, writes our code and data into memory the
official firmware does not use, and fixes the package header and checksum.
`patcher.html` does the same thing offline in a browser from a small delta, so no
firmware file ever has to be distributed.

The result of v1.0 is `HSM_AMPERO_MINI_v1.0.bin`, SHA-256
`9dcb6072c5c13637ae92a5f57177fcc740e1f70b22548afbb49932cbb3f686e2`. If you rebuild
without changing the sources, you must get exactly this value. That is the first
sanity check of any environment.

## Rules that are not up for negotiation

1. **Never commit or publish a firmware file.** Not the official `.bin`/`.zip`, not the
   built `HSM_AMPERO_MINI_v*.bin` (it contains Hotone's code), not a `.prst`, `.zip`
   or editor file of Hotone's, and nothing the emulator generates from them (everything
   under `tools/emulator/work/`: it holds a copy of the official file and pictures of
   Hotone's interface). The repository holds only our sources, our tools and
   documents. Run `git status` / look at the file list before every commit.
2. **Always build from the official V2.2**, never from another community mod. No code,
   bytes or data from any other mod may enter the repository or the firmware.
3. **Every patch must be guarded.** `build.py` reads the original bytes at an address
   and asserts they are what we expect before it overwrites them. Keep it that way.
   Addresses only mean something for that one official file.
4. **HSM STUDIO always comes with scenes.** Do not publish a variant without them.
5. **Do not add, move or renumber effect model IDs.** Ampero Editor 1.6.0 closes when it
   syncs a preset using a model ID it does not list. Only the pedal's own arrangement
   is safe. (Details: [lessons](docs/07-lessons-and-pitfalls.md).)
6. **Global EQ memory is shared with the CTRL 2 / CTRL 3 states in the stock firmware.**
   We moved the CTRL states out of it. Never switch the EQ on with values out of
   range, and set the EQ to OFF before going back to another firmware.
7. **Never use the window handle of the home screen after `WM_DELETE`.** One test build
   froze a real pedal this way. Keep the handle only from paint and touch messages.
8. **Do not claim hardware results you do not have.** The screenshots in this repository
   are renders of the firmware's own drawing code running in an emulator, not photos.
   Say so wherever you use one. See [testing](docs/05-testing-and-emulator.md) for what
   has and has not been confirmed on a real pedal.
9. **Flashing is the user's act.** Never tell anyone a build is safe on the strength of
   the emulator alone; say what was checked and what was not.
10. **Licence.** Hotone's code is under their Source Available Non-Commercial License.
    Everything here is shared under the same non-commercial terms ([NOTICE.md](NOTICE.md)).
    Do not add anything that would make it commercial.
11. **No personal data** (names, e-mail addresses, local paths, tokens) in any file of
    this repository or in any request to an outside service.

## Repository map

| Path | What it is |
|---|---|
| `firmware/build.py` | The builder: official `.bin`/`.zip` in, HSM STUDIO `.bin` out. Standard library only |
| `firmware/hsm.s` | Thumb-2 assembly: one small trampoline per hook; redoes the instructions it replaced and calls C |
| `firmware/hsm.c` | C: global EQ screens, LATCH mode, global tap tempo, EXP/FS pages, LEDs and pulse, HSM theme painting |
| `firmware/scenes.c` | C: the scene system (records, flash sectors, footswitches, LEDs, home screen, scene menu) |
| `firmware/theme.py` | The HSM theme: colour tables, picture swaps, per-scene palettes (a build-time data generator) |
| `firmware/assemble.py` | Compiles `hsm.s` + `hsm.c` + `scenes.c` with clang, links them itself, writes `hsm_bin.py` |
| `firmware/hsm_bin.py` | **Generated.** The compiled code, its symbol table and the SHA-256 of its sources |
| `firmware/VERSION`, `hsm_boot_v*.gif`, `hsm_logo_800x480.svg`, `make_boot_gif.py` | Version and the boot animation |
| `tools/make_patcher.py`, `tools/patcher_template.html` | Make `patcher.html`, the offline browser builder (a delta, not a firmware) |
| `tools/emulator/` | The emulator and the test suites. They read Hotone's official file **from your disk** (not included). Start with its [README](tools/emulator/README.md) |
| `patcher.html` | **Generated.** Do not edit by hand |
| `README.md`, `CHANGES.md`, `HISTORY.md`, `TECHNICAL.md`, `NOTICE.md`, `LICENSE` | Public documents for users |
| `docs/` | Contributor documentation (architecture, reverse engineering, features, tests, release, lessons) |
| `images/` | Screenshots (emulator renders) and the boot animation |

## Commands

```bash
# Build from the official file (Python 3, standard library only). Accepts Hotone's .zip or the .bin.
python3 firmware/build.py "Ampero Mini_firmware_V2.2.bin"
shasum -a 256 firmware/HSM_AMPERO_MINI_v1.0.bin      # must print 9dcb6072…86e2 for unchanged sources

# After editing hsm.s / hsm.c / scenes.c (needs a clang with ARM support; Xcode's works)
python3 firmware/assemble.py

# After editing VERSION or the logo (macOS sips, ImageMagick, the Ubuntu Sans Regular font)
python3 firmware/make_boot_gif.py

# Rebuild the offline browser builder (after build.py has produced the .bin)
python3 tools/make_patcher.py "Ampero Mini_firmware_V2.2.bin"

# Verify with the emulator and the suites (see tools/emulator/README.md; one suite at a time)
export AMPERO_OFFICIAL="$PWD/Ampero Mini_firmware_V2.2.bin"      # or the .zip
cd tools/emulator && python3 -B test_structure.py
```

`build.py` refuses to run if `hsm.s`, `hsm.c` or `scenes.c` changed since `hsm_bin.py`
was generated: run `assemble.py` first. `build.py` and `assemble.py` never write outside
`firmware/`.

## The loop for any change

1. Read the part of [docs/04-features-and-design.md](docs/04-features-and-design.md) that
   covers the feature, and [docs/03-reverse-engineering-notes.md](docs/03-reverse-engineering-notes.md)
   for the addresses and state variables you will touch.
2. Edit the C/assembly source (or `build.py` for a new hook), then `assemble.py`, then
   `build.py`.
3. **Verify before anyone flashes.** [`tools/emulator/`](tools/emulator/README.md) runs the
   real firmware in an instruction-level emulator and compares every changed byte and every
   changed behaviour with the official file ([docs/05-testing-and-emulator.md](docs/05-testing-and-emulator.md)).
   It needs Hotone's official file, which you supply. If you cannot run it, say plainly that
   the change is untested, keep it small, and prefer changes you can reason about from
   the stock code.
4. Update the user documents (`README.md`, `CHANGES.md`, `TECHNICAL.md`, `HISTORY.md`)
   in the same change, and the hashes in them if the output changed.
5. Release only as described in [docs/06-release-process.md](docs/06-release-process.md).

## Where to read next

| You want to… | Read |
|---|---|
| Understand how the whole thing fits together | [docs/01-architecture.md](docs/01-architecture.md) |
| Know the file format, memory map and how the build works | [docs/02-build-system.md](docs/02-build-system.md) |
| Find an address, a state variable, a stock routine | [docs/03-reverse-engineering-notes.md](docs/03-reverse-engineering-notes.md) |
| See how a feature works and why it was designed so | [docs/04-features-and-design.md](docs/04-features-and-design.md) |
| Test a change, or understand the emulator | [tools/emulator/README.md](tools/emulator/README.md), then [docs/05-testing-and-emulator.md](docs/05-testing-and-emulator.md) |
| Cut a release | [docs/06-release-process.md](docs/06-release-process.md) |
| Avoid the mistakes already made | [docs/07-lessons-and-pitfalls.md](docs/07-lessons-and-pitfalls.md) |
| Follow the project from the first idea to v1.0, step by step | [docs/08-timeline.md](docs/08-timeline.md) |
| Pick up open work | [docs/09-roadmap-and-open-questions.md](docs/09-roadmap-and-open-questions.md) |
