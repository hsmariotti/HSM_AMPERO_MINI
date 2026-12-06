"""A fuller Thumb-2 emulator, to run a real .bin (ROM + SDRAM)."""
import os
import functools
import re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

SENTINEL = 0xFFFFFFF0
M = 0xFFFFFFFF
CONDS = ('eq', 'ne', 'hs', 'lo', 'cs', 'cc', 'mi', 'pl', 'vs', 'vc', 'hi', 'ls', 'ge', 'lt', 'gt', 'le')
INVERSE = {'eq': 'ne', 'ne': 'eq', 'hs': 'lo', 'lo': 'hs', 'cs': 'cc', 'cc': 'cs', 'mi': 'pl', 'pl': 'mi',
           'vs': 'vc', 'vc': 'vs', 'hi': 'ls', 'ls': 'hi', 'ge': 'lt', 'lt': 'ge', 'gt': 'le', 'le': 'gt'}
_IMAGES = {}


def image(path):
    if path not in _IMAGES:
        tag = 'img%d' % len(_IMAGES)
        lib.fw[tag] = open(path, 'rb').read()
        lib.ROM[tag], lib.RAM[tag] = lib.parts(tag)
        _IMAGES[path] = (tag, {}, set())
    return _IMAGES[path]


LDRSTR = functools.lru_cache(maxsize=None)(re.compile(r'(ldr|str)(b|h|sb|sh|d)?').fullmatch)


class Stop(Exception):
    pass


