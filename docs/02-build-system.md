# 2. Build system

How the update file is made, how `build.py` turns the official file into HSM STUDIO, how
`assemble.py` produces our code without a linker, how `patcher.html` is made, and a recipe
for adding a patch.

## 2.1 The update file

Hotone's `Ampero Mini_firmware_V2.2.zip` holds one `Ampero Mini_firmware_V2.2.bin`
(SHA-256 `2928e3ca297cce1759944418cb91ce73a936a6b35032219086b652c3708c6f7c`). The format was
worked out by reading the file and the update code, and it is the same for the unmodified and
the modified file:

| Offset | Content |
|---|---|
| 0 … 47 | Header. **u32 at 4**: file length − 48. **u16 at 14**: checksum, the sum of every byte from offset 48 to the end, modulo 256 |
| 48 | Four `(offset, size)` pairs of u32, **relative to 48**, one for each segment |
| 80 | Segment 0 (main processor) — see below |
| … | Segments 1 to 3: audio processor and resources. Never touched |

Segment 0 starts with a **0x1C-byte header**: u32 flash address of the program, u32 length of
the program (ROM) part, u32 flash address of the data part (right after the program), u32
length of the data part; three more words are left untouched. After the header come the **program** part (it runs
from address 0; 0x4C324 bytes in V2.2) and the **data** part (copied by the stock start-up
code to `0x80000000` at boot: fonts, pictures, strings, callback tables, and the boot
animation).

Consequences that shape everything else:

* The program part has **no free space**. To have somewhere to put long jumps, `build.py`
  *inserts* 0xC0 zero bytes at its end and fixes: the file length at 4, the size of segment 0
  (first pair), the offsets of the three later segments (they move by 0xC0), the program length
  and the data part's flash address in the segment header, and finally the checksum.
* The data part is a flat image. Anything in it can be overwritten in place, with no change of
  size. This is where our code and tables go.

## 2.2 What `build.py` does, in order

`python3 firmware/build.py <official .zip or .bin>`

1. **Read and verify the input** (`read_input`). A `.zip` is opened and the single `.bin`
   inside is used. If its SHA-256 is not the official one the script stops
   ("This is not Hotone's official Ampero Mini V2.2 firmware"). It also checks that the
   checksum field of the input matches the bytes.
2. **Grow the program area** (`grow_program`) by `ROM_EXTRA` = 0xC0 bytes, as above.
3. **Check that the compiled code matches the sources**: the SHA-256 of `hsm.s + hsm.c +
   scenes.c` must equal `hsm_bin.SOURCE_SHA256`, otherwise "run `assemble.py` first".
4. **Replace the boot animation.** The GIF at `0x8008F7F4` (608,828 bytes in the stock
   file) is checked to be a GIF; our `hsm_boot_v1.0.gif` (800×480, `GIF89a`) is written there
   and the rest of the area up to `AREA_END` (0x8009FA00) is zeroed. The ROM literal that holds the
   animation's size (`0x208D8`) is changed to our size.
5. **Write our code** at `hsm_bin.BASE` (0x80093000).
6. **Write the long-jump stubs** (`STUBS`, 8 bytes each in the extra 0xC0): `ldr.w pc,[pc]`
   followed by the address of the symbol (with the Thumb bit).
7. **Install the hooks** (`hook(address, old_bytes, symbol, link, pad)`): the original bytes
   are asserted, then a 4-byte `b.w` (or `bl` when `link` is true) to the stub is written,
   plus `nop` padding if the original was longer. The full list is in
   [TECHNICAL.md](../TECHNICAL.md).
8. **Smaller patches** with the same assertion (`patch(address, old, new)`): the width of the
   preset name bar (564 → 422), the pointer to the periodic routine of the home screen, the
   jack-mode range checks (accept modes 3 and 4), the four-position MODE bar, the cyan → white
   LED colours, relocation of the CTRL 2 / CTRL 3 state (four literal pools now point to
   `0x8009F000`), the replacement of the two stock blocks that draw the LEDs of the FS1 and
   FS2 layers (these are verified by a prefix of the SHA-256 of the original block, because
   they are long), the About string and its 9 language pointers, and the version suffix.
9. **Theme.** `theme.apply(read, patch, new_table, symbols)` writes the HSM theme: the new
   row in the colour table, the dark-picture colour swaps, the per-scene palettes, the keyboard
   keys, the checks and the lower fields of the home screen. `new_table` hands out aligned
   room from `0x80099000` up to `0x8009F000`; it stops if there is no more.
10. **Fix the checksum** at offset 14 and write `HSM_AMPERO_MINI_v1.0.bin` next to the
    script. It prints the SHA-256.

The script is deterministic: the same input and the same `hsm_bin.py`, theme and GIF always
give the same output.

## 2.3 What `assemble.py` does

`python3 firmware/assemble.py` (needs `clang` with an ARM target)

* Compiles `hsm.c` and `scenes.c` with
  `--target=thumbv7em-none-eabi -mcpu=cortex-m7 -mthumb -Os -std=c11 -ffreestanding
  -fno-builtin -fno-pic -mfloat-abi=soft -fno-common -fno-exceptions -fno-unwind-tables
  -Wall -Wextra -Werror`, and assembles `hsm.s`.
* **Links by itself.** It reads each ELF32 object, lays out every `SHF_ALLOC` section one after
  the other starting at `BASE` (0x80093000), resolves global symbols, and applies the only
  relocation types the code uses (`R_ARM_ABS32`, `THM_CALL`/`THM_JUMP24`,
  `THM_MOVW_ABS_NC`/`THM_MOVT_ABS`); anything else stops the script. This avoids needing a
  GNU toolchain and makes the result independent of a linker script.
