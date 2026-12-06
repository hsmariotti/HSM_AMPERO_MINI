# HSM STUDIO v1.0: every change compared with Hotone's V2.2

This is the complete list of what is different between **Hotone's official Ampero
Mini V2.2 firmware** and **HSM STUDIO v1.0**. Anything not listed here is meant to
behave as Hotone made it.

> [!WARNING]
> **At your own risk.** The author has flashed this exact build on a real Ampero
> Mini; some functions are still waiting for specific confirmation on hardware (see
> the end of this page). HSM Studio and the author accept **no responsibility or
> liability for any damage to your pedal** or other equipment, lost presets or data,
> malfunction, failure to start or loss of warranty caused by updating or using this
> firmware.

## At a glance

| Area | Hotone V2.2 | HSM STUDIO v1.0 |
|---|---|---|
| Scenes | none | **BASE and three more in every preset** |
| Screen themes | seven | the same seven, plus **HSM** (navy and yellow) |
| Boot animation | Hotone | **HSM Studio**, with the firmware version |
| About screen | firmware version V2.2 | **HSM STUDIO v1.0** |
| Footswitch LEDs, normal role | cyan | **white** |
| LED of the CTRL layer on FS1 | green off, red on | **red off, red flashing at the tap tempo on** |
| EXP/FS jack | EXP, Single FS, Dual FS | the same, plus **LATCH** (latching amp footswitch) |
| Tap tempo | follows each preset | PRESET as before, or **one GLOBAL tempo** |
| BPM on the home screen | text only | **a button: tap it with your finger as a tap tempo** |
| Global EQ | processed, but no screen on the Mini | **three pages of controls** |
| CTRL 2 / CTRL 3 states | share memory with the global EQ | **own memory**, off at every preset load |

## Scenes

A preset has **BASE** and up to **three more scenes** (scene 2, 3 and 4).

**What a scene keeps**

* the on/off of the nine effect blocks;
* the parameter values of those blocks;
* a name and a colour, if you choose them.

BASE is the preset itself. The other scenes keep only the parameters in which they
differ from it, so a later change in BASE reaches whatever a scene never touched.
Block models, block order, preset volume and tap tempo belong to the whole preset.

**Home screen**

* A preset without scenes keeps Hotone's display; the preset name bar takes three
  quarters of its row and a **+ SCENE** button takes the rest.
* With scenes, the bar makes room for four scene buttons. Above them, in large
  letters: on BASE, the preset name; on the other scenes, the first three letters of
  the preset name and the scene's name or **SCENE n**. The preset number is not shown
  while scenes are in use, which leaves room for bigger letters.
* Tap a button to go to a scene, or to create it from the one playing. Hold it for
  the scene menu.

**Scene menu**

* **NAME:** CLEAN, DRIVE, DIST, BGMFF, FUZZ, 8FUZZ, SOLO, 8CTVE, CHRUS, PHASR, FLNGR,
  TREML, DELAY, RVERB. Tap the marked name again to remove it.
* **COLOR:** cyan, yellow, red, purple, green, blue, white. Without a choice: BASE
  cyan, scene 2 yellow, scene 3 red, scene 4 purple.
* **COPY THIS SCENE TO:** blocks and values go to another scene, creating it if
  empty; it keeps its own name and colour.
* **CLEAR:** removes the scene after a second tap. BASE cannot be cleared; when the
  last other scene goes, the preset name bar returns.

**Footswitches, LEDs and colours** (presets with scenes only)

* FS1 / FS2, tap: previous / next scene. Hold: previous / next preset.
* The CTRL and TAP layers of the footswitches are not available in these presets.
* Both LEDs show the colour of the current scene. With the HSM theme, the yellow of
  the whole interface takes that colour.

**Saving**

* **SAVE** writes the scenes with the preset, and you stay on the scene you were.
* Loading a preset starts on BASE. Without SAVE, changes are lost when you change
  presets.
* On/off, names and colours are stored inside the preset; parameter values in one
  flash sector per user preset (P01 to P33), in an area V2.2 does not use. A factory
  reset erases them with the user presets.
* **Ampero Editor backups do not carry scenes**, and importing a preset from the
  editor clears the scenes of that position.
