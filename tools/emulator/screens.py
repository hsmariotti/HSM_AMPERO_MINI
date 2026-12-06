"""Draws the screens of the firmware: its own code paints the emulator's video memory, with a
demo preset. They are renders, not photos of the pedal.

    python3 -B screens.py              # all of them, in parallel (about 15 minutes)
    python3 -B screens.py home-hsm     # only some (the names are in JOBS below)
    python3 -B screens.py scenes       # only the scene screens

Needs ImageMagick (`magick`). The images go to work/screens/ (git-ignored): they show
Hotone's interface artwork as drawn by the firmware you supplied, so do not publish them
unless you have the right to.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
import config                                             # noqa: E402

OUT = os.path.join(config.WORK, "screens")
DEMO = dict(quick=((1, 0, 0), (2, 0, 0), (2, 0, 1)), values={(1, 0): 64, (2, 0): 72, (2, 1): 45})
SCR = 0x20005c70                                  # state of the GLOBAL screen
JACK, EQ_ON, EQ_P = 0x20008928, 0x200089c4, 0x200089c6


def simple(path, skin, state):
    def job():
        from demo import boot, preset, screen, tick
        m = boot(path(), skin)
        preset(m, **DEMO)
        screen(m, state)
        tick(m, state)
        return m
    return job


def settings(tab, page, before=None):
    def job():
        from demo import boot, preset, screen, tick
        import hsm_bin
        symbol = lambda name: hsm_bin.SYMBOLS[name] & ~1
        m = boot(config.BUILT, 7)
        preset(m)
        screen(m, 8)
        tick(m, 8)
        if before:
            before(m, symbol)
        m.c.wr(SCR + 2, tab, 1)
        m.c.wr(SCR + 3, page, 1)
        m.c.wr(SCR + 5, 1, 1)
        tick(m, 8)
        return m
    return job


def eq(m, symbol):
    values = [m.c.call(0x141b0, p, limit=100000) for p in range(8)]
    values[1], values[4], values[6] = 115, 110, 114            # +3, -2, +2 dB
    for p, v in enumerate(values):
        m.c.wr(EQ_P + 2 * p, v, 2)
    m.c.wr(EQ_ON, 1, 2)


def amp(m, symbol):
    m.c.wr(JACK, 3, 2)
    m.c.wr(SCR + 2, 2, 1)
    for _ in range(16):                                        # down to "AMP On/Off"
        m.c.call(symbol("ui_tap"), 2, 2, limit=3000000)


def tap(m, symbol):
    m.c.wr(SCR + 2, 3, 1)
    m.c.wr(SCR + 3, 1, 1)
    m.c.call(symbol("ui_tap"), 1, 2, limit=3000000)            # TAP TEMPO = GLOBAL


built = lambda: config.BUILT
official = lambda: config.OFFICIAL

JOBS = {
    "home-hsm": simple(built, 7, 1),
    "home-official": simple(official, None, 1),
    "edit-hsm": simple(built, 7, 2),
    "rename-keyboard": simple(built, 7, 3),
    "drum": simple(built, 7, 5),
    "ctrl-exp": simple(built, 7, 7),
    "lock": simple(built, 7, 13),
    "global-menu": settings(0, 0),
    "global-eq-1": settings(0, 1, eq),
    "global-eq-2": settings(0, 2, eq),
    "global-eq-3": settings(0, 3, eq),
    "amp-mode": settings(2, 0, amp),
    "display-theme": settings(3, 0),
    "tap-global": settings(3, 1, tap),
    "about": settings(4, 0),
}


def one(name):
    from boot import save
    m = JOBS[name]()
    with tempfile.TemporaryDirectory() as folder:
        base = os.path.join(folder, name)
        save(m, base)
        shutil.copy(base + ".png", os.path.join(OUT, name + ".png"))


def rename(p, name):                                  # the preset name, as on the save screen
    from pedal import PRESET
    for i, value in enumerate(name.encode().ljust(19, b"\0")):
        p.c.wr(PRESET + i, value, 1)


def scenes():
    """scene-base, scene-2, scene-3, scene-4, scene-menu, scene-edit."""
    import pedal
    from pedal import Pedal, BANK
    from demo import screen

    pedal.OUT = OUT
    pedal.SHOTS = True
    p = Pedal()
    p.c.wr(BANK, 0, 2)
    rename(p, "MS800")
    p.tick()
    p.tap(1)                                          # scene 2
    p.knob(2, 0, 84)
    p.hold_scene(1)
    p.pick(("name", 1))                               # DRIVE
    p.close()
    p.tap(2)                                          # scene 3
    p.knob(2, 0, 96)
    p.hold_scene(2)
    p.pick(("name", 6))                               # SOLO
    p.close()
    p.tap(3)                                          # scene 4, no name
    p.knob(2, 0, 58)
    for scene, name in enumerate(("scene-base", "scene-2", "scene-3", "scene-4")):
        p.tap(scene)
        p.tick()
        p.shot(name)
        print("screen", name, p.current(), flush=True)
    p.tap(2)
    p.tick()
    p.hold_scene(2)
    assert p.menu(), "the menu did not open"
    p.shot("scene-menu")
    p.close()
    p.tick()
    screen(p.m, 2)                                    # EDIT on the red scene
    p.shot("scene-edit")


def main():
    if not shutil.which("magick"):
        sys.exit("ImageMagick (`magick`) is needed to write the images.")
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or ["scenes", *JOBS]

    def run(name):
        done = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--one", name],
                              capture_output=True, text=True)
        print(name, "ok" if not done.returncode
              else "FAILED\n" + done.stdout[-1500:] + done.stderr[-1500:], flush=True)
        return done.returncode

    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 1)) as pool:
        failed = sum(map(bool, pool.map(run, names)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        scenes() if sys.argv[2] == "scenes" else one(sys.argv[2])
    else:
        main()
