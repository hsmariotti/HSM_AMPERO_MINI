"""The "HSM" screen theme: colours, name, dark background pictures, keyboard keys
and the lower fields of the home screen.

Used by build.py. The colours come from the boot animation: navy #111722 and
yellow #fcb712. The code that runs on the pedal is in hsm.c and hsm.s.
"""
import colorsys
import itertools
import struct

HSM = 7                                    # number of the new theme (stock: 0 to 6)
NAVY = (0x11, 0x17, 0x22)

# The 32 colours of the theme, in the order of the stock tables (RRGGBB). Those
# behind white text (6, 9, 13 and 19) use a slightly deeper yellow (#e5a50f) so
# that the text stays readable; the others use the logo's #fcb712.
HSM_COLORS = (
    "111722 ffffff 808080 111722 1d2535 53441e e5a50f fcb712 "      # 0 to 7
    "1d2535 e5a50f 6e6244 5f4c1d 111722 e5a50f 1d2535 111722 "      # 8 to 15
    "1d2535 fcb712 1a2232 e5a50f 6e6244 ffffff fcb712 ff0000 "      # 16 to 23
    "111722 fcb712 6f571c 1c2434 fcb712 1a2232 0c1019 53441e"       # 24 to 31
).split()

LIT = "8a6a14"                             # GOLD_LIT: filled part of bars and slider
# With scenes the yellow of the theme takes the colour of the scene on stage, one
# of the seven the footswitch LEDs can show: cyan, yellow (HSM's own, also used
# by presets without scenes), red, purple, green, blue and white. A hue is given
# as (degrees, brightness); white swaps each yellow for a grey that keeps white
# text readable.
WHITE_GREYS = {"fcb712": "e9ebf0", "e5a50f": "6d707b", "8a6a14": "686b76", "53441e": "43454e",
               "6e6244": "60626b", "5f4c1d": "4a4c55", "6f571c": "555761"}
SCENE_HUES = ((188, 0.88), None, (2, 1.0), (268, 1.0), (128, 0.74), (214, 1.0), "white")

COLOR_TABLE = 0x800044C0                   # 7 themes x 32 colours 0x00BBGGRR
COLOR_LITERALS = (0x0743C, 0x28F88, 0x3A5BC)

RLE16 = 0x80427234                         # emWin drawing methods
RAW24 = 0x80427250

# Pictures with an almost black background, grouped by that colour: in the HSM
# theme the background becomes navy. GLOBAL icons, TEMPO/VOLUME, power button:
GRAY16_A = (0x80151BFC, 0x80219D5C, 0x8021B04C, 0x8021BCD4, 0x8021D594, 0x8021E714,
            0x80223284, 0x802D6700, 0x802D8EF8, 0x80387718)
GRAY16_B = (0x8021CB18, 0x802D7194, 0x802D8004, 0x802DA0C8, 0x802DA944)
# expression pedal calibration screens and the (c) of the About screen:
GRAY24 = (0x80036040, 0x8004AB14, 0x8005F5E8, 0x800740BC, 0x80088B90, 0x80153C4C)

# Rename keyboard: the stock firmware has one key picture for each of its 7 themes
KEY_SPECIAL = (0x802195DC, 0x80224A84, 0x80223684, 0x80224684, 0x80223A84, 0x80223E84,
               0x80224284)
KEY_LETTER = (0x802199D8, 0x8022627C, 0x80224E88, 0x80225E80, 0x80225284, 0x80225680,
              0x80225A84)
KEY_PRESSED = (0x802191DC, 0x80227AAC, 0x80226684, 0x802276A4, 0x80226A8C, 0x80226E94,
               0x8022729C)
KEY_SPECIAL_TABLE, KEY_LETTER_TABLE = 0x20005580, 0x2000559C    # in DTCM
KEY_SPECIAL_LITERAL, KEY_LETTER_LITERAL = 0x43910, 0x4390C
KEY_PRESSED_OFFSET = 0x43636               # add.w r7, r9, #distance to the pressed ones
# the HSM keys are the Gold theme's, repainted: (original, inner colour)
HSM_KEYS = ((0x802195DC, "7d672a"), (0x802199D8, "4a3f24"), (0x802191DC, "e5a50f"))


