"""HSM STUDIO scenes, running the .bin itself in the emulator: home-screen buttons,
footswitches, values per scene, the scene menu (name, colour, copy, clear), saving and
reloading with a simulated flash, LEDs and interface colour. It does not paint the
screen: the pictures come from screens.py (`python3 -B screens.py scenes`).

    python3 -B test_scenes.py
"""
import sys

sys.dont_write_bytecode = True
from pedal import *                               # noqa: E402,F403

fails, checks = [], 0


def check(cond, what):
    global checks
    checks += 1
    if not cond:
        fails.append(what)
        print("FAILED:", what, flush=True)


def after(texts, what):
    """The text painted right after `what` (emWin paints the screen in several passes)."""
    return texts[texts.index(what) + 1] if what in texts else None


def titled(p):
    """The start of the row on scenes 2 to 4: three letters of the preset name."""
    return p.name()[:3].rstrip() + " / "


def part(title):
    print("== " + title, flush=True)


def main():
    p = Pedal(draw=False)
    c = p.c
    c.wr(BANK, 0, 2)
    amp = lambda: (p.param(2, 0), p.param(2, 1))      # AMP: two controls
    dly = 7

    part("preset without scenes")
    check(p.record() is None, "the demo preset starts without a scene record")
    check(p.leds() == ("white", "white"), "without scenes, white LEDs: %s" % (p.leds(),))
    yellow = p.colour(7)
    keys = p.stock_keys
    p.click(1)
    check(p.stock_keys == keys + 1, "without scenes, the footswitch follows Hotone's function")
    p.tick()
    check(p.visible(0x844) and p.visible(0x845), "without scenes, the big number and the name bar are on screen")
    seen = p.painted()
    check("+ SCENE" in seen and not any(" /" in t for t in seen), "without scenes, only + SCENE: %s" % seen)

    part("creating scene 2 and changing values only in it")
    p.dsp.clear()
    p.switched.clear()
    p.tap(1)
    r = p.record()
    check(r and r["present"] == 0b0011 and r["masks"] == [BASE_ON] * 4 and p.current() == 1,
          "tapping 2 creates scene 2 and goes to it: %s" % (r,))
    check(p.switched == [] and p.dsp == [], "creating a scene does not touch the sound: %s %s" % (p.switched, p.dsp))
    p.tick()
    check(not p.visible(0x844) and not p.visible(0x845), "with scenes, the big number and the bar go away")
    title = titled(p)
    seen = p.painted()
    check(after(seen, title) == "SCENE 2" and "P01-1" not in seen,
          "the screen shows only PRESET NAME / SCENE NAME, without the number: %s" % seen)
    check("BASE" in seen and "+ SCENE" not in seen, "and the four buttons: %s" % seen)
    scene2 = BASE_ON ^ 0x80 | 0x40                    # without DLY, with FX3
    p.set_blocks(scene2)
    p.knob(2, 1, 55)
    check(p.leds() == ("yellow", "yellow"), "LEDs on scene 2: %s" % (p.leds(),))
    p.dsp.clear()
    p.tap(0)
    check(p.blocks() == BASE_ON and amp() == (72, 45), "BASE brings back blocks and values: %x %s" % (p.blocks(), amp()))
    check(any(d[:2] == (2, 1) for d in p.dsp), "BASE's value went to the audio processor: %s" % p.dsp)
    check(p.record()["masks"][1] == scene2, "the blocks of scene 2 stayed in it")
    p.tick()
    seen = p.painted()
    check(p.name() in seen and "P01-1" not in seen and not any(" /" in t for t in seen),
          "on BASE: only the preset name: %s" % seen)
    check(p.leds() == ("cyan", "cyan"), "LEDs on BASE: %s" % (p.leds(),))
    check(p.colour(7) != yellow, "the interface changes colour on BASE")
    p.knob(2, 0, 60)                                  # change on BASE
    p.tap(1)
    check(p.blocks() == scene2 and amp() == (60, 55),
          "scene 2 keeps volume 55 and inherits the rest from BASE: %x %s" % (p.blocks(), amp()))
    p.knob(2, 0, 80)
    p.tap(0)
    check(amp() == (60, 45), "gain 80 does not pass to BASE: %s" % (amp(),))
    p.tap(1)
    check(amp() == (80, 55), "and comes back on scene 2: %s" % (amp(),))

    part("scene 3 is born as a copy of the one that is playing")
    p.dsp.clear()
    p.switched.clear()
    p.tap(2)
    check(p.record()["present"] == 0b0111 and p.current() == 2 and p.dsp == [] and p.switched == [],
          "tapping 3 creates a scene equal to 2, without touching the sound")
    p.knob(2, 1, 30)
    p.tap(1)
    check(amp() == (80, 55), "scene 2 intact: %s" % (amp(),))
    p.tap(2)
    check(amp() == (80, 30), "scene 3 with its own volume: %s" % (amp(),))

    part("footswitches")
    keys = p.stock_keys
    for switch, index, values in ((1, 0, (60, 45)), (1, 1, (80, 55)), (1, 2, (80, 30)), (0, 1, (80, 55))):
        p.click(switch)
        check(p.current() == index and amp() == values,
              "FS%d goes to scene %d: %d %s" % (switch + 1, index, p.current(), amp()))
    check(p.stock_keys == keys, "with scenes, the footswitch tap does not call the old function")

    part("menu: name and colour of a scene that is not playing")
    early, opened = p.hold_scene(2)
    check(early == 0, "before the time is up the menu does not open")
    check(opened != 0 and p.menu() == opened, "holding, the menu opens with the finger still on the button")
    check(p.current() == 1 and amp() == (80, 55), "opening the menu does not change scene")
    p.pick(("name", 1))                               # DRIVE
    p.pick(("colour", 4))                             # green
    r = p.record()
    check(r["names"] == (0, 0, 2, 0) and r["colours"] == (0, 0, 5, 0), "name and colour stored: %s" % (r,))
    check(p.leds() == ("yellow", "yellow"), "the colour of another scene does not change the LEDs now")
    p.tap_at(100, 232)                                # COLOR label: nothing
    p.tap_at(400, 400)                                # gap between the buttons: nothing
    check(p.menu() == opened and c.rd(STATE, 4) == 1 and c.rd(BANK, 2) == 0,
          "tapping outside the options does nothing")
    p.close()
    check(p.menu() == 0, "CLOSE closes the menu")
    p.click(1)
    check(p.current() == 2 and p.leds() == ("green", "green"), "scene 3 is now green: %s" % (p.leds(),))
    green = p.colour(7)
    check(green != yellow, "and the interface turns green")
    p.tick()
    seen = p.painted()
    check(after(seen, titled(p)) == "DRIVE",
          "the named scene appears on the screen and on the button: %s" % seen)

    part("preset being chosen, not loaded yet")
    p.run(0x28a04, 1)                                 # selection goes to P01-2
    p.tick()
    seen = p.painted()
    check(c.rd(BANK, 2) == 0 and "P01-2" not in seen and not any(" /" in t for t in seen),
          "shows only the other one's name, no scene and no number: %s" % seen)
    p.run(0x28a04, 0)
    p.tick()
    seen = p.painted()
    check(titled(p) in seen, "going back, the scene shows again: %s" % seen)

    part("three letters of the name on the scenes")
    kept = bytes(c.rd(PRESET + i, 1) for i in range(19))
    for name, short in (("JCM800", "JCM / "), ("AB CDE", "AB / "), ("Z", "Z / ")):
        for i, value in enumerate(name.encode().ljust(19, b"\0")):
            c.wr(PRESET + i, value, 1)
        seen = p.painted()
        check(after(seen, short) == "DRIVE" and name not in seen, "%s becomes %r: %s" % (name, short, seen))
    for i, value in enumerate(kept):
        c.wr(PRESET + i, value, 1)

    part("menu: copy scene 2 to BASE")
    p.hold_scene(1)
    p.pick(("copy", 0))                               # others than 2: BASE, 3, 4
    r = p.record()
    check(r["masks"][0] == scene2, "BASE gained the blocks of scene 2: %s" % (r,))
    check(p.current() == 2 and amp() == (80, 30), "the scene that is playing (3) sounds the same: %s" % (amp(),))
    p.close()
    p.tap(0)
    check(p.blocks() == scene2 and amp() == (80, 55), "BASE with the sound of scene 2: %x %s" % (p.blocks(), amp()))
    p.knob(2, 0, 50)
    p.tap(2)
    check(amp() == (50, 30), "scene 3 keeps its volume and follows BASE's gain: %s" % (amp(),))
    p.tap(1)
    check(amp() == (50, 55), "scene 2, equal to BASE after the copy, follows BASE: %s" % (amp(),))

    part("menu: copy BASE to an empty scene and to the scene that is playing")
    p.tap(0)
    p.hold_scene(0)
    p.pick(("copy", 2))                               # others than BASE: 2, 3, 4
    check(p.record()["present"] == 0b1111 and p.current() == 0, "scene 4 was created without leaving BASE")
    p.close()
    p.tap(3)
    check(p.current() == 3 and amp() == (50, 55) and p.blocks() == scene2, "scene 4 sounds like BASE: %s" % (amp(),))
    p.hold_scene(2)
    p.dsp.clear()
    p.pick(("copy", 2))                               # others than 3: BASE, 2, 4
    check(amp() == (50, 30) and any(d[:2] == (2, 1) for d in p.dsp),
          "copying to the scene that is playing changes the sound at once: %s %s" % (amp(), p.dsp))
    p.close()

    part("menu: clear")
    p.hold_scene(3)
    p.pick("clear")
    check(p.record()["present"] == 0b1111 and p.menu() != 0, "the first tap on CLEAR only asks")
    p.pick("clear")
    p.tick()
    check(p.record()["present"] == 0b0111 and p.menu() == 0, "the second tap clears and closes: %s" % (p.record(),))
    check(p.current() == 0 and amp() == (50, 55), "and goes back to BASE: %d %s" % (p.current(), amp()))
    p.hold_scene(0)
    p.pick("clear")
    p.pick("clear")
    p.tick()
    check(p.record()["present"] == 0b0111 and p.menu() != 0, "BASE cannot be cleared")
    p.pick(("name", 0))                               # CLEAN
    p.close()
    p.tick()
    seen = p.painted()
    check(p.name() in seen and "CLEAN" in seen and not any(" /" in t for t in seen),
          "BASE with its own name: the name is on the button, only the preset on top: %s" % seen)

    part("holding an empty button")
    p.hold_scene(3)
    check(p.record()["present"] == 0b1111 and p.current() == 3 and p.menu() != 0,
          "holding the empty 4 creates the scene, goes to it and opens the menu")
    p.pick(("name", 13))                              # RVERB
    p.pick(("colour", 5))                             # blue
    check(p.leds() == ("blue", "blue"), "the colour of the scene that is playing changes at once: %s" % (p.leds(),))
    p.pick(("name", 13))                              # the same again
    check(p.record()["names"][3] == 0, "tapping the marked name again removes the name")
    picked = []
    for k in range(len(NAMES)):                       # each name button, one by one
        p.pick(("name", k))
        picked.append(p.record()["names"][3])
    check(len(NAMES) == 14 and picked == list(range(1, 15)), "the 14 names, each on its own button: %s" % picked)
    p.close()
    p.tick()
    seen = p.painted()
    check("RVERB" in seen, "the last name (RVERB) shows on the home screen: %s" % seen)
    p.hold_scene(3)
    p.pick(("name", 12))
    p.close()
    p.knob(2, 1, 91)

    part("saving on scene 2 and reloading")
    p.tap(1)
    p.knob(2, 1, 62)
    saved = p.record()
    p.sent.clear()
    p.writes.clear()
    p.run(0x26234, 0)                                 # SavePara(P01-1) on scene 2
    stored_on = sum(1 << i for i in range(9) if p.m.flash.get(SLOT(0) + 0x1ae + i))
    stored = lambda b, k: struct.unpack("<H", p.flash(SLOT(0) + 0x46 + 30 * b + 2 * k, 2))[0]
    check((SECTOR(0), 886) in p.writes, "the values go to the preset's sector: %s" % p.writes)
    check(stored_on == scene2 and (stored(2, 0), stored(2, 1)) == (50, 55),
          "the flash keeps the preset like BASE: %x %s" % (stored_on, (stored(2, 0), stored(2, 1))))
    f = p.record(0)
    check(f and f["present"] == 0b1111 and f["names"] == (1, 0, 2, 13) and f["colours"] == (0, 0, 5, 6),
          "with scenes, names and colours: %s" % (f,))
    check(p.current() == 1 and amp() == (50, 62), "after saving it stays on scene 2: %s" % (amp(),))
    check(p.sent and p.sent[-1][1][30:32] == (50, 62), "without passing the sound through BASE")
    p.hold(1)                                         # hold FS2: next preset
    check(c.rd(BANK, 2) == 1 and p.record() is None, "holding FS2 goes to the next preset, without scenes")
    check(p.leds() == ("white", "white") and p.colour(7) == yellow, "and everything goes back to normal")
    keys = p.stock_keys
    p.click(0)
    check(p.stock_keys == keys + 1, "in the preset without scenes the footswitch goes back to normal")
    for i in range(9):                                # the memory must not come from the previous preset
        c.wr(PARAMS + 30 * i, 0, 2)
    p.run(0x22d68, 0, 1, PRESET)                      # back to P01-1
    check(p.current() == 0 and amp() == (50, 55) and p.blocks() == scene2, "the preset opens on BASE: %s" % (amp(),))
    for index, values in ((1, (50, 62)), (2, (50, 30)), (3, (50, 91))):
        p.tap(index)
        check(amp() == values, "scene %d read from the flash: %s" % (index + 1, amp()))
    check(p.record()["names"] == (1, 0, 2, 13), "names read from the flash")
    p.tap(0)

    part("damaged sector: blocks, names and colours stay")
    at = SECTOR(0) + 100
    good = p.m.flash[at]
    p.m.flash[at] = good ^ 1
    p.run(0x22d68, 0, 1, PRESET)
    p.tap(1)
    check(p.current() == 1 and amp() == (50, 55), "without the values, the scene follows BASE: %s" % (amp(),))
    check(p.record()["names"] == (1, 0, 2, 13), "and the names stay")
    p.m.flash[at] = good
    p.run(0x22d68, 0, 1, PRESET)

    part("a control tied to the expression pedal stays out of the scenes")
    c.wr(EXP_TYPE, 1, 2)
    c.wr(EXP_BLOCK, 2, 1)
    c.wr(EXP_PARAM, 1, 1)
    p.knob(2, 1, 20)                                  # pedal position
    p.tap(1)
    check(amp() == (50, 20), "changing scene does not touch the pedal's control: %s" % (amp(),))
    p.knob(2, 1, 77)
    p.tap(2)
    check(amp() == (50, 77), "in no scene: %s" % (amp(),))
    c.wr(EXP_BLOCK, 0xff, 1)
    p.run(0x22d68, 0, 1, PRESET)

    part("model changed: the block starts over in every scene")
    p.tap(1)
    check(amp() == (50, 62), "scene 2 before the change: %s" % (amp(),))
    c.wr(MODELS + 4, 1, 2)                            # another AMP model
    c.wr(PARAMS + 60, 33, 2)
    c.wr(PARAMS + 62, 44, 2)
    p.tap(0)
    check(amp() == (33, 44), "BASE receives the new model with its values: %s" % (amp(),))
    p.tap(2)
    check(amp() == (33, 44), "and so do the other scenes: %s" % (amp(),))
    p.run(0x22d68, 0, 1, PRESET)
    check(p.model(2) == 0 and amp() == (50, 55), "without saving, nothing changed in the flash")

    part("menu and footswitch; menu and screen change")
    p.hold_scene(1)
    p.click(1)
    check(p.menu() == 0 and p.current() == 1, "the footswitch closes the menu and changes scene")
    p.hold_scene(1)
    p.run(0x29110, 2)                                 # edit screen
    p.exec()
    check(p.menu() == 0, "leaving the home screen undoes the menu")
    p.click(1)
    check(p.current() == 2 and amp() == (50, 30), "on the edit screen the footswitch changes scene: %s" % (amp(),))
    p.run(0x29110, 1)
    p.exec()
    p.hold_scene(2)
    check(p.menu() != 0, "the menu opens again after coming back")
    p.run(0x22d68, 1, 1, PRESET)                      # another preset, by MIDI for instance
    p.exec()
    check(p.menu() == 0, "changing preset closes the menu")
    p.run(0x22d68, 0, 1, PRESET)
    p.exec()

    part("looper, editor, damaged record")
    c.wr(STATE, 6, 4)
    keys, blocks = p.stock_keys, p.blocks()
    p.click(1)
    check(p.stock_keys == keys + 1 and p.blocks() == blocks, "in the looper the footswitches are Hotone's")
    c.wr(STATE, 1, 4)
    p.run(S["scene_import_load"] & ~1, 0, 1, PRESET)
    p.exec()
    check(p.record() is None and p.current() == 0, "a preset sent by the editor arrives without the old scenes")
    p.run(0x22d68, 0, 1, PRESET)
    p.exec()
    check(p.record()["present"] == 0b1111, "without saving, the flash stays as it was")
    c.wr(REC + 4, c.rd(REC + 4, 2) ^ 1, 2)
    check(p.leds() == ("white", "white"), "a record with a wrong sum is ignored")

    part("holding + SCENE on a preset without scenes and clearing again")
    p.run(0x22d68, 1, 1, PRESET)
    p.exec()
    p.tick()
    check(p.record() is None and p.visible(0x844) and p.visible(0x845), "P01-2 has no scenes")
    early, opened = p.hold_scene(1)
    r = p.record()
    check(early == 0 and opened and r and r["present"] == 0b0011 and p.current() == 1,
          "holding + SCENE creates scene 2 and opens the menu: %s" % (r,))
    p.pick("clear")
    p.pick("clear")
    p.tick()
    p.tick()
    check(p.record()["present"] == 0b0001 and p.menu() == 0, "clearing the only scene")
    check(p.visible(0x844) and p.visible(0x845), "the big number and the name bar come back")
    seen = p.painted()
    check("+ SCENE" in seen and not any(" /" in t for t in seen), "and + SCENE: %s" % seen)

    part("delay with sync")
    sync = None
    for model in range(c.rd(0x80388078 + 2 * dly, 2)):
        if p.m.call(0x18294, dly, model, 0x82700200, name="sync") & 0xff:
            sync = model, c.rd(0x82700200, 2), c.rd(0x82700202, 2)
            break
    check(sync is not None, "there is a delay model with sync")
    if sync:
        model, flag, time = sync
        p.run(0x22d68, 1, 1, PRESET)                  # clean preset
        c.wr(MODELS + 2 * dly, model, 2)
        for k in range(p.count(dly)):
            c.wr(PARAMS + 30 * dly + 2 * k, p.m.call(0x141bc, dly, model, k, name="d") & 0xffff, 2)
        p.knob(dly, flag, 0)
        p.knob(dly, time, min(7, p.top(dly, time)))
        plain = (p.param(dly, flag), p.param(dly, time))
        p.exec()
        p.tap(1)
        p.knob(dly, flag, 1)
        p.knob(dly, time, min(2, p.top(dly, time)))
        synced = (p.param(dly, flag), p.param(dly, time))
        p.tap(0)
        check((p.param(dly, flag), p.param(dly, time)) == plain, "BASE without sync: %s %s"
              % ((p.param(dly, flag), p.param(dly, time)), plain))
        p.tap(1)
        check((p.param(dly, flag), p.param(dly, time)) == synced, "synced scene: %s %s"
              % ((p.param(dly, flag), p.param(dly, time)), synced))

    print("%d checks, %d failures" % (checks, len(fails)))
    for what in fails:
        print("  -", what)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
