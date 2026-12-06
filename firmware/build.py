"""Builds HSM STUDIO for the Hotone Ampero Mini from Hotone's official V2.2
firmware (version in the VERSION file).

    python3 build.py "Ampero Mini_firmware_V2.2.bin"

The .zip that Hotone distributes works too. Needs only the Python standard
library (macOS, Linux or Windows). Nothing is sent to the pedal: the script just
writes a new .bin next to itself.

What it changes (every patch checks the original bytes first; the full list,
address by address, is in ../TECHNICAL.md):
  * Scenes: BASE plus three more per preset, each with its own blocks on/off and
    parameter values, saved with the preset; "+ SCENE" beside the preset name,
    then four scene buttons in its place (hold one for name, colour, copy and
    clear), FS1 / FS2 walk through them, and the LEDs and the HSM theme take their
    colour (scenes.c). The BPM text of the home screen is a tap tempo button.
  * Screen theme "HSM" in GLOBAL > Display (navy and yellow), switched on once
    at the first boot: theme.py plus the theme sections of hsm.c and hsm.s.
  * Boot animation: HSM Studio. GLOBAL > About shows "HSM STUDIO vX.Y".
  * LEDs (GLOBAL > EXP/FS pages 3 and 4): colours of the FS1, FS2 and idle LEDs
    (white instead of cyan by default), and ACTIVE LED, the way an active scene or
    CTRL shows on its LED (PULSE 1, PULSE 2, STATIC, BLINK), drawn in software at
    the start of the LED scan.
  * LATCH mode in GLOBAL > EXP/FS page 1, for a latching amp footswitch.
  * EXP/FS page 2: SCENE SWITCH (FS1/FS2 and the external switches go straight to
    scenes 1 to 4), SCENE TAP (SINGLE FS, LATCH) and FS2 HOLD (what FS2 does in the
    layer that holding it opens: TAP TEMPO, CTRL 1, 2 or 3).
  * Global tap tempo, GLOBAL > Display, page 2.
  * Global EQ screens, GLOBAL > I/O, pages 2 to 4. The CTRL 2 / CTRL 3 states
    move out of the memory they shared with the EQ and go back to off on every
    preset load.
"""
import hashlib
import io
import os
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
import hsm_bin
import theme

HERE = os.path.dirname(os.path.abspath(__file__))
OFFICIAL_SHA256 = "2928e3ca297cce1759944418cb91ce73a936a6b35032219086b652c3708c6f7c"
VERSION = open(os.path.join(HERE, "VERSION")).read().strip()
NAME = ("HSM STUDIO v" + VERSION).encode("ascii")
OUTPUT = os.path.join(HERE, "HSM_AMPERO_MINI_v%s.bin" % VERSION)
ANIMATION = os.path.join(HERE, "hsm_boot_v%s.gif" % VERSION)
SOURCES = ("hsm.s", "hsm.c", "scenes.c")

SDRAM = 0x80000000                    # data image, copied to SDRAM at boot
STOCK_ROM_LENGTH = 0x4C324            # program area of V2.2, runs from address 0
ROM_EXTRA = 0xC0                      # bytes added to it, for the long jumps

GIF_ADDR = 0x8008F7F4                 # boot animation
GIF_SIZE_LITERAL = 0x208D8            # ROM: sizeof() of the animation
GIF_STOCK_SIZE = 608828               # Hotone's animation; ours is far smaller,
AREA_END = 0x8009FA00                 # which frees this area for the new things:
TABLES = 0x80099000                   #   (hsm_bin.BASE) code, then theme tables,
FLAGS = 0x8009F000                    #   u16 CTRL 2 and u16 CTRL 3,
STRINGS = 0x8009F800                  #   the name shown on the About screen

# LEDs: FS1 uses bits G=0x01 R=0x02 B=0x04; FS2 G=0x08 R=0x10 B=0x20
FS1_WHITE, FS1_CYAN = 0x07, 0x05
FS2_WHITE, FS2_CYAN = 0x38, 0x28
LED_ROUTINE_AT = bytes.fromhex("eb4c2888")       # what the LED hook replaces
HOME_BAR_WIDTH = 0x8000073A           # width of the preset name bar on the home screen
HOME_PERIODIC = 0x80000018            # periodic routine of the home screen (table entry)
SHOW_PRESET = 0x1F11C                 # ROM: writes a preset on the home screen
SHOW_PRESET_CALLS = (0x1F562, 0x1F64E, 0x1F69A, 0x1F6B0, 0x47146)
FS1_HELD = 0x196E4                    # ROM: block that draws FS1 in the CTRL layer
FS1_HELD_SHA256 = "2f61eb05d3bc8db3"  # start of the sha256 of the original block
FS2_CLICK = 0x267A2                   # ROM: "b.w tap tempo" of FS2 in the layer that holding it opens
FS2_HELD = 0x19766                    # ROM: block that draws FS2 in that layer (flashing blue)
FS2_HELD_SHA256 = "7d4654a8b4ae9e5c"  # start of the sha256 of the original block

