# 3. Reverse-engineering notes

What we know about Hotone's V2.2 firmware, how it was learned, and the stock routines and
state our code relies on. **Everything here is specific to the official V2.2 file** (SHA-256
`2928e3ca…6f7c`). If Hotone publishes another version, every address below must be found again.

## 3.1 How the stock firmware was studied

In the order it is useful to do it:

1. **Hotone's published source** ([hotonelabs/AmperoMini](https://github.com/hotonelabs/AmperoMini),
   non-commercial licence). It names things (the editor's SysEx protocol is in
   `Components/MIDI/MidiDeal.c`, the LED driver in `Drivers/GPIO/board_gpio.c` and
   `MainMCU/Audio/audio.c`) and shows how the program is organised. Use it to know *what to
   look for*; the V2.2 binary is the authority on *where it is*.
2. **The package.** Opening the `.bin` as bytes revealed the header, the four segments and the
   checksum rule ([docs/02](02-build-system.md#21-the-update-file)). Segment 0 is the main
   processor: program from address 0, and a data image that the start-up code copies to
   `0x80000000`. A scatter-load-style compressed block initialises DTCM/RAM variables (the
   emulator tooling has a decompressor for it, `dtcm.py`).
3. **Disassembly.** Take a range of ROM bytes, wrap each halfword in `.inst.n 0x…`, assemble it
   with `clang --target=thumbv7em-none-eabi -mcpu=cortex-m7`, and print it with `objdump -d`.
   That gives readable Thumb-2 without a proper disassembler for a headerless blob. Strings are
   found in the data image; their ids go through a table of 9 language pointers per id
   (`0x800022DC`, 36 bytes per id).
4. **Cross-references.** Search the ROM for `bl` instructions to a routine or for literal-pool
   words that hold a RAM address. This is how every "who changes this variable" question was
   answered, and how the callers listed in `tap_filter` were found.
5. **The emulator.** Running the real routine with chosen inputs and watching what it reads,
   writes and calls (memory writes, calls to the LED pin routine or to the flash writer) is
   faster and safer than reading long functions, and is the quickest way to understand a
   driver or a save path. See [docs/05](05-testing-and-emulator.md).

Always **write down the address and what it is, the moment you know**. This document and the
`#define`s at the top of `hsm.c` and `scenes.c` are that notebook.

## 3.2 Conventions of the stock code

* **Thumb-2** on a Cortex-M7; every function address has bit 0 set when called (`FW()` does
  that). Arguments follow AAPCS (r0–r3, result in r0).
* **GUI: SEGGER emWin.** Windows have a callback `void cb(struct message *)`; a message has
  `id`, `window`, `source`, `data`. Ids we use: `WM_DELETE 0x0b`, `WM_PAINT 0x0f`,
  `WM_TOUCH 0x240`, and `0x400…0x40f` sent to the home screen by its touch handler, by
  position. Windows are created with `window_create` (0x31EB4),
  looked up inside a dialog with `dialog_item(window, id)` (0x322C0), shown/hidden with
  `window_show/hide`. Drawing uses `gui_color`, `gui_pen`, `gui_font`, `fill_rect`,
  `fill_round`, `edge_round`, text routines; fonts are tables at fixed SDRAM addresses.
* **The 800×480 screen** is a framebuffer drawn by emWin; colours are `0x00BBGGRR`.
  The themes are 7 rows × 32 colours at `0x800044C0`, read through `user_color(index)` (0x28F68).
* **Preset in RAM**: one global buffer at `0x200089E0` is "the preset on stage". Editing
  changes it, and `preset_edited()` (0x28FEC) marks it modified.
* **Parameter changes** go through `set_param(block, model, n, value)` (0x2871C), which stores the
  value and tells the audio processor; `block_switch(block, model, on)` (0x3054) turns a block
  on/off. Loading a preset calls the loader `load_preset(number, 1, to)` (0x22D68), which ends
  by sending everything to the audio processor.
* **Global settings** are one block in RAM from `0x200088E6`, saved to flash a moment after
  `SAVE_SOON` (0x200061A0) is set to 10.

## 3.3 Stock routines we call (all `FW(type, address)`)

| Name | Address | Purpose |
|---|---|---|
| `get_state` | 0x1667C | current GUI state: 1 home, 2 edit, 13 locked… |
| `get_preset` | 0x13990 | preset number on stage |
| `preset_name(n)` | 0x138F0 | pointer to the 19-byte name of preset n |
| `load_preset(n, 1, to)` | 0x22D68 | load preset n into a buffer and send it to sound |
| `default_preset(to)` | 0x9368 | fill a buffer with the default preset |
| `block_switch(b, model, on)` | 0x3054 | switch an effect block |
| `set_param(b, model, n, v)` | 0x2871C | change a parameter and send it |
| `param_number(b, model)` | 0x164F0 | how many parameters a model has |
| `param_max(b, model, n)` | 0x14300 | the maximum of a parameter |
| `preset_edited()` | 0x28FEC | mark the preset as changed |
| `flash_read(off, size, to)` | 0x204A0 | read from the user flash area |
| `flash_write(from, off, size)` | 0xD680 | write to the user flash area |
| `change_skin(n)` | 0x7158 | apply a theme (we hook its start) |
| `show_preset(window, n)` | 0x1F11C | write a preset number/name on the home screen |
| `tap_tempo()` | 0x1F04C | one press of the TAP footswitch |
| `home_periodic` | 0x1F231 | periodic routine of the home screen |
| `set_led(colours, state, ms)` | 0x28204 | set an LED channel group (see 3.6) |
| `fs_get/fs_set` | 0x13DC4 / 0x27CBC | read/write the function assigned to a footswitch |
| `jack_set` | 0x27838 | set the EXP/FS jack mode (`SetEXP2ConnectType`) |
| `eq_on_get/set`, `eq_get/set`, `eq_min/max/default` | 0x13B80, 0x2775C, 0x13E74, 0x27D88, 0x14F94, 0x14EAC, 0x141B0 | the global EQ |
| `load_string(id)` | 0x1BCDC | language-dependent text |
| `wm_object(handle)` | 0xEFCC | window handle → its record (callback at +0x10) |
| `text_stock` | 0x2B1AC | the callback of text widgets (the BPM text uses it) |

## 3.4 State in RAM

| Address | Name | Meaning |
|---|---|---|
| `0x200089E0` | `PRESET` | the preset on stage (name first, 19 bytes) |
| `0x200088E6` | settings base | global settings |
| `0x200089B4` | `SKIN` | theme, 0–6 stock, **7 = HSM** (settings base + 0xCE) |
| `0x20008928` | `JACK_MODE` | EXP/FS jack: 0 EXP, 1 SINGLE FS, 2 DUAL FS, **3 LATCH as FS3, 4 LATCH as FS4** (ours) |
| `0x20008BF2` | `TEMPO_NOW` | tap tempo in use, ms per beat |
| `0x20008BD8` | `CTRL_ON` | the CTRL (FS1 layer) is on |
| `0x20008CA4` | `SYS_TIME` | milliseconds since power on |
| `0x200061A0` | `SAVE_SOON` | write 10 to save the global settings soon |
| `0x20005C70…` | `SCREEN` | GLOBAL screen state: `[2]` tab (0 I/O, 2 EXP/FS, 3 Display), `[3]` page (**0-based**), `[5]` redraw flag |
| `0x20005CA0` | `WINDOW` | the GLOBAL screen window |
| `0x200130CC` | `TOUCH_DOWN` | finger on the screen |
| `0x20005286` | `TWO_SWITCHES` | both footswitches pressed together |
| `0x200089C4`, `0x200089C6…` | EQ | EQ on/off, then the 8 EQ parameters (stored value = real + 100) |
| `0x20008700` | CTRL struct | base used by `Get/SetCTRL2_FS` and `Get/SetCTRL3_FS`. `build.py` repoints their literals to `0x8009F000 − 0x2C8`, so the states were at base + `0x2C8` (`0x200089C8`, `0x200089CA`): inside the EQ block, which starts at `0x200089C4` |

The page number in `SCREEN[3]` is **0-based**: `SCR_PAGE == 1` is the second page the user sees.

### Settings words that are ours (the unused area)

The settings block has a part the Mini never uses (the ranking table of a game it lacks), saved
and restored with the rest and cleared by a factory reset. We use it:

| Address | Content |
|---|---|
| `0x2000894C` / `4E` | global tap tempo: magic `0x5447`, then the tempo in ms (240–1500) |
| `0x20008950` | "HSM theme already switched on once": `0x4D48` |
| `0x20008952` / `54` | options word: magic `0x5343`, then the bit field in [TECHNICAL.md](../TECHNICAL.md#global-settings) |
| `0x20008956` | TAP LED: `0x5400` + mode 0 to 3; anything else = BLINK. Offsets `0x66` to `0xCD` of the settings block (base `0x200088E6`) are not range-checked by the stock load routine at `0x16BA0`, and the block's 250 bytes are saved with a CRC |

## 3.5 The preset layout (bytes from `PRESET`)

| Offset | Size | Content |
|---|---|---|
| 0 | 19 | name |
| `0x2E` | `u16[9]` | model of each of the 9 effect blocks (FX1 … REVERB) |
| `0x46` | `u16[12][15]` | parameters: 12 rows of 15: the 9 blocks, then the drums, looper and tuner rows |
| **`0x154`** | 26 | **our scene record**, in row 9 (the first of those three rows, which have no parameters) |
| `0x1AE` | `u8[9]` | on/off of each block |
| `0x1BA` | `u16[2]` | what each expression pedal controls (1 = parameters) |
| `0x1BE`, `0x1CE` | `u8[2][4]` each | block and parameter of each EXP target |

The scene record can live in the drums/looper/tuner rows because V2.2 neither reads nor writes
them but stores them with the preset in flash. (Ampero Editor's backups do not carry scenes,
and a preset imported from the editor clears the scenes of its slot: `scene_import_load`.)
Its first word is a magic (`0x4854`) and its last a checksum: any preset not written by us
fails the check and simply has no scenes.

## 3.6 The footswitch path

`FS_Process` at **0xD3B4** receives a key message. Its fields (as `scene_footswitch` reads
them): `message[7] >> 4` is the kind (4 = key), `message[7] & 15` the key (0 FS1, 1 FS2, 2
FS3, 3 FS4), `message[6]` the event: **1 press, 2 hold, 4 click**. Our hook runs first; if it
returns 1 the stock code is skipped. FS3 and FS4 are the external switches on the EXP/FS jack
and send press only.

The external scan (`0x185DE`) receives `event`: `event >> 4` is the plug part (2 = tip) and
`event & 15` the contact state (1, 4 and 5 are the edges we count as a press in LATCH mode).

## 3.7 The LED driver

* Six channels: three colours for each of FS1 and FS2. Colour bits in calls to `set_led`:
  **G = 0x01, R = 0x02, B = 0x04** for FS1; the same shifted left by 3 for FS2
  (`0x07` / `0x38` mean "FS1 / FS2, all colours"). So white is `0x07`, cyan `0x05`, yellow `0x03`.
* `set_led(colours, state, ms)`: state **0 off, 1 on, 2 flash** (stock, `ms` is the half period).
  **States 3 and 4 are ours**: 3 "active" (follows ACTIVE LED), 4 the tap tempo light (follows TAP LED). The stock scan ignores every state above 2, so it treats them as already drawn.
* Hardware: the channels sit behind a 32-bit shift register, written by the **scan routine
  at `0x19B2C`**, which a timer interrupt calls **once per millisecond**. The pin routine is
  `0x268D4(mask, level, 1)`. Per-channel RAM: state `0x20004C78[6]`, the pin level that lights
  it `0x20004C84[6]`, what the scan drew last `0x20004C8A[6]`.
* The normal-screen LED routine (hooked at `0x1968A`) remembers what it drew in `LED_SEEN`
  (`0x20006178`, FS1 and FS2 `0x2000617A`); writing `0xFF` there or `0` to `LED_NORMAL`
  (`0x2000615A`) makes it redraw. FS1 and FS2 layers: `FS1_DRAWN` `0x20006170`, `FS2_CACHE`
  `0x2001362C` (the tempo last drawn, 0 after a change).
* The LEDs are only on or off. Brightness is an illusion made by switching them very fast
  ([docs/04](04-features-and-design.md#led-pulse-active-led)).

## 3.8 The home screen (800 × 480)

Widget ids used: `0x821…0x823` value bars under the name, `0x812` the "BPM: 120" text
(628,98 to 773,137), `0x844` the big preset number/name, `0x845` the sliding preset-name bar.
The big text area is y 158–307, the slider row y 308–359, x 118–681; the "+ SCENE" button
takes the last quarter of that row (x 542–681) and the four scene buttons are 138 wide at a
142 step. The home screen's rectangles are a table at `0x8000044C`; the name bar's width is
`0x8000073A` (564, we make it 422).

Fonts (SDRAM tables), named after their approximate size: `0x801DA0B0` (100), `0x80191AB8` (80),
`0x801F5FF4` (60), `0x80162934` (42), `0x803209A8` (34), `0x802F7F64` (30), `0x80428C6C` (20).

## 3.9 Flash

User presets are 99 records ending at `0x7856A4`; from there to `0x7F0000` the stock firmware
keeps nothing. We use one 4 KB sector per user preset, `0x786000 + n × 0x1000`, for the
scene values of preset `n` ([features](04-features-and-design.md#scenes)), with the stock
`flash_write`. **A factory reset erases these sectors along with the user presets.** The
record is `struct values`, 886 bytes (`_Static_assert`-ed), and it is written only by SAVE.

## 3.10 Things that cost us time (so they cost you less)

* An emWin window that has been deleted still receives a notice for each child that is
  deleted with it. Keep the handle only from `WM_PAINT`/`WM_TOUCH`.
* `change_skin` does not repaint the three value bars; invalidate them yourself.
* A delay model's "sync" switch rewrites its time parameter: apply a scene's parameters
  **twice**.
* A model change in a block makes the saved parameter values of that block meaningless: our
  sector stores the model of each block and forgets that block's differences when it changes.
* `load_preset` is also used for factory presets (numbers ≥ 99): they have no flash sector of
  ours. Check `number < USER_PRESETS` before reading or writing it.
* Ampero Editor knows jack modes 0–2 only. Modes 3 and 4 (LATCH) are reported to it as 1,
  SINGLE FS (`exp_report`, `exp_dump`).