class CPU:
    def __init__(self, path):
        self.tag, self.code, self.itdone = image(path)
        self.rom, self.ram = lib.ROM[self.tag], lib.RAM[self.tag]
        self.mem, self.stubs = {}, {}
        self.r = [0] * 16
        self.N = self.Z = self.C = self.V = 0
        self.it = []

    # ------------------------------------------------------------ memory ----
    def byte(self, a):
        if a in self.mem:
            return self.mem[a]
        if a >= 0x80000000:
            o = a - 0x80000000
            return self.ram[o] if o < len(self.ram) else 0
        if a < len(self.rom):
            return self.rom[a]
        return 0

    def rd(self, a, n=4):
        return sum(self.byte((a + i) & M) << (8 * i) for i in range(n))

    def wr(self, a, v, n=4):
        for i in range(n):
            self.mem[(a + i) & M] = (v >> (8 * i)) & 255

    def string(self, a):
        out = bytearray()
        while self.byte(a) and len(out) < 64:
            out.append(self.byte(a))
            a += 1
        return out.decode('latin-1')

    # ------------------------------------------------------------- code ------
    def load(self, start, length=160):
        end = start + length
        lines = lib.dis(self.tag, start, end)
        for i, (a, t) in enumerate(lines):
            nxt = lines[i + 1][0] if i + 1 < len(lines) else end
            if a + 4 <= end:
                text = t.split('@')[0].split('<')[0].strip() if not t.startswith('<') else t
                self.code[a] = (text, nxt - a)
                w = text.replace('.w', '').replace('.n', '')
                # data may follow an unconditional branch: stop storing
                if re.match(r'(b |bx |tbb|tbh|ldr pc|pop \{.*pc\})', w):
                    break

    def fetch(self, pc):
        if pc not in self.code:
            if not (pc < len(self.rom) or 0x80000000 <= pc < 0x80000000 + len(self.ram)):
                raise RuntimeError('PC outside the image: 0x%x' % pc)
            self.load(pc)
        return self.code[pc]

    # --------------------------------------------------------------- ALU ----
    def cond(self, c):
        N, Z, C, V = self.N, self.Z, self.C, self.V
        return bool({'eq': Z, 'ne': not Z, 'hs': C, 'cs': C, 'lo': not C, 'cc': not C, 'mi': N, 'pl': not N,
                     'vs': V, 'vc': not V, 'hi': C and not Z, 'ls': (not C) or Z, 'ge': N == V,
                     'lt': N != V, 'gt': (not Z) and N == V, 'le': Z or N != V}[c])

    def nz(self, v):
        self.N, self.Z = (v >> 31) & 1, int(v == 0)

    def addc(self, a, b, c, flags):
        full = a + b + c
        res = full & M
        if flags:
            self.nz(res)
            self.C = int(full > M)
            self.V = (~(a ^ b) & (a ^ res) & M) >> 31
        return res

    @staticmethod
    def signed(v, bits=32):
        return v - (1 << bits) if v >> (bits - 1) else v

    def shift(self, v, kind, n, flags):
        if n == 0:
            return v
        if kind == 'lsl':
            full = v << n
            res, c = full & M, (full >> 32) & 1
        elif kind == 'lsr':
            res, c = (v >> n) & M, (v >> (n - 1)) & 1
        elif kind == 'asr':
            s = self.signed(v)
            res, c = (s >> n) & M, (s >> (n - 1)) & 1
        elif kind == 'ror':
            n &= 31
            res = ((v >> n) | (v << (32 - n))) & M
            c = res >> 31
        else:
            raise NotImplementedError(kind)
        if flags:
            self.C = c
        return res

    # ------------------------------------------------------------ execution --
    @staticmethod
    @functools.lru_cache(maxsize=None)
    def regnum(s):
        s = s.strip().rstrip('!')
        return {'sp': 13, 'lr': 14, 'pc': 15, 'ip': 12, 'sb': 9, 'sl': 10, 'fp': 11}.get(s) if s in (
            'sp', 'lr', 'pc', 'ip', 'sb', 'sl', 'fp') else int(s[1:])

    @staticmethod
    @functools.lru_cache(maxsize=None)
    def imm(s):
        return int(s.strip().lstrip('#'), 0) & M

    def operand(self, o, i, flags=False):
        s = o[i]
        if s.startswith('#'):
            return self.imm(s)
        v = self.r[self.regnum(s)]
        if len(o) > i + 1:
            kind, n = o[i + 1].split()
            v = self.shift(v, kind, int(n.lstrip('#'), 0), flags)
        return v

    def reglist(self, ops):
        regs = []
        for tok in ops[ops.index('{') + 1:ops.index('}')].split(','):
            tok = tok.strip()
            if '-' in tok:
                a, b = tok.split('-')
                regs += range(self.regnum(a), self.regnum(b) + 1)
            else:
                regs.append(self.regnum(tok))
        return regs

    def address(self, pc, o, i):
        """address of a memory operand that starts at o[i]; handles pre- and post-index"""
        s = o[i]
        pre = s.endswith('!')
        inner = [x.strip() for x in s.rstrip('!').strip('[]').split(',')]
        if inner[0] == 'pc':
            base = (pc + 4) & ~3
        else:
            base = self.r[self.regnum(inner[0])]
        off = 0
        if len(inner) >= 2:
            if inner[1].startswith('#'):
                off = self.signed(self.imm(inner[1]))
            else:
                off = self.r[self.regnum(inner[1])]
                if len(inner) == 3:
                    kind, n = inner[2].split()
                    off = self.shift(off, kind, int(n.lstrip('#'), 0), False)
        a = (base + off) & M
        if len(o) > i + 1:                       # post-index
            post = self.signed(self.imm(o[i + 1]))
            self.r[self.regnum(inner[0])] = (base + post) & M
            return base
        if pre:
            self.r[self.regnum(inner[0])] = a
        return a

    def run(self, pc, limit=200000):
        r = self.r
        for _ in range(limit):
            if (pc & ~1) == SENTINEL:
                return
            pc &= ~1
            if pc in self.stubs:
                self.it = []
                self.stubs[pc](self)
                pc = r[14] & ~1
                continue
            text, size = self.fetch(pc)
            nxt = pc + size
            parts = text.split(None, 1)
            m = parts[0]
            ops = parts[1] if len(parts) > 1 else ''
            m = m.replace('.w', '').replace('.n', '')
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
            if re.fullmatch(r'it[te]{0,3}', m):
                first = ops.strip()
                self.it = [first] + [first if ch == 't' else INVERSE[first] for ch in m[2:]]
                if pc not in self.itdone:        # decode the block again with the right suffixes
                    self.load(pc)
                    self.itdone.add(pc)
                pc = nxt
                continue
            o = [x.strip() for x in re.split(r',\s*(?![^\[\{]*[\]\}])', ops)] if ops else []
            r[15] = pc + 4                       # reading PC as on the Cortex-M
            nxt = self.step(pc, nxt, m, ops, o, text)
            pc = nxt
        raise RuntimeError('instruction limit reached at 0x%x' % pc)

    def step(self, pc, nxt, m, ops, o, text):
        r = self.r
        reg = self.regnum
        if m in ('nop', 'dmb', 'dsb', 'isb', 'cpsie', 'cpsid'):
            return nxt
        if m == 'adr':
            r[reg(o[0])] = (((pc + 4) & ~3) + self.signed(self.imm(o[1]))) & M
            return nxt
        if m == 'push':
            regs = self.reglist(ops)
            r[13] -= 4 * len(regs)
            for i, x in enumerate(regs):
                self.wr(r[13] + 4 * i, r[x])
            return nxt
        if m == 'pop':
            regs = self.reglist(ops)
            vals = [self.rd(r[13] + 4 * i) for i in range(len(regs))]
            r[13] += 4 * len(regs)
            for x, v in zip(regs, vals):
                if x == 15:
                    nxt = v & ~1
                else:
                    r[x] = v
            return nxt
        if m == 'b':
            return int(o[0], 16) & M
        if m == 'bl':
            r[14] = nxt | 1
            return int(o[0], 16) & M
        if m in ('bx', 'blx'):
            target = r[reg(o[0])]
            if m == 'blx':
                r[14] = nxt | 1
            assert target & 1, 'branch to ARM mode: 0x%x at %x' % (target, pc)
            return target & ~1
        if len(m) == 3 and m[0] == 'b' and m[1:] in CONDS:
            return int(o[0], 16) & M if self.cond(m[1:]) else nxt
        if m in ('cbz', 'cbnz'):
            if (r[reg(o[0])] == 0) == (m == 'cbz'):
                return int(o[1], 16) & M
            return nxt
        if m in ('tbb', 'tbh'):
            inner = [x.strip() for x in o[0].strip('[]').split(',')]
            base = pc + 4 if inner[0] == 'pc' else r[reg(inner[0])]
            idx = r[reg(inner[1])]
            off = self.rd(base + idx, 1) if m == 'tbb' else self.rd(base + 2 * idx, 2)
            return pc + 4 + 2 * off
        mm = LDRSTR(m)
        if mm:
            load, kind = mm.group(1) == 'ldr', mm.group(2) or ''
            if kind == 'd':
                a = self.address(pc, o, 2)
                for i in range(2):
                    if load:
                        r[reg(o[i])] = self.rd(a + 4 * i)
                    else:
                        self.wr(a + 4 * i, r[reg(o[i])])
                return nxt
            n = {'': 4, 'b': 1, 'h': 2, 'sb': 1, 'sh': 2}[kind]
            a = self.address(pc, o, 1)
            if load:
                v = self.rd(a, n)
                if kind in ('sb', 'sh'):
                    v = self.signed(v, 8 * n) & M
                if reg(o[0]) == 15:
                    assert v & 1
                    return v & ~1
                r[reg(o[0])] = v
            else:
                self.wr(a, r[reg(o[0])], n)
            return nxt
        if m in ('ldmdb', 'stmdb'):
            base = reg(o[0])
            regs = self.reglist(ops)
            a = (r[base] - 4 * len(regs)) & M
            for i, x in enumerate(regs):
                if m == 'ldmdb':
                    r[x] = self.rd(a + 4 * i)
                else:
                    self.wr(a + 4 * i, r[x])
            if o[0].endswith('!'):
                r[base] = a
            return nxt
        if m in ('ldm', 'stm'):
            base = reg(o[0])
            regs = self.reglist(ops)
            a = r[base]
            for i, x in enumerate(regs):
                if m == 'ldm':
                    r[x] = self.rd(a + 4 * i)
                else:
                    self.wr(a + 4 * i, r[x])
            if o[0].endswith('!'):
                r[base] = a + 4 * len(regs)
            return nxt
        # ---------------------------------------------- data
        d = reg(o[0])
        two = len(o) == 2 or (len(o) == 3 and re.match(r'(lsl|lsr|asr|ror) ', o[2]))
        if m in ('mov', 'movs', 'movw', 'mvn', 'mvns'):
            v = self.operand(o, 1, m.endswith('s'))
            if m.startswith('mvn'):
                v = ~v & M
            if d == 15:
                return v & ~1
            r[d] = v
            if m.endswith('s'):
                self.nz(v)
            return nxt
        if m == 'movt':
            r[d] = (r[d] & 0xFFFF) | (self.imm(o[1]) << 16)
            return nxt
        base = m[:-1] if m.endswith('s') and m not in ('mls',) else m
        flags = m != base
        if base in ('add', 'addw', 'sub', 'subw', 'rsb', 'adc', 'sbc', 'and', 'orr', 'eor', 'bic', 'orn'):
            if two:
                a, i = r[d], 1
            else:
                a, i = (r[reg(o[1])] if o[1] != 'pc' else (pc + 4) & ~3), 2
            logical = base in ('and', 'orr', 'eor', 'bic', 'orn')
            b = self.operand(o, i, flags and logical)
            if base in ('add', 'addw'):
                res = self.addc(a, b, 0, flags)
            elif base in ('sub', 'subw'):
                res = self.addc(a, ~b & M, 1, flags)
            elif base == 'rsb':
                res = self.addc(b, ~a & M, 1, flags)
            elif base == 'adc':
                res = self.addc(a, b, self.C, flags)
            elif base == 'sbc':
                res = self.addc(a, ~b & M, self.C, flags)
            else:
                res = {'and': a & b, 'orr': a | b, 'eor': a ^ b, 'bic': a & ~b, 'orn': a | ~b}[base] & M
                if flags:
                    self.nz(res)
            r[d] = res
            return nxt
        if base in ('lsl', 'lsr', 'asr', 'ror'):
            if len(o) == 2:
                a, n = r[d], self.operand(o, 1) & 255
            else:
                a, n = r[reg(o[1])], self.operand(o, 2) & 255
            res = self.shift(a, base, n, flags)
            r[d] = res
            if flags:
                self.nz(res)
            return nxt
        if m in ('cmp', 'cmn', 'tst', 'teq'):
            a = r[d]
            b = self.operand(o, 1, m in ('tst', 'teq'))
            if m == 'cmp':
                self.addc(a, ~b & M, 1, True)
            elif m == 'cmn':
                self.addc(a, b, 0, True)
            else:
                self.nz(a & b if m == 'tst' else a ^ b)
            return nxt
        v = [r[reg(x)] if re.match(r'(r\d+|sp|lr|ip|sb|sl|fp)$', x) else None for x in o]
        if base == 'mul':
            res = (v[1] * v[2]) & M if len(o) == 3 else (r[d] * v[1]) & M
            r[d] = res
            if flags:
                self.nz(res)
        elif m == 'mla':
            r[d] = (v[1] * v[2] + v[3]) & M
        elif m in ('smulbb', 'smlabb'):
            res = self.signed(v[1] & 0xFFFF, 16) * self.signed(v[2] & 0xFFFF, 16)
            r[d] = (res + (v[3] if m == 'smlabb' else 0)) & M
        elif m == 'mls':
            r[d] = (v[3] - v[1] * v[2]) & M
        elif m in ('umull', 'smull'):
            a, b = v[2], v[3]
            if m == 'smull':
                a, b = self.signed(a), self.signed(b)
            p = (a * b) & 0xFFFFFFFFFFFFFFFF
            r[d], r[reg(o[1])] = p & M, p >> 32
        elif m == 'smmul':
            r[d] = ((self.signed(v[1]) * self.signed(v[2])) >> 32) & M
        elif m == 'udiv':
            r[d] = v[1] // v[2] if v[2] else 0
        elif m == 'sdiv':
            a, b = self.signed(v[1]), self.signed(v[2])
            r[d] = (int(abs(a) // abs(b)) * (1 if (a < 0) == (b < 0) else -1)) & M if b else 0
        elif m == 'clz':
            r[d] = 32 - v[1].bit_length()
        elif m in ('uxtab', 'uxtah', 'sxtab', 'sxtah'):
            bits = 8 if m[-1] == 'b' else 16
            x = self.operand(o, 2) & ((1 << bits) - 1)
            if m[0] == 's':
                x = self.signed(x, bits)
            r[d] = (v[1] + x) & M
        elif m in ('rev', 'rev16'):
            x = v[1] if len(o) > 1 else r[d]
            b = x.to_bytes(4, 'little')
            r[d] = int.from_bytes(b[::-1] if m == 'rev' else bytes((b[1], b[0], b[3], b[2])), 'little')
        elif m == 'rbit':
            r[d] = int(format(v[1], '032b')[::-1], 2)
        elif m in ('uxtb16',):
            r[d] = self.operand(o, 1) & 0x00ff00ff
        elif m in ('usat', 'ssat'):
            n = self.imm(o[1]); x = self.signed(self.operand(o, 2))
            lo, hi = (0, (1 << n) - 1) if m == 'usat' else (-(1 << (n - 1)), (1 << (n - 1)) - 1)
            r[d] = max(lo, min(hi, x)) & M
        elif m in ('smlal', 'umlal'):
            a, b = v[2], v[3]
            if m == 'smlal':
                a, b = self.signed(a), self.signed(b)
            p = (a * b + (r[reg(o[1])] << 32 | r[d])) & 0xFFFFFFFFFFFFFFFF
            r[d], r[reg(o[1])] = p & M, p >> 32
        elif m in ('smlabt', 'smlatb', 'smlatt', 'smulbt', 'smultb', 'smultt'):
            h = lambda x, t: self.signed((x >> 16 if t == 't' else x) & 0xFFFF, 16)
            res = h(v[1], m[4]) * h(v[2], m[5])
            r[d] = (res + (v[3] if m[1:3] == 'ml' else 0)) & M
        elif m == 'smmla':
            r[d] = (((self.signed(v[3]) << 32) + self.signed(v[1]) * self.signed(v[2])) >> 32) & M
        elif m in ('uxtb', 'uxth', 'sxtb', 'sxth'):
            bits = 8 if m[-1] == 'b' else 16
            x = self.operand(o, 1) & ((1 << bits) - 1)
            r[d] = self.signed(x, bits) & M if m[0] == 's' else x
        elif m in ('ubfx', 'sbfx'):
            lsb, w = self.imm(o[2]), self.imm(o[3])
            x = (v[1] >> lsb) & ((1 << w) - 1)
            r[d] = self.signed(x, w) & M if m[0] == 's' else x
        elif m == 'bfi':
            lsb, w = self.imm(o[2]), self.imm(o[3])
            mask = ((1 << w) - 1) << lsb
            r[d] = (r[d] & ~mask | (v[1] << lsb) & mask) & M
        elif m == 'bfc':
            lsb, w = self.imm(o[1]), self.imm(o[2])
            r[d] = r[d] & ~(((1 << w) - 1) << lsb) & M
        else:
            raise NotImplementedError('%x: %s' % (pc, text))
        return nxt

    def call(self, addr, *args, sp=0x2002F000, regs=None, limit=200000):
        r = self.r
        for i, v in enumerate(args):
            r[i] = v & M
        r[13], r[14] = sp, SENTINEL | 1
        for k, v in (regs or {}).items():
            r[k] = v
        self.it = []
        self.run(addr, limit)
        return r[0]