def _word(value):
    return struct.pack("<I", value)


def _rgb(text):
    return tuple(bytes.fromhex(text))


def _tint(color, scene):
    """A colour of the yellow family moved to the hue of a scene; others stay."""
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in color))
    if scene is None or not (30 <= h * 360 <= 55 and s > 0.25):
        return color
    if scene == "white":
        return _rgb(WHITE_GREYS[bytes(color).hex()])
    moved = colorsys.hsv_to_rgb(scene[0] / 360, s, v * scene[1])
    return tuple(round(c * 255) for c in moved)


def _bgr(color):
    r, g, b = color
    return _word(r | g << 8 | b << 16)


def _luma(color):
    r, g, b = color
    return (r + g + b) / 3


def _rgb16(value):                         # emWin RLE16: red in the low bits
    return ((value & 31) * 255 / 31, ((value >> 5) & 63) * 255 / 63, (value >> 11) * 255 / 31)


def _pack16(color):
    r, g, b = (min(max(c, 0), 255) for c in color)
    return round(r * 31 / 255) | round(g * 63 / 255) << 5 | round(b * 31 / 255) << 11


def _rgb24(value):
    return (value & 255, (value >> 8) & 255, value >> 16)


def _pack24(color):
    r, g, b = (round(min(max(c, 0), 255)) for c in color)
    return r | g << 8 | b << 16


def _near(parts, limits, radius, weights):
    """The wanted colour and then its neighbours, from the closest outwards."""
    steps = itertools.product(*(range(-r, r + 1) for r in radius))
    for delta in sorted(steps, key=lambda d: sum((x * w) ** 2 for x, w in zip(d, weights))):
        moved = [p + d for p, d in zip(parts, delta)]
        if all(0 <= p <= top for p, top in zip(moved, limits)):
            yield moved


def _near16(value):
    parts = (value & 31, (value >> 5) & 63, value >> 11)
    for r, g, b in _near(parts, (31, 63, 31), (3, 6, 3), (8, 4, 8)):
        yield r | g << 5 | b << 11


def _near24(value):
    for r, g, b in _near(_rgb24(value), (255, 255, 255), (3, 3, 3), (1, 1, 1)):
        yield r | g << 8 | b << 16


class _Pictures:
    def __init__(self, read):
        self.read = read

    def header(self, address):
        x, y, row, bits, data, palette, methods = struct.unpack("<4H3I", self.read(address, 20))
        assert not palette and methods in (RLE16, RAW24), "unexpected picture at 0x%08x" % address
        return x, y, row, bits, data, methods

    def decode(self, address):
        """(colours, data address, size in bytes)."""
        x, y, row, bits, data, methods = self.header(address)
        if methods == RAW24:
            assert bits == 24 and row == 3 * x
            raw = self.read(data, row * y)
            return [raw[i] | raw[i + 1] << 8 | raw[i + 2] << 16
                    for i in range(0, len(raw), 3)], data, len(raw)
        assert bits == 16
        colors, at = [], data
        while len(colors) < x * y:
            count = self.read(at, 1)[0]
            if count:
                colors += [struct.unpack("<H", self.read(at + 1, 2))[0]] * count
                at += 3
            else:
                count = self.read(at + 1, 1)[0]
                assert count
                colors += struct.unpack("<%dH" % count, self.read(at + 2, 2 * count))
                at += 2 + 2 * count
        assert len(colors) == x * y, "unexpected picture at 0x%08x" % address
        return colors, data, at - data


def _encode16(colors):
    out, at, total = bytearray(), 0, len(colors)
    repeats = lambda i: i + 2 < total and colors[i] == colors[i + 1] == colors[i + 2]
    while at < total:
        if repeats(at):
            end = at
            while end < total and end - at < 255 and colors[end] == colors[at]:
                end += 1
            out += struct.pack("<BH", end - at, colors[at])
        else:
            end = at
            while end < total and end - at < 255 and not repeats(end):
                end += 1
            out += struct.pack("<BB%dH" % (end - at), 0, end - at, *colors[at:end])
        at = end
    return bytes(out)


