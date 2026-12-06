"""Package layout, size, long jumps and the regions that were changed, checked on the
built firmware against Hotone's official one.

    python3 -B test_structure.py
"""
import struct
import sys

from config import *
from emu3 import CPU
import dtcm
import build
import hsm_bin
import theme

fails, checks = [], 0


def check(cond, what):
    global checks
    checks += 1
    if not cond:
        fails.append(what)
        print("FAILED:", what)


o, n = open(OFFICIAL, "rb").read(), open(NEW, "rb").read()
extra = build.ROM_EXTRA
check(len(n) == len(o) + extra, "size")
check(n[:4] == o[:4] and n[8:14] == o[8:14] and n[16:48] == o[16:48], "header")
check(struct.unpack_from("<I", n, 4)[0] == len(n) - 48, "total size in the header")
check(struct.unpack_from("<H", n, 14)[0] == sum(n[48:]) & 0xFF, "checksum")
to, tn = struct.unpack_from("<8I", o, 48), struct.unpack_from("<8I", n, 48)
for k in range(4):
    off, size = tn[2 * k], tn[2 * k + 1]
    check(off + size == (tn[2 * k + 2] if k < 3 else len(n) - 48), "segment %d does not touch the next one" % k)
    if k:
        check(n[48 + off:48 + off + size] == o[48 + to[2 * k]:48 + to[2 * k] + to[2 * k + 1]],
              "segment %d (audio and resources) changed" % k)


def parts(b):
    image = 48 + struct.unpack_from("<I", b, 48)[0]
    head = struct.unpack_from("<7I", b, image)
    rom = b[image + 28:image + 28 + head[1]]
    ram = b[image + 28 + head[1]:image + 28 + head[1] + head[3]]
    check(head[2] == head[0] + head[1], "SDRAM address in the flash")
    return head, rom, ram


ho, ro, so = parts(o)
hn, rn, sn = parts(n)
check(hn[1] == ho[1] + extra and hn[3] == ho[3] and hn[4:] == ho[4:], "processor header")
print("package: ok (program +%d bytes; the other 3 segments are identical)" % extra)

# regions that were changed
rom_ok = [(build.STOCK_ROM_LENGTH, 8 * len(build.STUBS)), (0x185DE, 6), (0x28AB8, 4), (0x178D6, 4),
          (0x27866, 4), (0x2F51E, 4), (0x7432, 4), (0x1726A, 6), (0x45E7E, 4), (0x1763A, 4), (0x45F72, 4),
          (0x45F26, 4), (0x22E9C, 4), (0x27838, 2), (0x16D2A, 2), (0x1768A, 2), (0x17290, 2), (0x13A14, 4),
          (0x13A24, 4), (0x2727C, 4), (0x272DC, 4), (0x196CE, 2), (0x19744, 2), (0x196E4, 48), (0x16790, 5),
          (0x208D8, 4), (0x743C, 4), (0x28F88, 4), (0x3A5BC, 4), (0x43910, 4), (0x4390C, 4), (0x43636, 4),
          (0x16DA0, 12), (0x16B34, 2), (0x45FA4, 8), (0x17A06, 2), (0x179F8, 8), (0x39ED4, 8), (0x39FEC, 8),
          (0x445F6, 10), (0x42B6C, 8), (0x7158, 8), (0x47154, 8), (0x3A1E0, 8),
          # scenes: footswitches, LEDs, home screen, new preset or one coming from the editor, SAVE
          (0xD3B4, 4), (0x1968A, 4), (0x1F562, 4), (0x1F64E, 4), (0x1F69A, 4), (0x1F6B0, 4), (0x47146, 4),
          (0x46928, 4), (0x26234, 4), (0x20DA2, 4), (0x22DB2, 4),
          (0x1765E, 4), (0x267A2, 4), (0x19766, 44),
          # the > on page 1 of EXP/FS; FS2 HOLD (click, LED); LEDs: pulse, GLOBAL LED (2 points)
          (0x19B2C, 4), (0x196D0, 4), (0x19746, 4)]
grown = ro + bytes(extra)
outside = [i for i in range(len(rn)) if rn[i] != grown[i] and not any(a <= i < a + s for a, s in rom_ok)]
check(not outside, "ROM changed outside the list: %s" % [hex(x) for x in outside[:10]])
slot = build.STRING_TABLE + 36 * build.ABOUT_LABEL - build.SDRAM
ram_ok = [(build.GIF_ADDR - build.SDRAM, build.AREA_END - build.GIF_ADDR), (slot, 36),
          (build.HOME_PERIODIC - build.SDRAM, 4), (build.HOME_BAR_WIDTH - build.SDRAM, 2)]   # scenes
outside = [i for i in range(len(sn)) if sn[i] != so[i] and not any(a <= i < a + s for a, s in ram_ok)]
check(not outside, "SDRAM changed outside the list: %s" % [hex(x) for x in outside[:10]])
print("changed regions: only the expected ones")

# long jumps
S = hsm_bin.SYMBOLS
for i, name in enumerate(build.STUBS):
    at = build.STOCK_ROM_LENGTH + 8 * i
    check(rn[at:at + 4] == bytes.fromhex("dff800f0"), "jump %s" % name)
    t, = struct.unpack_from("<I", rn, at + 4)
    check(t == S[name] | 1 and hsm_bin.BASE <= t - 1 < hsm_bin.BASE + len(hsm_bin.CODE), "target %s %x" % (name, t))
gif = open(build.ANIMATION, "rb").read()
check(struct.unpack_from("<I", rn, 0x208D8)[0] == len(gif), "animation size")
at = build.GIF_ADDR - build.SDRAM
check(sn[at:at + len(gif)] == gif, "animation")
flags = build.FLAGS - build.SDRAM
check(sn[flags:flags + 8] == bytes(8), "CTRL 2/3 start zeroed")

# About screen and the version read over USB
c = CPU(NEW)
r = c.call(0x1678c)
check(c.string(r) == "", "the About screen must not add V2.2: %r" % c.string(r))
r = c.call(0x16780)
check(c.string(r) == "V2.2", "version over USB: %r" % c.string(r))
for lang in range(9):
    p = c.rd(build.STRING_TABLE + 36 * build.ABOUT_LABEL + 4 * lang)
    check(c.string(p) == "HSM STUDIO v1.0", "About label, language %d: %r" % (lang, c.string(p)))
print("About: HSM STUDIO v1.0; the version over USB is still V2.2")

print("%d checks, %d failures" % (checks, len(fails)))
sys.exit(1 if fails else 0)