* Stops if the blob does not fit before `LIMIT` (0x80099000).
* Writes `hsm_bin.py`: `SOURCE_SHA256`, `BASE`, `CODE` (hex) and `SYMBOLS` (every global).
  `build.py` looks up hooks by symbol name here.

`hsm_bin.py` is committed. Building only needs it, not clang. If you regenerate it with
a different compiler version the machine code may change (it will still be correct, but
the SHA-256 of the firmware will not equal the one in the documents), so treat the committed
file as the source of truth for a release.

## 2.4 `theme.py`

Pure Python data and logic, called from `build.py`. It knows the stock tables (colour table at
`0x800044C0`: 7 themes × 32 colours; the picture addresses grouped by background colour; the
rename-keyboard pictures and tables), builds the HSM row (navy `#111722`, yellow `#fcb712`,
`#e5a50f` behind white text), derives one **palette per scene colour**
(`SCENE_HUES`: cyan, HSM yellow, red, purple, green, blue, white), and emits the tables that
`hsm.c` (`theme_images`, `theme_home_paint`, …) and `scenes.c` (`interface_colour`) use at run
time. The dark pictures are repainted in memory with reversible colour swaps when the theme is
chosen and restored when another one is.

## 2.5 The boot animation

`make_boot_gif.py` draws it from `hsm_logo_800x480.svg` (rasterised with macOS `sips` and
ImageMagick, text in Ubuntu Sans Regular). The firmware's own animation player takes **frame
delays in units of 8 ms**, so the file written for the pedal is `hsm_boot_v1.0.gif` and a
second copy with times adjusted for computer viewers goes to `images/boot.gif`. The last frame
is `images/boot_last.png`. The version text in the corner comes from `VERSION`. The file
is one global 32-colour palette with partial frames, like the stock animation, and is
about 14 KB. `build.py` only needs the finished GIF.

## 2.6 `patcher.html` (the offline builder)

`tools/make_patcher.py <official file>` imports `build`, takes the output of `build.py`, and:

1. rebuilds the *expanded official file* (the official bytes with 0xC0 zero bytes inserted
   at the end of the program part),
2. computes the **delta** between that and our output as records of
   `(gap since the previous record, length, new bytes)` with variable-length integers,
3. fills `tools/patcher_template.html` with: the delta in base64, both SHA-256 values, the
   input size, the insertion point and length, and the output file name.

The page (no server, no network) hashes the user's file, refuses it unless it is exactly the
official one, unzips it if needed, inserts the 0xC0 bytes, applies the records, hashes the
result and refuses to offer it unless it equals the expected output, then lets the user save
it. It carries only the bytes that differ, which are all ours (about 67 KB of delta in the final v1.0, in a page of about 100 KB), so it
contains no Hotone firmware.

## 2.7 Recipe: adding a hook or a patch

1. **Find the place.** Read Hotone's published source for the area, find the routine in the
   official file with a Thumb-2 disassembler (the emulator tooling described in
   [docs/05](05-testing-and-emulator.md) wraps clang's disassembler), and settle which
   instruction pair or call you will replace. The best hooks are:
   * a `bl X` (4 bytes) you can replace with a `bl` to the stub, with the stub's code calling
     `X` itself; or
   * 4 bytes of independent instructions at the start of a function that the trampoline
     can redo; or
   * a literal-pool constant or a table entry.
2. **Pick a stub name** and add it to `STUBS` in `build.py`. Only 24 stubs fit in the
   0xC0 bytes and **23 are used**. If you need more, raise `ROM_EXTRA` (a multiple of 8): the
   builder, the tests and `make_patcher.py` all take the value from `build.ROM_EXTRA`.
3. **Write the trampoline** in `hsm.s` with the `hook` macro. Save and restore any register
   the stock code still needs, redo the instructions you overwrote, call your C function
   (AAPCS: arguments in r0–r3, r0 result, r4–r11 preserved by the callee) and leave with
   `jump 0xADDRESS` where the address includes the Thumb bit (`…E5` for `…E4`).
4. **Write the C function** in `hsm.c` (global things) or `scenes.c` (scenes). Refer to stock
   routines through `FW(type, address)`, which adds the Thumb bit, and to RAM through a named
   `#define` with a comment saying what it is.
5. **Register the hook** in `build.py`: `hook(address, bytes.fromhex("…original…"), "name",
   link, pad=…)`. The original bytes are mandatory: take them from the official file.
6. `python3 firmware/assemble.py` then `python3 firmware/build.py …`.
7. **Verify** (docs/05), update `TECHNICAL.md`, `CHANGES.md` and `README.md`, and regenerate
   `patcher.html`.

## 2.8 Capacity budget (v1.0)

| Resource | Total | Used |
|---|---|---|
| Long-jump stubs | 24 (0xC0 bytes) | 23 |
| Code window `0x80093000…0x80099000` | 24,576 bytes | 19,620 bytes (4,956 free) |
| Tables window `0x80099000…0x8009F000` | 24,576 bytes | theme tables (see `theme.py`) |
| Animation | up to `BASE` − `0x8008F7F4` = 0x380C (14,348) bytes | about 14 KB (`build.py` asserts that it fits) |
| Flash for scene values | one 4 KB sector per user preset (99), 886 bytes used each | 99 sectors, `0x786000…0x7E9000` |
| Scene record in the preset | 26 bytes at preset offset `0x154` | 26 |