CTRL_STRUCT = 0x20008700              # base used by Get/SetCTRL2_FS and CTRL3_FS
STRING_TABLE = 0x800022DC             # 9 pointers (one per language) per text id
ABOUT_LABEL, LANGUAGES = 0x3D, 9      # "Firmware Version"
ABOUT_VERSION = 0x16790               # ROM: the "V2.2" the About screen appends
JACK_SETTER = 0x27838                 # ROM: SetEXP2ConnectType
JACK_BOOT_CHECK = 0x16D2A             # ROM: the same range check at boot

# Long jumps, in the bytes added to the program area. A 4 byte branch reaches
# them; each one is "ldr.w pc, [pc]" followed by the address in SDRAM.
STUBS = ("amp_key", "tap_entry", "ui_display_tail", "exp_report", "exp_dump",
         "theme_bar_props", "hook_io", "hook_next", "hook_exp", "hook_drag",
         "hook_tap", "preset_reset", "fs_entry", "save_entry", "led_entry",
         "home_entry", "scene_import_load", "scene_default", "scene_preset_shown",
         "exp_arrow", "fs2_layer", "led_scan", "led_idle")


# ---------------------------------------------------------------- Thumb-2 -----

def branch(source, target, link):
    offset = target - (source + 4)
    assert -(1 << 24) <= offset < (1 << 24) and offset % 2 == 0
    s = (offset >> 24) & 1
    j1 = ((offset >> 23) & 1) ^ s ^ 1
    j2 = ((offset >> 22) & 1) ^ s ^ 1
    first = 0xF000 | (s << 10) | ((offset >> 12) & 0x3FF)
    second = (0xD000 if link else 0x9000) | (j1 << 13) | (j2 << 11) | ((offset >> 1) & 0x7FF)
    return struct.pack("<HH", first, second)


def word(value):
    return struct.pack("<I", value)


def halves(*values):
    return struct.pack("<%dH" % len(values), *values)


NOP = 0xBF00


# ----------------------------------------------------------------- package ----

def read_input(path):
    """The official .bin, either as it is or inside Hotone's .zip."""
    data = open(path, "rb").read()
    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".bin")]
            assert len(names) == 1, "expected exactly one .bin in the zip"
            data = archive.read(names[0])
    if hashlib.sha256(data).hexdigest() != OFFICIAL_SHA256:
        raise SystemExit("This is not Hotone's official Ampero Mini V2.2 firmware "
                         "(SHA-256 does not match).")
    return data


def grow_program(fw, extra):
    """Adds `extra` zero bytes to the end of the main processor's program area and
    updates the lengths and offsets of the package. Returns the offset of that
    processor's image in the file."""
    total, = struct.unpack_from("<I", fw, 4)
    table = list(struct.unpack_from("<8I", fw, 48))          # offset, size x 4
    image = 48 + table[0]
    flash, rom_length, ram_at, ram_length = struct.unpack_from("<4I", fw, image)
    assert total == len(fw) - 48 and rom_length == STOCK_ROM_LENGTH
    assert ram_at == flash + rom_length and table[1] == 0x1C + rom_length + ram_length
    end = image + 0x1C + rom_length
    fw[end:end] = bytes(extra)
    struct.pack_into("<I", fw, 4, total + extra)
    table[1] += extra                                        # this image is longer
    for index in (2, 4, 6):                                  # the next ones move
        table[index] += extra
    struct.pack_into("<8I", fw, 48, *table)
    struct.pack_into("<2I", fw, image + 4, rom_length + extra, ram_at + extra)
    return image


# ----------------------------------------------------------------- firmware ---

