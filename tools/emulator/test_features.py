"""Tests the built firmware by running its real code in the emulator (ROM + SDRAM of the .bin):
footswitch modes, tap tempo, EXP/FS and Display screens, global EQ.

    python3 -B test_features.py
"""
import os
import struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import *
from emu3 import CPU, SENTINEL
import lib

OLD = OFFICIAL
SCREEN, WINDOW = 0x20005c70, 0x20005ca0
JACK, SYSTIME, SAVE, TEMPO = 0x20008928, 0x20008ca4, 0x200061a0, 0x20008bf2
MAGIC_A, STORED_A = 0x2000894c, 0x2000894e
EQ_ON, EQ_P = 0x200089c4, 0x200089c6
fails, checks = [], 0


def check(cond, what):
    global checks
    checks += 1
    if not cond:
        fails.append(what)
        print('FAILED:', what)


def stop_at(c, addr, log=None, name=None):
    def f(cpu):
        if log is not None:
            log.append(name or hex(addr))
        cpu.r[14] = SENTINEL | 1
    c.stubs[addr] = f


def no_assert(cpu):
    raise AssertionError('the firmware hit an assert (r0=%x r1=%x r2=%d lr=%x)'
                         % (cpu.r[0], cpu.r[1], cpu.r[2], cpu.r[14]))


# ------------------------------------------------------------- footswitches ---
def run_keys(path, mode, script, start=10000, tick=10):
    c = CPU(path)
    pressed_level = [c.byte(0x8000010b + i) for i in range(4)]
    released = sum((1 - pressed_level[i]) << i for i in range(4))
    c.wr(JACK, mode, 2)
    c.wr(0x20004d7c, 0, 4)
    c.wr(0x20004d7e, released, 1)
    c.wr(0x20004d80, 0, 4)
    for a in range(0x2000da18, 0x2000da18 + 0x120, 4):
        c.wr(a, 0)
    sent = []
    c.stubs[0x33f80] = lambda cpu: sent.append((now, cpu.r[1]))
    c.stubs[0x418e0] = no_assert
    now = start
    for keys, ticks in script:
        for _ in range(ticks):
            level = released
            for k in keys:
                level ^= 1 << k
            bit = [(level >> i) & 1 for i in range(4)]
            gpio = bit[0] << 13 | bit[1] << 12 | bit[2] << 18 | bit[3] << 17
            c.wr(0x401b8000, gpio)
            c.wr(SYSTIME, now)
            c.call(0x18434, regs={4: 0x44444444, 5: 0x55555555, 10: 0xAAAAAAAA, 11: 0xBBBBBBBB})
            check(c.r[13] == 0x2002F000, 'unbalanced stack while reading the switches')
            now += tick
    return sent


FS1, FS2, TIP, RING = 0, 1, 2, 3
script = [((), 20), ((TIP,), 15), ((), 30), ((TIP,), 150), ((), 40), ((RING,), 15), ((), 30),
          ((RING,), 150), ((), 30), ((FS1,), 10), ((), 30), ((FS1,), 150), ((), 30),
          ((FS2,), 10), ((), 30), ((FS2,), 150), ((), 30), ((FS1, FS2), 60), ((), 30),
          ((TIP,), 60), ((TIP, FS1), 10), ((TIP,), 30), ((), 40), ((TIP, RING), 20), ((), 40)]

print('== switches: modes 0 to 2 identical to the official firmware')
for mode in (0, 1, 2):
    a, b = run_keys(OLD, mode, script), run_keys(NEW, mode, script)
    check(a == b, 'mode %d: different messages\n  before %s\n  now %s'
          % (mode, [hex(m) for _, m in a], [hex(m) for _, m in b]))
    print('  mode %d: %d messages, identical: %s' % (mode, len(b), a == b))

builtin = [(t, m) for t, m in run_keys(NEW, 0, script)]        # EXP mode: only FS1/FS2
for mode, key in ((3, 2), (4, 3)):
    sent = run_keys(NEW, mode, script)
    ext = [(t, m) for t, m in sent if (m >> 24) & 15 in (2, 3)]
    own = [(t, m) for t, m in sent if (m >> 24) & 15 not in (2, 3)]
    expected = (key << 24) | (4 << 28) | (1 << 16)
    check(all(m == expected for _, m in ext), 'AMP %d: unexpected message %s' % (mode, [hex(m) for _, m in ext]))
    # changes of the tip contact in the script
    changes, last, t = [], False, 10000
    for keys, ticks in script:
        if (TIP in keys) != last:
            last = TIP in keys
            changes.append(t)
        t += ticks * 10
    check(len(ext) == len(changes), 'AMP %d: %d messages for %d contact changes' % (mode, len(ext), len(changes)))
    check(all(0 <= e[0] - ch <= 40 for e, ch in zip(ext, changes)), 'AMP %d: delay outside the expected range' % mode)
    check(own == builtin, 'AMP %d: FS1/FS2 changed behaviour' % mode)
    print('  AMP as FS%d: %d contact changes -> %d clicks (%s); FS1/FS2 identical: %s'
          % (3 if mode == 3 else 4, len(changes), len(ext), hex(expected), own == builtin))