* A parameter assigned to the expression pedal follows the pedal and stays out of
  the scenes. Giving a block another model makes it start over in every scene.

| Without scenes | BASE | Scene 3, named SOLO |
|---|---|---|
| ![Home screen without scenes](images/screens/home-hsm.png) | ![Scene BASE](images/screens/scene-base.png) | ![Scene 3 in red](images/screens/scene-3.png) |

![Scene menu](images/screens/scene-menu.png)

## 1. Boot animation and name

* New HSM Studio boot animation, 800 × 480: the letters H, S and M rise into place
  and STUDIO is painted from left to right. "Firmware v1.0" is written in the corner.
* **GLOBAL › About** shows `HSM STUDIO v1.0`, in every interface language.
* Over USB the pedal still reports version 2.2, so Ampero Editor behaves as with the
  official firmware.

![HSM Studio boot animation](images/boot.gif)

![About screen showing HSM STUDIO v1.0](images/screens/about.png)

## 2. New footswitch LEDs

In presets with scenes both LEDs show the scene colour. In the others:

| Situation | Hotone V2.2 | HSM STUDIO v1.0 |
|---|---|---|
| Normal footswitch role, both LEDs (home screen, tuner, drums) | cyan | **white** |
| CTRL layer on FS1 (hold FS1), CTRL off | green | **red, steady** |
| CTRL layer on FS1, CTRL on | red, steady | **red, flashing once per beat of the tap tempo** |
| TAP layer on FS2 (hold FS2) | blue, flashing | unchanged |

When the tap tempo changes, the flashing follows it.

## 3. Global EQ

The V2.2 firmware already processes a global EQ, but the Ampero Mini offers no
screen for it. HSM STUDIO adds one: **GLOBAL › I/O**, then **>** for pages 2 to 4.
Touch the sides of a row to step the value, or drag its bar.

| Page | Field | Range | Default |
|---|---|---|---|
| 2 | GLOBAL EQ | ON / OFF | **OFF** |
| 2 | LOW FREQ | 20 Hz to 20 kHz | 100 Hz |
| 2 | LOW GAIN | −12 to +12 dB | 0 dB |
| 3 | MID FREQ | 20 Hz to 20 kHz | 1.0 kHz |
| 3 | MID Q | 0.1 to 10.0 | 0.7 |
| 3 | MID GAIN | −12 to +12 dB | 0 dB |
| 4 | HIGH FREQ | 20 Hz to 20 kHz | 5.0 kHz |
| 4 | HIGH GAIN | −12 to +12 dB | 0 dB |
| 4 | EQ VOLUME | 0 to 100 | 50 |

* Frequency steps: 5 Hz up to 200 Hz, 25 Hz up to 1 kHz, 100 Hz up to 5 kHz and
  500 Hz up to 20 kHz.
* Stored values that are out of range are replaced by the defaults before the EQ can
  be switched on.
* The first time, try it at **low volume**.

| Page 2 | Page 3 | Page 4 |
|---|---|---|
| ![Global EQ, page 2](images/screens/global-eq-1.png) | ![Global EQ, page 3](images/screens/global-eq-2.png) | ![Global EQ, page 4](images/screens/global-eq-3.png) |

> [!IMPORTANT]
> **Set GLOBAL EQ to OFF before flashing any other firmware, including Hotone's.**
> Firmware without these screens cannot switch it off.

## 4. Tap tempo: global, and a BPM button on the screen

**GLOBAL › Display › page 2 › TAP TEMPO: PRESET or GLOBAL.** The default is PRESET,
which is the stock behaviour.

In **GLOBAL** there is a single tempo:

* it stays when you change presets, and after power off;
* tapping, the touch screen, MIDI and the editor change it;
* loading, importing or restoring presets does not change it;
* the first tap no longer jumps to 500 ms before your second tap;
* if you save a preset while in GLOBAL, the global tempo is stored in that preset;
* it covers 40 to 250 BPM (1500 to 240 ms);
* a factory reset returns to PRESET.

![TAP TEMPO set to GLOBAL](images/screens/tap-global.png)

**BPM button on the home screen**

