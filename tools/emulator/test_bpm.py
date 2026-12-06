"""The BPM text of the home screen as a tap-tempo button, running the .bin itself in the
emulator with real touches (through Hotone's touch dispatcher).

    python3 -B test_bpm.py [--screens]

Nothing is sent to any device.
"""
import sys

sys.dont_write_bytecode = True
from pedal import *                               # noqa: E402,F403

TEMPO = 0x20008bf2                                    # tempo in use, in ms
TAP_MAGIC, TAP_STORED = 0x2000894c, 0x2000894e
BPM = (700, 118)                                      # the BPM text: 120
HOLD = (480, 118)                                     # the button that locks the screen
fails, checks = [], 0


def check(cond, what):
    global checks
    checks += 1
    if not cond:
        fails.append(what)
        print("FAILED:", what, flush=True)


def part(title):
    print("== " + title, flush=True)


def taps(p, gaps, x=None, y=None):
    """Taps on the BPM separated by `gaps` ms (foot to foot) and the tempo after each one."""
    x, y = (x, y) if x is not None else BPM
    out = []
    for gap in gaps:
        p.time += gap
        p.at(p.time)
        p.touch(x, y, True)
        p.at(p.time + 60)
        p.touch(x, y, False)
        out.append(p.c.rd(TEMPO, 2))
    return out


def main():
    p = Pedal(draw=False)
    c = p.c
    del c.stubs[0x28ab8]                              # a real SetTapTempoVal, with our filter

    def bus(c):                                       # I2C/SPI: they wait for a real part
        c.r[0] = 0

    def answered(c):                                  # the audio processor answers "done"
        c.wr(0x202002f8 + 0x11, 1, 1)
        c.r[0] = 1

    c.stubs[0x267c8] = bus
    c.stubs[0x2319c] = bus
    c.stubs[0x24a3c] = answered
    c.wr(BANK, 0, 2)
    p.tick()

    part("preset without scenes")
    start = c.rd(TEMPO, 2)
    keys = p.stock_keys
    check(start == 500, "the demo preset is at 120 BPM: %d ms" % start)
    p.time = 100000
    first = taps(p, [0])[0]
    check(first == 500, "the first tap only starts counting (500 ms): %d" % first)
    got = taps(p, [400, 400, 400])
    check(got == [400, 400, 400], "taps every 400 ms give 150 BPM: %s" % got)
    got = taps(p, [600])
    check(got == [600], "slower taps: 100 BPM: %s" % got)
    got = taps(p, [100])
    check(got == [240], "faster than the limit stays at 240 ms (250 BPM): %s" % got)
    got = taps(p, [4000])
    check(got == [240], "after a long pause the tap only restarts the count: %s" % got)
    got = taps(p, [500])
    check(got == [500], "and the next one measures the interval: %s" % got)
    check(p.stock_keys == keys, "the tap on the screen does not go through the footswitch function")
    check(c.rd(STATE, 4) == 1, "stays on the home screen")
    p.tick()

    part("the sides of the button")
    c.wr(TEMPO, 500, 2)
    for label, point in (("the strip between HOLD and BPM", (625, 118)), ("above the panel", (650, 83)),
                         ("below the panel", (650, 155))):
        taps(p, [5000], *point)
        got = taps(p, [450], *point)
        check(got == [500] and c.rd(STATE, 4) == 1, "tapping %s does not change the tempo: %s" % (label, got))
    for label, point in (("the top corner", (628, 86)), ("the bottom corner", (797, 152)),
                         ("the middle of the text", (700, 118)), ("the tip of the text", (772, 136)),
                         ("the gap to the right of the text", (790, 100)), ("the gap below the text", (640, 148))):
        c.wr(TEMPO, 500, 2)
        taps(p, [5000], *point)
        got = taps(p, [450], *point)
        check(got == [450], "tapping %s counts: %s" % (label, got))
    check(c.rd(STATE, 4) == 1, "stays on the home screen")

    part("with scenes, the scene buttons stay the same")
    p.tap(1)
    r = p.record()
    check(r and r["present"] == 0b0011 and p.current() == 1, "tapping + SCENE creates scene 2: %s" % (r,))
    got = taps(p, [5000, 380, 380])
    check(got[1:] == [380, 380], "with scenes, BPM is a button too: %s" % got)
    check(p.current() == 1 and p.record()["present"] == 0b0011, "and the tap does not touch the scenes")
    p.tap(0)
    check(p.current() == 0, "the scene buttons keep responding")

    part("a finger that starts on the BPM and slides across it")
    taps(p, [5000])
    p.time += 450
    p.at(p.time)
    p.touch(700, 118, True)
    p.touch(730, 125, True)                           # slides inside the text
    p.touch(785, 140, True)                           # and then onto the strip beside it
    p.at(p.time + 80)
    p.touch(785, 140, False)
    check(c.rd(TEMPO, 2) == 450 and p.menu() == 0, "sliding on the BPM counts as one tap only: %d" % c.rd(TEMPO, 2))
    got = taps(p, [450])
    check(got == [450], "and the next tap measures 450 ms: %s" % got)

    part("only on the home screen")
    c.wr(STATE, 13, 4)                                # locked
    before = c.rd(TEMPO, 2)
    got = taps(p, [700])
    check(got == [before], "with the screen locked the tap does not count: %s" % got)
    c.wr(STATE, 1, 4)

    part("global tempo")
    c.wr(TAP_STORED, 500, 2)
    c.wr(TAP_MAGIC, 0x5447, 2)
    p.time += 8000
    taps(p, [0])
    got = taps(p, [420, 420])
    check(got == [420, 420] and c.rd(TAP_STORED, 2) == 420, "in GLOBAL mode the tap stores the tempo: %s %d"
          % (got, c.rd(TAP_STORED, 2)))
    c.wr(TAP_MAGIC, 0, 2)

    print("%d checks, %d failures" % (checks, len(fails)))
    for what in fails:
        print("  -", what)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