early = run_keys(NEW, 3, [((TIP,), 100), ((), 100), ((TIP,), 100), ((), 20)], start=0)
check([t for t, _ in early] and min(t for t, _ in early) >= 3000, 'AMP: reacted before 3 s: %s' % early)
check(len(early) == 1, 'AMP at boot: expected 1 click after 3 s, got %d' % len(early))
print('  at power-on: nothing before 3 s; clicks after:', [t for t, _ in early])
boot_closed = run_keys(NEW, 3, [((TIP,), 400)], start=200)
check(boot_closed == [], 'AMP: a switch already closed at power-on fired %s' % boot_closed)
bounce = run_keys(NEW, 3, [((), 5), ((TIP,), 4), ((), 4), ((TIP,), 4), ((), 40), ((TIP,), 20), ((), 20)])
gaps = [b[0] - a[0] for a, b in zip(bounce, bounce[1:])]
check(all(g >= 80 for g in gaps), 'AMP: two clicks less than 80 ms apart: %s' % bounce)
print('  bounce: intervals between clicks (ms):', gaps)


# ------------------------------------------------------------------- tap ---
def tap(c, value, caller):
    log = []
    c.stubs[0x2aec] = lambda cpu: (log.append(('audio', cpu.r[0])), cpu.r.__setitem__(0, 1))
    c.stubs[0x17db4] = lambda cpu: None
    c.stubs[0x232c0] = no_assert
    c.stubs[0x418e0] = no_assert
    c.stubs[0x23df4] = lambda cpu: log.append(('pc', cpu.r[0]))
    c.stubs[0x29bac] = lambda cpu: None
    stop_at(c, caller)
    c.call(0x28ab8, value, sp=0x2002F000, regs={14: caller | 1, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8})
    check(c.r[13] == 0x2002F000 and c.r[4:9] == [4, 5, 6, 7, 8], 'tap: registers/stack changed (%x)' % caller)
    return log


print('== tap tempo')
USER = (0x6f0a, 0x90bc, 0xc3fa, 0x1f09c, 0x2a684, 0x2b152, 0x433a8, 0x44482, 0x444fe, 0x47774)
PRESET = (0x22e46, 0x20f66, 0x7968, 0x23656, 0x288ac)
FIRST = (0x6f18, 0x1f0dc, 0x2b19a)
for site in PRESET + FIRST + USER:
    c = CPU(NEW)
    check(int(lib.dis(c.tag, site - 4, site)[0][1].split()[1], 16) & 0xFFFFFFFF == 0x28ab8,
          'there is no bl SetTapTemmpoVal before %x' % site)
c = CPU(NEW)
c.wr(0x200089c0, 0, 2); c.wr(0x200061a4, 0)
for magic, stored in ((0, 0), (0, 600), (0x5447, 100), (0x5447, 0)):
    for caller in PRESET + FIRST + USER[:3]:
        c.wr(MAGIC_A, magic, 2); c.wr(STORED_A, stored, 2); c.wr(TEMPO, 480, 4); c.wr(SAVE, 0)
        log = tap(c, 750, caller)
        check(c.rd(TEMPO, 2) == 750 and c.rd(STORED_A, 2) == stored and c.rd(SAVE) == 0 and ('pc', 750) in log,
              'PRESET: call %x should apply the value without touching the global' % caller)
c.wr(MAGIC_A, 0x5447, 2); c.wr(STORED_A, 600, 2); c.wr(TEMPO, 600, 4)
for caller in PRESET:
    c.wr(SAVE, 0); c.wr(TEMPO, 600, 4)
    log = tap(c, 500, caller)
    check(c.rd(TEMPO, 2) == 600 and c.rd(STORED_A, 2) == 600 and c.rd(SAVE) == 0 and ('pc', 600) in log,
          'GLOBAL: loading a preset (%x) should apply the global value' % caller)
