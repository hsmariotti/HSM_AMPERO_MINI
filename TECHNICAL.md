# Technical notes

Everything here refers to the official Ampero Mini **V2.2** `.bin` (SHA-256
`2928e3ca…6f7c`). The addresses are meaningless for any other file.
`firmware/build.py` checks the input and the original bytes of every patch.

## The update file

| Offset | Content |
|---|---|
| 4 | u32: file length − 48 |
| 14 | u16: sum of all bytes from offset 48 on, modulo 256 |
| 48 | four (offset, size) pairs, relative to 48 |
| 80 | segment 0: header of 0x1C bytes, program (runs from address 0), data (loaded at `0x80000000`) |
| … | segments 1 to 3: audio processor and resources, left untouched |

The segment 0 header holds the flash address and length of the program and of the
data.

## Room for the new code

* The program (0x4C324 bytes) has no free space. It is extended by **0xC0 bytes**;
  lengths, offsets and the checksum are updated. The new bytes hold 8-byte long
  jumps (`ldr.w pc, [pc]` + address), reachable with an ordinary branch.
* Hotone's boot animation (608,828 bytes at `0x8008F7F4`) is replaced by ours
  (about 14 KB). The freed memory holds:

| Address | Content |
|---|---|
| `0x80093000` | code compiled from `hsm.c`, `hsm.s` and `scenes.c` (about 19 KB, room up to `0x80099000`) |
| `0x80099000` | theme tables and pictures, including the scene palettes |
| `0x8009F000` | the CTRL 2 and CTRL 3 states |
| `0x8009F800` | the name shown on the About screen |

## Hooks and patches in the program

| Address | What | Handled by |
|---|---|---|
| `0x185DE` | external footswitch scan: LATCH mode | `amp_key` |
| `0x28AB8` | every tap tempo change | `tap_entry` |
| `0x178D6` | GLOBAL › Display page 2: TAP TEMPO row | `ui_display_tail` |
| `0x27866`, `0x2F51E` | the editor keeps seeing jack modes 0 to 2 | `exp_report`, `exp_dump` |
| `0x7432` | value bar colours | `theme_bar_props` |
| `0x1726A` | drawing of the I/O tab (EQ pages) | `hook_io` |
| `0x45E7E` | `>` button (I/O pages 1 to 4, EXP/FS pages 1 to 4) | `hook_next` |
| `0x1763A` | drawing of the EXP/FS tab (LATCH mode) | `hook_exp` |
| `0x45F72`, `0x45F26` | drag and tap on a row | `hook_drag`, `hook_tap` |
| `0x22E9C` | preset load: CTRL 2 / 3 off, scenes loaded | `preset_reset` |
| `0xD3B4` | footswitch events: scenes | `fs_entry` |
| `0x26234` | saving a preset | `save_entry` |
| `0x1968A` | LED routine: scene colour | `led_entry` |
| `0x46928` | home screen messages: scene buttons, menu, display | `home_entry` |
| `0x80000018` | periodic routine of the home screen: long press, menu | `scene_tick` |
| `0x1F562`, `0x1F64E`, `0x1F69A`, `0x1F6B0`, `0x47146` | preset number and name on the home screen (the number is no longer drawn in presets with scenes) | `scene_preset_shown` |
| widget `0x812` (the BPM text) | its callback is replaced each time the home screen is built, so a touch is one call of the stock TAP routine `0x1F04C` | `bpm_patch`, `bpm_window` |
| `0x20DA2` | a preset imported by Ampero Editor starts without scenes | `scene_import_load` |
| `0x22DB2` | an empty slot starts without scenes | `scene_default` |
| `0x8000073A` | preset name bar: 564 to 422 pixels, room for **+ SCENE** | |
| `0x27838`, `0x16D2A` | jack modes 3 and 4 accepted | |
| `0x1768A`, `0x17290` | MODE bar with four positions; `>` on I/O page 1 | |
| `0x13A14`, `0x13A24`, `0x2727C`, `0x272DC` | new home of the CTRL 2 / 3 states | |
| `0x196CE`, `0x19744` | cyan LEDs become white (the stock default of both LEDs) | |
| `0x196D0`, `0x19746` | the call that draws both LEDs idle: replaced by the GLOBAL LED colour | `led_idle` |
| `0x196E4` (48 bytes) | LED of the layer opened by holding FS1 | `fs1_draw` |
| `0x19766` (44 bytes) | LED of the layer opened by holding FS2 | `fs2_draw` |
| `0x267A2` | click on FS2 in that layer: FS2 HOLD (stock: tap tempo) | `fs2_layer` |
| `0x19B2C` | start of the LED scan (once per millisecond, from the timer interrupt): the pulse | `led_scan` |
| `0x1765E` | the right arrow of EXP/FS page 1 | `exp_arrow` |
| `0x16790` and string 0x3D | About screen | |

