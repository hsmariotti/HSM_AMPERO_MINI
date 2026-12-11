# 4. Features and design

One section per feature: what the user sees (short; the full description is in
[README.md](../README.md)), **how it works**, where the code is, where its data lives, and
**why it was designed so**. Function names are those in `hsm.c` and `scenes.c`; hook addresses
are in [TECHNICAL.md](../TECHNICAL.md).

Contents: [Scenes](#scenes) · [Scene footswitches, SCENE SWITCH and SCENE TAP](#scene-footswitches-scene-switch-and-scene-tap) ·
[EXP/FS pages](#the-expfs-pages) · [LED colours](#led-colours) · [LED pulse (ACTIVE LED)](#led-pulse-active-led) ·
[FS2 HOLD](#fs2-hold) · [LATCH mode](#latch-mode) · [Global tap tempo and the BPM button](#global-tap-tempo-and-the-bpm-button) ·
[Global EQ](#global-eq) · [The HSM theme](#the-hsm-theme) · [Boot animation and About](#boot-animation-and-about) ·
[The CTRL 2 / CTRL 3 fix](#the-ctrl-2--ctrl-3-fix)

---

## Scenes

**User view.** A preset has BASE and up to three more scenes. Each has its own on/off for the
nine blocks and its own parameter values, a name (14 choices), a colour (7) and is saved with
the preset. On the home screen, a `+ SCENE` button, then four scene buttons; hold one for
the menu (name, colour, copy, clear).

**Data model** (`scenes.c`):

* `struct record` (26 bytes, **inside the preset** at offset `0x154`): magic `0x4854`
  ("TH"), `present` (bit *n* = scene *n* exists; BASE always), `mask[4]` (which blocks are on
  in each scene), `name[4]`, `colour[4]`, `stamp`, `sum`, `check`. `record_ok()` validates
  magic, ranges and the checksum; a preset that fails has no scenes.
* `struct values` (886 bytes, **one flash sector per user preset**, magic `0x5354` "TS"): the
  model of each block and, for scenes 2–4, a bitmask of the parameters that differ from BASE
  plus their values. `stamp` and `sum` in the record tie the record to *its* sector; if they do
  not match (the sector is stale, from an editor import…) only on/off, names and colours
  are used.
* **BASE is the preset itself.** In RAM the preset on stage is whatever scene is playing;
  `base[9][15]` holds BASE's parameters while another scene is on stage.

**How it behaves:**

* `keep()` — "what is on stage belongs to the scene on stage". It first lets blocks whose
  *model* changed start over in every scene (`models_follow`), then, on BASE, captures all
  parameters into `base[]`; on another scene, records only the parameters that differ from
  BASE as overrides (`override()`), skipping parameters an expression pedal moves
  (`on_pedal()`), then stores the block mask. Called before every scene change and before saving.
* `apply(n)` — puts scene *n* into the sound: switches off the blocks that should be off,
  sets every parameter whose value differs through `set_param` (**twice**, because a delay's
  sync switch rewrites its time), switches the blocks that should be on.
* `scene_go`, `scene_create` (copy of the scene on stage, then go), `scene_copy` (copies mask
  and values; copying *into* BASE keeps the other scenes sounding as before), `scene_remove`,
  `scene_step` (next or previous *existing* scene, wrapping).
* **Loading** (`scene_loaded`, called from the `preset_reset` hook on every preset load): the
  stored preset is BASE; read the sector if the preset is a user preset and the record is
  valid; stay on the current scene after a SAVE-triggered reload.
* **Saving** (`scene_saving`, start of `SavePara`): `keep()`, write the sector with a new
  stamp, make the preset that goes to flash BASE again (`write_memory(PRESET, 0)`), and
  remember the scene to come back to after the reload that follows the save.
* **Imports and empty slots** (`scene_import_load`, `scene_default`): a preset sent by Ampero
  Editor, or an empty slot, starts with no scenes (the record is wiped).

**Home screen** (`scene_home`, `buttons_paint`, `preset_paint`, `buttons_touch`):

* the preset name bar is narrowed from 564 to 422 pixels, leaving the last quarter of that row
  to `+ SCENE`; with scenes, the bar and the big text are hidden (`layout_sync`) and four
  buttons are drawn in the row. The big line becomes "PRE / SCENE" (first three letters of the
  preset, then the scene's name or `SCENE n`) in the largest font that fits;
* a touch is tracked in `finger`: down on a button starts a hold timer (`HOLD_MS` 550 ms); lift
  before it = tap (`button_tapped`: go, or create), after = hold (`button_held`: menu). The
  periodic routine (`scene_tick`) fires the hold while the finger is still down.
* the **scene menu** is our own window, a child of the home screen (`menu_open`), laid out by
  `item_box` (items: close, 14 names, 7 colours, 3 "copy to" targets, clear). The finger that
  opened it must lift before the menu reacts (`armed`). CLEAR needs two taps. A footswitch
  closes it.

**Interface colour.** With the HSM theme on, the whole screen takes the colour of the current
scene: `interface_colour()` copies the palette `theme.py` generated for that colour over the
theme's row of the colour table, sets `scene_lit` (the colour of filled bars), calls
`change_skin(HSM)` and invalidates the three value bars, which do not repaint themselves.

**Why it was designed so:**

* *Store the record inside the preset* so that it travels with the stock save and load paths,
  without new hooks for I/O. The drum/looper/tuner rows are the only parameter rows the
  firmware never touches.
* *Store the values apart, in flash the firmware does not use*, because the preset area has no
  room for three more sets of 9 × 15 parameters.
* *Store only differences from BASE*, so changing BASE reaches whatever a scene never touched;
  this is also what lets 886 bytes hold three scenes.
* *Models belong to the whole preset* (a different model makes its parameters meaningless),
  which keeps scene changes to "parameters and on/off" — fast and without audio gaps from
  reloading models.
* *The saved preset is always BASE*, so a plain load, a factory preset or the stock editor
  all see a normal preset.
* *No scenes ⇒ no change.* Presets without a valid record run the stock paths.

**Limits** (documented in the README): models are per preset; preset volume and tap tempo are
per preset; EXP-controlled parameters stay out of scenes; scenes exist only for user presets;
Ampero Editor backups do not carry them; unsaved scene work is lost when changing presets.

---

## Scene footswitches, SCENE SWITCH and SCENE TAP

**Hook:** `fs_entry` at the start of `FS_Process` (`0xD3B4`) → `scene_footswitch(message)`.

* In a preset with scenes (and on the home, edit or locked screens): FS1 click = previous scene,
  FS2 click = next; hold = previous/next preset (not when both switches are pressed).
* **SCENE SWITCH** (option bit 0, default off; needs a jack mode with footswitches): FS1 click
  = scene 1 (BASE), FS2 = scene 2; the external switches, which only send "pressed",
  go to scenes 3 and 4 (`external_switch` + `scene_external_scene`): in **DUAL FS**, FS3 → 3
  and FS4 → 4; in **SINGLE FS** and **LATCH** there is one switch and **SCENE TAP** (bit 4)
  says whether it is scene 3 or 4. A request for a scene that does not exist does nothing.
* **LEDs** (`scene_leds`, hook `led_entry` at `0x1968A`): normally both LEDs show the colour of
  the scene on stage. With SCENE SWITCH, FS1 shows the colour of BASE and FS2 that of scene 2
  (dark if none); the active one is drawn with LED state 3 (pulsing). On scenes 3 and 4, which
  have no LED of their own, FS1 and FS2 stay steady in the colours of 1 and 2.
  `LED_SEEN` is used to redraw only when something changes.

**Why:** a player on a stage wants one press per scene, not "next, next, next". The external
switch is the only extra hardware the jack offers; a single switch can reach only one more
scene, hence SCENE TAP.

---

## The EXP/FS pages

GLOBAL › EXP/FS grew from one page to four. `SCR_PAGE` is 0-based (page 1 = 0).

| Page | Drawn by | Rows |
|---|---|---|
| 1 | stock, or `draw_amp` in LATCH mode | Hotone's EXP/FS settings; MODE bar has four positions (EXP, SINGLE FS, DUAL FS, **LATCH**) |
| 2 | `draw_pedals` | SCENE SWITCH, SCENE TAP (only in SINGLE FS/LATCH with the switch on), FS2 HOLD |
| 3 | `draw_led_pages(2)` | FS1 LED, FS2 LED, GLOBAL LED |
| 4 | `draw_led_pages(3)` | ACTIVE LED, TAP LED |

Mechanics: the hook `hook_exp` (`0x1763A`) lets our code draw instead of the stock one for
pages ≥ 2 and for LATCH mode; `hook_next` (`0x45E7E`) makes the `>` button go through the four
pages; `hook_tap` (`0x45F26`) and `hook_drag` (`0x45F72`) route a tap on the side of a row, or a
drag on a bar, to `ui_tap` / `ui_drag` → `pedal_move`, `led_pages_move`. A page with fewer than
three rows hides the surplus row widgets (`pedal_rows`) and invalidates the window so the old
text is painted over. Settings are changed through `options_set()`, which stores the word,
sets `SAVE_SOON = 10` and asks for a redraw.

All options are one 16-bit word (magic `0x5343`) in the unused part of the global settings:
[bit layout](../TECHNICAL.md#global-settings). A factory reset clears them to the defaults.

---

## LED colours

Three options, 3 bits each (0 = factory colour, 1–7 = the colour list plus one): **FS1 LED** (bits
1–3, the layer opened by holding FS1, default RED), **FS2 LED** (bits 10–12, holding FS2, default
BLUE), **GLOBAL LED** (bits 13–15, both LEDs when nothing is held, default WHITE). The factory
colours of these in Hotone's firmware are green (FS1 layer, CTRL off), flashing blue (FS2 layer)
and cyan (idle). Implementation: the cyan → white default is a two-byte patch at `0x196CE` and
`0x19744`; the two layer blocks are replaced by `fs1_draw` and `fs2_draw`; the idle drawing goes
through `led_idle`, which reads GLOBAL LED. `led_bits()` maps the
colour to the G/R/B channel bits (`RED, GREEN, BLUE, YELLOW, CYAN, PURPLE, WHITE` →
`0x02, 0x01, 0x04, 0x03, 0x05, 0x06, 0x07`). Changing one calls `led_redraw()`, which resets
the memory of the stock LED routine so it redraws. These options do **not** apply in presets with
scenes, where the scene colours rule.

---

## LED pulse (ACTIVE LED)

**Problem.** The LEDs are on or off only (a shift register), yet we want an "active" LED that
breathes in time with the tempo.

**Solution** (`pulse_scan`, hook `led_scan` at `0x19B2C`): the LED scan runs once per
millisecond from a timer interrupt; our function runs first. For each footswitch (channels
0–2 and 3–5) it:

1. looks for channels in the new **state 3** (active) or **state 4** (tap tempo light); if none, resets;
2. keeps `phase`, the millisecond position inside the current beat (`TEMPO_NOW`, minimum
   100 ms);
3. computes the wanted duty cycle from ACTIVE LED (state 3) or TAP LED (state 4): PULSE 1 falls linearly from 100 % to 20 % during the beat,
   PULSE 2 to 40 %, STATIC is 100 %, BLINK is 100 % for the first half of the beat and 0 for
   the second;
4. adds the duty (0–256) to a **sigma-delta accumulator**; the LED is on in this millisecond if
   the accumulator reached 256, which is then subtracted. So 20 % means on one millisecond out
   of five, spread evenly, which the eye reads as a dimmer light;
5. writes the pins with the stock pin routine (`0x268D4`) only when the level changes.

The stock scan sees state 3 as "already drawn" and leaves it alone; when an LED leaves state 3,
the stock scan draws it again.

**Why this design:** no change to the stock driver beyond one hook; the cost is a few dozen
instructions per millisecond; STATIC and BLINK use the same accumulator so there is one code path
and **TAP TEMPO's own hard flash** (stock state 2) is untouched. If flicker is ever visible, STATIC
and BLINK do not use PWM.

**TAP LED** (added after the first v1.0 round). The light of the tap tempo used to ignore every
option. Now it has the same four choices in its own word (`0x20008956`, `0x5400` + mode;
anything else reads as BLINK, which is also the factory value). BLINK keeps the stock flash
(state 2) exactly as before; PULSE 1, PULSE 2 and STATIC use state 4, which `pulse_scan` handles
like state 3 but with TAP LED's value. `fs2_draw` zeroes `LED_APPLIED` for the channel after
drawing state 4 so that every new tap starts a new beat. The stock scan skips every state
above 2, so no stock code had to change.

---

## FS2 HOLD

In a preset **without scenes**, holding FS2 opens a layer where a click on FS2 is the tap tempo.
**FS2 HOLD** (bits 5–6) chooses what that click does in any EXP/FS mode: TAP TEMPO (stock) or
toggle CTRL 1, 2 or 3 (as if a footswitch were assigned to them). Hook `fs2_layer` at
`0x267A2` replaces the stock `b.w` to the tap-tempo routine with a jump to the address returned
by `fs2_layer_target()` (one of four stock routines: tap tempo or the CTRL 1/2/3 toggles).
`fs2_draw` draws the FS2 LED for that layer: what TAP LED says for TAP TEMPO (stock hard flash by default), steady/pulsing (ACTIVE LED)
for the CTRLs depending on whether the CTRL is on (`ctrl1_get/ctrl2_get/ctrl3_get` read the
states). A fourth CTRL was planned and dropped because Ampero Editor does not know a CTRL 4.

---

## LATCH mode

A latching amp footswitch (a switch that stays closed) gives "pressed" when the contact closes
and "released" when it opens. The stock jack logic treats it as a momentary switch. **LATCH
mode** (jack modes 3 and 4 = latch read as FS3 or as FS4) counts **both edges as one click**.

* **Hook** `amp_key` at `0x185DE`: in stock modes the replaced instructions run; in LATCH mode
  `amp_event(event, mode)` accepts only the tip of the plug, only the states 1, 4 and 5,
  ignores the first `AMP_BOOT_MS` (3 s) after power on and anything closer than `AMP_GAP_MS`
  (80 ms) to the previous event (contact bounce), and returns a "pressed" event of FS3 or FS4.
* The range checks of the jack-mode setter and of the boot check accept 3 and 4
  (`0x27838`, `0x16D2A`); the MODE bar has four positions (`0x1768A`); EXP/FS page 1 shows a `>`
  button to reach the new pages (`exp_arrow`, `0x1765E`), and so does I/O page 1 for the EQ
  pages (`0x17290`).
* **Editor compatibility:** `exp_report` and `exp_dump` make Ampero Editor see mode 1 (SINGLE FS)
  when the real mode is 3 or 4.
* The page shows `LATCH AS FS3/FS4` and the function assigned to that footswitch (a list of 23
  stock functions, `load_string(0xa8 + n)`), set through `fs_set`.

It was first called AMP mode; the stock firmware needs nothing else.

---

## Global tap tempo and the BPM button

**Global tap tempo** (GLOBAL › Display page 2, row TAP TEMPO: PRESET / GLOBAL). In stock V2.2 the
tempo is part of each preset; with GLOBAL, one tempo (240–1500 ms) is kept in the settings words
`0x2000894C/4E` (magic `0x5447`).

* Hook `tap_entry` at `0x28AB8` sends **every** request to change the tap tempo through
  `tap_filter(value, caller)`. When the setting is global, the filter looks at the *return
  address of the caller*: requests that merely set a default (the first tap's 500 ms at three
  call sites) are dropped (returns 0); requests that load a tempo from a preset (five call
  sites: preset load, USB preset, …) are answered with the stored global tempo; any other
  caller (a tap, the screen, MIDI) is a new tempo, which is stored (`SAVE_SOON`) and applied.
* `ui_display_tail` adds the row at the end of Display page 2.

**BPM button** (scenes.c): the "BPM: 120" text of the home screen is a widget with its own touch
handling. `bpm_patch()` replaces its callback each time the home screen is built (the widget is
new each time) with `bpm_window`, which turns a touch into one call of `tap_tempo()` — exactly a
press of the TAP footswitch. `finger.bpm` keeps one tap per touch, however the touch reaches us
(window or home screen).

**Why:** a player wants one song tempo across presets; tapping the screen is quicker than
reaching the footswitch.

---

## Global EQ

Hotone's V2.2 already processes a global EQ, with no screen on the Mini. We added **GLOBAL ›
I/O, pages 2 to 4**: an on/off switch, then LOW FREQ, LOW GAIN, MID FREQ, MID Q, MID GAIN,
HIGH FREQ, HIGH GAIN and EQ VOLUME, three rows per page (`draw_eq`, `eq_param(page, n)`).
Values are stored as `value + 100`. `eq_format` shows frequencies in Hz/kHz (a stored value up
to 1000 is Hz; above, steps of 100 Hz), Q in tenths, gains in dB (value − 12) and volume as a
number. `eq_step` moves frequencies by 5 Hz below 200 Hz, 25 Hz up to 1 kHz, 100 Hz up to 5 kHz and
500 Hz above, and the other values by one unit;
`eq_apply` clamps to the stock `eq_min/eq_max` and calls the stock setter, which stores the
value and **sends it to the audio processor**.

**Safety** (see the global EQ hazard in [lessons](07-lessons-and-pitfalls.md)): `eq_value()` shows
the default when a stored value is out of range, and `eq_enable(on)` first replaces **every**
invalid value with its default before switching the EQ on. Never turn it on by writing the flag
yourself. The EQ is global (all presets), not stored per preset.

---

## The HSM theme

A new theme number, 7, in GLOBAL › Display, switched on once at the first boot
(`theme_check`: a mark `0x4D48` in our settings area). The colours come from the boot animation:
navy `#111722`, yellow `#fcb712`, and a deeper `#e5a50f` where white text sits on yellow.

How it is built:

* **Colour table**: the stock table (7 themes × 32 colours at `0x800044C0`) is copied into our
  tables window with an eighth row, the HSM one, appended, and the three literals that refer to
  the stock table (`COLOR_LITERALS`) are repointed to the copy. The theme field of GLOBAL ›
  Display is allowed to go up to 7 and the range check when the settings are loaded becomes
  `theme_check`.
* **Dark pictures** (icons, TEMPO/VOLUME, the power button, expression-pedal calibration, the (c)
  of the About screen): their backgrounds are almost black in stock; `theme_images` repaints the
  pictures *in memory* with a table of colour swaps (emWin 16-bit RLE and 24-bit raw formats are
  both handled) when the theme is chosen, and restores them exactly when another is chosen.
  The cache lines are cleaned (`DCCMVAC`) so the display sees the change.
* **Hand-drawn controls and backgrounds** are hooked at the places the stock code writes colours
  directly (`theme_paint_bg`, `theme_paint_inner`, `theme_looper_bg`, `theme_dialog_bg`, …) and
  get their colours from `theme_color(which)`.
* **Rename keyboard**: the HSM keys are the Gold theme's keys repainted.
* **Lower fields of the home screen** (`theme_home_paint`, `theme_slider_thumb`,
  `theme_bar_props`): the preset row is drawn like the top buttons (dark gold, rounded corners,
  yellow border, white text) because white text on bright yellow was hard to read; the three quick
  access parameters have no box of their own, only a value bar.
* **Per-scene palettes**: `theme.py` writes one palette for each scene colour; `scenes.c` copies
  the right one over the row (see Scenes).

---

## Boot animation and About

`build.py` replaces Hotone's boot animation (a GIF, 608,828 bytes) with `hsm_boot_v1.0.gif`
(800×480, 13,554 bytes) and patches the size literal at `0x208D8`. The firmware's own animation
player plays it unchanged, which is also what the emulator verified (all 33 frames).
**GLOBAL › About** shows `HSM STUDIO v1.0`: the string for the "Firmware Version" label is
replaced in all nine languages (they all point to our string at `0x8009F800`) and the
`V2.2` suffix is zeroed. The version Ampero Editor reads over USB comes from elsewhere and stays
V2.2.

---

## The CTRL 2 / CTRL 3 fix

In stock V2.2 the on/off state of CTRL 2 and CTRL 3 lives at `0x200089C8`/`0x200089CA`, in the
same block as the global EQ's parameters, so the two overlapped. With EQ screens that can write
there, this had to be fixed: the four literal pools of
`GetCTRL2_FS`, `GetCTRL3_FS`, `SetCTRL2_FS` and `SetCTRL3_FS` (`0x13A14`, `0x13A24`, `0x2727C`,
`0x272DC`) point to our `0x8009F000` (two u16). `preset_reset` (hook at `0x22E9C`) puts both back
to off on every preset load. After flashing, the EQ must be switched off before returning to
another firmware (see lessons).