def _key_picture(pictures, source, inner):
    """A Gold theme key repainted: black becomes navy, the inside becomes `inner`
    and the shades in between (outline, soft edges) end up half way."""
    colors, _, _ = pictures.decode(source)
    base = _luma(_rgb16(max(set(colors), key=colors.count)))
    target = _rgb(inner)

    def paint(value):
        k = min(_luma(_rgb16(value)) / base, 1.6)
        if k <= 1:
            return _pack16(tuple(n + k * (t - n) for n, t in zip(NAVY, target)))
        return _pack16(tuple(t + (k - 1) * 0.5 * (255 - t) for t in target))

    return _encode16([paint(v) for v in colors])


def _swaps(pictures, addresses, methods, background):
    """Colour swaps that turn the `background` colour navy, and the way back.

    Shades between the background and white (soft edges, glows) get their share
    of navy. Every swapped colour goes to one that no picture of the group uses
    unswapped, and never two to the same one: going back is exact."""
    wide = methods == RAW24
    rgb, pack, near = (_rgb24, _pack24, _near24) if wide else (_rgb16, _pack16, _near16)
    counts, areas = {}, []
    for address in addresses:
        assert pictures.header(address)[5] == methods
        colors, data, size = pictures.decode(address)
        assert max(set(colors), key=colors.count) == background, \
            "unexpected background at 0x%08x" % address
        areas.append((data, size, len(colors)))
        for value in colors:
            counts[value] = counts.get(value, 0) + 1
    old_background = rgb(background)

    def ideal(value):
        color = rgb(value)
        light = (_luma(color) - _luma(old_background)) / (255 - _luma(old_background))
        keep = 1 - min(max(light, 0), 1)
        return pack(tuple(c + keep * (n - o) for c, n, o in zip(color, NAVY, old_background)))

    stays = {v for v in counts if ideal(v) == v}
    swaps, used = {}, set()
    for value in sorted(set(counts) - stays, key=lambda v: (v != background, -counts[v], v)):
        goal = ideal(value)
        swaps[value] = next(c for c in near(goal) if c not in used and c not in stays and c != value)
        used.add(swaps[value])
    assert swaps[background] == pack(NAVY)
    back = {new: old for old, new in swaps.items()}
    for value in counts:                       # there and back gives the original
        painted = swaps.get(value, value)
        assert back.get(painted, painted) == value
    return areas, swaps, back