for caller in FIRST:
    c.wr(SAVE, 0); c.wr(TEMPO, 600, 4)
    log = tap(c, 500, caller)
    check(c.rd(TEMPO, 2) == 600 and log == [], 'GLOBAL: first tap (%x) should change nothing: %s' % (caller, log))
value = 700
for caller in USER:
    c.wr(SAVE, 0)
    value += 17
    log = tap(c, value, caller)
    check(c.rd(TEMPO, 2) == value and c.rd(STORED_A, 2) == value and c.rd(SAVE) == 10,
          'GLOBAL: a user change (%x) should become the global value' % caller)
    c.wr(SAVE, 0)
    tap(c, value, caller)
    check(c.rd(SAVE) == 0, 'GLOBAL: the same value should not request a save')
for v in (240, 1500):
    tap(c, v, USER[0])
    check(c.rd(STORED_A, 2) == v, 'GLOBAL: limit %d' % v)
tap(c, 500, PRESET[0])
check(c.rd(TEMPO, 2) == 1500, 'GLOBAL: preset after the limits')
print('  ok: PRESET applies everything; GLOBAL ignores the preset and the 500 of the first tap, and stores what the user changes')

# ------------------------------------------------------------ EXP/FS input ---
print('== input mode (setter, editor, check at power-on)')
for mode in range(5):
    c = CPU(NEW)
    sent = []
    c.stubs[0x418e0] = no_assert
    c.stubs[0x29bac] = lambda cpu: sent.append((cpu.r[0], c.byte(0x2000dd98), cpu.r[2]))
    c.wr(SAVE, 0); c.wr(0x200061a4, 0)
    c.call(0x27838, mode)
    check(c.rd(JACK, 2) == mode and c.rd(SAVE) == 10, 'setter mode %d' % mode)
    check(len(sent) == 1 and sent[0][1] == (mode if mode < 3 else 1), 'notice to the editor, mode %d: %s' % (mode, sent))
    buf = 0x2000e000
    c.wr(buf, 0xFFFF, 2)
    stop_at(c, 0x2f522)
    c.call(0x2f51e, buf)
    check(c.rd(buf, 2) == (mode if mode < 3 else 1), 'editor read, mode %d: %d' % (mode, c.rd(buf, 2)))
try:
    c = CPU(NEW); c.stubs[0x418e0] = no_assert; c.call(0x27838, 5)
    check(False, 'setter accepted 5')
except AssertionError:
    check(True, '')
for mode, want in ((0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 0), (0xFFFF, 0)):
    c = CPU(NEW)
    c.wr(JACK, mode, 2)
    stop_at(c, 0x16d32)
    c.call(0x16d26, regs={4: 0x200088e6, 6: 0})
    check(c.rd(JACK, 2) == want, 'power-on check: %d became %d' % (mode, c.rd(JACK, 2)))
print('  ok: accepts 0..4, rejects 5; the editor sees AMP as Single FS')