* The **BPM** text beside the HOLD button is now a button: touching it is one tap of
  the tap tempo, exactly as the TAP footswitch does it (the same measuring, limits and
  restart after a pause, and the global tempo when TAP TEMPO is GLOBAL).
* It works on the home screen, with or without scenes. While the screen is locked
  with HOLD it does nothing.
* A finger that slides over the text still counts as one tap. The layout is the same
  as before.
## 5. LATCH mode for a latching amp footswitch - you can use your amp footswitch to activate new features

Many amp channel switches are simple **latching** one button pedals with a TS plug.
They do not fit Hotone's momentary footswitch modes. LATCH mode makes them work.

**GLOBAL › EXP/FS**

| Field | Meaning |
|---|---|
| MODE | EXP, Single FS, Dual FS or **LATCH** |
| LATCH AS | the pedal acts as external footswitch **FS3** or **FS4** |
| FS3 TAP / FS4 TAP | the function triggered by each click |

* **Every change of the switch is one click**, whether the contact closes or opens.
  There is no "hold" function.
* Available functions: CTRL 1, CTRL 2, CTRL 3, Looper Rec/Play, Looper Stop, Looper,
  Drum On/Off, Drum, Tuner, Bank+, Bank−, Tap Tempo, Patch+, Patch−, FX1, FX2, AMP,
  NR, CAB, EQ, FX3, DLY and RVB On/Off.
* The function is the same FS3 TAP / FS4 TAP setting used by Hotone's footswitch
  modes.
* The light on the amp footswitch only shows the position of its latch, not the
  state in the pedal.
* The switch is ignored during the first 3 seconds after power on, and changes less
  than 80 ms apart count as one (contact bounce). Plugging or unplugging may count
  as a click.
* Only the tip contact of the plug is used.
* The mode is kept after power off.
* Ampero Editor shows LATCH mode as "Single FS". Choosing a jack mode in the editor
  leaves LATCH mode.

![LATCH mode in GLOBAL, EXP/FS](images/screens/amp-mode.png)

## 6. Fix: CTRL 2 and CTRL 3

In V2.2 the on/off states of CTRL 2 and CTRL 3 use the same memory as the global EQ.
They now have their own memory, so one cannot disturb the other, and both start off
at power on and every time a preset is loaded.

## 7. Under the hood

* Built directly from Hotone's official V2.2; the build refuses any other file
  (SHA-256 check) and checks the original bytes before each patch.
* The main program, which has no free space, is extended by 192 bytes to hold long
  jumps.
* Hotone's boot animation (about 600 KB) is replaced by a much smaller one (about
  14 KB). The freed memory holds the new code (about 16 KB) and the theme tables.
* The **audio processor firmware and the resource data are not touched**: they are
  identical to V2.2, byte for byte.

Addresses and hooks are listed in [TECHNICAL.md](TECHNICAL.md); all source is in
[`firmware/`](firmware).

## What does not change

Effects, amp models and their sound; Sound Clone and IR slots; presets without
scenes; looper; drum machine; tuner; MIDI; USB audio. **The regular Ampero Editor
is used without any modification.**

## What has been verified, and what has not

* **Verified in an emulator:** scenes and the BPM button, by touching the screen and
  the footswitches (behaviour, saving and loading, changing screens); and, compared with the official
  V2.2, package layout and every changed byte, LEDs, LATCH mode, global tap tempo,
  global EQ screens and limits, and the theme (more than 20,000 automated checks).
  The screens on this page are drawn by the firmware in the same emulator. Hardware
  and the audio processor are simulated.
* **On a real pedal:** the author has flashed this exact build and approved it,
  scenes included.
* **Still waiting for specific confirmation on a real pedal:** LATCH mode with a real
  footswitch, global tap tempo and the sound of the global EQ. Small visual
  imperfections are possible.

Reports are welcome in the repository's **Issues**.

## Disclaimer

This is unofficial firmware, not affiliated with, endorsed by or supported by
Hotone. It is supplied **as is, without any warranty**. You decide to install it and
you carry the whole risk: **HSM Studio and the author are not responsible for any
damage to pedals or other equipment, loss of data, or any other loss resulting from
the firmware update or from the use of this firmware.**
