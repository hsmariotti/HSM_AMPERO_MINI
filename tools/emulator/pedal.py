"""The simulated pedal of the scene tests: the .bin in the emulator, with the audio
processor and the flash write replaced by logs."""
import os
import struct
import sys

sys.dont_write_bytecode = True
import config                                         # noqa: E402  (also puts this folder and firmware/ on sys.path)

from demo import boot, preset, screen, tick, save     # noqa: E402
import hsm_bin                                        # noqa: E402

HERE = config.HERE
NEW = config.BUILT                                    # the firmware built from Hotone's V2.2
OUT = os.path.join(config.WORK, "screens")            # images go here (git-ignored)
SHOTS = "--screens" in sys.argv                       # pictures need ImageMagick; off by default
S = hsm_bin.SYMBOLS

PRESET = 0x200089e0
MODELS, PARAMS, ON, REC = PRESET + 0x2e, PRESET + 0x46, PRESET + 0x1ae, PRESET + 0x154
EXP_TYPE, EXP_BLOCK, EXP_PARAM = PRESET + 0x1ba, PRESET + 0x1be, PRESET + 0x1ce
BANK, SYS_TIME, STATE, MSG = 0x200088e6, 0x20008ca4, 0x20008c38, 0x82700000
SLOT = lambda n: 0x778000 + 0x22c * n
SECTOR = lambda n: 0x786000 + 0x1000 * n
BASE_ON = 0x195                                       # FX1, AMP, CAB, DLY, REVERB
# the emWin routines that paint pixels: skipping them makes the emulator about five times faster
PIXELS = (0x3bed0, 0x391b8, 0x3b7cc, 0x360b8, 0x37754, 0x394f8)
NAMES = ("CLEAN", "DRIVE", "DIST", "BGMFF", "FUZZ", "8FUZZ", "SOLO",
         "8CTVE", "CHRUS", "PHASR", "FLNGR", "TREML", "DELAY", "RVERB")
COLOURS = ("cyan", "yellow", "red", "purple", "green", "blue", "white")


def checksum(data):
    total = 0xa5c3
    for value in data:
        total = ((total << 5 | total >> 27) + value) & 0xffffffff
    return (total ^ total >> 16) & 0xffff