def apply(read, patch, new_table, symbols):
    """Writes the theme into the firmware: read(address, n), patch(address, old,
    new), new_table(bytes) -> address, and the symbols of hsm_bin."""
    pictures = _Pictures(read)
    jump = lambda name: bytes.fromhex("dff800f0") + _word(symbols[name] | 1)   # ldr.w pc, [pc]

    # colours: the stock table gains the HSM row and moves
    stock = read(COLOR_TABLE, 7 * 32 * 4)
    assert struct.unpack_from("<I", stock, 0)[0] == 0x000E0E0D                # Gold background
    assert struct.unpack_from("<I", stock, 4 * 6)[0] == 0x005A86A2            # Gold's gold
    assert len(HSM_COLORS) == 32
    row = b"".join(_word(r | g << 8 | b << 16) for r, g, b in map(_rgb, HSM_COLORS))
    colors = new_table(stock + row)
    for literal in COLOR_LITERALS:
        patch(literal, _word(COLOR_TABLE), _word(colors))

    # scenes: where the HSM row is, and what it holds in each scene
    palettes = b"".join(_bgr(_tint(_rgb(c), scene))
                        for scene in SCENE_HUES for c in HSM_COLORS + [LIT])
    scene_theme = new_table(_word(colors + HSM * 32 * 4) + palettes)
    patch(symbols["scene_theme_data"], bytes(4), _word(scene_theme))

    # keyboard keys: three new pictures and the tables with 8 themes
    hsm_keys = []
    for source, inner in HSM_KEYS:
        data = _key_picture(pictures, source, inner)
        x, y, line, bits, _, methods = pictures.header(source)
        hsm_keys.append(new_table(struct.pack("<4H3I", x, y, line, bits, new_table(data), 0, methods)))
    for address in KEY_SPECIAL + KEY_LETTER + KEY_PRESSED:
        assert pictures.header(address)[:2] == (70, 64)
    table = lambda keys: struct.pack("<8I", *keys)
    special = new_table(table(KEY_SPECIAL + (hsm_keys[0],)))
    letters = new_table(table(KEY_LETTER + (hsm_keys[1],)) + table(KEY_PRESSED + (hsm_keys[2],)))
    patch(KEY_SPECIAL_LITERAL, _word(KEY_SPECIAL_TABLE), _word(special))
    patch(KEY_LETTER_LITERAL, _word(KEY_LETTER_TABLE), _word(letters))
    patch(KEY_PRESSED_OFFSET, bytes.fromhex("09f11c07"), bytes.fromhex("09f12007"))

    # dark background pictures: colour swaps done in memory by hsm.c
    groups, ranges = [], []
    for addresses, methods, background in ((GRAY16_A, RLE16, 0x1062), (GRAY16_B, RLE16, 0x1082),
                                           (GRAY24, RAW24, 0x0E0E0D)):
        areas, swaps, back = _swaps(pictures, addresses, methods, background)
        ranges += [(data, data + size) for data, size, _ in areas]
        listing = new_table(b"".join(struct.pack("<2I", data, count) for data, _, count in areas))
        pairs = lambda mapping: new_table(b"".join(struct.pack("<2I", *item)
                                                   for item in sorted(mapping.items())))
        groups.append(struct.pack("<6I", 3 if methods == RAW24 else 2, len(areas), listing,
                                  len(swaps), pairs(swaps), pairs(back)))
    ranges.sort()
    assert all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])), "overlapping pictures"
    theme = new_table(_word(len(groups)) + b"".join(groups))
    patch(symbols["theme_data"], bytes(4), _word(theme))

    # when the settings are loaded: the theme check (0 to 6) becomes theme_check
    patch(0x16DA0, bytes.fromhex("b4f8ce00062888bfa4f8ce60"),
          struct.pack("<4H", 0x4620, 0x4901, 0x4788, 0xE001)      # mov r0, r4; ldr r1; blx r1; b
          + _word(symbols["theme_check"] | 1))
    # GLOBAL > Display: the theme field goes up to 7 (button, drag and bar)
    patch(0x16B34, bytes.fromhex("0628"), bytes.fromhex("0728"))              # cmp r0, #7
    patch(0x45FA4, bytes.fromhex("00eb40004fea4000"),
          bytes.fromhex("c0ebc000aff30080"))                                  # rsb: x7; nop.w
    patch(0x17A06, bytes.fromhex("0622"), bytes.fromhex("0722"))              # movs r2, #7
    # name on screen, colours written into the code and the picture painting
    patch(0x179F8, bytes.fromhex("c93004f06ff90146"), jump("theme_name"))
    patch(0x39ED4, bytes.fromhex("5048d7f784fb1034"), jump("theme_paint_bg"))
    patch(0x39FEC, bytes.fromhex("0c48d7f7f8fa0096"), jump("theme_paint_inner"))
    patch(0x445F6, bytes.fromhex("d8496068edf73ffb6068"),
          bytes.fromhex("dff804f000bf") + _word(symbols["theme_looper_bg"] | 1))  # ldr.w pc, [pc, #4]
    patch(0x42B6C, bytes.fromhex("60680021eff784f8"), jump("theme_dialog_bg"))
    patch(0x07158, bytes.fromhex("30b593b002216846"), jump("theme_apply"))
    # lower fields of the home screen, in the style of the top buttons
    patch(0x47154, bytes.fromhex("1420e1f707ffcaf7"), jump("theme_home"))
    patch(0x3A1E0, bytes.fromhex("10b50446406888b0"), jump("theme_slider"))