The theme patches (colour table with an eighth row, keyboard keys, settings check,
Display field, background painting, lower fields of the home screen) are in
`firmware/theme.py`.

## Scenes (`firmware/scenes.c`)

| Where | What |
|---|---|
| inside the preset, offset `0x154` (26 bytes) | which scenes exist, block on/off, names, colours, checksum. These are the parameter rows of drums, looper and tuner, which have no parameters |
| flash `0x786000` + preset number × `0x1000` | parameter values of scenes 2 to 4 of each user preset (886 bytes), paired with the record by a stamp and a checksum |

* The preset written by SAVE is always BASE. If the values sector does not match its
  preset, only on/off, names and colours are used.
* The scene menu is a child window of the home screen. The home window handle is
  only kept from paint and touch messages: after `WM_DELETE` the window still
  receives notices from its children.
* With the HSM theme, `theme.py` writes one palette per scene colour and `scenes.c`
  copies the one of the current scene over the theme's colours.

## Global settings

* The global tap tempo and the "theme already switched on" mark live in a part of
  the settings that a factory reset clears and the Mini does not use.
* The theme's dark pictures are repainted in memory with reversible colour swaps
  when the theme is selected, and restored when another theme is chosen.
* The EXP/FS options live in that same part of the settings (`0x20008952`): one 16-bit
  word with a magic number (`0x5343`), laid out like this:

| Bits | Option |
|---|---|
| 0 | SCENE SWITCH |
| 1 to 3 | FS1 LED (0 = factory, else colour + 1) |
| 4 | SCENE TAP (0 = scene 3, 1 = scene 4) |
| 5, 6 | FS2 HOLD (0 = TAP TEMPO, 1 to 3 = CTRL 1 to 3) |
| 7, 8 | ACTIVE LED (0 = PULSE 1, 1 = PULSE 2, 2 = STATIC, 3 = BLINK) |
| 10 to 12 | FS2 LED |
| 13 to 15 | GLOBAL LED |

* **TAP LED** has its own 16-bit word at `0x20008956` (the options word has no free bits left),
  saved and cleared with the rest of that area. It holds `0x5400` plus the mode (0 = PULSE 1,
  1 = PULSE 2, 2 = STATIC, 3 = BLINK); anything else, such as a pedal that never saved it or
  a factory reset, reads as BLINK.

## LED pulse

* The LED driver turns six channels (three colours for each footswitch) on and off through
  a 32-bit shift register, scanned once per millisecond. Its state 3 is new: "active".
* `pulse_scan` runs first in each scan, once per millisecond. For each footswitch it
  keeps the position inside the current beat of the tap tempo (`TEMPO_NOW`) and a
  sigma-delta accumulator: the duty cycle falls from 100% to the low value of the
  chosen ACTIVE LED (20% or 40%) during the beat, and the accumulator decides, each
  millisecond, whether the LED is on. The pins are written only when that level changes,
  with the stock pin routine. STATIC and BLINK use the same accumulator with a constant
  or a square duty cycle.
* State 4 is the same thing for the tap tempo light and follows TAP LED instead of ACTIVE
  LED; TAP LED's BLINK is not ours, it is the stock flash (state 2). `fs2_draw` restarts the
  beat when it draws state 4, so a new tap starts a new beat.
* The stock scan sees states 3 and 4 as already drawn. When an LED leaves them, the stock
  scan draws the LED again.

## Changing and rebuilding

| Change | Then run | Needs |
|---|---|---|
| `hsm.c`, `hsm.s`, `scenes.c` | `python3 firmware/assemble.py` | a `clang` with ARM support (Xcode's works) |
| `VERSION`, `hsm_logo_800x480.svg` | `python3 firmware/make_boot_gif.py` | macOS `sips`, ImageMagick, Ubuntu Sans Regular (or `FONT=…`) |
| anything | `python3 firmware/build.py <official file>` | Python 3 |
| after building | `python3 tools/make_patcher.py <official file>` | Python 3 |

`hsm_bin.py` and the boot GIF are committed, so building needs only Python.

## If you modify it

* Keep every patch guarded by the original bytes.
* Do not add or move effect model IDs: the stock Ampero Editor may close when it
  reads one it does not list.
* Treat the global EQ memory with care, and never switch the EQ on with values out
  of range.
* Test on the emulator or at low volume, and keep the official firmware at hand.
