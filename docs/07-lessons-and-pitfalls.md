# 7. Lessons and pitfalls

Mistakes that were made, near-mistakes caught in time, and constraints that are not obvious from
the code. Each entry says what happened, why it matters and what to do. Read this before changing
anything that touches the editor, the EQ, windows, LEDs or flash.

## The editor closes on unknown model IDs

**What.** Ampero Editor 1.6.0 builds its lists of effect models from its own files. Reading its
program showed that when it synchronises a preset that uses a model ID it does not list, it
dereferences a null pointer and closes. This was found by reading the editor's disassembly; it was
not reproduced in the running program. An independent review of the change caught it before it
was installed on any machine.

**What we had done.** An early private build put all ten Sound Clone slots in the AMP block
(and removed Sound Clone 1–5 from FX1/FX2). It would have made the stock editor close as soon as
the pedal's current preset used a moved model. We had first concluded that unknown IDs were
harmless; they are not.

**Rule.** Do not move, add or renumber effect model IDs. Only the pedal's own arrangement is safe
with the stock editor. If you ever add models, they must also be added to the editor's lists on
every computer, and a patched editor must be undone only while no preset uses them. For the same
reason, **CTRL 4** was dropped: the editor does not know it. Likewise LATCH mode (jack modes 3
and 4) is reported to the editor as SINGLE FS.

## The global EQ and the CTRL states

**What.** V2.2 already processes a global EQ but has no screen for it on the Mini. In stock
firmware the EQ's low gain shares storage with the CTRL 2 state, and the EQ's mid frequency with
CTRL 3 (`0x200089C8`, `0x200089CA`). At every boot the firmware resets out-of-range EQ values to
their defaults (routine at `0x16B44`); then CTRL 2 writes over them again. On the author's pedal
the EQ low gain once read 0 (valid raw values are 100–124).

**Why it matters.** With an invalid value, switching the EQ **on** underflows in the DSP path
and can give an extremely loud or broken sound. Firmware that has no EQ screens cannot switch the
EQ off.

**What we do.** The CTRL states live in our own memory (`0x8009F000`). The EQ screens show the
default for an invalid value, and `eq_enable(1)` replaces every invalid value with its default
before switching on.

**Rules.** Never enable the EQ over USB before reading all eight values and checking them. Before
any rollback to firmware without EQ screens, set **GLOBAL EQ to OFF**. After flashing a build that
has the screens, the EQ is off by default; at 0 dB and volume 50 it should not change the sound.

## A test build froze the real pedal

**What.** Test build 2 of the scene system hung the pedal when leaving the home screen (EDIT and
the other menus). A power cycle recovered it.

**Cause.** Our home-screen callback stored the window handle every time it was called. In emWin, a
window that is being deleted still receives one notice for **each child** deleted with it, *after*
its own `WM_DELETE`. Our code stored the handle again from those notices and then wrote to a
window that no longer existed.

**Fix.** `scene_home` records the handle only from `WM_PAINT` and `WM_TOUCH`, clears it on
`WM_DELETE`, and the periodic routine does not touch the screen right after it was left.

**Why the emulator missed it.** The tests changed state by calling the state-selection routine
directly. After this, the navigation test drives **real touches on the real buttons**, runs the
current screen's periodic routine every millisecond and uses the real stack size. That test
fails on the bad build. **Lesson: a test that cannot fail the way the real thing fails proves
nothing.**

## LEDs

* **State 3 is ours.** The stock scan treats an unknown state as "already drawn", which is what we
  want, and draws an LED again as soon as it leaves state 3. If you invent another state, check
  what the stock scan does with it.
* **Redraw by resetting memory.** The stock LED routine draws only when something changed. To force
  a redraw, reset what it remembers (`LED_SEEN` = `0xFF`, `LED_NORMAL` = 0, the FS1 and FS2 layer
  caches), as `led_redraw()` does.
* **Brightness is software PWM.** It was *not tested on a real LED* for flicker. STATIC and BLINK
  do not use it; users with a visible flicker should use them.
