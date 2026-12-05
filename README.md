# Hotone Ampero Mini custom firmware: HSM STUDIO

**[About the project at hsmdesign.tech/studio](https://hsmdesign.tech/studio/)**

**HSM STUDIO** is a free, unofficial custom firmware for the **Hotone Ampero
Mini**, built from Hotone's official **V2.2** firmware. Made by a musician for
other musicians, to unlock a few more tools in a great little pedal: **scenes**, a
new screen theme, an amp footswitch mode, global tap tempo, global EQ and new LEDs.

![HSM theme home screen on the Ampero Mini](images/screens/home-hsm.png)

> [!WARNING]
> **Downloads are paused.** HSM STUDIO will always come with scenes. Our own scene
> system, written on Hotone's official firmware, is **in development**, and there is
> nothing to download until it is ready.

> [!CAUTION]
> **Disclaimer: you update your pedal entirely at your own risk.** HSM Studio and
> the author accept **no responsibility or liability for any damage to your pedal**
> or other equipment, lost presets or data, malfunction, failure to start or loss of
> warranty caused by updating or using this firmware.

This project is **not affiliated with, endorsed by or supported by Hotone**.

## All changes compared with Hotone's V2.2

| Area | Hotone V2.2 | HSM STUDIO v1.0 |
|---|---|---|
| Scenes | none | **in development** |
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

## Scenes (in development)

> [!NOTE]
> Scenes do not exist in Hotone's V2.2. The pictures below are from the author's own
> pedal build, which uses the scene system of the Dubshift firmware. The scenes of
> HSM STUDIO are being written from scratch.

The plan for the first release: BASE and three more scenes, each turning effect
blocks on and off, saved in the preset. Each scene has the colour of its footswitch
LED, and **the whole interface changes colour with the current scene**, so one look
at the floor tells you where you are on stage.

| BASE: cyan | SCENE 2: yellow |
|---|---|
| ![Scene BASE in cyan](images/author-pedal/scene-base.png) | ![Scene 2 in yellow](images/author-pedal/scene-2.png) |
| **SCENE 3: red** | **SCENE 4: purple** |
| ![Scene 3 in red](images/author-pedal/scene-3.png) | ![Scene 4 in purple](images/author-pedal/scene-4.png) |

Unused scenes stay dark and without border, and when BASE is the only scene of a
preset it shows just its name:

![Preset with only the BASE scene](images/author-pedal/scene-only-base.png)

## What stays stock

Effects, amp models, Sound Clone and IR slots, presets, looper, drums, tuner and
MIDI are Hotone's. The audio processor firmware and resource data are identical to
V2.2, byte for byte. **The regular Ampero Editor works without any change.**

## Going back to Hotone's firmware

For those who installed the earlier beta. **Flashing erases your user presets.**

1. Set **GLOBAL EQ** to **OFF**.
2. In Ampero Editor, use **Export All Patches**. Write down your GLOBAL settings and
   keep your IR and Sound Clone files.
3. Unplug power and USB. Hold **footswitch 1** while connecting power, then connect
   USB (directly, no hub).
4. Open Ampero Editor, click **Update** and choose Hotone's official V2.2 file.
5. Wait for the success message, power cycle the pedal and import your backup.

If the pedal does not start, enter the update mode again (step 3) and flash the
official file. This recovery has not been tested with a broken firmware.

| File | SHA-256 |
|---|---|
| Official `Ampero Mini_firmware_V2.2.bin` | `2928e3ca297cce1759944418cb91ce73a936a6b35032219086b652c3708c6f7c` |

## Testing status

* **Emulator:** the firmware's own routines were run on a computer and compared with
  the official V2.2: package layout and every changed byte, LEDs, AMP mode, tap
  tempo, global EQ screens and limits, and the theme. The screens above come from
  the same emulator. Hardware and the audio processor are simulated, so this does
  not replace a real test.
* **Real pedal:** AMP mode, global tap tempo and global EQ are still waiting for
  hardware confirmation. Scenes are in development.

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
