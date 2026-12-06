"""Bottom fields of the home screen in the HSM theme, on the build made from the official
firmware: the preset row in the style of the top buttons; quick controls without a box.

The other themes are compared with the official firmware; the HSM theme, which the
official firmware does not have, is checked against absolute values. With ImageMagick it
also draws a rough preview (letters and bars approximated).

    python3 -B test_fields.py
"""
import os
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config
from vfp import VCPU
import dtcm
import hsm_bin
import theme

NEW = config.NEW
BASE = config.OFFICIAL
S = {k: v & ~1 for k, v in hsm_bin.SYMBOLS.items()}
SP = 0x2002E000
INFO, TEXT = 0x20012000, 0x20013000
HOME_END = 0x4714a

fails = []


def check(cond, text):
    if not cond:
        fails.append(text)


class Stop(Exception):
    pass


class Screen:
    """A firmware with the drawing primitives replaced by a log."""

    def __init__(self, path, skin):
        c = self.c = VCPU(path)
        self.is_new = path == NEW
        dtcm.load(c)
        c.wr(0x200089b4, skin, 2)
        self.log, self.color, self.pen = [], 0, 1
        self.pressed, self.bk, self.label = False, 0, b""

        def op(name, n, extra=0):
            def f(c):
                args = [self.signed(c.r[i]) for i in range(n)]
                args += [self.signed(c.rd(c.r[13] + 4 * i)) for i in range(extra)]
                self.log.append((name, self.color, self.pen) + tuple(args))
            return f
        c.stubs[0x115e2] = lambda c: setattr(self, "color", c.r[0])
        c.stubs[0x1183c] = lambda c: setattr(self, "pen", c.r[0])
        c.stubs[0x10104] = op("rect", 4)
        c.stubs[0x1015c] = op("filled", 4, 1)
        c.stubs[0xff9c] = op("rounded_line", 4, 1)
        c.stubs[0xe9e4] = op("border", 4, 1)
        c.stubs[0xfe4c] = op("line", 4)
        for a in (0x1161c, 0x11878, 0x32834):
            c.stubs[a] = lambda c: None

        def text(c):
            r = c.r[1]
            self.log.append(("text", self.color, self.pen,
                             *[self.signed(c.rd(r + 2 * i, 2), 16) for i in range(4)],
                             c.string(c.r[0])))
        c.stubs[0xfa0c] = text
        c.stubs[0x4636] = lambda c: c.r.__setitem__(0, int(self.pressed))
        c.stubs[0x4570] = lambda c: c.r.__setitem__(0, self.bk)
        c.stubs[0x45a0] = lambda c: c.r.__setitem__(0, 0)

        def copy_label(buf):
            for i, v in enumerate(self.label + b"\0"):
                c.wr(buf + i, v, 1)
        c.stubs[0x45e0] = lambda c: copy_label(c.r[1])
        c.stubs[0x24832] = lambda c: copy_label(c.r[1])
        c.stubs[0x4338] = lambda c: self.log.append(("default_button", c.rd(c.r[0] + 4)))
        c.stubs[0x24708] = lambda c: self.log.append(("default_control", c.rd(c.r[0] + 4)))

    @staticmethod
    def signed(v, bits=32):
        return v - (1 << bits) if v >> (bits - 1) else v

    def colour(self, i):
        return self.c.call(0x28f68, i)

    def item(self, cmd, x0, y0, x1, y1):
        for i, v in enumerate((0x30000000, cmd, 0, 0, x0, y0, x1, y1)):
            self.c.wr(INFO + 4 * i, v, 4)
        return INFO

    def draw(self, address, cmd, rect):
        self.log = []
        r = self.c.call(address, self.item(cmd, *rect), limit=200000)
        return r, self.log

    def paint(self):
        """The WM_PAINT handling of the home screen."""
        self.log = []

        def end(c):
            raise Stop
        self.c.stubs[HOME_END] = end
        try:
            self.c.call(0x47154, regs={7: 3}, sp=SP, limit=200000)
        except Stop:
            pass
        else:
            check(False, "the painting did not reach its end")
        del self.c.stubs[HOME_END]
        return self.log

    def bars(self, skin):
        """The 10 words that ChangeSkin hands to the value-bar skin."""
        got = []
        self.c.stubs[0x2015c] = lambda c: got.append(
            ([c.rd(c.r[0] + 4 * i) for i in range(10)], c.r[1]))
        if self.is_new:                      # repainting the pictures is test_theme's job
            self.c.stubs[S["theme_images"]] = lambda c: None
        self.c.stubs[0x4728] = lambda c: None
        self.c.stubs[0x45c8] = lambda c: None
        self.c.call(0x7158, skin, limit=400000000)
        check(len(got) == 1, "ChangeSkin called the bar skin %d times" % len(got))
        return got[0]


