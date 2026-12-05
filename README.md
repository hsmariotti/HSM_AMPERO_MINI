# Hotone Ampero Mini custom firmware: HSM STUDIO

**[Build the firmware in your browser and read the update guide at hsmdesign.tech/studio](https://hsmdesign.tech/studio/)**

**HSM STUDIO v1.0** is a free, unofficial custom firmware for the **Hotone Ampero
Mini**, built directly from Hotone's official **V2.2** firmware. Made by a musician
for other musicians, to unlock a few more tools in a great little pedal: a new
screen theme, an amp footswitch mode, global tap tempo, global EQ and new LEDs.
A second [version with scenes](#version-with-scenes) is built from your own
Dubshift 1.2 file.

![HSM theme home screen on the Ampero Mini](images/screens/home-hsm.png)

> [!WARNING]
> **Public beta. The build made from Hotone's official firmware has been verified
> only in an emulator: it has not been flashed on a real pedal yet.** The version
> with scenes is based on the one on the author's pedal; its latest visual change
> has only been checked in an emulator. Flashing modified firmware may make your pedal
> misbehave, lose data or fail to start, and may void your warranty. If you are not
> comfortable being among the first to try it, wait for hardware reports in
> [Issues](https://github.com/hsmariotti/HSM_AMPERO_MINI/issues).

> [!CAUTION]
> **Disclaimer: you update your pedal entirely at your own risk.** HSM Studio and
> the author accept **no responsibility or liability for any damage to your pedal**
> or other equipment, lost presets or data, malfunction, failure to start or loss of
> warranty caused by updating or using this firmware.

This project is **not affiliated with, endorsed by or supported by Hotone**.

## All changes compared with Hotone's V2.2

| Area | Hotone V2.2 | HSM STUDIO v1.0 |
|---|---|---|
| Screen themes | seven | the same seven, plus **HSM** (navy and yellow) |
| Boot animation | Hotone | **HSM Studio**, with the firmware version |
| About screen | firmware version V2.2 | **HSM STUDIO v1.0** |
| Footswitch LEDs, normal role | cyan | **white** |
| LED of the CTRL layer on FS1 | green off, red on | **red off, red flashing at the tap tempo on** |
| EXP/FS jack | EXP, Single FS, Dual FS | the same, plus **AMP** (latching amp footswitch) |
| Tap tempo | follows each preset | PRESET as before, or **one GLOBAL tempo** |
| Global EQ | processed, but no screen on the Mini | **three pages of controls** |
| CTRL 2 / CTRL 3 states | share memory with the global EQ | **own memory**, off at every preset load |

**Every change in full detail, with all settings, ranges and defaults:
[CHANGES.md](CHANGES.md).**

## What each new feature does

*About the pictures: every screen below was drawn by the firmware itself, running
in a computer emulator with a demo preset. They are not photographs; colours on the
pedal's LCD can look a little different.*

### 1. Boot animation and name

HSM Studio boot animation, and **GLOBAL › About** shows `HSM STUDIO v1.0`. Ampero
Editor still sees firmware 2.2.

| Boot animation | About |
|---|---|
| ![HSM Studio boot animation](images/boot.gif) | ![About screen showing HSM STUDIO v1.0](images/screens/about.png) |

### 2. New footswitch LEDs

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

### 4. Global tap tempo

**GLOBAL › Display › page 2 › TAP TEMPO: PRESET or GLOBAL** (default PRESET, the
stock behaviour). In GLOBAL there is a single tempo: it survives preset changes and
power cycles, and tap, screen, MIDI and editor change it, while loading, importing
or restoring presets does not. If you save a preset while in GLOBAL, the global
tempo is stored in it.

![TAP TEMPO set to GLOBAL](images/screens/tap-global.png)

### 5. AMP mode for a latching amp footswitch - you can use your amp footswitch to activate new features

**GLOBAL › EXP/FS › MODE = AMP** lets the EXP/FS jack take a simple one button
**latching** amp footswitch with a TS plug (the kind sold for amp channel
switching), and turns each press into one click of an external footswitch.

![AMP mode in GLOBAL, EXP/FS](images/screens/amp-mode.png)

| Field | Meaning |
|---|---|
| MODE | EXP, Single FS, Dual FS or **AMP** |
| AMP AS | the pedal acts as external footswitch **FS3** or **FS4** |
| FS3 TAP / FS4 TAP | the function it triggers (the same list as the other modes) |

* Every step is one click, whether the switch closes or opens. There is no "hold".
* The light on the amp footswitch only shows the latch position.
* The switch is ignored for the first 3 seconds after power on, and changes less
  than 80 ms apart count as one. Plugging or unplugging may count as a click.
* Ampero Editor shows this mode as "Single FS". Choosing a mode in the editor
  leaves AMP mode.

### 6. A small fix

The CTRL 2 and CTRL 3 states no longer share memory with the global EQ, and go back
to off every time a preset is loaded.

## Version with scenes

> [!NOTE]
> **This version is built at [hsmdesign.tech/studio](https://hsmdesign.tech/studio/#build),
> not with the files in this repository.** Scenes do not exist in Hotone's V2.2. The
> scene system is the work of the [Dubshift](https://dubshift.dev/patch) custom
> firmware: you build Dubshift yourself from Hotone's official file, and the website
> applies the HSM STUDIO changes to it. None of Dubshift's code is in this repository.

It has the HSM STUDIO features listed above on top of Dubshift's scenes, LFOs, XY
pad, user drum patterns and Loop Sync. Each scene has the colour of its footswitch
LED, and **the whole interface changes colour with the current scene**, so one look
at the floor tells you where you are on stage. One difference in the menus: here the
global EQ is on **GLOBAL › I/O, pages 3 to 5**.

| BASE: cyan | SCENE 2: yellow |
|---|---|
| ![Scene BASE in cyan](images/author-pedal/scene-base.png) | ![Scene 2 in yellow](images/author-pedal/scene-2.png) |
| **SCENE 3: red** | **SCENE 4: purple** |
| ![Scene 3 in red](images/author-pedal/scene-3.png) | ![Scene 4 in purple](images/author-pedal/scene-4.png) |

Unused scenes stay dark and without border, and when BASE is the only scene of a
preset it shows just its name:

![Preset with only the BASE scene](images/author-pedal/scene-only-base.png)

### How to build it

1. Download the official **Ampero Mini V2.2** firmware from Hotone's website.
2. Load it at [dubshift.dev/patch](https://dubshift.dev/patch), keep every option
   selected and save the **Dubshift 1.2** file.
3. Drop that file on the builder at
   [hsmdesign.tech/studio](https://hsmdesign.tech/studio/#build).
4. Save `HSM_AMPERO_MINI_v1.0_SCENES.bin`, then follow [Back up](#3-back-up) and
   [Flash](#4-flash) below, choosing this file.

| File | SHA-256 |
|---|---|
| Dubshift 1.2 file (every option selected) | `265d8f93714ccc595aa04e102083fd3984c36e56b9ee32f4f9dee5f40f2ef2e3` |
| `HSM_AMPERO_MINI_v1.0_SCENES.bin` (result) | `38c4f4e1ccc4b5ebf31a19c85ac0fc94b7af012cb3a41d10916bf334f013d55f` |

> [!IMPORTANT]
> **The ten effects that Dubshift adds are not in this version** (Hyper Fuzz,
> Opto 2A, Synth, Sustainer, Granular, Freezer, Pitch Parrot, Uni-Vibe, Tape Echo,
> Shimmer+). If a preset uses one of them, change that effect on the pedal and save
> before you back up and flash, or Ampero Editor may close. Scenes are not included in the
> editor's backup, so note them down. Dubshift calls itself alpha software.

## What stays stock (build from the official firmware)

Effects, amp models, Sound Clone and IR slots, presets, looper, drums, tuner and
MIDI are Hotone's. The audio processor firmware and resource data are identical to
V2.2, byte for byte. **The regular Ampero Editor works without any change.**

## Install

This repository contains **no firmware file**. You build it from your own copy of
Hotone's official download. These steps build the version without scenes; for the
other one see [Version with scenes](#version-with-scenes).

### 1. Get the official firmware
Download the **Ampero Mini V2.2** firmware from Hotone's website.

| File | SHA-256 |
|---|---|
| Official `Ampero Mini_firmware_V2.2.bin` | `2928e3ca297cce1759944418cb91ce73a936a6b35032219086b652c3708c6f7c` |
| `HSM_AMPERO_MINI_v1.0.bin` (result) | `b5850f855a1e675618449383becdefdbff4d0cb7bab8fb06d1d463f9f0552f73` |

### 2. Build HSM STUDIO

**In the browser (easiest).** Download this repository (**Code › Download ZIP**),
unzip it and open `patcher.html` in your browser. Drop Hotone's `.zip` (or the
`.bin` inside it) on the page and save the result. It works offline; nothing is
uploaded.

**Or with Python 3** (standard library only):

```bash
python3 firmware/build.py "Ampero Mini_firmware_V2.2.bin"
```

The result appears in `firmware/`. Neither method sends anything to the pedal.

### 3. Back up
**Flashing erases your user presets.**

1. In Ampero Editor, use **Export All Patches**.
2. Write down your GLOBAL settings and keep your IR and Sound Clone files.
3. Keep Hotone's official V2.2 firmware at hand.

### 4. Flash
1. Unplug power and USB.
2. Hold **footswitch 1** while connecting power, then connect USB (directly, no hub).
3. Open Ampero Editor and click **Update**. With your backup done, accept the
   warning that user presets will be deleted.
4. Choose `HSM_AMPERO_MINI_v1.0.bin`.
5. Wait for the success message. Do not unplug or close anything meanwhile.
6. Power cycle the pedal and import your backup.

## Going back to Hotone's firmware

1. Set **GLOBAL EQ** to **OFF**.
2. Back up, then flash Hotone's official V2.2 with the same steps.

If the pedal does not start, try the update mode again (steps 1 and 2 of *Flash*)
and flash the official file. This recovery has not been tested with a broken
firmware.

## Testing status

* **Emulator:** the generated firmware's own routines were run on a computer and
  compared with the official V2.2: package layout and every changed byte, LEDs, AMP
  mode, tap tempo, global EQ screens and limits, and the theme. The screens above
  come from the same emulator. Hardware and the audio processor are simulated, so
  this does not replace a real test.
* **Real pedal:** **not yet for the build from the official firmware.** The version
  with scenes is based on the one on the author's pedal, where the boot animation and
  the theme were seen; its latest visual change has only been checked in the
  emulator. AMP mode, global tap tempo and global EQ are still waiting for hardware
  confirmation.

**Beta testers are welcome:** if you flash it, please tell how it went in the
repository's [Issues](https://github.com/hsmariotti/HSM_AMPERO_MINI/issues).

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
