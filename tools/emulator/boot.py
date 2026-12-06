"""Brings the firmware's GUI up in the emulator: graphics, factory settings and theme."""
import sys
sys.dont_write_bytecode = True
from scr import *
from config import OFFICIAL, BUILT, WORK

SETTINGS = 0x200088e6

def boot(path, skin=None):
    m = Machine(path)
    c = m.c
    m.call(0x109d4, name='GUI_Init')
    m.call(0x1bca4, name='variant')
    c.wr(0x20008700 + 0x1e6 + 0x2c, 120, 2)          # tempo
    if skin is not None:
        c.wr(0x200089b4, skin, 2)
    print('theme', c.rd(0x200089b4, 2), 'language', c.rd(0x200089b6, 2))
    m.call(0x7158, c.rd(0x200089b4, 2), name='ChangeSkin', limit=400000000)
    return m

def save(m, name, buf=None):
    buf = m.shown[-1] if buf is None and m.shown else (buf or 0)
    m.shot(name, buf)
    subprocess.run(['magick', name + '.ppm', '-rotate', '-90', name + '.png'], check=True)