def build(source):
    original = read_input(source)
    assert struct.unpack_from("<H", original, 14)[0] == sum(original[48:]) & 0xFF
    fw = bytearray(original)
    image = grow_program(fw, ROM_EXTRA)
    rom_length = STOCK_ROM_LENGTH + ROM_EXTRA
    rom = image + 0x1C
    ram = rom + rom_length

    def where(address):
        return ram + (address - SDRAM) if address >= SDRAM else rom + address

    def read(address, size):
        return bytes(fw[where(address):where(address) + size])

    def patch(address, old, new):
        assert len(old) == len(new)
        assert read(address, len(old)) == old, "unexpected bytes at 0x%08x" % address
        fw[where(address):where(address) + len(new)] = new

    movs = lambda rd, value: bytes([value, 0x20 + rd])
    symbols = hsm_bin.SYMBOLS
    sources = b"".join(open(os.path.join(HERE, n), "rb").read() for n in SOURCES)
    assert hashlib.sha256(sources).hexdigest() == hsm_bin.SOURCE_SHA256, \
        "hsm.c or hsm.s changed: run first: python3 assemble.py"

    # Boot animation: Hotone's comes out and the HSM Studio one goes in, leaving
    # the rest of that area empty for the new code and tables
    assert os.path.exists(ANIMATION), "run first: python3 make_boot_gif.py"
    gif = open(ANIMATION, "rb").read()
    assert gif[:10] == b"GIF89a" + struct.pack("<HH", 800, 480) and gif[-1:] == b";", "bad GIF"
    assert GIF_ADDR + len(gif) <= hsm_bin.BASE, "animation too large: %d bytes" % len(gif)
    stock = read(GIF_ADDR, GIF_STOCK_SIZE)
    assert stock[:6] == b"GIF89a" and stock[-2:] == b";\0" and AREA_END <= GIF_ADDR + GIF_STOCK_SIZE
    fw[where(GIF_ADDR):where(AREA_END)] = gif + bytes(AREA_END - GIF_ADDR - len(gif))
    patch(GIF_SIZE_LITERAL, word(GIF_STOCK_SIZE), word(len(gif)))

    # New code
    assert hsm_bin.BASE + len(hsm_bin.CODE) <= TABLES
    patch(hsm_bin.BASE, bytes(len(hsm_bin.CODE)), hsm_bin.CODE)

    # Long jumps
    assert 8 * len(STUBS) <= ROM_EXTRA and STOCK_ROM_LENGTH % 4 == 0
    stub = {}
    for index, name in enumerate(STUBS):
        stub[name] = STOCK_ROM_LENGTH + 8 * index
        patch(stub[name], bytes(8), halves(0xF8DF, 0xF000) + word(symbols[name] | 1))

    def hook(address, old, name, link, pad=0):
        patch(address, old, branch(address, stub[name], link) + halves(*[NOP] * pad))

    # external switch scan (AMP mode counts closing and opening the contact)
    hook(0x185DE, bytes.fromhex("0221b1eb101f"), "amp_key", False, pad=1)
    # every request to change the tap tempo goes through tap_filter
    hook(0x28AB8, bytes.fromhex("2de9f041"), "tap_entry", False)
    # end of Display page 2 gains the TAP TEMPO row
    hook(0x178D6, branch(0x178D6, 0x20174, True), "ui_display_tail", True)
    # Ampero Editor (USB) keeps seeing only jack modes 0 to 2
    hook(0x27866, branch(0x27866, 0x239AC, False), "exp_report", False)
    hook(0x2F51E, branch(0x2F51E, 0x13B8C, True), "exp_dump", True)
    # value bar colours go through theme_bar_props (HSM theme)
    hook(0x7432, branch(0x7432, 0x2015C, True), "theme_bar_props", True)
    # GLOBAL screens: draw I/O, ">" button, draw EXP/FS, drag, tap on a row
    hook(0x1726A, halves(0xA801) + branch(0x1726C, 0x13EB0, True), "hook_io", True, pad=1)
    hook(0x45E7E, halves(0x78B0, 0x2801), "hook_next", True)
    hook(0x1763A, halves(0x78E8, 0x2800), "hook_exp", True)
    # the right arrow of EXP/FS page 1 shows ">" (the stock text there is empty)
    hook(0x1765E, bytes.fromhex("aff23c01"), "exp_arrow", True)
    # FS2 HOLD: a click on FS2 in the layer that holding it opens
    hook(FS2_CLICK, branch(FS2_CLICK, 0x2B0FC, False), "fs2_layer", False)
    # pulsing LEDs (state 3) are drawn at the start of the LED scan
    hook(0x19B2C, bytes.fromhex("2de9f05f"), "led_scan", False)
    # GLOBAL LED: the white of both LEDs when nothing is held
    hook(0x196D0, branch(0x196D0, 0x28204, True), "led_idle", True)
    hook(0x19746, branch(0x19746, 0x28204, True), "led_idle", True)
    hook(0x45F72, halves(0xF8DF, 0xA210), "hook_drag", True)
    hook(0x45F26, branch(0x45F26, 0x167D8, True), "hook_tap", True)
    # preset load: CTRL 2 and CTRL 3 back to off, scenes told
    hook(0x22E9C, branch(0x22E9C, 0x213A8, True), "preset_reset", True)
    # scenes: footswitch events, saving, LEDs, the home screen
    hook(0xD3B4, bytes.fromhex("2de9f041"), "fs_entry", False)
    hook(0x26234, bytes.fromhex("2de9f05f"), "save_entry", False)
    hook(0x1968A, LED_ROUTINE_AT, "led_entry", False)
    hook(0x46928, bytes.fromhex("2de9f04f"), "home_entry", False)
    # a preset from Ampero Editor, and an empty slot, start without scenes
    hook(0x20DA2, branch(0x20DA2, 0x22D68, True), "scene_import_load", True)
    hook(0x22DB2, branch(0x22DB2, 0x9368, True), "scene_default", True)
    # the preset name bar leaves 25% of its row to the "+ SCENE" button; with
    # scenes it is hidden and four scene buttons take the row
    patch(HOME_BAR_WIDTH, halves(564), halves(422))
    # the number and name on the home screen: with scenes, "PRESET NAME / SCENE"
    for address in SHOW_PRESET_CALLS:
        hook(address, branch(address, SHOW_PRESET, True), "scene_preset_shown", True)
    # long press on those buttons and the scene menu
    patch(HOME_PERIODIC, word(0x1F231), word(symbols["scene_tick"] | 1))

    # the EXP/FS jack now accepts modes 3 and 4 (AMP as FS3 or as FS4)
    for address in (JACK_SETTER, JACK_BOOT_CHECK):
        patch(address, halves(0x2802), halves(0x2804))           # cmp r0, #4
    # the MODE bar has four positions
    patch(0x1768A, movs(2, 2), movs(2, 3))
    # I/O page 1 gets a ">" button (adr r1 now points to ">" instead of "")
    patch(0x17290, halves(0xA1E4), halves(0xA1E7))

    # CTRL 2 / CTRL 3 states move out of the global EQ's memory
    for literal in (0x13A14, 0x13A24):                           # GetCTRL2_FS / GetCTRL3_FS
        patch(literal, word(CTRL_STRUCT), word(FLAGS - 0x2C8))
    for literal in (0x2727C, 0x272DC):                           # SetCTRL2_FS / SetCTRL3_FS
        patch(literal, word(CTRL_STRUCT), word(FLAGS - 0x2C8))

    # LEDs: home screen (also tuner, drums and the rest) white instead of cyan
    patch(0x196CE, movs(0, FS1_CYAN), movs(0, FS1_WHITE))
    patch(0x19744, movs(0, FS2_CYAN), movs(0, FS2_WHITE))
    # CTRL layer on FS1: the stock block is replaced by a call to fs1_draw
    new = (halves(0x4801, 0x4780, 0xE014, NOP)                   # ldr r0,=fs1_draw; blx r0; b end
           + word(symbols["fs1_draw"] | 1) + halves(*[NOP] * 18))
    old = read(FS1_HELD, len(new))
    assert hashlib.sha256(old).hexdigest().startswith(FS1_HELD_SHA256), "unexpected LED routine"
    patch(FS1_HELD, old, new)

    # layer opened by holding FS2: the stock block that draws FS2 is replaced by a call
    # to fs2_draw (ldr r0,=fs2_draw; blx r0; b end, with the word where the ldr reads it)
    new = (halves(0x4801, 0x4780, 0xE012) + word(symbols["fs2_draw"] | 1) + halves(*[NOP] * 17))
    old = read(FS2_HELD, len(new))
    assert len(new) == 44 and hashlib.sha256(old).hexdigest().startswith(FS2_HELD_SHA256), \
        "unexpected LED routine"
    patch(FS2_HELD, old, new)

    # About screen: "HSM STUDIO vX.Y" in place of "Firmware Version V2.2" (the
    # version Ampero Editor reads over USB comes from elsewhere and is unchanged)
    patch(STRINGS, bytes(len(NAME) + 1), NAME + b"\0")
    for language in range(LANGUAGES):
        slot = STRING_TABLE + 36 * ABOUT_LABEL + 4 * language
        pointer = read(slot, 4)
        assert struct.unpack("<I", pointer)[0] >> 24 == SDRAM >> 24
        patch(slot, pointer, word(STRINGS))
    patch(ABOUT_VERSION, b"V2.2\0", bytes(5))

    # HSM theme; its tables go one after the other
    assert hsm_bin.BASE + len(hsm_bin.CODE) <= TABLES
    next_table = [TABLES]

    def new_table(data):
        address = (next_table[0] + 3) & ~3
        assert address + len(data) <= FLAGS, "no room left for the new tables"
        patch(address, bytes(len(data)), data)
        next_table[0] = address + len(data)
        return address

    theme.apply(read, patch, new_table, symbols)

    # Package checksum (8 bit sum of everything after the header)
    struct.pack_into("<H", fw, 14, sum(fw[48:]) & 0xFF)

    assert len(fw) == len(original) + ROM_EXTRA
    with open(OUTPUT, "wb") as f:
        f.write(fw)
    print("written:", OUTPUT)
    print("%s | animation: %d bytes | sha256: %s"
          % (NAME.decode(), len(gif), hashlib.sha256(fw).hexdigest()))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(sys.argv[1])
