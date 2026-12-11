# 1. Architecture

## The idea in one page

Hotone distributes the Ampero Mini firmware as an update package (`Ampero Mini_firmware_V2.2.zip`
containing one `.bin`). HSM STUDIO does not rewrite that firmware; it **patches** it:

1. `build.py` takes the user's own copy of the official V2.2 file and verifies it by SHA-256.
2. It makes room: the program area grows by 0xC0 bytes, and the boot animation Hotone ships
   (608,828 bytes) is replaced by a much smaller one (about 14 KB). That frees roughly 590 KB
   of the SDRAM image, of which our code and tables use about 52 KB.
3. It puts **our compiled code** and **our data tables** into that freed memory.
4. At about 30 places in Hotone's code (the *hooks*) it replaces a few bytes by a branch that
   leads into our code, and it makes a few dozen smaller patches (constants, table entries,
   data). Our code does its work, then either returns to the stock code or replaces what the
   stock code would have done.
5. It fixes the package header and its checksum.

Nothing of Hotone's is shipped: the repository holds only our sources and tools, and
`patcher.html` holds the *difference* between the official file and ours.

```
                       ┌──────────────────────────────────────────────────────────┐
 official V2.2 .zip/.bin│ package header │ segment 0: program (ROM) │ data (SDRAM)  │ segments 1-3
        │               └──────────────────────────────────────────────────────────┘ audio DSP etc.
        ▼                         ▲ +0xC0 B (long jumps)        ▲ our code/tables/animation
  ┌───────────┐  hsm_bin.py ──────┴──────────────────────────────┘ replace Hotone's animation
  │ build.py  │◄─ theme.py (colour tables, picture swaps, scene palettes)
  └─────┬─────┘◄─ hsm_boot_v1.0.gif
        ▼
 HSM_AMPERO_MINI_v1.0.bin ──► tools/make_patcher.py ──► patcher.html (delta + SHA-256s + JS)
```

## Components

| Component | Role |
|---|---|
| `firmware/build.py` | Reads and verifies the input; grows the program area; installs every patch and hook; writes tables, strings, the animation; fixes header and checksum |
| `firmware/hsm.s` | One tiny **trampoline** per hook, in Thumb-2 assembly: it re-executes the instructions the hook overwrote, calls our C function with the right arguments, and jumps back (or elsewhere) |
| `firmware/hsm.c` | C code for: global EQ screens, LATCH mode, global tap tempo, EXP/FS pages 1–4, LED colours and the software pulse, HSM theme painting |
| `firmware/scenes.c` | C code for the scene system (data model, loading and saving, footswitches, LEDs, home screen, scene menu, BPM button) |
| `firmware/theme.py` | Build-time generator of the HSM theme data: colour table, dark-picture colour swaps, per-scene palettes, keyboard and bar properties |
| `firmware/assemble.py` | Compiles the three sources with clang and links them itself into one blob at a fixed address; records every symbol in `hsm_bin.py` |
| `firmware/hsm_bin.py` | Generated: bytes of the blob, `BASE`, the symbol table that `build.py` uses to aim hooks, and a hash of the sources |
| `tools/make_patcher.py` | Builds `patcher.html` from the `.bin` that `build.py` produced |

The split between C and assembly follows one rule: **assembly only where a hook needs exact
register and stack handling**; everything with logic is C.

## How a hook works (worked example: LATCH mode)

The stock firmware scans the external footswitch jack at ROM `0x185DE`. We want a latching
footswitch to count as one click on both edges.

1. `build.py` finds the 6 bytes at `0x185DE` (it asserts that they are the instructions it
   expects) and replaces them with a 4-byte `b.w` to a **stub** in the 0xC0 extra bytes of the
   program, plus a `nop`.
2. The stub (8 bytes) is `ldr.w pc, [pc]` followed by the 32-bit address of the symbol
   `amp_key` in the blob. A 4-byte branch only reaches ±16 MB, which cannot span from address
   0 to `0x80093000`; the stub does the long jump. There are 24 stub slots; 23 are used.
3. `amp_key` (in `hsm.s`) re-executes the two instructions the hook overwrote
   (`movs r1,#2`, `cmp.w r1,r0,lsr #4`) when the jack is in a stock mode, then jumps back to
   `0x185E5`. For LATCH mode it calls the C function `amp_event(event, mode)` and either
   sends "pressed" or ignores the event by jumping to the matching places in the stock code.

