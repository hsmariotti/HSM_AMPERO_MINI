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
| Footswitches in a preset with scenes | FS1 / FS2 tap: previous / next scene | the same, or with **SCENE SWITCH** **FS1 to FS4 = scenes 1 to 4** (an external pedal reaches scene 3 or 4) |
| Footswitch LEDs, normal role | cyan | **white**, or the colour you pick (**GLOBAL LED**) |
| LED of the layer opened by holding FS1 | green off, red on | **your FS1 LED colour (red), steady off, pulsing at the tap tempo on** |
| LED of the layer opened by holding FS2 | blue, flashing | **your FS2 LED colour (blue)**, same flashing for TAP TEMPO unless you change **TAP LED** |
| Click on FS2 in that layer | tap tempo | **FS2 HOLD: TAP TEMPO, CTRL 1, CTRL 2 or CTRL 3** |
| How an active LED looks | n/a | **ACTIVE LED: PULSE 1, PULSE 2, STATIC or BLINK** |
| How the tap tempo light looks | flashing | **TAP LED: PULSE 1, PULSE 2, STATIC or BLINK** (BLINK is Hotone's flash) |
| EXP/FS jack | EXP, Single FS, Dual FS | the same, plus **LATCH** (latching amp footswitch) |
| GLOBAL › EXP/FS | one page | **four pages** (> and <) |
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
* Both LEDs show the colour of the current scene, steady. With the HSM theme, the
  yellow of the whole interface takes that colour.
* **SCENE SWITCH** changes the footswitches and the LEDs; see the next block. With it
  OFF (the default), everything is as described above.

**SCENE SWITCH** (GLOBAL › EXP/FS › page 2; default OFF)

With it ON, in a preset with scenes, the footswitches go straight to a scene:

| EXP/FS mode | FS1 | FS2 | External footswitch |
|---|---|---|---|
| DUAL FS | scene 1 (BASE) | scene 2 | FS3: scene 3, FS4: scene 4 |
| SINGLE FS | scene 1 | scene 2 | scene 3 or 4, as **SCENE TAP** says |
| LATCH, as FS3 | scene 1 | scene 2 | scene 3 or 4, as **SCENE TAP** says |
| LATCH, as FS4 | scene 1 | scene 2 | scene 3 or 4, as **SCENE TAP** says |
| EXP | (the page says **NEEDS A FS MODE**) | | |

* **SCENE TAP: SCENE 3 / SCENE 4** (default SCENE 3) is shown only while SCENE SWITCH is
  ON in SINGLE FS or LATCH, the modes with one external footswitch. In DUAL FS the two
  external footswitches take scenes 3 and 4.
* A tap on FS1 / FS2 acts when the switch is released. **Holding FS1 / FS2 still goes to
  the previous / next preset.**
* A scene that does not exist is ignored.
* Presets without scenes, SCENE SWITCH OFF and EXP mode behave as before.
* **LEDs:** FS1 shows the colour of BASE and FS2 the colour of scene 2 (dark if the
  preset has no scene 2). The active one pulses (see ACTIVE LED in section 2). On
  scenes 3 and 4 the external pedal has no LED, so FS1 and FS2 **keep the colours of
  scenes 1 and 2 and stay steady**; only the colour of the screen follows scene 3 or 4.
  The scene colours ignore the FS1 LED, FS2 LED and GLOBAL LED options.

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

## 2. Footswitch LEDs, FS2 HOLD and the new EXP/FS pages

**GLOBAL › EXP/FS** now has **four pages**: **>** (bottom right) goes to the next one and
**<** goes back. Everything is stored in the pedal's settings, and a factory reset
returns it to the defaults.

| Page | Fields | Defaults |
|---|---|---|
| 1 | Hotone's own (jack mode and so on) plus LATCH, section 5 | |
| 2 | SCENE SWITCH, SCENE TAP, FS2 HOLD | OFF, SCENE 3, TAP TEMPO |
| 3 | FS1 LED, FS2 LED, GLOBAL LED | RED, BLUE, WHITE |
| 4 | ACTIVE LED, TAP LED | PULSE 1, BLINK |

In presets with scenes both LEDs show the scene colours (see Scenes). In the others:

| Situation | Hotone V2.2 | HSM STUDIO v1.0 |
|---|---|---|
| Normal footswitch role, both LEDs (home screen, tuner, drums) | cyan | **white** (**GLOBAL LED**) |
| Layer opened by holding FS1, CTRL off | green | **red, steady** (**FS1 LED**) |
| Same layer, CTRL on | red, steady | **pulsing at the tap tempo** (**ACTIVE LED**) |
| Layer opened by holding FS2 | blue, flashing | **blue** (**FS2 LED**), flashing for TAP TEMPO as before (or as **TAP LED** says) |

When the tap tempo changes, the pulsing and the flashing follow it.

**Page 3: colours.** RED, GREEN, BLUE, YELLOW, CYAN, PURPLE or WHITE:

| Field | Changes | Default |
|---|---|---|
| FS1 LED | the LED of the layer opened by holding FS1 | RED |
| FS2 LED | the LED of the layer opened by holding FS2 | BLUE |
| GLOBAL LED | both LEDs when nothing is held (normal role) | WHITE |

A change shows as soon as you leave GLOBAL. Presets with scenes keep using the scene
colours.

![The LED colours on page 3](images/screens/exp-fs-led-colours.png)

**Page 4: ACTIVE LED and TAP LED.** ACTIVE LED applies to everything that is *active*: the scene that is
playing (with SCENE SWITCH, BASE and scene 2), a CTRL that is on in the layer of FS1, and a
CTRL that is on in the layer of FS2 (when FS2 HOLD is a CTRL).

| Value | The LED |
|---|---|
| **PULSE 1** | falls from 100% to 20% on every beat of the tap tempo and jumps back to 100% |
| **PULSE 2** | the same, falling to 40% |
| **STATIC** | stays on, with no pulse or blink |
| **BLINK** | hard on and off, half a beat each |

* The LEDs only know on and off, so the pulse is made by switching them on and off
  very fast (software, about 1 kHz). If you notice flicker, use STATIC or BLINK.
* **TAP TEMPO** (FS2 HOLD, below) is not an *active* LED: its light has its own field, **TAP LED**.

**TAP LED** takes the same four values for the light of the tap tempo (the FS2 LED in the layer
opened by holding FS2, with FS2 HOLD on TAP TEMPO), whatever ACTIVE LED is:

| Value | The tap tempo light |
|---|---|
| **BLINK** (default) | Hotone's own hard flash, half a beat on and half off |
| **PULSE 1** | falls from 100% to 20% on every beat, then jumps back to 100% |
| **PULSE 2** | the same, falling to 40% |
| **STATIC** | stays on |

A new tap starts a new beat. The colour is still the one of FS2 LED. The default does not
change anything compared with the previous v1.0 build.

![ACTIVE LED and TAP LED on page 4](images/screens/exp-fs-active-led.png)

**Page 2: FS2 HOLD.** Only in a preset **without scenes**: holding FS2 opens a layer in
which, in Hotone's firmware, a click on FS2 is the tap tempo. FS2 HOLD says what that click
does, in **every** EXP/FS mode:

| Value | A click on FS2 in that layer | LED of FS2 |
|---|---|---|
| TAP TEMPO (default) | tap tempo, as Hotone | what **TAP LED** says (default BLINK: flashes hard at the tempo) |
| CTRL 1, CTRL 2, CTRL 3 | acts as any footswitch assigned to that CTRL (it switches the blocks it points to in CTRL/EXP › CTRL Settings) | steady when off, pulsing when on |

CTRL 4 is not offered: Ampero Editor does not know it. In a preset with scenes, holding FS2
still goes to the next preset.

![FS2 HOLD set to CTRL 2](images/screens/exp-fs-fs2-hold.png)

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
  14 KB). The freed memory holds the new code (about 19 KB) and the theme tables.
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
  the footswitches (behaviour, saving and loading, changing screens); the SCENE SWITCH,
  SCENE TAP, FS2 HOLD and LED options, with their pages, footswitch actions and the
  LEDs' output; and, compared with the official V2.2, package layout and every changed byte,
  LEDs, LATCH mode, global tap tempo, global EQ screens and limits, and the theme (more
  than 20,000 automated checks).
  The screens on this page are drawn by the firmware in the same emulator. Hardware
  and the audio processor are simulated.
* **On a real pedal:** the author has flashed this exact build and approved it,
  scenes included.
* **Still waiting for specific confirmation on a real pedal:** LATCH mode and SCENE
  SWITCH with a real external footswitch, global tap tempo and the sound of the global
  EQ. Small visual imperfections are possible, and so is a visible flicker in the LED
  pulse (STATIC and BLINK avoid it).

Reports are welcome in the repository's **Issues**.

## Disclaimer

This is unofficial firmware, not affiliated with, endorsed by or supported by
Hotone. It is supplied **as is, without any warranty**. You decide to install it and
you carry the whole risk: **HSM Studio and the author are not responsible for any
damage to pedals or other equipment, loss of data, or any other loss resulting from
the firmware update or from the use of this firmware.**
