"""Faster emulator: memory in blocks and instructions decoded only once."""
import re, struct, sys
sys.dont_write_bytecode = True
import emu3
from emu3 import CPU, M, SENTINEL, INVERSE
from vfp import VCPU

REGIONS = ((0x00000000, 0x00100000), (0x20000000, 0x00100000), (0x20200000, 0x00100000),
           (0x80000000, 0x02800000))

_split = re.compile(r',\s*(?![^\[\{]*[\]\}])')
_itre = re.compile(r'it[te]{0,3}')

class Mem(dict):
    pass

class Fast(VCPU):
    def __init__(self, path):
        super().__init__(path)
        self.dec = {}
        self.blocks = []
        for base, size in REGIONS:
            b = bytearray(size)
            src = self.rom if base == 0 else self.ram if base == 0x80000000 else b''
            b[:len(src)] = src
            self.blocks.append((base, base + size, b))
        self.rom_b, self.dtcm_b, self.oc_b, self.sd_b = (x[2] for x in self.blocks)
        self.mem = Writer(self)

    def block(self, a):
        if a >= 0x80000000:
            if a < 0x82800000: return self.sd_b, a - 0x80000000
        elif a >= 0x20000000:
            if a < 0x20100000: return self.dtcm_b, a - 0x20000000
            if 0x20200000 <= a < 0x20300000: return self.oc_b, a - 0x20200000
        elif a < 0x00100000:
            return self.rom_b, a
        return None, 0

    def byte(self, a):
        b, o = self.block(a)
        if b is None: return self.other.get(a, 0)
        return b[o]

    other = {}

    def rd(self, a, n=4):
        b, o = self.block(a)
        if b is not None:
            if n == 4: return b[o] | b[o+1] << 8 | b[o+2] << 16 | b[o+3] << 24
            if n == 2: return b[o] | b[o+1] << 8
            if n == 1: return b[o]
        return sum(self.byte((a + i) & M) << (8 * i) for i in range(n))

    def wr(self, a, v, n=4):
        a &= M
        b, o = self.block(a)
        if b is not None:
            if n == 4:
                b[o] = v & 255; b[o+1] = v >> 8 & 255; b[o+2] = v >> 16 & 255; b[o+3] = v >> 24 & 255
            elif n == 2:
                b[o] = v & 255; b[o+1] = v >> 8 & 255
            else:
                for i in range(n): b[o+i] = v >> (8*i) & 255
        else:
            for i in range(n): self.other[(a + i) & M] = v >> (8 * i) & 255

    def load(self, start, length=160):
        super().load(start, length)
        self.dec.clear()

    def run(self, pc, limit=200000):
        r = self.r
        dec = self.dec
        stubs = self.stubs
        step = self.step
        for _ in range(limit):
            if pc >= 0xFFFFFFF0:
                return
            pc &= ~1
            if pc in stubs:
                self.it = []
                stubs[pc](self)
                pc = r[14] & ~1
                continue
            d = dec.get(pc)
            if d is None:
                text, size = self.fetch(pc)
                parts = text.split(None, 1)
                m = parts[0].replace('.w', '').replace('.n', '')
                ops = parts[1] if len(parts) > 1 else ''
                o = [x.strip() for x in _split.split(ops)] if ops else []
                isit = bool(_itre.fullmatch(m))
                d = dec[pc] = (m, ops, o, pc + size, text, isit)
            m, ops, o, nxt, text, isit = d
            if self.it:
                c = self.it.pop(0)
                if m.endswith(c):
                    m = m[:-2]
                else:
                    alias = {'hs': 'cs', 'lo': 'cc', 'cs': 'hs', 'cc': 'lo'}.get(c)
                    assert alias and m.endswith(alias), 'IT out of sync at %x: %s (%s)' % (pc, text, c)
                    m = m[:-2]
                if not self.cond(c):
                    pc = nxt
                    continue
            elif isit:
                first = ops.strip()
                it = [first] + [first if ch == 't' else INVERSE[first] for ch in m[2:]]
                if pc not in self.itdone:
                    self.load(pc)
                    dec = self.dec
                    self.itdone.add(pc)
                self.it = it
                pc = nxt
                continue
            r[15] = pc + 4
            pc = step(pc, nxt, m, ops, o, text)
        raise RuntimeError('instruction limit reached at 0x%x' % pc)

class Writer:
    """c.mem[a] = v, as in the old version (used by dtcm.load)."""
    def __init__(self, c): self.c = c
    def __setitem__(self, a, v): self.c.wr(a, v, 1)
    def __getitem__(self, a): return self.c.byte(a)
    def __contains__(self, a): return False
    def __iter__(self): return iter(())