# 1) painting of the home screen
for skin in range(7):
    a, b = Screen(NEW, skin).paint(), Screen(BASE, skin).paint()
    check(a == b and a, "painting of theme %d differs from the base" % skin)
hsm = Screen(NEW, 7)
log = hsm.paint()
boxes = [e[3:7] for e in log if e[0] == "filled"]
# the "+ SCENE" button takes the right part of the row
check(boxes == [(118, 308, 539, 359)], "boxes of the painting %r" % boxes)
check(all(e[1] == hsm.colour(5) for e in log if e[0] == "filled"), "inner fill of the boxes")
borders = [e for e in log if e[0] == "border"]
check(len(borders) == 3 and all(e[1] == hsm.colour(7) and e[2] == 1 for e in borders), "borders of the boxes")
check([e[2] for e in log if e[0] == "line"] == [2, 2, 2], "top lines")
print("1) painting: themes 0 to 6 identical to the base; HSM draws the preset row in the style of the top buttons, with no box on the quick controls")

# 2) preset control
for skin in range(8):
    for cmd in (0, 5, 7, 0xf, 0x13, 0x14):
        if skin == 7 and cmd != 0x13:
            continue                       # the official firmware has no theme 7 to compare with
        pair = (Screen(NEW, skin),) + ((Screen(BASE, skin),) if skin < 7 else ())
        for t in pair:
            t.label = b"A01"
        results = [t.draw(0x3a1e0, cmd, (0, 0, 39, 51)) for t in pair]
        r1, a = results[0]
        if skin == 7:
            check(r1 == 0 and a == [("filled", 0x146a8a, a[0][2], 4, 4, 35, 47, 3)], "moving part %r" % a)
        else:
            r2, b = results[1]
            check(a == b and (r1 == r2 or cmd in (0, 5)), "control theme %d command %d differs" % (skin, cmd))
print("2) preset control: only the moving part changes, and only on HSM")

# 3) value bars
for skin in range(8):
    a, b = Screen(NEW, skin).bars(skin), Screen(BASE, skin).bars(skin)
    if skin < 7:
        check(a == b, "bars of theme %d changed" % skin)
    else:
        t = Screen(NEW, 7)
        check(a[0] == [0x146a8a] * 4 + [t.colour(0)] * 4 + [t.colour(7), t.colour(1)] and a[1] == b[1],
             "HSM bars %r" % (a,))
print("3) value bars: on HSM the filled part is #8a6a14, the empty part blue, the frame yellow")


# ---------------------------------------------------------------- preview ----
def rgb(v):
    return "#%02x%02x%02x" % (v & 255, v >> 8 & 255, v >> 16 & 255)