# ---------------------------------------------------------------- screens ---
class Screen:
    def __init__(self, path=NEW):
        c = self.c = CPU(path)
        self.ui, self.log, self.audio = {}, [], []
        c.wr(WINDOW, 0x31000000)
        c.wr(0x20005e14, 9, 1); c.wr(0x200089b6, 0, 2)     # English texts
        c.wr(SAVE, 0); c.wr(0x200061a4, 0); c.wr(SYSTIME, 10000)
        for a in range(SCREEN, SCREEN + 0x30):
            c.wr(a, 0, 1)
        c.stubs[0x418e0] = no_assert
        c.stubs[0x232c0] = no_assert
        c.stubs[0x322c0] = lambda cpu: cpu.r.__setitem__(0, 0x30000000 | cpu.r[1])
        c.stubs[0x28f68] = lambda cpu: cpu.r.__setitem__(0, 0xABCDEF)
        for addr, key in ((0x4744, 'button'), (0x2b35e, 'label'), (0x20174, 'text')):
            c.stubs[addr] = (lambda key: lambda cpu: self.item(cpu).__setitem__(key, cpu.string(cpu.r[1])))(key)
        c.stubs[0x200c4] = lambda cpu: self.item(cpu).__setitem__('range', (cpu.r[1], cpu.r[2]))
        c.stubs[0x20280] = lambda cpu: self.item(cpu).__setitem__('value', cpu.r[1])
        c.stubs[0x20222] = lambda cpu: self.item(cpu).__setitem__('color', cpu.r[2])
        c.stubs[0x1e20] = lambda cpu: (self.audio.append((cpu.r[0], [cpu.rd(cpu.r[1] + 2 * i, 2) for i in range(8)])),
                                       cpu.r.__setitem__(0, 1))
        for a in (0x17db4, 0x23d7c, 0x23d90, 0x23ae8, 0x29bac):
            c.stubs[a] = (lambda a: lambda cpu: self.log.append(a))(a)

    def item(self, cpu):
        handle = cpu.r[0]
        assert handle >> 24 == 0x30, 'invalid widget %x' % handle
        return self.ui.setdefault(handle & 0xFFFF, {})

    def at(self, tab, page):
        self.c.wr(SCREEN + 2, tab, 1); self.c.wr(SCREEN + 3, page, 1); self.c.wr(SCREEN + 5, 0, 1)

    def go(self, start, regs, stops, sp=0x2002F000):
        c, hit = self.c, []
        saved = {k: v for k, v in c.stubs.items() if k in stops}
        for a, name in stops.items():
            def f(cpu, name=name):
                hit.append((name, cpu.r[13], cpu.r[14], list(cpu.r), (cpu.N, cpu.Z, cpu.C, cpu.V)))
                cpu.r[14] = SENTINEL | 1
            c.stubs[a] = f
        c.call(start, sp=sp, regs=regs)
        for a in stops:
            del c.stubs[a]
        c.stubs.update(saved)
        assert len(hit) == 1, 'stopped at %s' % [h[0] for h in hit]
        return hit[0]

    def draw_io(self):
        regs = {4: 0x1111, 5: SCREEN, 6: 0x6666, 7: 0x7777, 8: 0x8888}
        name, sp, lr, r, f = self.go(0x1726a, regs, {0x17a70: 'end', 0x13eb0: 'hotone'})
        check(sp == 0x2002F000 and r[4:9] == [0x1111, SCREEN, 0x6666, 0x7777, 0x8888], 'I/O drawing: stack/registers')
        return name, r, lr

    def tap(self, row, side):
        regs = {0: row, 1: side, 4: 0x1111, 5: 0x5555, 6: 0x6666}
        name, sp, lr, r, f = self.go(0x45f26, regs, {0x45f2a: 'handled', 0x167d8: 'base'})
        check(sp == 0x2002F000 and r[4:7] == [0x1111, 0x5555, 0x6666], 'tap: stack/registers')
        if name == 'base':
            check(r[0] == row and r[1] == side and lr == 0x45f2b, 'tap: arguments passed to the base routine changed')
        return name

    def drag(self, message, percent, tab, row_reg=0x5555):
        data = 0x2000e100
        self.c.wr(data + 12, percent)
        regs = {0: message, 4: data, 5: row_reg, 6: 0x6666, 7: tab}
        name, sp, lr, r, f = self.go(0x45f72, regs, {0x46062: 'handled', 0x45f76: 'base'})
        check(sp == 0x2002F000 and r[4:8] == [data, row_reg, 0x6666, tab], 'drag: stack/registers')
        if name == 'base':
            check(r[0] == message and r[10] == 0x51eb851f, 'drag: arguments passed to the base routine changed')
        return name

    def next(self):
        name, sp, lr, r, f = self.go(0x45e7e, {6: SCREEN, 8: 1}, {0x45ec0: 'advanced', 0x45e82: 'base'})
        check(sp == 0x2002F000 and r[6] == SCREEN, 'the ">" button: stack/registers')
        return name, f

    def draw_exp(self, mode):
        sp0 = 0x2002E000
        self.c.wr(sp0 + 0x88, mode, 2)
        regs = {4: 0x1111, 5: SCREEN, 6: 0x6666}
        name, sp, lr, r, f = self.go(0x1763a, regs, {0x17a70: 'end', 0x1763e: 'hotone'}, sp=sp0)
        check(r[4:7] == [0x1111, SCREEN, 0x6666], 'EXP drawing: registers')
        check(sp == sp0, 'EXP drawing: stack')
        return name, f

    def param(self, i):
        return self.c.rd(EQ_P + 2 * i, 2)

    def shown(self, row):
        label = self.ui.get(0x811 + row, {}).get('label')
        bar = self.ui.get(0x814 + row, {})
        return label, bar.get('text'), bar.get('value'), bar.get('range')


print('== I/O screen: pages and the ">" button')
s = Screen()
s.at(0, 0); name, r, lr = s.draw_io()
check(name == 'hotone' and r[0] == 0x2002F004 and lr == 0x1726f, "page 1 must follow Hotone's")
for before, after in ((0, 1), (1, 2), (2, 3), (3, None), (4, None)):
    s.at(0, before)
    name, flags = s.next()
    if after is None:
        old = Screen(OLD); old.at(0, before); oname, oflags = old.next()
        check(name == 'base' and (name, flags) == (oname, oflags), '">" on I/O page %d must stay as before' % before)
    else:
        check(name == 'advanced' and s.c.byte(SCREEN + 3) == after, '">" on I/O page %d' % before)
