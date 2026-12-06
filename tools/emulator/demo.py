"""A demo preset in the pedal's memory, and shortcuts to draw screens."""
import sys
sys.dont_write_bytecode = True
from boot import *

G = 0x20008700
NAME_AT, MODELS, PARAMS = G + 0x2e0, G + 0x30e, G + 0x326
QUICK_MOD, QUICK_MODEL, QUICK_PARAM = G + 0x4f6, G + 0x4fc, G + 0x502
TEMPO = 0x20008bf2

def text(m, at, s, room=18):
    for i in range(room):
        m.c.wr(at + i, ord(s[i]) if i < len(s) else 0, 1)

def preset(m, name='HSM CLEAN', quick=((0, 0, 0), (0, 0, 1), (0, 0, 2)), values=None, bpm=120):
    for k in range(9):                       # block order and which blocks are on
        m.c.wr(0x200089f6 + 2 * k, k, 2)
        m.c.wr(G + 0x48e + k, 1 if k in (0, 2, 4, 7, 8) else 0, 1)
    text(m, NAME_AT, name)
    m.c.wr(TEMPO, 60000 // bpm, 2)
    for i, (mod, model, par) in enumerate(quick):
        m.c.wr(QUICK_MOD + 2 * i, mod, 2)
        m.c.wr(QUICK_MODEL + 2 * i, model, 2)
        m.c.wr(QUICK_PARAM + 2 * i, par, 2)
        m.c.wr(MODELS + 2 * mod, model, 2)
    for (mod, par), v in (values or {}).items():
        m.c.wr(PARAMS + 30 * mod + 2 * par, v, 2)

def screen(m, state):
    m.call(0x29110, state, name='screen %d' % state, limit=300000000)
    m.call(0x10074, name='GUI_Exec', limit=300000000)

def tick(m, state, times=2):
    for _ in range(times):
        m.call(m.c.rd(0x80000014 + 4 * state) & ~1, name='periodic', limit=300000000)
        m.call(0x10074, name='GUI_Exec', limit=300000000)