def to_magick(log, dx, dy):
    out = []
    for e in log:
        name = e[0]
        if name.startswith("default"):
            continue
        colour = rgb(e[1])
        x0, y0, x1, y1 = e[3] + dx, e[4] + dy, e[5] + dx, e[6] + dy
        if name == "rect":
            out += ["-fill", colour, "-stroke", "none", "-draw", "rectangle %d,%d %d,%d" % (x0, y0, x1, y1)]
        elif name == "filled":
            out += ["-fill", colour, "-stroke", "none", "-draw",
                    "roundrectangle %d,%d %d,%d %d,%d" % (x0, y0, x1, y1, e[7], e[7])]
        elif name in ("border", "rounded_line"):
            out += ["-fill", "none", "-stroke", colour, "-strokewidth", "1", "-draw",
                    "roundrectangle %d,%d %d,%d %d,%d" % (x0, y0, x1, y1, e[7], e[7])]
        elif name == "line":
            out += ["-fill", "none", "-stroke", colour, "-strokewidth", str(e[2]), "-draw",
                    "line %d,%d %d,%d" % (x0, y0, x1, y1)]
    return out


def letters(text, x0, y0, x1, y1, colour, size):
    return ["-stroke", "none", "-fill", colour, "-pointsize", str(size), "-gravity", "NorthWest",
            "-draw", "gravity Center text %d,%d '%s'" % ((x0 + x1) // 2 - 400, (y0 + y1) // 2 - 240, text)]


def screen_args(path):
    """The whole home screen, approximated."""
    t = Screen(path, 7)
    bars, _ = t.bars(7)
    args = ["-size", "800x480", "xc:" + rgb(t.colour(0))]
    for i, name in enumerate(("CTRL/EXP", "DRUM", "GLOBAL", "EDIT")):
        x = (20, 213, 407, 600)[i]
        for cmd in (5, 0x12):
            t.label = name.encode()
            args += to_magick(t.draw(0x3a470, cmd, (0, 0, 179, 79))[1], x, 0)
        args += letters(name, x, 10, x + 179, 79, "white", 30)
    args += to_magick(t.paint(), 0, 0)
    args += letters("A01", 118, 160, 682, 305, "white", 120)
    for x, sign in ((20, "<"), (692, ">")):
        args += ["-fill", rgb(t.colour(29)), "-stroke", "none", "-draw", "rectangle %d,156 %d,359" % (x, x + 87)]
        args += letters(sign, x, 156, x + 87, 359, "white", 40)
    t.label = b"CLEAN"
    t.log = []
    for cmd, rect in ((0x14, (0, 0, 563, 51)), (0x13, (150, 0, 189, 51))):
        _, log = t.draw(0x3a1e0, cmd, rect)
        args += to_magick([e for e in log if e[0] != "text"], 118, 308)
    args += letters("CLEAN", 118, 308, 681, 359, "white", 30)
    for i, (name, value) in enumerate((("AMP  Gain", 72), ("AMP  VOL", 50), ("RVB  Mix", 31))):
        x = 33 + (0, 257, 512)[i]
        args += letters(name, x, 368, x + 219, 411, "white", 26)
        end = x + 219 * value // 100
        args += ["-fill", rgb(bars[4]), "-stroke", "none", "-draw", "rectangle %d,415 %d,464" % (x, x + 219),
                 "-fill", rgb(bars[0]), "-draw", "rectangle %d,415 %d,464" % (x, end),
                 "-fill", "none", "-stroke", rgb(bars[8]), "-strokewidth", "1",
                 "-draw", "rectangle %d,415 %d,464" % (x, x + 219)]
        args += letters(str(value), x, 415, x + 219, 464, "white", 30)
    return args


FONTS = ("/System/Library/Fonts/Supplemental/Arial Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
font = os.environ.get("PREVIEW_FONT") or next((f for f in FONTS if os.path.isfile(f)), None)
if shutil.which("magick") and font:                   # optional: a rough preview of the home screen
    folder = os.path.join(config.WORK, "fields-preview")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, "home_hsm.png")
    done = subprocess.run(["magick", "-font", font] + screen_args(NEW) + [target], capture_output=True)
    print("preview:", target if not done.returncode else "ImageMagick failed (not a test; skipped)")
else:
    print("(preview skipped: needs ImageMagick and a TrueType font; set PREVIEW_FONT to one)")

print("FAILURES:" if fails else "ALL OK", *fails[:30], sep="\n  ")
sys.exit(1 if fails else 0)
