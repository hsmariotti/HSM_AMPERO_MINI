# HSM STUDIO v1.0: every change compared with Hotone's V2.2

This is the complete list of what is different between **Hotone's official Ampero
Mini V2.2 firmware** and **HSM STUDIO v1.0**. Anything not listed here is meant to
behave as Hotone made it.

> [!WARNING]
> **Experimental, and at your own risk.** These changes have been verified only in
> an emulator; **this build has not been flashed on a real pedal yet.** HSM Studio
> and the author accept **no responsibility or liability for any damage to your
> pedal** or other equipment, lost presets or data, malfunction, failure to start or
> loss of warranty caused by updating or using this firmware.

## At a glance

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

## 1. "HSM" screen theme

An eighth theme in **GLOBAL › Display**, after Hotone's seven.

* Colours taken from the HSM Studio logo: navy background `#111722`, yellow
  highlights `#fcb712`, and a slightly deeper yellow `#e5a50f` behind white text.
  A full table of 32 interface colours.
* Switched on once, at the first boot of this firmware (and again after a factory
  reset). After that, the theme you choose is kept.
* **Home screen:** the preset slider row is drawn like the CTRL/EXP, DRUM, GLOBAL
  and EDIT buttons: dark gold, rounded corners, yellow border, white text. The three
  quick access parameters have no box of their own: only the value bar has a
  background and a border.
* **Preset slider:** gold thumb, a little smaller, so that the border stays visible.
* **Value bars on every screen:** dark gold fill (`#8a6a14`), navy background and
  yellow frame, so the white values stay readable.
* **Dark pictures repainted in navy:** GLOBAL menu icons, TEMPO and VOLUME, the power
  button, the expression pedal calibration screens and the © of the About screen.
  The colour swaps are done in memory and are exactly reversible.
* **Looper screen, message boxes** and other hand drawn backgrounds follow the theme.
* **Rename keyboard:** its own set of navy and gold keys.
* Hotone's seven themes are left exactly as they were.

| Hotone V2.2 | HSM STUDIO |
|---|---|
| ![Home screen, Hotone V2.2](images/screens/home-official.png) | ![Home screen, HSM theme](images/screens/home-hsm.png) |
| ![EDIT screen, HSM theme](images/screens/edit-hsm.png) | ![Rename keyboard, HSM theme](images/screens/rename-keyboard.png) |

*Screens drawn by the firmware itself in a computer emulator, with a demo preset;
not photographs.*

## 2. Boot animation and name

* New HSM Studio boot animation, 800 × 480: the letters H, S and M rise into place
  and STUDIO is painted from left to right. "Firmware v1.0" is written in the corner.
* **GLOBAL › About** shows `HSM STUDIO v1.0`, in every interface language.
* Over USB the pedal still reports version 2.2, so Ampero Editor behaves as with the
  official firmware.

![HSM Studio boot animation](images/boot.gif)

![About screen showing HSM STUDIO v1.0](images/screens/about.png)

## 3. Footswitch LEDs

| Situation | Hotone V2.2 | HSM STUDIO v1.0 |
|---|---|---|
| Normal footswitch role, both LEDs (home screen, tuner, drums) | cyan | **white** |
| CTRL layer on FS1 (hold FS1), CTRL off | green | **red, steady** |
| CTRL layer on FS1, CTRL on | red, steady | **red, flashing once per beat of the tap tempo** |
| TAP layer on FS2 (hold FS2) | blue, flashing | unchanged |

When the tap tempo changes, the flashing follows it.

## 4. AMP mode: a latching amp footswitch on the EXP/FS jack

Many amp channel switches are simple **latching** one button pedals with a TS plug.
They do not fit Hotone's momentary footswitch modes. AMP mode makes them work.

**GLOBAL › EXP/FS**

| Field | Meaning |
|---|---|
| MODE | EXP, Single FS, Dual FS or **AMP** |
| AMP AS | the pedal acts as external footswitch **FS3** or **FS4** |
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
* Ampero Editor shows AMP mode as "Single FS". Choosing a jack mode in the editor
  leaves AMP mode.

![AMP mode in GLOBAL, EXP/FS](images/screens/amp-mode.png)

## 5. Global tap tempo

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

## 6. Global EQ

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

## 7. Fix: CTRL 2 and CTRL 3

In V2.2 the on/off states of CTRL 2 and CTRL 3 use the same memory as the global EQ.
They now have their own memory, so one cannot disturb the other, and both start off
at power on and every time a preset is loaded.

## 8. Under the hood

* Built directly from Hotone's official V2.2; the build refuses any other file
  (SHA-256 check) and checks the original bytes before each patch.
* The main program, which has no free space, is extended by 128 bytes to hold long
  jumps.
* Hotone's boot animation (about 600 KB) is replaced by a much smaller one (about
  19 KB). The freed memory holds the new code (under 5 KB) and the theme tables.
* The **audio processor firmware and the resource data are not touched**: they are
  identical to V2.2, byte for byte.

Addresses and hooks are listed in [TECHNICAL.md](TECHNICAL.md); all source is in
[`firmware/`](firmware).

## What does not change

Effects, amp models and their sound; Sound Clone and IR slots; presets; looper;
drum machine; tuner; MIDI; USB audio. **The regular Ampero Editor is used without
any modification.**

## What has been verified, and what has not

* **Verified in an emulator:** package layout and every changed byte, LEDs, AMP
  mode, global tap tempo, global EQ screens and limits, and the theme, compared with
  the official V2.2 (more than 20,000 automated checks). The screens on this page
  are drawn by the firmware in the same emulator. Hardware and the audio processor
  are simulated.
* **Not yet verified on a real pedal:** this exact build. In particular, nobody has
  confirmed yet that Hotone's updater accepts the slightly larger file, how AMP
  mode behaves with a real footswitch, global tap tempo, the sound of the global EQ,
  or how the theme looks on every screen. Small visual imperfections are possible.

Reports are welcome in the repository's **Issues**.

## Disclaimer

This is unofficial firmware, not affiliated with, endorsed by or supported by
Hotone. It is supplied **as is, without any warranty**. You decide to install it and
you carry the whole risk: **HSM Studio and the author are not responsible for any
damage to pedals or other equipment, loss of data, or any other loss resulting from
the firmware update or from the use of this firmware.**