* **TAP TEMPO's flash is hard on purpose** (stock state 2) and ignores ACTIVE LED. Its own choice is TAP LED (state 4 for the pulses); BLINK there keeps the stock flash and is the factory value. The options word had no free bit, so TAP LED has its own word with a tag in the high byte, which makes an unsaved or erased word read as the default.
* Scenes 3 and 4 are reached from the external jack, which has no LED; FS1 and FS2 keep the colours
  of scenes 1 and 2, steady. A first version painted both LEDs with the colour of scene 3/4 and was
  corrected by the tester.

## Settings, flash and what survives a factory reset

* Our options and the global tap tempo live in an unused part of the global settings. It is saved
  with them and **cleared by a factory reset**, so every option returns to its default. This is
  documented as a feature.
* Scene values live in flash sectors the stock firmware never uses. **A factory reset erases
  them with the user presets**, and an update erases user presets. Ampero Editor backups do not
  contain scenes; a preset imported from the editor starts without scenes.
* The scene record is validated by magic, ranges and checksum, and tied to its sector by a stamp
  and a checksum; a mismatch means "no values", never a crash.
* Factory presets (numbers ≥ 99) have no sector of ours: always check `number < USER_PRESETS`.

## Parameters and scenes

* Apply a scene's parameters **twice**: a delay's sync switch rewrites the time that depends on it.
* Never write parameters that an expression pedal moves (`on_pedal()`); they belong to the pedal.
* When a block gets another model, forget that block's differences in every scene
  (`models_follow`), because the old values mean nothing for the new model.
* BASE is what is saved; a scene change after SAVE reloads the preset, so remember the scene to
  return to (`restore`).

## The window system

* `change_skin` does not repaint the value bars; invalidate them.
* After hiding or showing row widgets, invalidate the window or the old text stays painted.
* A text widget's callback is replaced each time the home screen is built (the widget is new
  every time); patch it on every paint (`bpm_patch`), and only if it still holds the stock one.
* The finger that opened a menu must lift before the menu reacts (`armed`), or one touch both
  opens and presses.
* Hold and tap on a button are told apart by time (`HOLD_MS` 550 ms), and the hold must fire from
  the periodic routine while the finger is still down.

## Build and tooling

* **`hsm_bin.py` is the source of truth.** A different clang version may produce different
  machine code from the same C; the hash of the firmware would then differ from the documents.
* **Code space is tight:** 23 of 24 stubs used, about 4.9 KB free in the code window. Plan a
  feature's size before you start; raise `ROM_EXTRA` if you need more stubs.
* **Run test suites one at a time**; they share temporary disassembler files.
* **Do not run `build.py` inside a publishing folder with other files**: it writes the `.bin` next
  to itself, and that file must never be published.
* **Verify the original bytes of every patch**, and for long routines a prefix of their SHA-256.
* There is no Pillow in a default macOS Python; compare images with `cmp` or convert with
  `sips`/ImageMagick.

## Working with a tester and with users

* **Flashing erases presets.** Always say what to export first and how to go back.
* **Show the screens before the build.** A tester will often change their mind after seeing
  them; it costs less than a flash.
* **Tell the truth about testing.** Public text says "approved by the author" and lists the
  features still waiting for hardware confirmation. Pictures are emulator renders, and are
  labelled so.
* **Tunable numbers change.** The ACTIVE LED depth was changed four times in a row by the tester
  (20/50, 10/60, 10/40, then 20/40). The last message wins; keep such numbers in one place.
* **Do not build an option the editor cannot show** (CTRL 4) or an arrangement it cannot read.

## Licence and publication

* Hotone's code is under a non-commercial licence: publish no firmware file, only a patcher that
  holds our differences and refuses any input except the official file.
* Do not use another mod's code or bytes, in any form. This project's scenes were written from the
  behaviour wanted, on the official file.
* Keep personal data out of public files and of requests to outside services.
* Use plain commit messages; do not accept an auto-generated suggestion that was not written for
  the change.
