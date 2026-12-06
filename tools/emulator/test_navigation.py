"""Navigation as on the pedal: real touches on the buttons, the periodic routine of the
current screen every millisecond, and a stack of the real size. This is the test that
was missing when a test build froze the pedal on leaving the home screen.

    python3 -B test_navigation.py [firmware.bin]

Nothing is sent to any device.
"""
import sys

sys.dont_write_bytecode = True
import pedal                                      # noqa: E402
from pedal import *                               # noqa: E402,F403

STACK_TOP = 0x20004c00                                # the real stack, about 19 KB
LIMIT = 80000000                                      # instructions; going past this means a freeze
HOME_WINDOW, ID_BIG_TEXT, ID_NAME_BAR = 0x200053a0, 0x844, 0x845
HOME = 1
BUTTONS = (("CTRL/EXP", 110), ("DRUM", 303), ("GLOBAL", 496), ("EDIT", 690))
BACK = (92, 45)
SAVE = (705, 45)                                      # SAVE while editing, OK when saving
passed = failed = 0


class Stop(Exception):
    pass


def check(label, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print("  ok    %s" % label, flush=True)
    else:
        failed += 1
        print("  FAIL %s %s" % (label, detail), flush=True)


class Real(pedal.Pedal):
    def __init__(self, path):
        super().__init__(path, draw=False)
        c = self.c
        c.wr(BANK, 0, 2)

        def stop(c):
            raise Stop("assert, line %d, called from 0x%x" % (c.r[2], c.r[14]))

        def bus(c):                                   # I2C/SPI: they wait for a real part
            c.r[0] = 0

        c.stubs[0x418e0] = stop
        c.stubs[0x267c8] = bus
        c.stubs[0x2319c] = bus

        def answered(c):                              # every answer from the audio
            c.wr(0x202002f8 + 0x11, 1, 1)             # processor arrives fine and says "done"
            c.r[0] = 1

        c.stubs[0x24a3c] = answered

        def reload(c):                                # only if a question was left unanswered
            raise Stop("audio processor reload, requested from 0x%x; calls: %s"
                       % (c.r[14], ["%x" % h[0] for h in self.m.hist[-12:]]))

        c.stubs[0x232c0] = reload
        c.stubs.pop(0x28ab8, None)                    # a real tap tempo
        original = c.call

        def call(addr, *args, sp=None, regs=None, limit=LIMIT):
            return original(addr, *args, sp=STACK_TOP - 0x80, regs=regs, limit=min(limit, LIMIT))

        c.call = call
        self.ms(30)

    def run(self, address, *args, limit=LIMIT):
        return self.c.call(address, *args, limit=limit)

    def state(self):
        return self.c.rd(STATE, 4)

    def ms(self, n):
        for _ in range(n):
            self.time += 1
            self.at(self.time)
            self.c.wr(0x20008700 + 0x5a4, self.time, 4)
            routine = self.c.rd(0x80000014 + 4 * self.state(), 4)
            if routine:
                self.run(routine & ~1)
            if self.time % 5 == 0:
                self.run(0x10074)

    def press(self, x, y, down):                      # through the current screen's handler
        c = self.c
        c.wr(MSG, x | (480 - y) << 16, 4)
        c.wr(MSG + 4, 0, 2)
        c.wr(MSG + 6, int(down), 1)
        c.wr(MSG + 7, 2 << 4, 1)
        self.run(c.rd(0x800000cc + 4 * self.state(), 4) & ~1, MSG, 0)
        self.exec()

    def finger(self, x, y, hold=100):
        for _ in range(hold // 10):
            self.press(x, y, True)
            self.ms(10)
        self.press(x, y, False)
        self.ms(60)

    def scenes_on(self):
        r = self.record()
        return bool(r and r["present"] > 1)

    def home_ok(self, label):
        wanted = not self.scenes_on()
        got = (self.visible(ID_NAME_BAR), self.visible(ID_BIG_TEXT))
        check(label + ": home screen is right", self.state() == HOME and got == (wanted, wanted),
              "screen %d, visible %s, expected %s" % (self.state(), got, wanted))


def tour(p, label):
    for name, x in BUTTONS:
        p.finger(x, 45)
        p.ms(150)
        check("%s: %s opens" % (label, name), p.state() != HOME, "screen %d" % p.state())
        p.finger(*BACK)
        p.ms(250)
        p.home_ok("%s: back from %s" % (label, name))


def without_scenes(path):
    print("without scenes")
    p = Real(path)
    p.home_ok("at power-on")
    tour(p, "without scenes")


def with_scenes(path):
    print("with scenes")
    p = Real(path)
    p.finger(611, 333, 120)
    check("+ SCENE creates scene 2", p.scenes_on() and p.current() == 1)
    p.home_ok("with scenes")
    tour(p, "with scenes")
    p.finger(187, 333)
    check("BASE after the tour", p.current() == 0, "scene %d" % p.current())
    p.finger(329, 333)
    check("scene 2 after the tour", p.current() == 1, "scene %d" % p.current())

    print("editing scene 2")
    before = p.blocks()
    p.finger(690, 45)                                 # EDIT
    p.ms(150)
    p.finger(426, 152)                                # AMP block
    p.ms(100)
    p.finger(120, 418)                                # on/off
    p.ms(100)
    changed = p.blocks()
    check("AMP off while editing", changed != before, "%x %x" % (before, changed))
    p.finger(400, 422)                                # EDIT of the block
    p.ms(200)
    volume = p.param(2, 0)
    p.finger(150, 440)                                # AMP volume by touch
    p.ms(150)
    louder = p.param(2, 0)
    check("volume changed on the block screen", louder != volume, "%d %d" % (volume, louder))
    p.finger(*BACK)
    p.ms(200)
    p.finger(*BACK)
    p.ms(300)
    p.home_ok("after editing")
    check("scene 2 is still on", p.current() == 1, "scene %d" % p.current())
    p.finger(187, 333)
    p.ms(100)
    check("BASE brings the AMP back", p.blocks() == before, "%x %x" % (p.blocks(), before))
    check("and BASE's volume", p.param(2, 0) == volume, "%d %d" % (p.param(2, 0), volume))
    p.finger(329, 333)
    p.ms(100)
    check("scene 2 kept the edit", p.blocks() == changed, "%x %x" % (p.blocks(), changed))
    check("and its volume", p.param(2, 0) == louder, "%d %d" % (p.param(2, 0), louder))

    print("saving through the screen")
    p.finger(690, 45)                                 # EDIT
    p.ms(150)
    p.finger(*SAVE)
    p.ms(200)
    check("SAVE opens the save screen", p.state() == 3, "screen %d" % p.state())
    written = len(p.writes)
    p.finger(*SAVE)                                   # OK
    p.ms(600)
    saved = p.record(slot=0)
    check("OK stores the preset with its scenes", len(p.writes) > written and saved is not None
          and saved["present"] > 1, "%s %s" % (p.writes[written:], saved))
    for _ in range(3):
        if p.state() == HOME:
            break
        p.finger(*BACK)
        p.ms(250)
    p.home_ok("after saving")

    print("scene menu and leaving from under it")
    p.finger(329, 333, 900)                           # hold scene 2
    p.ms(100)
    check("holding opens the menu", p.menu() != 0)
    p.finger(710, 43)                                 # CLOSE
    p.ms(150)
    check("CLOSE closes the menu", p.menu() == 0)
    p.home_ok("after the menu")
    p.finger(329, 333, 900)
    p.ms(100)
    p.run(0x29110, 2, 0xf)                            # changing screens with the menu open
    p.ms(250)
    check("changing screens takes the menu along", p.state() == 2 and p.menu() == 0,
          "screen %d, menu %x" % (p.state(), p.menu()))
    p.finger(*BACK)
    p.ms(300)
    p.home_ok("back without the menu")
    tour(p, "at the end")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else pedal.NEW
    print(path)
    for scenario in (without_scenes, with_scenes):
        try:
            scenario(path)
        except Exception as e:                        # it froze: the emulator stops here
            check("does not freeze", False, "%s: %s" % (type(e).__name__, str(e)[:400]))
    print("%d ok, %d failed" % (passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