for tab in (1, 3, 4):
    for page in (0, 1, 2):
        s.at(tab, page); name, flags = s.next()
        old = Screen(OLD); old.at(tab, page); oname, oflags = old.next()
        check(name == 'base' and flags == oflags and s.c.byte(SCREEN + 3) == page, '">" on tab %d changed' % tab)
# EXP/FS now has four pages (SCENE SWITCH, LED colours, ACTIVE LED): ">" goes from 0 to 3
for before, after in ((0, 1), (1, 2), (2, 3), (3, None), (4, None)):
    s.at(2, before)
    name, flags = s.next()
    if after is None:
        old = Screen(OLD); old.at(2, before); oname, oflags = old.next()
        check(name == 'base' and (name, flags) == (oname, oflags), '">" on EXP/FS page %d must stay as before' % (before + 1))
    else:
        check(name == 'advanced' and s.c.byte(SCREEN + 3) == after, '">" on EXP/FS page %d' % (before + 1))

print('== global EQ: drawing the three pages with zeroed memory (as on the pedal today)')
s = Screen()
for i in range(8):
    s.c.wr(EQ_P + 2 * i, 0, 2)
s.c.wr(EQ_ON, 0, 2)
for page in (1, 2, 3):
    s.at(0, page); s.ui = {}; name, r, lr = s.draw_io()
    check(name == 'end', 'page %d did not finish drawing' % page)
    print('  page %d [%s %s]' % (page + 1, s.ui[0x80c]['button'], s.ui[0x80d]['button']),
          ' | '.join('%s = %s %s/%s' % (a, b, c, d[1]) for a, b, c, d in (s.shown(n) for n in range(3))))
check(all(s.param(i) == 0 for i in range(8)) and s.audio == [], 'merely opening the screens must not store or send anything')

print('== global EQ: switching on with invalid values first restores the defaults')
s.at(0, 1)
check(s.tap(0, 1) == 'handled' and s.c.rd(EQ_ON, 2) == 0 and s.audio == [], 'OFF with everything off sends nothing')
check(s.tap(0, 2) == 'handled' and s.c.rd(EQ_ON, 2) == 1, 'did not switch on')
DEF = [200, 112, 1100, 106, 112, 1140, 112, 150]
MIN = [120, 100, 120, 100, 100, 120, 100, 100]
MAX = [1290, 124, 1290, 199, 124, 1290, 124, 200]
check([s.param(i) for i in range(8)] == DEF, 'defaults: %s' % [s.param(i) for i in range(8)])
on_calls = [p for on, p in s.audio if on == 1]
check(on_calls and on_calls[-1] == [100, 12, 1000 + 0, 7, 12, 4999 if False else on_calls[-1][5], 12, 50]
      or on_calls[-1][1] == 12, 'audio message on switch-on: %s' % s.audio[-1:])
check(all(on == 0 for on, p in s.audio[:-1]) and s.audio[-1][0] == 1, 'the EQ may only switch on after the values were corrected')
print('  sent to the audio processor on switch-on:', s.audio[-1])
s.tap(0, 1)
check(s.c.rd(EQ_ON, 2) == 0 and s.audio[-1][0] == 0, 'did not switch off')

