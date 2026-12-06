"""emu3 plus the subset of VFP (single/double floats) that the firmware uses."""
import os
import struct, math, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu3 import CPU, M

def f32(bits): return struct.unpack('<f', struct.pack('<I', bits & M))[0]
def b32(v):
    try: return struct.unpack('<I', struct.pack('<f', v))[0]
    except OverflowError: return 0x7f800000 if v > 0 else 0xff800000

class VCPU(CPU):
    def __init__(self, path):
        super().__init__(path)
        self.s = [0] * 64
        self.vflags = (0, 0, 0, 0)

    def sget(self, n):
        return f32(self.s[int(n[1:])]) if n[0] == 's' else struct.unpack('<d', struct.pack('<II', self.s[2*int(n[1:])], self.s[2*int(n[1:])+1]))[0]

    def sset(self, n, v):
        if n[0] == 's':
            self.s[int(n[1:])] = b32(v)
        else:
            lo, hi = struct.unpack('<II', struct.pack('<d', v))
            self.s[2*int(n[1:])], self.s[2*int(n[1:])+1] = lo, hi

    def raw(self, n):
        return self.s[int(n[1:])]

    def toint(self, v, signed, rnd):
        if math.isnan(v): return 0
        if rnd: x = int(round(v))
        else: x = math.trunc(v) if abs(v) < 1e30 else (1e30 if v > 0 else -1e30)
        x = int(x)
        lo, hi = (-(1 << 31), (1 << 31) - 1) if signed else (0, M)
        return max(lo, min(hi, x)) & M

    def step(self, pc, nxt, m, ops, o, text):
        if not m.startswith('v'):
            return super().step(pc, nxt, m, ops, o, text)
        r, reg = self.r, self.regnum
        if m in ('vpush', 'vpop'):
            regs = [x.strip() for x in ops.strip('{}').split(',')]
            lst = []
            for t in regs:
                if '-' in t:
                    a, b = t.split('-'); lst += ['%s%d' % (a[0], i) for i in range(int(a[1:]), int(b[1:]) + 1)]
                else: lst.append(t)
            words = []
            for t in lst:
                words += [int(t[1:])] if t[0] == 's' else [2*int(t[1:]), 2*int(t[1:])+1]
            if m == 'vpush':
                r[13] -= 4 * len(words)
                for i, w in enumerate(words): self.wr(r[13] + 4*i, self.s[w])
            else:
                for i, w in enumerate(words): self.s[w] = self.rd(r[13] + 4*i)
                r[13] += 4 * len(words)
            return nxt
        if m in ('vldr', 'vstr'):
            d = o[0]
            a = self.address(pc, o, 1)
            n = 1 if d[0] == 's' else 2
            idx = int(d[1:]) * (1 if n == 1 else 2)
            for i in range(n):
                if m == 'vldr': self.s[idx+i] = self.rd(a + 4*i)
                else: self.wr(a + 4*i, self.s[idx+i])
            return nxt
        if m.startswith('vmov'):
            d, srcs = o[0], o[1:]
            if d[0] in 'sd' and srcs[0].startswith('#'):
                self.sset(d, float(srcs[0].split()[0][1:])); return nxt
            if d[0] == 's' and srcs[0][0] == 's' and len(srcs) == 1:
                self.s[int(d[1:])] = self.raw(srcs[0]); return nxt
            if d[0] == 'd' and srcs[0][0] == 'd' and len(srcs) == 1:
                self.sset(d, self.sget(srcs[0])); return nxt
            if d[0] == 's' and len(srcs) == 1:
                self.s[int(d[1:])] = r[reg(srcs[0])]; return nxt
            if d[0] == 'd' and len(srcs) == 2:
                i = 2*int(d[1:]); self.s[i], self.s[i+1] = r[reg(srcs[0])], r[reg(srcs[1])]; return nxt
            if len(o) == 3 and o[2][0] == 'd':
                i = 2*int(o[2][1:]); r[reg(o[0])], r[reg(o[1])] = self.s[i], self.s[i+1]; return nxt
            r[reg(d)] = self.raw(srcs[0]); return nxt
        if m.startswith('vcvt'):
            _, to, frm = m.split('.') if m.count('.') == 2 else ('vcvt', None, None)
            rnd = m.startswith('vcvtr')
            d, a = o[0], o[1]
            if frm in ('u32', 's32'):
                x = self.raw(a)
                if frm == 's32' and x & 0x80000000: x -= 1 << 32
                self.sset(d, float(x)); return nxt
            if to in ('u32', 's32'):
                self.s[int(d[1:])] = self.toint(self.sget(a), to == 's32', rnd); return nxt
            if to in ('f32', 'f64'):
                self.sset(d, self.sget(a)); return nxt
            raise NotImplementedError(text)
        base = m.split('.')[0]
        if base in ('vadd', 'vsub', 'vmul', 'vdiv', 'vnmul'):
            a, b = self.sget(o[1]), self.sget(o[2])
            if base == 'vdiv' and b == 0: v = math.inf if a > 0 else (-math.inf if a < 0 else math.nan)
            else: v = {'vadd': lambda: a + b, 'vsub': lambda: a - b, 'vmul': lambda: a * b, 'vdiv': lambda: a / b, 'vnmul': lambda: -(a * b)}[base]()
            self.sset(o[0], v); return nxt
        if base in ('vmla', 'vmls', 'vfma', 'vfms'):
            a, b, d = self.sget(o[1]), self.sget(o[2]), self.sget(o[0])
            self.sset(o[0], d + a*b if base in ('vmla', 'vfma') else d - a*b); return nxt
        if base in ('vneg', 'vabs', 'vsqrt'):
            a = self.sget(o[1])
            self.sset(o[0], {'vneg': -a, 'vabs': abs(a), 'vsqrt': math.sqrt(a) if a >= 0 else math.nan}[base]); return nxt
        if base in ('vcmp', 'vcmpe'):
            a = self.sget(o[0]); b = float(o[1].split()[0][1:]) if o[1].startswith('#') else self.sget(o[1])
            if math.isnan(a) or math.isnan(b): self.vflags = (0, 0, 1, 1)
            elif a == b: self.vflags = (0, 1, 1, 0)
            elif a < b: self.vflags = (1, 0, 0, 0)
            else: self.vflags = (0, 0, 1, 0)
            return nxt
        if base == 'vmrs':
            self.N, self.Z, self.C, self.V = self.vflags; return nxt
        raise NotImplementedError('%x: %s' % (pc, text))
