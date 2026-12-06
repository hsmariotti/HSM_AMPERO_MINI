"""Runs the firmware's GUI in the emulator and saves the video memory."""
import sys, time, struct, subprocess
sys.dont_write_bytecode = True
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import Fast as VCPU
import dtcm

VRAM = 0x81d00000

class Machine:
    def __init__(self, path):
        c = self.c = VCPU(path)
        dtcm.load(c)
        self.n = 0
        self.hist = []
        self.shown = []
        orig = c.step
        def step(pc, nxt, m, ops, o, text):
            self.n += 1
            if m in ('bl', 'blx'):
                self.hist.append((pc, ops.split('@')[0]))
                del self.hist[:-40]
            return orig(pc, nxt, m, ops, o, text)
        c.step = step
        def disp(c):
            if c.r[1] == 0xe:
                self.shown.append(c.rd(c.r[2]))
            c.r[0] = 0
        c.stubs[0x19370] = disp
        self.flash = {}
        self.reads = []
        def flash_read(c):
            off, size, dst = c.r[0], c.r[1], c.r[2]
            self.reads.append((off, size, dst))
            for i in range(min(size, 0x20000)):
                c.wr(dst + i, self.flash.get(off + i, 0xFF), 1)
            c.r[0] = 0
        c.stubs[0x204a0] = flash_read
        def delay(c):
            pass
        c.stubs[0x17db4] = delay

    def call(self, addr, *args, limit=60000000, name=''):
        t, n = time.time(), self.n
        try:
            r = self.c.call(addr, *args, sp=0x2002F000, limit=limit)
            print('%-14s ok r0=%x  %d instr %.0fs' % (name or hex(addr), r, self.n - n, time.time() - t), flush=True)
            return r
        except Exception as e:
            print('%-14s STOPPED: %s %s' % (name or hex(addr), type(e).__name__, str(e)[:200]))
            for h in self.hist[-14:]:
                print('   ', hex(h[0]), h[1])
            raise

    def shot(self, name, buf=0):
        c = self.c
        base = VRAM + buf * 0xBB800
        # the memory is 480 x 800 (portrait); the screen is 800 x 480
        raw = bytearray()
        data = c.sd_b[base - 0x80000000:base - 0x80000000 + 768000]
        for v in struct.unpack('<384000H', bytes(data)):
                r, g, b = v >> 11, (v >> 5) & 63, v & 31
                raw += bytes(((r * 527 + 23) >> 6, (g * 259 + 33) >> 6, (b * 527 + 23) >> 6))
        open(name + '.ppm', 'wb').write(b'P6\n480 800\n255\n' + raw)

    def written(self):
        return ()