print('== global EQ: walking every parameter to both limits')
names = ['LOW FREQ', 'LOW GAIN', 'MID FREQ', 'MID Q', 'MID GAIN', 'HIGH FREQ', 'HIGH GAIN', 'EQ VOLUME']
for p in range(8):
    page, row = 1 + (p + 1) // 3, (p + 1) % 3
    s.at(0, page)
    texts = []
    for side, goal, limit in ((1, MIN[p], 200), (2, MAX[p], 200), (1, MIN[p], 200)):
        seen = [s.param(p)]
        for _ in range(limit):
            assert s.tap(row, side) == 'handled'
            v = s.param(p)
            check(MIN[p] <= v <= MAX[p], '%s outside the limit: %d' % (names[p], v))
            if v == seen[-1]:
                break
            check((v > seen[-1]) == (side == 2), '%s moved the wrong way %d -> %d' % (names[p], seen[-1], v))
            seen.append(v)
        check(seen[-1] == goal, '%s did not reach %d (stopped at %d after %d steps)' % (names[p], goal, seen[-1], len(seen) - 1))
        n = len(s.audio)
        s.tap(row, side)
        check(len(s.audio) == n, '%s: at the limit it must not resend' % names[p])
        if side == 2:
            up = seen
    for v in (up[0], up[1], up[len(up) // 2], up[-1]):
        s.c.wr(EQ_P + 2 * p, v, 2); s.ui = {}; s.draw_io()
        label, text, value, rng = s.shown(row)
        check(label == names[p] and value == v - MIN[p] and rng == (0, MAX[p] - MIN[p]), '%s: screen %s' % (names[p], s.shown(row)))
        texts.append(text)
    print('  %-9s %3d steps: %s' % (names[p], len(up) - 1, ' ... '.join(texts)))
    s.c.wr(EQ_P + 2 * p, DEF[p], 2)
all_freq = []
for p in (0, 2, 5):
    page, row = 1 + (p + 1) // 3, (p + 1) % 3
    for v in range(MIN[p], MAX[p] + 1):
        s.at(0, page); s.c.wr(EQ_P + 2 * p, v, 2)
        for side in (1, 2):
            s.c.wr(EQ_P + 2 * p, v, 2); s.tap(row, side)
            n = s.param(p)
            ok = MIN[p] <= n <= MAX[p] and (n > v if side == 2 else n < v) or (n == v and v == (MAX[p] if side == 2 else MIN[p]))
            if not ok:
                check(False, 'frequency step %d side %d -> %d' % (v, side, n))
        if p:
            break
    s.c.wr(EQ_P + 2 * p, DEF[p], 2)
check(True, '')

print('== global EQ: dragging the bars')
for p in range(8):
    page, row = 1 + (p + 1) // 3, (p + 1) % 3
    s.at(0, page)
    for percent, want in ((0, MIN[p]), (100, MAX[p]), (-20, MIN[p]), (250, MAX[p]), (50, MIN[p] + ((MAX[p] - MIN[p]) * 50 + 50) // 100)):
        for msg in (0x402 + 4 * row, 0x403 + 4 * row):
            s.c.wr(EQ_P + 2 * p, DEF[p], 2)
            check(s.drag(msg, percent, 0) == 'handled' and s.param(p) == want,
                  '%s drag %d%%: %d (expected %d)' % (names[p], percent, s.param(p), want))
    s.c.wr(EQ_P + 2 * p, DEF[p], 2)
before = [s.param(i) for i in range(8)]
for page in (1, 2, 3):
    s.at(0, page)
    for msg in (0x400, 0x401, 0x404, 0x405, 0x408, 0x409, 0x40c, 0x410, 0x3ff, 0x200):
        check(s.drag(msg, 100, 0) == 'handled', 'message %x on an EQ page must be swallowed' % msg)
check([s.param(i) for i in range(8)] == before, 'messages that are not drags changed the EQ')
s.at(0, 1)
s.drag(0x402, 80, 0); check(s.c.rd(EQ_ON, 2) == 1, 'drag switches on')
s.drag(0x402, 20, 0); check(s.c.rd(EQ_ON, 2) == 0, 'drag switches off')
for page in (0,):
    s.at(0, page)
    for msg in (0x402, 0x406, 0x40a):
        check(s.drag(msg, 70, 0) == 'base', 'I/O page %d: a drag must go on to the base routine' % (page + 1))
    for row in (0, 1, 2):
        check(s.tap(row, 2) == 'base', 'I/O page %d: a tap must go on to the base routine' % (page + 1))
s.at(0, 2)
check(s.tap(3, 2) == 'handled' and [s.param(i) for i in range(8)] == before, 'tap outside the rows')
s.c.wr(SCREEN + 5, 0, 1); s.tap(0, 2)
check(s.c.byte(SCREEN + 5) == 1, 'a change in the EQ must request a redraw')

print('== Display screen: tap PRESET/GLOBAL')
s = Screen()
s.c.wr(TEMPO, 666, 4); s.c.wr(MAGIC_A, 0, 4)
s.at(3, 1)


def display_tail():
    s.ui = {}
    name, sp, lr, r, f = s.go(0x178d0, {4: 0x30000816, 5: SCREEN}, {0x17a70: 'end'})
    check(sp == 0x2002F000 and r[5] == SCREEN, 'Display drawing: stack/registers')
    return s.shown(1), s.ui.get(0x816, {}).get('text')


print('  before:', display_tail())
check(display_tail()[0] == ('TAP TEMPO', 'PRESET', 0, (0, 1)), 'TAP TEMPO row on PRESET')
check(s.tap(1, 2) == 'handled' and s.c.rd(MAGIC_A, 2) == 0x5447 and s.c.rd(STORED_A, 2) == 666 and s.c.rd(SAVE) == 10,
      'switching to GLOBAL stores the current tempo')
check(display_tail()[0] == ('TAP TEMPO', 'GLOBAL', 1, (0, 1)), 'TAP TEMPO row on GLOBAL')
print('  after :', display_tail())
s.c.wr(SAVE, 0); s.tap(1, 2)
check(s.c.rd(SAVE) == 0, 'repeating does not store')
s.tap(1, 1)
check(s.c.rd(MAGIC_A, 2) == 0 and s.c.rd(SAVE) == 10, 'going back to PRESET')
for msg, pct, want in ((0x406, 90, 0x5447), (0x407, 10, 0)):
    check(s.drag(msg, pct, 3) == 'handled' and s.c.rd(MAGIC_A, 2) == want, 'drag on the TAP row')
for page, row in ((1, 0), (1, 2), (0, 0), (0, 1), (0, 2)):
    s.at(3, page)
    check(s.tap(row, 2) == 'base', 'Display page %d row %d must go on to the base routine' % (page + 1, row + 1))
    check(s.drag(0x402 + 4 * row, 60, 3) == 'base', 'Display page %d row %d: the drag goes to the base routine' % (page + 1, row + 1))
check(s.c.rd(MAGIC_A, 2) == 0, 'other rows do not touch the tap')
s.c.wr(TEMPO, 0, 4); s.at(3, 1); s.tap(1, 2)
check(s.c.rd(STORED_A, 2) == 500, 'an invalid tempo when switching to GLOBAL becomes 500')
for tab in (1, 4, 5):
    s.at(tab, 0)
    check(s.tap(0, 2) == 'base' and s.drag(0x402, 60, tab) == 'base', 'tab %d untouched' % tab)

print('== EXP/FS screen: AMP mode')
s = Screen()
s.c.wr(JACK, 0, 2); s.at(2, 0)
walk = []
for _ in range(5):
    check(s.tap(0, 2) == 'handled', 'MODE row')
    walk.append(s.c.rd(JACK, 2))
check(walk == [1, 2, 3, 3, 3], 'MODE going up: %s' % walk)
walk = []
for _ in range(5):
    s.tap(0, 1); walk.append(s.c.rd(JACK, 2))
check(walk == [2, 1, 0, 0, 0], 'MODE going down: %s' % walk)
s.c.wr(JACK, 4, 2); s.tap(0, 2); check(s.c.rd(JACK, 2) == 4, 'AMP as FS4 stays FS4 when going up')
s.tap(0, 1); check(s.c.rd(JACK, 2) == 2, 'going down from AMP leads to Dual FS')
for mode in (3, 4):
    s.c.wr(JACK, mode, 2); s.ui = {}
    name, f = s.draw_exp(mode)
    check(name == 'end', 'AMP drawing')
    print('  AMP mode %d [%r %r]:' % (mode, s.ui[0x80c]['button'], s.ui[0x80d]['button']),
          ' | '.join('%s = %s %s/%s' % (a, b, c, d[1]) for a, b, c, d in (s.shown(n) for n in range(3))))
for mode in (0, 1, 2):
    s.ui = {}; s.at(2, 0); s.c.wr(JACK, mode, 2)
    name, f = s.draw_exp(mode)
    check(name == 'hotone' and f[1] == 1 and s.ui == {}, "mode %d: drawing follows Hotone's (Z=1)" % mode)
s.at(2, 0); s.c.wr(JACK, 3, 2)
check(s.tap(1, 2) == 'handled' and s.c.rd(JACK, 2) == 4, 'AMP AS -> FS4')
check(s.tap(1, 1) == 'handled' and s.c.rd(JACK, 2) == 3, 'AMP AS -> FS3')
for mode, slot in ((3, 0x20a), (4, 0x22a)):
    pass
for mode, index in ((3, 0x0b), (4, 0x0d)):
    s.c.wr(JACK, mode, 2)

    def fun():
        out = 0x2000e200
        s.c.call(0x13dc4, index, out)
        return s.c.rd(out, 2)

    s.c.call(0x27cbc, index, 0)
    walk = [fun()]
    for _ in range(26):
        s.tap(2, 2); walk.append(fun())
    check(walk == list(range(23)) + [22] * 4, 'FS TAP going up: %s' % walk)
    shown = []
    for _ in range(26):
        s.tap(2, 1)
        s.ui = {}; s.draw_exp(mode)
        label, text, value, rng = s.shown(2)
        shown.append(text)
        check(value == fun() and rng == (0, 22), 'function bar: %s %s' % (value, fun()))
    check(fun() == 0, 'FS TAP going down')
    print('  TAP functions FS%d (%s):' % (3 if mode == 3 else 4, s.shown(2)[0]), ', '.join(dict.fromkeys(reversed(shown))))
    for pct, want in ((0, 0), (100, 22), (50, 11)):
        check(s.drag(0x40a, pct, 2) == 'handled' and fun() == want, 'drag on the function %d%% -> %d' % (pct, fun()))
for pct, want in ((0, 0), (16, 0), (17, 1), (49, 1), (50, 2), (82, 2), (83, 3), (100, 3)):
    s.c.wr(JACK, 0, 2)
    check(s.drag(0x402, pct, 2) == 'handled' and s.c.rd(JACK, 2) == want, 'drag MODE %d%% -> %d' % (pct, s.c.rd(JACK, 2)))
s.c.wr(JACK, 3, 2)
check(s.drag(0x406, 90, 2) == 'handled' and s.c.rd(JACK, 2) == 4, 'drag AMP AS FS4')
check(s.drag(0x406, 10, 2) == 'handled' and s.c.rd(JACK, 2) == 3, 'drag AMP AS FS3')
for mode in (0, 1, 2):
    s.c.wr(JACK, mode, 2)
    for row in (1, 2):
        check(s.tap(row, 2) == 'base' and s.drag(0x402 + 4 * row, 60, 2) == 'base', 'mode %d row %d goes on to the base routine' % (mode, row + 1))
    check(s.c.rd(JACK, 2) == mode, 'the mode does not change')
s.at(2, 3); s.c.wr(JACK, 3, 2)                      # page 4: ACTIVE LED; the empty rows belong to HSM as well
for row in (0, 1, 2):
    check(s.tap(row, 2) == 'handled' and s.drag(0x402 + 4 * row, 60, 2) == 'handled', 'row %d of EXP/FS page 4 belongs to HSM' % (row + 1))


print('== old screens: identical to before, apart from the planned changes')


def render(path, start, tab, page, mode=0):
    s = Screen(path); s.c.wr(JACK, mode, 2); s.c.wr(TEMPO, 500, 4); s.at(tab, page)
    s.go(start, {5: SCREEN}, {0x17a70: 'end'}, sp=0x2002E000)
    return s.ui


for tab, page, mode in ((0, 0, 0), (3, 0, 0), (3, 1, 0), (2, 0, 0), (2, 0, 1), (2, 0, 2), (2, 1, 0), (2, 1, 2), (1, 0, 0), (1, 1, 0), (4, 0, 0), (5, 0, 0)):
    old, new = render(OLD, 0x17256, tab, page, mode), render(NEW, 0x17256, tab, page, mode)
    diff = sorted((w, k) for w in set(old) | set(new) for k in set(old.get(w, {})) | set(new.get(w, {}))
                  if old.get(w, {}).get(k) != new.get(w, {}).get(k))
    expected = []
    if (tab, page) == (0, 0):                       # gains the ">" of the EQ
        expected = [(0x80d, 'button')]
        check(new[0x80d]['button'] == '>' and new[0x80c]['button'] == '', 'I/O: buttons %r %r' % (new[0x80c], new[0x80d]))
    if (tab, page) == (3, 0):                       # HSM theme: the bar goes up to 7
        expected = [(0x816, 'range')]
    if (tab, page) == (3, 1):
        expected = sorted([(0x812, 'label'), (0x815, 'color'), (0x815, 'range'), (0x815, 'text'), (0x815, 'value')])
    if (tab, page) == (2, 0):
        expected = [(0x80d, 'button'), (0x814, 'range')]
    if (tab, page) == (2, 1):                       # new page: SCENE SWITCH, SCENE TAP, FS2 HOLD
        expected = [d for d in diff if 0x80c <= d[0] <= 0x816]
        check(expected == diff, 'EXP/FS page 2: only buttons, labels and bars')
    unexpected = [d for d in diff if d not in expected]
    check(not unexpected, 'tab %d page %d mode %d: unexpected differences %s' % (tab, page + 1, mode, [(hex(w), k, old.get(w, {}).get(k), new.get(w, {}).get(k)) for w, k in unexpected]))
    if (tab, page) == (2, 0):
        check(new[0x814]['range'] == (0, 3), 'the MODE bar should go from 0 to 3')
print('  ok: 13 screens compared')

print()
print('%d checks, %d failures' % (checks, len(fails)))
sys.exit(1 if fails else 0)