def item_box(item):
    """The boxes of the scene menu, as in scenes.c."""
    if item == "close":
        return 640, 14, 140, 58
    if item == "clear":
        return 20, 410, 760, 55
    kind, k = item
    if kind == "name":                                # 0 to 13
        return 20 + 109 * (k % 7), 108 + 54 * (k // 7), 104, 49
    if kind == "colour":
        return 20 + 109 * k, 248, 104, 51
    assert kind == "copy", item                       # 0 to 2: the other scenes, in order
    return 20 + 255 * k, 336, 250, 55


class Pedal:
    def __init__(self, path=NEW, draw=True):
        self.m = boot(path, 7)
        c = self.c = self.m.c
        self.draw = draw
        self.switched, self.sent, self.dsp, self.writes = [], [], [], []
        self.stock_keys, self.time = 0, 10000
        self.texts = []

        def block_switch(c):                          # AlgorOFFON: memory only
            block, model, on = c.r[0], c.r[1], c.r[2]
            self.switched.append((block, model, on))
            c.wr(0x20008700 + 0x30e + 2 * block, model, 2)
            c.wr(ON + block, on, 1)

        def send(c):                                  # PresetParaChange: what goes to the DSP
            self.sent.append((self.blocks(), self.all_params()))

        def dsp_param(c):                             # ADSP_SetPara
            self.dsp.append((c.r[0], c.r[2], c.r[3]))
            c.r[0] = 1

        def flash_write(c):
            data, address, size = c.r[0], c.r[1], c.r[2]
            self.writes.append((address, size))
            for i in range(size):
                self.m.flash[address + i] = c.rd(data + i, 1)
            c.r[0] = 0

        def ok(c):
            c.r[0] = 1

        def nothing(c):
            c.r[0] = 0

        def fs_function(c):                           # a footswitch as in Hotone's firmware: just log it
            self.stock_keys += 1
            c.wr(c.r[1], 20, 2)                       # FS_NOP

        c.stubs[0x3054] = block_switch
        c.stubs[0x213a8] = send
        c.stubs[0x2480] = dsp_param
        c.stubs[0xd680] = flash_write
        for address in (0x2364, 0x23f0):
            c.stubs[address] = ok
        for address in (0x28ab8, 0x23ec4, 0x23dc4, 0x23bb8):
            c.stubs[address] = nothing
        c.stubs[0x13dc4] = fs_function
        if not draw:
            for address in PIXELS:
                c.stubs[address] = lambda c: None

            def text_in(c):                           # GUI_DispStringInRect: log the text
                at, out = c.r[0], bytearray()
                while len(out) < 80 and c.rd(at, 1):
                    out.append(c.rd(at, 1))
                    at += 1
                self.texts.append(out.decode("latin-1"))

            c.stubs[0xfa0c] = text_in
        preset(self.m, quick=((1, 0, 0), (2, 0, 0), (2, 0, 1)),
               values={(1, 0): 64, (2, 0): 72, (2, 1): 45})
        screen(self.m, 1)
        tick(self.m, 1)

    # reading ----------------------------------------------------------------
    def blocks(self):
        return sum(1 << i for i in range(9) if self.c.rd(ON + i, 1))

    def model(self, b):
        return self.c.rd(MODELS + 2 * b, 2)

    def param(self, b, p):
        return self.c.rd(PARAMS + 30 * b + 2 * p, 2)

    def all_params(self):
        return tuple(self.param(b, p) for b in range(9) for p in range(15))

    def count(self, b):
        return min(self.m.call(0x164f0, b, self.model(b), name="n") & 0xffff, 15)

    def top(self, b, p):
        return self.m.call(0x14300, b, self.model(b), p, name="max") & 0xffff

    def visible(self, ident):                         # is the home-screen item on screen?
        item = self.run(0x322c0, self.c.rd(0x200053a0, 4), ident) & 0xffffffff
        assert item, hex(ident)
        return bool(self.c.rd((self.run(0xefcc, item) & 0xffffffff) + 0x28, 2) & 2)

    def name(self):
        out = bytes(self.c.rd(PRESET + i, 1) for i in range(18)).split(b"\0")[0]
        return out.decode("latin-1").rstrip()

    def painted(self):                                # texts of one painting of the home screen
        self.texts.clear()
        self.run(0x3298c, self.c.rd(0x200053a0, 4))
        self.exec()
        return list(self.texts)

    def current(self):
        return self.c.rd(S["scene_current"], 1)

    def menu(self):
        return self.c.rd(S["scene_menu"], 4)

    def flash(self, at, n):
        return bytes(self.m.flash.get(at + i, 0xff) for i in range(n))

    def record(self, slot=None):
        """The scene record in memory, or what the flash holds for preset `slot`."""
        if slot is None:
            raw = bytes(self.c.rd(REC + i, 1) for i in range(26))
        else:
            raw = self.flash(SLOT(slot) + 0x154, 26)
        magic, present, *masks = struct.unpack_from("<6H", raw)
        names, colours = tuple(raw[12:16]), tuple(raw[16:20])
        stamp, total, check = struct.unpack_from("<3H", raw, 20)
        if magic != 0x4854 or check != checksum(raw[:24]) or not present & 1:
            return None
        return dict(present=present, masks=masks, names=names, colours=colours,
                    stamp=stamp, sum=total)

    # what the musician does ------------------------------------------------
    def run(self, address, *args, limit=300000000):
        return self.m.call(address, *args, limit=limit)

    def exec(self, times=2):
        for _ in range(times):
            self.run(0x10074)

    def tick(self):                                   # periodic routine of the home screen
        self.run(self.c.rd(0x80000018, 4) & ~1)
        self.exec()

    def knob(self, b, p, value):                      # a real SetPara
        self.run(0x2871c, b, self.model(b), p, value)

    def set_blocks(self, mask):                       # as if switched on and off
        for i in range(9):
            self.c.wr(ON + i, mask >> i & 1, 1)

    def touch(self, x, y, pressed):
        c = self.c
        c.wr(MSG, x | (480 - y) << 16, 4)
        c.wr(MSG + 4, 0, 2)
        c.wr(MSG + 6, int(pressed), 1)
        c.wr(MSG + 7, 2 << 4, 1)
        self.run(0x1fc54, MSG, 0)
        self.exec()

    def at(self, ms):
        self.c.wr(SYS_TIME, ms, 4)

    def tap_at(self, x, y, ms=120):
        self.time += 5000
        self.at(self.time)
        self.touch(x, y, True)
        self.at(self.time + ms)
        self.touch(x, y, False)

    def scene_x(self, scene):                         # centre of the button, as in scenes.c
        r = self.record()
        if r and r["present"] > 1:
            return 118 + 142 * scene + 69
        assert scene == 1, "without scenes there is only the + SCENE button"
        return 611

    def tap(self, scene):                             # the scene button on the home screen
        self.tap_at(self.scene_x(scene), 333)

    def hold_scene(self, scene):                      # hold: the menu opens with the finger still there
        x = self.scene_x(scene)
        self.time += 5000
        self.at(self.time)
        self.touch(x, 333, True)
        self.at(self.time + 300)
        self.tick()
        early = self.menu()
        self.at(self.time + 700)
        self.tick()
        opened = self.menu()
        self.touch(x, 333, False)
        self.tick()
        return early, opened

    def pick(self, item):                             # a tap in the menu
        x, y, w, h = item_box(item)
        self.tap_at(x + w // 2, y + h // 2)

    def close(self):
        self.pick("close")
        self.tick()

    def key(self, switch, event):
        c = self.c
        c.wr(MSG, self.time, 4)
        c.wr(MSG + 4, 0, 2)
        c.wr(MSG + 6, event, 1)
        c.wr(MSG + 7, 4 << 4 | switch, 1)
        c.wr(0x20005286, 0, 1)
        self.run(0xd3b4, MSG)
        self.exec()

    def click(self, switch):
        self.key(switch, 1)
        self.key(switch, 4)

    def hold(self, switch):
        self.key(switch, 1)
        self.key(switch, 2)

    def leds(self):
        c = self.c
        for _ in range(3):
            self.run(0x19638)
        state = struct.unpack_from("<I", c.rom, 0x28254)[0]
        names = {"": "off", "GRB": "white", "GB": "cyan", "GR": "yellow",
                 "R": "red", "RB": "purple", "B": "blue", "G": "green"}
        out = []
        for first in (0, 3):
            lit = "".join(x for i, x in enumerate("GRB") if c.rd(state + first + i, 1))
            out.append(names.get(lit, lit))
        return tuple(out)

    def colour(self, index):                          # colour `index` of the HSM theme in use
        return self.run(0x28f68, index)

    def shot(self, name):
        if SHOTS and self.draw:
            tick(self.m, self.c.rd(STATE, 4), 1)
            os.makedirs(OUT, exist_ok=True)
            save(self.m, os.path.join(OUT, name))
            with open(os.path.join(OUT, name + ".ppm"), "rb") as f:
                pixels = f.read()
            os.remove(os.path.join(OUT, name + ".ppm"))
            return pixels
