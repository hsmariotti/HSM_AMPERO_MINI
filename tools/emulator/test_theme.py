"""HSM theme on the build made from the official firmware: runs the real routines and checks them.

    python3 -B test_theme.py
"""
import os
import random, shutil, struct, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from vfp import VCPU
from emu3 import SENTINEL
import dtcm
import hsm_bin
import theme

path = config.NEW
BASE = config.OFFICIAL
S = hsm_bin.SYMBOLS


class Stop(Exception):
    pass


def new(p=path):
    c = VCPU(p)
    dtcm.load(c)
    return c


fails = []


def check(cond, text):
    if not cond:
        fails.append(text)


def until(c, addr, stop, regs, sp=0x2002E000):
    seen = {}

    def halt(c):
        seen['r'] = list(c.r)
        raise Stop
    c.stubs[stop] = halt
    try:
        c.call(addr, regs=regs, sp=sp)
    except Stop:
        pass
    del c.stubs[stop]
    return seen.get('r')


# 1) theme check when the settings are read, compared with the original
random.seed(7)
a, b = new(), new(BASE)
P = 0x20010000


def sanitize(c, data):
    for i, v in enumerate(data):
        c.mem[P + i] = v
    c.call(0x16b44, P, limit=100000)
    return bytes(c.byte(P + i) for i in range(len(data)))


cases = []
for n in range(60):
    data = bytearray(random.randrange(256) if n % 3 else 0 for _ in range(0x200))
    mark, skin = random.choice([(0, 0), (0, 3), (0x4d48, 0), (0x4d48, 3), (0x4d48, 7),
                                (0x4d48, 8), (0x4d48, 0xffff), (0x1111, 5)])
    struct.pack_into('<H', data, 0x6a, mark)
    struct.pack_into('<H', data, 0xce, skin)
    new_out, old_out = sanitize(a, data), sanitize(b, data)
    want = 7 if mark != 0x4d48 else (skin if skin <= 7 else 0)
    got = struct.unpack_from('<H', new_out, 0xce)[0]
    check(got == want, 'settings: mark %x theme %d became %d' % (mark, skin, got))
    check(struct.unpack_from('<H', new_out, 0x6a)[0] == 0x4d48, 'mark not written')
    differs = [i for i in range(len(data)) if new_out[i] != old_out[i] and i not in (0x6a, 0x6b, 0xce, 0xcf)]
    check(not differs, 'settings: other fields changed %r' % differs[:8])
print('1) settings: 60 cases; the first time switches HSM on, afterwards the choice is respected')

# 2) colours per theme
for skin in range(8):
    a.wr(0x200089b4, skin, 2)
    b.wr(0x200089b4, skin, 2)
    got = [a.call(0x28f68, i) for i in range(32)]
    if skin < 7:
        check(got == [b.call(0x28f68, i) for i in range(32)], 'colours of theme %d changed' % skin)
    else:
        want = [int(x[4:6] + x[2:4] + x[0:2], 16) for x in theme.HSM_COLORS]
        check(got == want, 'HSM colours')
    which = [a.call(S['theme_color'], i) for i in range(4)]
    check(which == ([0x221711, 0x35251d, 0x221711, 0x221711] if skin == 7
                    else [0x0e0e0e, 0x212426, 0x0e0e0d, 0]), 'fixed colours %d %r' % (skin, which))
for lit in (0x743c, 0x3a5bc):
    check(a.rd(lit) == a.rd(0x28f88), 'colour literal %x' % lit)
print('2) colours: themes 0 to 6 identical to the base; 7 = HSM')

# 3) name on the Display screen, limits and bar
for skin in range(8):
    c = new()
    ids = []
    c.stubs[0x1bcdc] = lambda c: (ids.append(c.r[0]), c.r.__setitem__(0, 0x1234))
    r = until(c, 0x179f8, 0x20174, {0: skin, 4: 0x20001000})
    check(r is not None, 'name: did not return')
    if skin == 7:
        check(not ids and c.string(r[1]) == 'HSM' and r[0] == 0x20001000, 'HSM name %r %r' % (ids, r[:2]))
    else:
        check(ids == [0xc9 + skin] and r[1] == 0x1234 and r[0] == 0x20001000, 'name %d %r' % (skin, ids))
