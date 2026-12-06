"""LEDs, running the firmware's real routine and comparing it with the official one;
CTRL 2/3 state kept out of the EQ memory and cleared at every preset.

    python3 -B test_leds.py
"""
import struct
import sys

from config import *
from emu3 import CPU, SENTINEL
import build

fails, checks = [], 0


def check(cond, what):
    global checks
    checks += 1
    if not cond:
        fails.append(what)
        print("FAILED:", what)


def machine(path):
    c = CPU(path)
    lit = lambda a: struct.unpack_from("<I", c.rom, a)[0]
    c.LEDSTATE, c.FTIME = lit(0x28254), lit(0x28258)
    c.screen = [1]
    c.stubs[0x1667c] = lambda c: c.r.__setitem__(0, c.screen[0])
    for a in (0x23d54, 0x13aec, 0x13b14, 0x13dc4, 0x13a58, 0x13424, 0x3054, 0x17db4):
        c.stubs[a] = lambda c: None
    c.wr(0x20008bf2, 500, 2); c.wr(0x20008c38, 1, 4); c.wr(0x200089c8, 112, 2)
    c.wr(0x2000615a, 0, 2)
    return c


def led(c, base):
    out = []
    for i, col in enumerate("GRB"):
        st = c.rd(c.LEDSTATE + base + i, 1)
        if st:
            out.append(col + ("*%d" % c.rd(c.FTIME + 4 * (base + i), 4) if st == 2 else "~" if st == 3 else ""))
    name = "".join(x[0] for x in out)
    names = {"": "off", "GRB": "white", "GB": "cyan", "R": "red", "B": "blue", "G": "green"}
    t = sorted({x[2:] for x in out if "*" in x})
    pulsing = any(x.endswith("~") for x in out)
    return names.get(name, name) + (" blinking %s" % ",".join(t) if t else " pulsing" if pulsing else (" steady" if out else ""))


def tick(c):
    for _ in range(3):
        c.call(0x19638)
        check(c.r[13] == 0x2002F000, "stack in the LED routine")


m0, m1, ctrl, tempo = 0x2000a0bc, 0x2000a0c0, 0x20008bd8, 0x20008bf2
a, b = machine(OFFICIAL), machine(NEW)
steps = (("home screen", {}), ("FS1 on CTRL, off", {m0: 1}), ("CTRL on", {ctrl: 1}),
          ("tap 800", {tempo: 800}), ("tap 255", {tempo: 255}), ("tap 500", {tempo: 500}),
          ("CTRL off", {ctrl: 0}), ("tap changes while off", {tempo: 640}), ("leaves CTRL", {m0: 0}),
          ("returns already on", {m0: 1, ctrl: 1}), ("leaves", {m0: 0, ctrl: 0}), ("FS2 on TAP", {m1: 1}),
          ("tap 600", {tempo: 600}), ("both together", {m0: 1, ctrl: 1}), ("tap 1000", {tempo: 1000}),
          ("normal", {m0: 0, m1: 0}), ("looper", {"screen": 6}), ("back from looper", {"screen": 1}),
          ("another screen", {"screen": 4}), ("screen 11", {"screen": 11}), ("home", {"screen": 1}))
print("%-24s | %-32s | %s" % ("", "official FS1 / FS2", "HSM FS1 / FS2"))
for name, changes in steps:
    for c in (a, b):
        for k, v in changes.items():
            if k == "screen":
                c.screen[0] = v
            else:
                c.wr(k, v, 4 if k in (m0, m1) else 2)
        tick(c)
    A, B = (led(a, 0), led(a, 3)), (led(b, 0), led(b, 3))
    print("%-24s | %-32s | %s" % (name, " / ".join(A), " / ".join(B)))
    on_ctrl = a.rd(m0, 4) == 1 and a.screen[0] != 6
    on_tap = a.rd(m1, 4) == 1 and a.screen[0] != 6
    if on_ctrl:
        expected = "red pulsing" if b.rd(ctrl, 2) else "red steady"
        check(B[0] == expected, "%s: FS1 %s (expected %s)" % (name, B[0], expected))
    else:
        check(B[0] == A[0].replace("cyan", "white"), "%s: FS1 %s, official %s" % (name, B[0], A[0]))
    if on_tap:
        check(B[1] == A[1] == "blue blinking %d" % (b.rd(tempo, 2) // 2), "%s: FS2 %s / %s" % (name, B[1], A[1]))
    else:
        check(B[1] == A[1].replace("cyan", "white"), "%s: FS2 %s, official %s" % (name, B[1], A[1]))

# CTRL 2/3: reading and writing use the new home; the EQ is not touched
c = machine(NEW)
EQ_LOW_GAIN, EQ_MID_FREQ = 0x200089c8, 0x200089ca
c.wr(EQ_LOW_GAIN, 111, 2); c.wr(EQ_MID_FREQ, 1222, 2)
for setter, getter, addr in ((0x27224, 0x13a08, build.FLAGS), (0x27284, 0x13a18, build.FLAGS + 2)):
    for v in (1, 0, 1):
        c.call(setter, v)
        c.wr(0x2000e000, 0xFFFF, 2)
        c.call(getter, 0x2000e000)
        check(c.rd(addr, 2) == v and c.rd(0x2000e000, 2) == v, "CTRL %x = %d" % (addr, v))
check(c.rd(EQ_LOW_GAIN, 2) == 111 and c.rd(EQ_MID_FREQ, 2) == 1222, "CTRL 2/3 still touches the EQ")
o = machine(OFFICIAL); o.wr(EQ_LOW_GAIN, 111, 2)
o.call(0x27224, 1)
check(o.rd(EQ_LOW_GAIN, 2) == 1, "in the official firmware CTRL 2 should land in the EQ memory")

# preset loaded: clears CTRL 2/3 and goes on to the original call
c = machine(NEW)
c.wr(build.FLAGS, 0x00010001, 4)
seen = []


def target(cpu):
    seen.append((cpu.r[0], cpu.r[1], cpu.r[2], cpu.r[3], cpu.r[13], cpu.r[14]))
    cpu.r[14] = SENTINEL | 1


c.stubs[0x213a8] = target
c.call(0x22e9a, regs={1: 0x11, 2: 0x22, 3: 0x33, 8: 0x20013638})
check(c.rd(build.FLAGS, 4) == 0, "CTRL 2/3 were not cleared")
check(seen == [(0x20013638, 0x11, 0x22, 0x33, 0x2002F000, 0x22ea1)], "preset call altered: %r" % seen)
print("CTRL 2/3: new home, EQ untouched, cleared when a preset loads")

print("%d checks, %d failures" % (checks, len(fails)))
sys.exit(1 if fails else 0)
