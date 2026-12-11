# 9. Roadmap and open questions

Nothing here is a promise. It is a map of what is unfinished, what was tried and dropped (so
you do not repeat it), and what the tight spots of the current design are.

## 9.1 Waiting for confirmation on hardware

Verified only by emulation (the author approved v1.0 as a whole on the pedal, scenes included):

| Feature | What to try |
|---|---|
| **LATCH mode** with a real latching external switch | each contact change is one click, including booting with the switch in either position; both FS3 and FS4 modes |
| **SCENE SWITCH** with a real external footswitch | DUAL FS (FS3 → scene 3, FS4 → scene 4), SINGLE FS and LATCH with SCENE TAP |
| **Global tap tempo** | the tempo survives preset changes; the first tap does not reset it; a preset received over USB does not replace it |
| **Global EQ** | at 0 dB / volume 50 it does not change the sound; every control audibly does what it says; **EQ OFF before a rollback** |
| **ACTIVE LED pulse** | no visible flicker on the real LED; if there is, PULSE 2, STATIC or BLINK |
| **TAP LED** | on the real LED: PULSE 1, PULSE 2 and STATIC in the FS2 hold layer with FS2 HOLD on TAP TEMPO (flicker, and the beat restarting on each tap); the setting survives a power cycle; a factory reset returns it to BLINK |
| **Scene changes** | no audio clicks when changing scenes with delay or reverb tails |

Reports, with the firmware hash, steps and result, are the most valuable contribution.

## 9.2 Known imperfections

* **A stale comment** in `scenes.c` (`LED_PULSE`, "100% to 30%") says 30 %. The real depths are 20 %
  (PULSE 1) and 40 % (PULSE 2), as documented everywhere else. It was left alone because any change
  to a source file changes `SOURCE_SHA256` in `hsm_bin.py`; fix it together with the next real
  change, and run `assemble.py`.
* The recovery path "enter update mode again and flash the official file" has **not been tested
  with a broken firmware** (the README says so).
* Scenes are not in Ampero Editor backups, and a preset imported from the editor clears the scenes
  of its slot.
* Unsaved scene work is lost when changing preset (as with any unsaved edit).

## 9.3 Hard limits of the design

* **Models belong to the whole preset.** A scene cannot use a different amp model. Allowing it
  would mean reloading models on every scene change, with the audio gap and the DSP load that
  implies; it was left out on purpose.
* **Preset volume and tap tempo** are per preset (use block volumes for a louder solo).
* **Expression-pedal parameters** stay out of scenes by design.
* **Code space:** 23 of 24 stubs used; about 4.9 KB left in the code window
  (`0x80093000`…`0x80099000`). `ROM_EXTRA` can be raised, and the tables window
  (`0x80099000`…`0x8009F000`) is shared with the theme. The boot animation could be made smaller
  still.
* **The audio processor** is a separate firmware (segments 1–3) that we do not modify. Anything that
  needs a new DSP effect is out of scope.
* **Flash:** one sector per user preset for scene values; 99 sectors from `0x786000`.

## 9.4 Tried and dropped (do not repeat without a new idea)

| Idea | Why it stopped |
|---|---|
| All ten Sound Clone slots in the AMP block | Ampero Editor closes on unknown model IDs |
| Every effect available in FX1, FX2 and FX3 | not a simple change; same editor constraint |
| More IR slots in the CAB block | the stock editor offers only ten on the Mini |
| Sending model lists from the pedal to the editor | the editor reads its own files only |
| A custom editor for macOS and Linux; a Linux setup for the official editor | looked into, set aside; not part of this project |
| **CTRL 4** | Ampero Editor does not know it |
| Both LEDs in the colour of scene 3/4 | scenes 3/4 are reached from a jack that has no LED; FS1/FS2 keep the colours of scenes 1/2 |
| Scenes with LFO, XY pads, drum patterns, loop sync | out of the agreed first scope of the scene system |

## 9.5 Ideas that look feasible

(Each would need the verification of [docs/05](05-testing-and-emulator.md) first.)

* **More tunables in GLOBAL › EXP/FS**, now that the page structure and the options word exist.
  The 16-bit word is full ([bit layout](../TECHNICAL.md#global-settings): bits 0–8 and 10–15 are in
  use, and bit 9 stays reserved because earlier test builds left data there); a second word in the
  unused settings area, with its own magic number, is the clean way.
* **Scene commands from MIDI** (the tap-tempo filter shows how to intercept a request by who
  made it).
* **More of the test harness.** The emulator and the main suites are now in
  [`tools/emulator/`](../tools/emulator/README.md) and take the user's own official file as
  input. Still private: the check that searches the build for byte sequences of another
  community mod (it needs that mod's file), and the older suites of earlier test builds.
  Welcome: a Linux/Windows setup (only macOS was tried), and suites for the parts the
  emulator cannot reach yet.
* **Windows/Linux support for the boot-animation generator** (it uses `sips` and ImageMagick;
  building the firmware itself already needs only Python).
* **Translations** of the README.

## 9.6 Questions for the owner

* The version number of the next feature round (everything so far is `1.0`; see
  [release process](06-release-process.md#61-what-a-release-is)).
* Whether Hotone has any objection to tools that read their firmware from the user's own disk
  (none is known; the repository contains no Hotone data, and `tools/emulator/README.md` lists
  what must never be published). Asking them would settle it.
* Whether the licence text Hotone published (marked as a draft for legal review) has changed.