check(a.rd(0x17a06, 2) == 0x2207, 'theme bar')
for skin in range(8):
    c = new()
    sp = 0x2002E000
    c.wr(sp + 0x18, skin, 2)
    r = until(c, 0x16b30, 0x28a50, {}, sp=sp)
    check(r and r[0] == min(skin + 1, 7), 'button: from %d went to %r' % (skin, r and r[0]))
drag = {}
for p, tag in ((path, 'novo'), (BASE, 'base')):
    c = new(p)
    for pos in range(101):
        c.wr(0x2000100c, pos, 4)
        r = until(c, 0x45fa2, 0x28a50, {4: 0x20001000, 10: 0x51eb851f})
        drag[tag, pos] = r[0]
check(all(drag['base', p] == p * 6 // 100 for p in range(101)), 'unexpected base drag')
check(all(drag['novo', p] == p * 7 // 100 for p in range(101)), 'new drag %r' % [drag['novo', p] for p in (0, 50, 99, 100)])
print('3) Display: HSM name, button and drag reach 7')

# 4) colours written straight into the code
for skin, want in ((7, (0x221711, 0x35251d, 0x221711, 0x221711)), (1, (0x0e0e0e, 0x212426, 0x0e0e0d, 0))):
    c = new()
    c.wr(0x200089b4, skin, 2)
    colors = []
    c.stubs[0x115e2] = lambda c: colors.append(c.r[0])
    r = until(c, 0x39ed4, 0x10104, {4: 0x20001000})
    check(r and r[4] == 0x20001000 and colors == [want[0]], 'background drawn %r %r' % (colors, r and r[4]))
    sp = 0x2002E000
    c.wr(sp, 0, 4)
    colors.clear()
    r = until(c, 0x39fec, 0xebb0, {6: 2}, sp=sp)
    check(r and c.rd(sp) == 2 and r[13] == sp and colors == [want[1]], 'inner fill %r' % colors)
    bk = []
    c.stubs[0x31c7c] = lambda c: bk.append((c.r[0], c.r[1]))
    c.wr(0x20001104, 0xabcd, 4)
    r = until(c, 0x445f6, 0x322c0, {4: 0x20001100})
    check(r and r[0] == 0xabcd and r[1] == 0x811 and bk == [(0xabcd, want[2])], 'looper %r' % bk)
    bk.clear()
    r = until(c, 0x42b6c, 0x322c0, {4: 0x20001100})
    check(r and r[0] == 0xabcd and r[1] == 0x808 and bk == [(0xabcd, want[3])], 'dialog %r' % bk)
print('4) fixed colours: blue on HSM, original on the other themes')

# 5) keyboard keys
c = new()
letters, special = c.rd(0x4390c), c.rd(0x43910)
check(c.rd(0x43636, 2) == 0xf109 and c.rd(0x43638, 2) == 0x0720, 'distance to the pressed ones')
base_tables = {0x2000559c: letters, 0x20005580: special, 0x200055b8: letters + 0x20}
for old, new_table in base_tables.items():
    check([c.rd(new_table + 4 * i) for i in range(7)] == [c.rd(old + 4 * i) for i in range(7)], 'keys %x' % old)
pics = theme._Pictures(lambda ad, n: bytes(c.byte(ad + i) for i in range(n)))
hsm_keys = [c.rd(t + 4 * 7) for t in (special, letters, letters + 0x20)]
for k in hsm_keys:
    check(pics.header(k)[:4] == (70, 64, 140, 16), 'new key %x' % k)
    colors = pics.decode(k)[0]
    check(colors[0] == 0x20c2 and colors[69] == 0x20c2, 'key corner %x' % k)
print('5) HSM keys:', [hex(k) for k in hsm_keys])

# 6) pictures: paint, unpaint and paint again
c = new()
read = lambda ad, n: bytes(c.byte(ad + i) for i in range(n))
pics = theme._Pictures(read)
areas = {}
for ad in theme.GRAY16_A + theme.GRAY16_B + theme.GRAY24:
    colors, data, size = pics.decode(ad)
    areas[ad] = (data, size)
original = {ad: read(*areas[ad]) for ad in areas}
outside = {}


def change(skin):
    c.wr(0x200089b4, skin, 2)
    t = time.time()
    r = until(c, 0x7158, 0x45c8, {0: 11, 1: 22, 2: 33, 3: 44, 4: 55, 5: 66})
    return r, time.time() - t


def stray():
    inside = sorted((d, d + n) for d, n in areas.values())
    import bisect
    starts = [s for s, _ in inside]
    out = []
    for ad in c.mem:
        flag_ = S['theme_data'] + 4                        # the pictures_hsm variable
        if 0x80000000 <= ad < 0xE0000000 and not flag_ <= ad < flag_ + 4:
            i = bisect.bisect_right(starts, ad) - 1
            if i < 0 or ad >= inside[i][1]:
                out.append(ad)
    return out


writes_before = set(a for a in c.mem if a >= 0x80000000)
limit_run = c.run
c.run = lambda pc, limit=0: limit_run(pc, 400000000)
r, secs = change(7)
check(r and r[1] == 2 and r[0] == r[13] and r[13] == 0x2002E000 - 0x58, 'ChangeSkin: continuation %r' % (r and [r[0], r[1], r[13]]))
print('   painting took %.0f s in the simulator' % secs)
painted = {ad: read(*areas[ad]) for ad in areas}
navy16, navy24 = 0x20c2, 0x221711
for ad in areas:
    colors = pics.decode(ad)[0]
    top = max(set(colors), key=colors.count)
    check(top == (navy24 if ad in theme.GRAY24 else navy16), 'background of %x became %x' % (ad, top))
flag = [x for x in stray() if x not in writes_before]
check(not flag, 'writes outside the pictures: %d %r' % (len(flag), [hex(x) for x in flag[:8]]))
r, secs = change(7)
check({ad: read(*areas[ad]) for ad in areas} == painted and secs < 5, 'applying the same theme repainted')
r, secs = change(0)
back = {ad: read(*areas[ad]) for ad in areas}
check(back == original, 'going back did not restore the original: %r' % [hex(a) for a in areas if back[a] != original[a]])
r, secs = change(3)
check({ad: read(*areas[ad]) for ad in areas} == original, 'switching between old themes touched the pictures')
r, secs = change(7)
check({ad: read(*areas[ad]) for ad in areas} == painted, 'the second painting differs')
print('6) pictures: blue background on HSM, original bytes when going back')

# pictures to inspect by eye (optional; needs ImageMagick). They are decoded from the
# firmware you supplied, so they stay in work/ (git-ignored) and must never be published.
folder = os.path.join(config.WORK, 'theme-images', '')
os.makedirs(folder, exist_ok=True)
names = []
for ad in list(areas) + hsm_keys:
    colors, _, _ = pics.decode(ad)
    x, y = pics.header(ad)[:2]
    wide = pics.header(ad)[5] == theme.RAW24
    rgb = theme._rgb24 if wide else theme._rgb16
    name = folder + 'hsm_%08x.ppm' % ad
    open(name, 'wb').write(b'P6 %d %d 255\n' % (x, y) + bytes(int(round(v)) for cl in colors for v in rgb(cl)))
    names.append(name)
if shutil.which('magick'):
    done = subprocess.run(['magick', 'montage', '-background', '#111722', '-geometry', '+6+6',
                           '-tile', '7x'] + names + [folder + 'hsm_sheet.png'], capture_output=True)
    print('contact sheet:', folder + 'hsm_sheet.png' if not done.returncode else 'ImageMagick failed (not a test; skipped)')
else:
    print('(ImageMagick not found: skipped the contact sheet)')
print('FAILURES:' if fails else 'ALL OK', *fails[:30], sep='\n  ')
sys.exit(1 if fails else 0)
