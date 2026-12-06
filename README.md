# Hotone Ampero Mini custom firmware: HSM STUDIO

**[About the project at hsmdesign.tech/studio](https://hsmdesign.tech/studio/)**

**HSM STUDIO** is a free, unofficial custom firmware for the **Hotone Ampero
Mini**, built from Hotone's official **V2.2** firmware. Made by a musician for
other musicians, to unlock a few more tools in a great little pedal: **scenes**, a
new screen theme, a **LATCH** mode for a latching amp footswitch, global tap tempo with
a BPM button on the screen, global EQ and new LEDs.

![HSM STUDIO home screen with four scenes on the Ampero Mini](images/screens/scene-2.png)

> [!CAUTION]
> **Disclaimer: you update your pedal entirely at your own risk.** HSM Studio and
> the author accept **no responsibility or liability for any damage to your pedal**
> or other equipment, lost presets or data, malfunction, failure to start or loss of
> warranty caused by updating or using this firmware.

This project is **not affiliated with, endorsed by or supported by Hotone**.

## Get HSM STUDIO v1.0

No firmware file is distributed here. You build it from your own copy of Hotone's
official one, in your browser:

1. Download the official **Ampero Mini V2.2** firmware from Hotone's website.
2. Open the builder at **[hsmdesign.tech/studio](https://hsmdesign.tech/studio/)**,
   or download [`patcher.html`](patcher.html) from this repository and open it on
   your computer (it works offline).
3. Choose Hotone's `.zip` as downloaded, or the `.bin` inside it. Nothing is
   uploaded. Save `HSM_AMPERO_MINI_v1.0.bin`.

With Python 3 you can build it from the sources instead:

```
python3 firmware/build.py "Ampero Mini_firmware_V2.2.bin"
```

| File | SHA-256 |
|---|---|
| Official `Ampero Mini_firmware_V2.2.bin` | `2928e3ca297cce1759944418cb91ce73a936a6b35032219086b652c3708c6f7c` |
| `HSM_AMPERO_MINI_v1.0.bin` | `27858253758d5c9f205848be00b6498581d46718965dd01607816f6b47fb4536` |

## Installing

**Flashing erases your user presets.**

1. In Ampero Editor, use **Export All Patches**. Write down your GLOBAL settings and
   keep your IR and Sound Clone files. If your pedal has a GLOBAL EQ screen, set it
   to **OFF**.
2. Close the editor. Unplug power and USB.
3. Hold **footswitch 1** while connecting power, then connect USB (directly, no
   hub).
4. Open Ampero Editor, click **Update** and choose `HSM_AMPERO_MINI_v1.0.bin`.
5. Wait for the success message, power cycle the pedal and import your backup.

## All changes compared with Hotone's V2.2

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

**Every change in full detail, with all settings, ranges and defaults:
[CHANGES.md](CHANGES.md).**

## Scenes

*About the pictures: every screen on this page was drawn by the firmware itself,
running in a computer emulator with a demo preset. They are not photographs;
colours on the pedal's LCD can look a little different.*

A preset has **BASE** and up to **three more scenes**. Each scene has its own on/off
of the effect blocks and its own parameter values, and is saved with the preset.
Each one has a colour: both footswitch LEDs show it, and with the HSM theme **the
whole interface changes colour with the current scene**, so one look at the floor
tells you where you are on stage.

| BASE: cyan | Scene 2: yellow |
|---|---|
| ![Scene BASE in cyan](images/screens/scene-base.png) | ![Scene 2 in yellow, named DRIVE](images/screens/scene-2.png) |
| **Scene 3: red** | **Scene 4: purple** |
| ![Scene 3 in red, named SOLO](images/screens/scene-3.png) | ![Scene 4 in purple, without a name](images/screens/scene-4.png) |

On **BASE** the screen shows the preset name. On the other scenes it shows the
first three letters of the preset name and the scene's name or number, such as
**MS8 / SOLO** or **MS8 / SCENE 4**. The preset number is not shown while scenes are
in use, so the names can be bigger.

### Creating and using scenes

A preset without scenes looks as usual, with the preset name bar and a
**+ SCENE** button beside it.

![Preset without scenes: preset name bar and + SCENE button](images/screens/home-hsm.png)

| Gesture | Result |
|---|---|
| Tap **+ SCENE** | creates scene 2, equal to what is playing, and goes there |
| Hold **+ SCENE** | creates scene 2 and opens its menu |
| Tap an empty scene button | creates that scene, equal to what is playing, and goes there |
| Tap a scene button | goes to that scene |
| Hold a scene button | opens the scene menu |
| Turn a control or switch a block | belongs to the scene that is playing |
| **SAVE** | stores the scenes with the preset |

**BASE is the preset itself.** The other scenes keep only what you changed in them:
change something in BASE that a scene never touched, and the scene follows.

### Scene menu

![Scene menu with names, colours, copy and clear](images/screens/scene-menu.png)

| Option | Result |
|---|---|
| NAME | CLEAN, DRIVE, DIST, BGMFF, FUZZ, 8FUZZ, SOLO, 8CTVE, CHRUS, PHASR, FLNGR, TREML, DELAY or RVERB; tap the marked name again to remove it |
| COLOR | cyan, yellow, red, purple, green, blue or white |
| COPY THIS SCENE TO | copies blocks and values to another scene, creating it if empty |
| CLEAR SCENE | removes the scene; asks for a second tap. BASE cannot be cleared |
| CLOSE | closes the menu (a footswitch also closes it) |

The interface follows the scene on every screen:

![Effect chain screen in the colour of the red scene](images/screens/scene-edit.png)

### Footswitches in a preset with scenes

| Footswitch | Result |
|---|---|
| FS1, tap | previous scene |
| FS2, tap | next scene |
| FS1, hold | previous preset |
| FS2, hold | next preset |

In these presets the CTRL layer (hold FS1) and the TAP layer (hold FS2) are not
available. **Presets without scenes work exactly as before.**

### Limits

* Block models and their order belong to the whole preset. Giving a block another
  model makes that block start over, equal in every scene.
* Preset volume and tap tempo belong to the whole preset. For a louder solo, use the
  volume of the amp or of a block.
* A control assigned to the expression pedal follows the pedal and stays out of the
  scenes.
* Scenes are for the user presets (P01 to P33).
* **Ampero Editor backups do not carry scenes**, and importing a preset from the
  editor clears the scenes of that position.
* Without **SAVE**, what you did in the scenes is lost when you change presets.

## What else is new

### 1. Boot animation and name

HSM Studio boot animation, and **GLOBAL › About** shows `HSM STUDIO v1.0`. Ampero
Editor still sees firmware 2.2.

| Boot animation | About |
|---|---|
| ![HSM Studio boot animation](images/boot.gif) | ![About screen showing HSM STUDIO v1.0](images/screens/about.png) |

### 2. New footswitch LEDs

In presets without scenes (in presets with scenes both LEDs show the scene colour):

| Situation | Hotone V2.2 | HSM STUDIO |
|---|---|---|
| Normal footswitch role (home screen, tuner, drums) | 🔵 cyan | ⚪ **white** |
| CTRL layer on FS1 (hold FS1), CTRL off | 🟢 green | 🔴 **red, steady** |
| CTRL layer on FS1, CTRL on | 🔴 red, steady | 🔴 **red, flashing at the tap tempo** |
| TAP layer on FS2 (hold FS2) | 🔵 blue, flashing | unchanged |

### 3. Global EQ

V2.2 already processes a global EQ, but the Mini has no screen for it. Here it gets
one, in **GLOBAL › I/O, pages 2 to 4** (use **>**), to fit your sound to the room or
the PA without editing every preset. It is **off** by default; the values below are
only an example.

| Page 2: switch and low | Page 3: mid | Page 4: high and volume |
|---|---|---|
| ![Global EQ, page 2](images/screens/global-eq-1.png) | ![Global EQ, page 3](images/screens/global-eq-2.png) | ![Global EQ, page 4](images/screens/global-eq-3.png) |

| Page | Fields | Range |
|---|---|---|
| 2 | GLOBAL EQ, LOW FREQ, LOW GAIN | 20 Hz to 20 kHz, −12 to +12 dB |
| 3 | MID FREQ, MID Q, MID GAIN | Q 0.1 to 10.0 |
| 4 | HIGH FREQ, HIGH GAIN, EQ VOLUME | volume 0 to 100 |

Invalid stored values are replaced by defaults before the EQ is switched on. Try it
at **low volume** the first time.

> [!IMPORTANT]
> **Set GLOBAL EQ to OFF before flashing any other firmware, including Hotone's.**
> Firmware without these screens cannot switch it off.

### 4. Tap tempo: global, and a BPM button on the screen

**GLOBAL › Display › page 2 › TAP TEMPO: PRESET or GLOBAL** (default PRESET, the
stock behaviour). In GLOBAL there is a single tempo: it survives preset changes and
power cycles, and tap, screen, MIDI and editor change it, while loading, importing
or restoring presets does not. If you save a preset while in GLOBAL, the global
tempo is stored in it.

![TAP TEMPO set to GLOBAL](images/screens/tap-global.png)

**BPM button.** On the home screen, the **BPM** text beside HOLD is now a button: touch
it with your finger and it counts as one tap of the tap tempo, just like the TAP
footswitch (and it sets the global tempo when TAP TEMPO is GLOBAL). It works with or
without scenes, and does nothing while the screen is locked with HOLD. The layout is
the same as before.
### 5. LATCH mode for a latching amp footswitch - you can use your amp footswitch to activate new features

**GLOBAL › EXP/FS › MODE = LATCH** lets the EXP/FS jack take a simple one button
**latching** amp footswitch with a TS plug (the kind sold for amp channel
switching), and turns each press into one click of an external footswitch.

![LATCH mode in GLOBAL, EXP/FS](images/screens/amp-mode.png)

| Field | Meaning |
|---|---|
| MODE | EXP, Single FS, Dual FS or **LATCH** |
| LATCH AS | the pedal acts as external footswitch **FS3** or **FS4** |
| FS3 TAP / FS4 TAP | the function it triggers (the same list as the other modes) |

* Every step is one click, whether the switch closes or opens. There is no "hold".
* The light on the amp footswitch only shows the latch position.
* The switch is ignored for the first 3 seconds after power on, and changes less
  than 80 ms apart count as one. Plugging or unplugging may count as a click.
* Ampero Editor shows this mode as "Single FS". Choosing a mode in the editor
  leaves LATCH mode.

### 6. A small fix

The CTRL 2 and CTRL 3 states no longer share memory with the global EQ, and go back
to off every time a preset is loaded.

## What stays stock

Effects, amp models, Sound Clone and IR slots, looper, drums, tuner and MIDI are
Hotone's, and presets without scenes behave as before. The audio processor firmware
and resource data are identical to V2.2, byte for byte. **The regular Ampero Editor
works without any change.**

## Going back to Hotone's firmware

**Flashing erases your user presets and their scenes.**

1. Set **GLOBAL EQ** to **OFF**.
2. In Ampero Editor, use **Export All Patches**. Write down your GLOBAL settings and
   keep your IR and Sound Clone files.
3. Unplug power and USB. Hold **footswitch 1** while connecting power, then connect
   USB (directly, no hub).
4. Open Ampero Editor, click **Update** and choose Hotone's official V2.2 file.
5. Wait for the success message, power cycle the pedal and import your backup.

If the pedal does not start, enter the update mode again (step 3) and flash the
official file. This recovery has not been tested with a broken firmware.

## Testing status

* **Emulator:** the firmware's own routines were run on a computer: scenes by
  touching the screen and the footswitches, and everything else compared with the
  official V2.2 (package layout and every changed byte, LEDs, LATCH mode, tap tempo, the BPM button,
  global EQ screens and limits, theme). The screens above come from the same
  emulator. Hardware and the audio processor are simulated.
* **Real pedal:** the author has flashed this exact v1.0 on an Ampero Mini and
  approved it, scenes included. LATCH mode, global tap tempo and global EQ are still
  waiting for specific confirmation on hardware.

News and reports: the repository's
[Issues](https://github.com/hsmariotti/HSM_AMPERO_MINI/issues).

## More

* [CHANGES.md](CHANGES.md): every change compared with Hotone's V2.2, in detail.
* [HISTORY.md](HISTORY.md): everything that was done, including what was tried and
  left out.
* [TECHNICAL.md](TECHNICAL.md): how the patch works and how to change it.

## Licence

HSM STUDIO CUSTOM FIRMWARE is a modification of the Hotone Ampero Mini firmware,
shared under Hotone’s Source Available Non-Commercial License
([hotonelabs/AmperoMini](https://github.com/hotonelabs/AmperoMini)). Copyright of
the original firmware: Hotone Audio Co., Ltd. Modifications: HSM Studio, described
and published as source on [GitHub](https://github.com/hsmariotti/HSM_AMPERO_MINI).
Hotone and Ampero are trademarks of their owner. Supplied as is, without any
warranty.

Full licence text: [LICENSE](LICENSE). See also [NOTICE.md](NOTICE.md). **Free,
non-commercial use only: do not sell it or include it in any product or paid
service.**

Thanks to Hotone for the pedal and for publishing its source.