Every hook follows this shape. The table of all of them, with addresses and the function that
handles each, is in [TECHNICAL.md](../TECHNICAL.md#hooks-and-patches-in-the-program).

Other kinds of patch used:

* **Interpose on a call**: a `bl X` to a stock routine becomes a `bl` to our stub, so our
  function runs and calls the stock `X` itself (or not). This is how the preset line of the
  home screen (`show_preset`), the end of Display page 2 and the preset loader are extended.
* **Replace a table entry** (for example the periodic routine of the home screen at
  `0x80000018`, a pointer in the SDRAM image, becomes `scene_tick`).
* **Change a constant** (the width of the preset name bar, a colour value, a range check).
* **Replace data** (the boot animation, the About string, the colour table, pictures).

All of them go through one helper, `patch(address, old, new)`, that asserts `old` first.

## Where things live at run time

| Region | Content |
|---|---|
| `0x00000000…` | Hotone's program (ROM), 0x4C324 bytes + our 0xC0 stubs |
| `0x20000000…` | RAM: stock state (preset on stage `0x200089e0`, global settings from `0x200088e6`, LED state, GUI state…) |
| `0x80000000…` | The data image copied from flash to SDRAM at boot: tables, fonts, pictures, the callback table of the home screen, and our code and data |
| `0x80093000` | Our compiled code (`BASE`), about 19.6 KB, room up to `0x80099000` |
| `0x80099000` | Theme tables and pictures (including the scene palettes) |
| `0x8009F000` | u16 CTRL 2 and u16 CTRL 3 states (their new home) |
| `0x8009F800` | The string shown on the About screen |
| flash `0x786000 + n × 0x1000` | One sector per user preset with the parameter values of scenes 2–4 |

The code runs from SDRAM, so there is no flash wear and no need to relocate anything at boot:
the stock start-up code already copies the whole data image there, and the build puts our blob
inside that image.

## The graphical interface as we see it

The screens are drawn with **SEGGER emWin** (the stock code calls routines such as
`GUI_SetColor`, `WINDOW_SetBkColor`, uses message ids like `WM_PAINT` and `WM_TOUCH`, and
widgets with callbacks). Our code:

* adds **rows and pages** to existing GLOBAL screens by hooking the routines that draw them
  and the ones that handle a tap or a drag on a row (`ui_draw_io`, `ui_draw_exp`, `ui_tap`,
  `ui_drag`);
* **replaces widget callbacks** where behaviour changes: the home screen callback (scene
  buttons, preset line, long-press menu) and the callback of the BPM text (a touch there is a
  tap of the tap tempo);
* creates **one window of its own**, the scene menu, as a child of the home screen.

The stock code keeps the home screen's window handle only from paint and touch messages in
our code, because a window that was deleted still receives notices from its children (see
[lessons](07-lessons-and-pitfalls.md)).

## Where state is stored

| State | Where | Notes |
|---|---|---|
| Scenes: which exist, block on/off per scene, names, colours | inside the preset, offset `0x154` (26 bytes) | Saved with the preset by the stock code. It lives in the parameter rows of the drum, looper and tuner blocks, which have no parameters, so the stock firmware neither reads nor writes them |
| Scenes: parameter values of scenes 2–4 | flash sector `0x786000 + preset × 0x1000` (886 bytes) | Area the stock firmware never uses; erased by a factory reset together with the presets |
| SCENE SWITCH, SCENE TAP, FS2 HOLD, ACTIVE LED, LED colours | one 16-bit word at `0x20008954` with magic `0x5343` at `0x20008952` | Part of the global settings the Mini does not use, so it is saved and restored with them and cleared by a factory reset |
| TAP LED | one 16-bit word at `0x20008956`: `0x5400` + mode (anything else reads as BLINK) | Same area, own word because the options word is full |
| Global tap tempo | `0x2000894e` with magic `0x5447` at `0x2000894c` | Same area |
| "HSM theme already switched on once" | mark `0x4d48` at `0x20008950` | Same area |
| CTRL 2 and CTRL 3 on/off | `0x8009F000`, `0x8009F002` | Moved out of the memory shared with the global EQ |

## Why it is built this way

* **A patch set, not a distribution.** Hotone's licence is non-commercial and shared as source;
  redistributing their binary is not ours to do. A deterministic builder and a delta-only
  web page let every user make the file from their own legal download.
* **Our code in SDRAM, hooks at their code.** The program area has no free space and a
  re-link is impossible without Hotone's tool chain, so the only way is binary patching with
  long jumps. The boot animation is the one big, useless-to-us block that can be given up.
* **Written from behaviour, from the official file.** Our scenes and everything else were
  written for the official V2.2 from scratch, so there is no third-party code to license or
  to keep in sync.
* **Few, guarded patches.** Each hook is as small as the stock code allows and every one
  checks the original bytes, so building against the wrong input fails loudly instead of
  producing a broken file.
* **Everything checkable offline.** The builder needs only Python; the emulator-based
  verification described in [docs/05](05-testing-and-emulator.md) runs the real firmware code,
  which is how a project like this can be done without flashing a pedal for every idea.
