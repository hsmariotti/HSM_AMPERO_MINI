"""SCENE SWITCH, SCENE TAP and FS2 HOLD: page 2 of GLOBAL > EXP/FS (real touches, as on the pedal) and what the footswitches do on a preset with scenes and on one without. Runs the .bin itself in the emulator.

    python3 -B test_pedals.py

Nothing is sent to any device.
"""
import struct
import sys

sys.dont_write_bytecode = True
sys.argv = [sys.argv[0]]                              # no screenshots: only text and memory
import pedal                                      # noqa: E402
import test_navigation as nav                          # noqa: E402
from pedal import *                               # noqa: E402,F403

SCR, JACK = 0x20005c70, 0x20008928                    # state of the GLOBAL screen; jack mode
OPT_MAGIC, OPT_VALUE, SAVE = 0x20008952, 0x20008954, 0x200061a0
GLOBAL_BUTTON, EXP_TAB = (496, 45), (650, 150)
RIGHT_ARROW, LEFT_ARROW = (745, 425), (50, 425)
ROW0_LEFT, ROW0_RIGHT = (120, 445), (270, 445)
ROW1_LEFT, ROW1_RIGHT = (330, 445), (470, 445)
ROW2_LEFT, ROW2_RIGHT = (530, 445), (670, 445)
HOLD_SHIFT = 5                                        # bits 5-6 of the options: FS2 HOLD
LED_SHIFT = 7                                         # bits 7-8: ACTIVE LED
EXP, SINGLE, DUAL, LATCH3, LATCH4 = 0, 1, 2, 3, 4
fails, checks = [], 0


def check(cond, what):
    global checks
    checks += 1
    if not cond:
        fails.append(what)
        print("FAILED:", what, flush=True)


def part(title):
    print("== " + title, flush=True)


class Pedals(nav.Real):
    def option(self, switch=0, tap=0, hold=0, led=0, fs1=None, fs2=None, idle=None):
        """Stores the options the way the screen stores them (magic and value). `led`: ACTIVE LED, 0 PULSE 1 (factory),
        1 PULSE 2, 2 STATIC, 3 BLINK. `fs1`, `fs2`, `idle`: the LED colour (index into
        RED, GREEN, BLUE, YELLOW, CYAN, PURPLE, WHITE); None is the factory one."""
        field = lambda colour: 0 if colour is None else colour + 1
        self.c.wr(OPT_MAGIC, 0x5343, 2)
        self.c.wr(OPT_VALUE, switch | tap << 4 | hold << HOLD_SHIFT | led << LED_SHIFT
                  | field(fs1) << 1 | field(fs2) << 10 | field(idle) << 13, 2)

    def mode(self, mode):
        self.c.wr(JACK, mode, 2)

    def ext(self, key):                               # FS3 / FS4: they only send "pressed"
        self.key(key, 1)

    def scenes(self, how_many):
        """The demo preset with `how_many` scenes (BASE included), on BASE."""
        for n in range(1, how_many):
            self.tap(n)
        self.tap(0)

    def watch(self):
        """Logs the texts the screen sends to buttons, labels and bars (the three Hotone routines
        that the firmware calls; the drawing itself does not matter for these tests)."""
        self.said = []

        def record(c):
            at, out = c.r[1], bytearray()
            while len(out) < 40 and c.rd(at, 1):
                out.append(c.rd(at, 1))
                at += 1
            self.said.append(out.decode("latin-1"))

        for address in (0x4744, 0x2b35e, 0x20174):
            self.c.stubs[address] = record

    def seen(self, ms=80):
        """The texts requested after asking for the GLOBAL screen to be redrawn."""
        self.c.wr(SCR + 5, 1, 1)
        self.said.clear()
        self.ms(ms)
        return list(self.said)

    def page(self):
        return self.c.rd(SCR + 3, 1)

    def value(self):
        return self.c.rd(OPT_VALUE, 2)

    def drag(self, row, percent, tab=2):
        """A finger dragged to `percent` (0 to 100) of the bar on row `row`, straight into the handler."""
        info = MSG + 0x100
        for i in range(4):
            self.c.wr(info + 4 * i, percent if i == 3 else 0, 4)
        self.run(self.symbol("ui_drag"), 0x402 + 4 * row, info, 0, tab)


def screens(p):
    c = p.c
    p.watch()
    part("the screen: page 1 gains the >")
    check(c.rd(OPT_MAGIC, 2) == 0 and c.rd(OPT_VALUE, 2) == 0, "by default both options are off")
    p.mode(DUAL)
    p.finger(*GLOBAL_BUTTON)
    p.ms(300)
    check(p.state() == 8, "GLOBAL opens: screen %d" % p.state())
    p.finger(*EXP_TAB)
    p.ms(300)
    check(c.rd(SCR + 2, 1) == 2 and p.page() == 0, "EXP/FS tab, page 1")
    seen = p.seen()
    check(">" in seen, "page 1 shows the >: %s" % seen)

    part("the screen: page 2 with the jack in DUAL FS")
    p.finger(*RIGHT_ARROW)
    p.ms(300)
    check(p.page() == 1, "the > opens page 2: page %d" % p.page())
    seen = p.seen()
    check("SCENE SWITCH" in seen and "OFF" in seen and "<" in seen,
          "shows SCENE SWITCH off and the <: %s" % seen)
    check("SCENE TAP" not in seen, "and no SCENE TAP in DUAL FS")
    check("FS2 HOLD" in seen and "TAP TEMPO" in seen, "the second row is FS2 HOLD, on TAP TEMPO: %s" % seen)
    p.finger(*ROW0_RIGHT)
    p.ms(200)
    check(c.rd(OPT_MAGIC, 2) == 0x5343 and p.value() & 1 == 1, "tapping right switches on: %x %x"
          % (c.rd(OPT_MAGIC, 2), p.value()))
    check(c.rd(SAVE, 4) == 10, "and asks to store the settings")
    check("ON" in p.seen(), "the bar now says ON")
    p.finger(*ROW0_LEFT)
    p.ms(200)
    check(p.value() & 1 == 0, "tapping left switches off")
    p.drag(0, 90)
    check(p.value() & 1 == 1, "dragging right switches on")
    p.drag(0, 10)
    check(p.value() & 1 == 0, "dragging left switches off")
    p.drag(2, 90)
    check(p.value() == 0, "in DUAL FS row 3 does not exist: %x" % p.value())
    p.finger(*ROW1_RIGHT)
    p.ms(200)
    check(p.value() == 1 << HOLD_SHIFT and "CTRL 1" in p.seen(), "FS2 HOLD: tapping right goes to CTRL 1: %x" % p.value())
    p.finger(*ROW1_RIGHT)
    p.finger(*ROW1_RIGHT)
    p.ms(200)
    seen = p.seen()
    check(p.value() == 3 << HOLD_SHIFT and "CTRL 3" in seen, "and to CTRL 3 after two more taps: %x %s" % (p.value(), seen))
    p.finger(*ROW1_RIGHT)
    p.ms(200)
    check(p.value() == 3 << HOLD_SHIFT, "CTRL 3 is the last: it does not go past")
    p.finger(*ROW1_LEFT)
    p.ms(200)
    check(p.value() == 2 << HOLD_SHIFT and "CTRL 2" in p.seen(), "tapping left goes back to CTRL 2: %x" % p.value())
    for percent, hold in ((0, 0), (30, 1), (60, 2), (100, 3), (10, 0), (45, 1), (70, 2), (90, 3)):
        p.drag(1, percent)
        check(p.value() >> HOLD_SHIFT == hold, "dragging FS2 HOLD to %d%%: %d" % (percent, p.value() >> HOLD_SHIFT))
    p.drag(1, 0)
    check(p.value() == 0 and "TAP TEMPO" in p.seen(), "back to TAP TEMPO, with no bit left over: %x" % p.value())
    p.drag(0, 90)
    p.drag(1, 60)
    check(p.value() == 1 | 2 << HOLD_SHIFT, "SCENE SWITCH and FS2 HOLD coexist: %x" % p.value())
    p.drag(1, 0)
    p.drag(0, 90)
    p.finger(*LEFT_ARROW)
    p.ms(300)
    check(p.page() == 0 and c.rd(SCR + 2, 1) == 2, "the < goes back to page 1")
    seen = p.seen()
    check("MODE" in seen and "FS3 TAP" in seen and "FS4 TAP" in seen,
          "and Hotone's three rows are back: %s" % seen)
    check(c.rd(JACK, 2) == DUAL, "touching page 2 does not change the jack mode")

    part("the screen: SCENE SWITCH and SCENE TAP in SINGLE FS and in LATCH")
    for mode in (SINGLE, LATCH3):
        c.wr(OPT_MAGIC, 0, 2)
        c.wr(OPT_VALUE, 0, 2)
        p.mode(mode)
        p.ms(100)
        p.finger(*RIGHT_ARROW)
        p.ms(300)
        check(p.page() == 1, "mode %d: the > opens page 2: %d" % (mode, p.page()))
        seen = p.seen()
        check("SCENE SWITCH" in seen and "OFF" in seen and "SCENE TAP" not in seen,
              "mode %d: SCENE SWITCH off: there is no SCENE TAP yet: %s" % (mode, seen))
        check("FS2 HOLD" in seen and "TAP TEMPO" in seen, "mode %d: the second row is FS2 HOLD: %s" % (mode, seen))
        p.finger(*ROW1_RIGHT)
        p.ms(200)
        check(p.value() == 1 << HOLD_SHIFT and "CTRL 1" in p.seen(), "mode %d: FS2 HOLD goes to CTRL 1: %x" % (mode, p.value()))
        p.drag(1, 100)
        check(p.value() == 3 << HOLD_SHIFT, "mode %d: dragging FS2 HOLD goes to CTRL 3: %x" % (mode, p.value()))
        p.drag(1, 0)
        p.finger(*ROW0_RIGHT)
        p.ms(200)
        check(p.value() == 1, "mode %d: SCENE SWITCH switches on: %x" % (mode, p.value()))
        seen = p.seen()
        check("ON" in seen and "SCENE TAP" in seen and "SCENE 3" in seen,
              "mode %d: when switched on SCENE TAP appears, on SCENE 3: %s" % (mode, seen))
        check("FS2 HOLD" in seen and "TAP TEMPO" in seen, "mode %d: and FS2 HOLD moves down to the third row: %s" % (mode, seen))
        p.finger(*ROW1_RIGHT)
        p.ms(200)
        check(p.value() == 1 | 1 << 4, "mode %d: SCENE TAP goes to scene 4: %x" % (mode, p.value()))
        check("SCENE 4" in p.seen() and "ON" in p.seen(), "mode %d: and the screen says SCENE 4" % mode)
        p.finger(*ROW1_LEFT)
        p.ms(200)
        check(p.value() == 1, "mode %d: tapping left goes back to scene 3: %x" % (mode, p.value()))
        p.drag(1, 90)
        check(p.value() == 1 | 1 << 4, "mode %d: dragging row 2 right: scene 4" % mode)
        p.drag(1, 10)
        check(p.value() == 1, "mode %d: dragging left: scene 3" % mode)
        p.finger(*ROW2_RIGHT)
        p.ms(200)
        check(p.value() == 1 | 1 << HOLD_SHIFT and "CTRL 1" in p.seen(), "mode %d: with SCENE SWITCH on, FS2 HOLD is row 3: %x" % (mode, p.value()))
        p.drag(2, 100)
        check(p.value() == 1 | 3 << HOLD_SHIFT, "mode %d: dragging FS2 HOLD goes to CTRL 3: %x" % (mode, p.value()))
        p.drag(1, 90)
        check(p.value() == 1 | 1 << 4 | 3 << HOLD_SHIFT, "mode %d: the three rows coexist: %x" % (mode, p.value()))
        p.finger(*ROW2_LEFT)
        p.ms(200)
        check(p.value() == 1 | 1 << 4 | 2 << HOLD_SHIFT, "mode %d: tapping left: CTRL 2 and the rest unchanged: %x" % (mode, p.value()))
        p.drag(0, 10)
        seen = p.seen()
        check(p.value() == 1 << 4 | 2 << HOLD_SHIFT and "SCENE TAP" not in seen and "CTRL 2" in seen,
              "mode %d: switching SCENE SWITCH off hides SCENE TAP (and keeps the choice): %x %s" % (mode, p.value(), seen))
        p.drag(1, 0)
        p.drag(0, 90)
        check(p.value() == 1 | 1 << 4, "mode %d: switching on again brings SCENE TAP back as it was (scene 4): %x" % (mode, p.value()))
        p.drag(2, 0)
        p.drag(1, 10)
        p.drag(0, 10)
        check(p.value() == 0, "mode %d: everything back to the start: %x" % (mode, p.value()))
        p.finger(*LEFT_ARROW)
        p.ms(300)
        check(p.page() == 0, "mode %d: the < goes back" % mode)
        if mode == LATCH3:
            seen = p.seen()
            check(">" in seen and "LATCH AS" in seen, "LATCH mode has the > too: %s" % seen)

    part("the screen: in EXP mode there is nothing to choose")
    c.wr(OPT_MAGIC, 0x5343, 2)
    c.wr(OPT_VALUE, 1 | 1 << 4, 2)
    p.mode(EXP)
    p.ms(100)
    p.finger(*RIGHT_ARROW)
    p.ms(300)
    seen = p.seen()
    check(p.page() == 1 and "NEEDS A FS MODE" in seen, "page 2 warns: %s" % seen)
    check("FS2 HOLD" in seen and "SCENE TAP" not in seen, "and the bottom row is FS2 HOLD: %s" % seen)
    p.finger(*ROW0_LEFT)
    p.ms(200)
    p.drag(0, 0)
    p.drag(2, 100)
    check(p.value() == 1 | 1 << 4, "tapping the warning and a row that does not exist changes nothing: %x" % p.value())
    p.finger(*ROW1_RIGHT)
    p.ms(200)
    check(p.value() == 1 | 1 << 4 | 1 << HOLD_SHIFT, "FS2 HOLD works in EXP mode: %x" % p.value())
    p.drag(1, 0)
    check(p.value() == 1 | 1 << 4, "and goes back to TAP TEMPO: %x" % p.value())
    p.finger(*LEFT_ARROW)
    p.ms(300)
    p.finger(*nav.BACK)
    p.ms(400)
    check(p.state() == 1, "BACK returns to the home screen: screen %d" % p.state())

    part("the options go to the flash together with the settings")
    c.wr(OPT_MAGIC, 0x5343, 2)
    c.wr(OPT_VALUE, 1 | 1 << 4, 2)
    p.writes.clear()
    c.wr(SAVE, 10, 4)
    for _ in range(12):
        p.run(0x3228)
    written = [w for w in p.writes if w[1] != 886]
    check(written, "the pedal stores the settings: %s" % p.writes)
    if written:
        address, size = written[-1]
        raw = p.flash(address, size)
        offset = OPT_MAGIC - BANK
        check(size >= offset + 4 and raw[offset:offset + 4] == bytes((0x43, 0x53, 0x11, 0x00)),
              "the flash has both words: %s" % raw[offset:offset + 4].hex())


LAYER_FS1, LAYER_FS2 = 0x2000a0bc, 0x2000a0c0         # held FS1 / FS2: CTRL / TAP layer
CTRL_TARGETS, CTRL1_STATE, CTRL23_STATE = 0x20008bda, 0x20008bd8, 0x8009f000
FS2_FUNCTION, TAP, TEMPO = 0x26794, 0x2b0fc, 0x20008bf2   # FS2 on the home screen


def led(p, base):
    """The footswitch LED (base 0: FS1, 3: FS2) as the LED routine left it: "B" steady,
    "B*250" strong blinking with a half period of 250 ms, "B~" active (pulses, steady or blinks, depending on ACTIVE LED),
    "B^" tap tempo light that follows TAP LED (pulses or steady), "GRB" white."""
    c = p.c
    state, times = struct.unpack_from("<I", c.rom, 0x28254)[0], struct.unpack_from("<I", c.rom, 0x28258)[0]
    out = []
    for i, colour in enumerate("GRB"):
        status = c.rd(state + base + i, 1)
        if status:
            out.append(colour + ("*%d" % c.rd(times + 4 * (base + i), 4) if status == 2 else "~" if status == 3 else "^" if status == 4 else ""))
    names = sorted({x[1:] for x in out})
    return "".join(x[0] for x in out) + (names[0] if len(names) == 1 else "")


def leds(p):
    for _ in range(3):
        p.run(0x19638)
    return led(p, 3)


def led_after(p, base):
    """The LED (0: FS1, 3: FS2) after Hotone's LED routine ran on the home screen."""
    for _ in range(3):
        p.run(0x19638)
    return led(p, base)


def hold_layer(p):
    c = p.c
    taps, loaded = [], []
    c.stubs[TAP] = lambda c: taps.append((c.r[0], c.r[1]))
    c.stubs[0x22d68] = lambda c: loaded.append(c.r[0])   # loading a preset
    c.wr(TEMPO, 500, 2)

    def click():
        p.time += 1000
        p.at(p.time)
        p.run(FS2_FUNCTION, 0, p.time)

    def reset(hold):
        p.option(hold=hold)
        c.wr(LAYER_FS1, 0, 4)
        c.wr(CTRL1_STATE, 0, 2)
        c.wr(CTRL23_STATE, 0, 4)
        for n in range(12):
            c.wr(CTRL_TARGETS + 2 * n, 0, 2)
        p.set_blocks(0b110010101)                     # FX1, AMP, CAB, DLY... on as in the demo
        p.switched.clear()
        taps.clear()
        loaded.clear()

    part("FS2 HOLD: the FS2 click in the FS2 layer")
    reset(0)
    c.wr(LAYER_FS2, 1, 4)
    click()
    check(len(taps) == 1 and not loaded and not p.switched, "TAP TEMPO (factory): the click is Hotone's tap tempo: %s" % taps)
    check(taps and taps[0][1] == p.time, "and it receives the same tempo")
    # the targets: CTRL 1 on block 2 (on->off) and on 3 (off->on), CTRL 2 on 2, CTRL 3 on 3 and on 4
    for slot, mask in ((2, 0b011), (3, 0b101), (4, 0b100)):
        c.wr(CTRL_TARGETS + 2 * slot, mask, 2)
    for hold, targets, state in ((1, (2, 3), lambda: c.rd(CTRL1_STATE, 2)),
                                 (2, (2,), lambda: c.rd(CTRL23_STATE, 2)),
                                 (3, (3, 4), lambda: c.rd(CTRL23_STATE + 2, 2))):
        reset(hold)
        for slot, mask in ((2, 0b011), (3, 0b101), (4, 0b100)):
            c.wr(CTRL_TARGETS + 2 * slot, mask, 2)
        c.wr(LAYER_FS2, 1, 4)
        before = {slot: c.rd(ON + slot, 1) for slot in range(9)}
        click()
        name = "CTRL %d" % hold
        check(not taps and not loaded, "%s: the click is neither tap tempo nor a preset change" % name)
        check(sorted(b for b, _, _ in p.switched) == sorted(targets), "%s: touches only its own blocks: %s" % (name, p.switched))
        check(all(c.rd(ON + slot, 1) == (1 - before[slot] if slot in targets else before[slot]) for slot in range(9)),
              "%s: each of its blocks inverts, the rest stays" % name)
        check(state() == 1, "%s: the CTRL state switches on: %d" % (name, state()))
        others = {1: (c.rd(CTRL23_STATE, 2), c.rd(CTRL23_STATE + 2, 2)),
                  2: (c.rd(CTRL1_STATE, 2), c.rd(CTRL23_STATE + 2, 2)),
                  3: (c.rd(CTRL1_STATE, 2), c.rd(CTRL23_STATE, 2))}[hold]
        check(others == (0, 0), "%s: the other two CTRLs do not change: %s" % (name, others))
        click()
        check(state() == 0 and all(c.rd(ON + slot, 1) == before[slot] for slot in range(9)),
              "%s: the second click undoes it" % name)
        check(c.rd(LAYER_FS2, 4) == 1, "%s: stays in the layer" % name)
        c.wr(LAYER_FS2, 0, 4)
        p.switched.clear()
        click()
        check(not p.switched and not taps and state() == 0 and len(loaded) == 1,
              "%s: outside the layer FS2 is the usual one (next preset): %s %s" % (name, loaded, p.switched))
        loaded.clear()

    part("FS2 HOLD: the FS2 LED in the layer")
    p.mode(DUAL)
    c.wr(TEMPO, 500, 2)
    for hold in range(4):
        reset(hold)
        for slot in range(12):
            c.wr(CTRL_TARGETS + 2 * slot, 0, 2)
        c.wr(LAYER_FS2, 0, 4)
        c.wr(0x20006178, 0xff, 2)                     # the idle LED is drawn again (the options
        c.wr(0x2000617a, 0xff, 2)                     # were written directly, without going through the screen)
        check(leds(p) == "GRB", "FS2 HOLD %d, outside the layer: white: %s" % (hold, leds(p)))
        c.wr(LAYER_FS2, 1, 4)
        got = leds(p)
        check(got == ("B*250" if hold == 0 else "B"),
              "FS2 HOLD %d, in the layer: %s" % (hold, got))
        if hold:
            click()
            got = leds(p)
            check(got == "B~", "FS2 HOLD %d, CTRL on: blue pulsing (no strong blink): %s" % (hold, got))
            c.wr(TEMPO, 800, 2)
            got = leds(p)
            check(got == "B~", "FS2 HOLD %d: the pulse reads the tap tempo at once, without redrawing: %s" % (hold, got))
            c.wr(TEMPO, 500, 2)
            click()
            check(leds(p) == "B", "FS2 HOLD %d: CTRL off again: steady blue" % hold)
        else:
            c.wr(TEMPO, 800, 2)
            check(leds(p) == "B*400", "TAP TEMPO: the blink follows the tempo: %s" % leds(p))
            c.wr(TEMPO, 500, 2)
    # changing the option with the layer open redraws the LED
    reset(0)
    c.wr(LAYER_FS2, 1, 4)
    check(leds(p) == "B*250", "TAP TEMPO in the layer: blinks")
    p.option(hold=2)
    check(leds(p) == "B", "switching to CTRL 2 (off) the LED turns steady blue: %s" % leds(p))
    c.wr(CTRL23_STATE, 1, 2)
    check(leds(p) == "B~", "and with CTRL 2 on it pulses (even without a click): %s" % leds(p))
    c.wr(LAYER_FS2, 0, 4)
    c.stubs.pop(TAP), c.stubs.pop(0x22d68)
    p.option()
    p.mode(DUAL)


LED_STATE, LED_ONLEVEL, LED_APPLIED, SYS_MS = 0x20004c78, 0x20004c84, 0x20004c8a, 0x20008ca4
LED_SCAN, PIN_WRITE = 0x19b2c, 0x268d4


def run_scan(p, ms, start=0, level=None):
    """Runs Hotone's LED scan (with the pulse hook already in) once per millisecond and
    returns, per millisecond, what the pedal shows on each channel (1 lit, 0 off, None
    no write yet), according to the writes to the pins. `level` is the level that lights each channel."""
    c = p.c
    shown = [None] * 6
    writes = []

    def pins(c):
        mask, value = c.r[0], c.r[1]
        writes.append((mask, value))
        for ch in range(6):
            if mask >> ch & 1:
                shown[ch] = int(value == c.rd(LED_ONLEVEL + ch, 1))

    c.stubs[PIN_WRITE] = pins
    timeline = []
    for t in range(start, start + ms):
        c.wr(SYS_MS, t, 4)
        p.run(LED_SCAN)
        timeline.append(list(shown))
    c.stubs.pop(PIN_WRITE)
    return timeline, writes


def pulse_engine(p):
    c = p.c
    part("the LED pulse (state 3), PULSE 1: 100% to 20% in the tap time, never goes out")
    saved = c.rd(SYS_MS, 4)
    for on_level in (0, 1):
        for ch in range(6):
            c.wr(LED_ONLEVEL + ch, on_level, 1)
            c.wr(LED_STATE + ch, 0, 1)
            c.wr(LED_APPLIED + ch, 0, 1)
        c.wr(TEMPO, 500, 2)
        for first, name in ((3, "FS2"), (0, "FS1")):
            ch = first + 2
            c.wr(LED_STATE + ch, 3, 1)
            c.wr(LED_APPLIED + ch, 0xff, 1)
            line, writes = run_scan(p, 2000, start=1000)
            on = [1 if row[ch] else 0 for row in line]
            check(None not in [row[ch] for row in line], "%s level %d: the pulse already wrote the pin in the 1st ms" % (name, on_level))
            check(c.rd(LED_APPLIED + ch, 1) == 3, "%s: marked as drawn by the pulse" % name)
            beats = [on[i * 500:(i + 1) * 500] for i in range(4)]
            for n, beat in enumerate(beats):
                head, tail, mean = sum(beat[:50]) / 50, sum(beat[-50:]) / 50, sum(beat) / 500
                check(head >= 0.90, "%s level %d, time %d: starts at ~100%% (the first 50 ms): %.2f" % (name, on_level, n, head))
                check(0.15 <= tail <= 0.34, "%s level %d, time %d: ends at ~20%%: %.2f" % (name, on_level, n, tail))
                check(0.53 <= mean <= 0.68, "%s level %d, time %d: mean over time ~60%%: %.2f" % (name, on_level, n, mean))
            longest = run = 0
            for v in on:
                run = 0 if v else run + 1
                longest = max(longest, run)
            check(longest <= 6, "%s level %d: never goes out (longest off: %d ms)" % (name, on_level, longest))
            # decays over time: each fifth of the time is weaker than the previous one
            fifths = [sum(beats[1][i * 100:(i + 1) * 100]) for i in range(5)]
            check(all(a >= b for a, b in zip(fifths, fifths[1:])) and fifths[0] > fifths[-1] + 20,
                  "%s level %d: the light goes down over time: %s" % (name, on_level, fifths))
            others = [row[x] for row in line for x in range(6) if x != ch and row[x] is not None]
            check(not any(v for v in others if v), "%s: the other channels do not light" % name)
            # the tempo rules: 1000 ms takes twice as long to go down
            c.wr(TEMPO, 1000, 2)
            c.wr(LED_STATE + ch, 0, 1)
            run_scan(p, 3, start=4990)
            c.wr(LED_STATE + ch, 3, 1)
            line, _ = run_scan(p, 2000, start=5000)
            on = [1 if row[ch] else 0 for row in line]
            beat = on[0:1000]
            quarters = [sum(beat[i * 250:(i + 1) * 250]) for i in range(4)]
            check(quarters[0] > quarters[1] > quarters[2] > quarters[3] and quarters[3] >= 45,
                  "%s: with 1000 ms the pulse lasts 1000 ms: %s" % (name, quarters))
            c.wr(TEMPO, 500, 2)
            # leaving state 3: Hotone's scan takes over again
            c.wr(LED_STATE + ch, 0, 1)
            line, writes = run_scan(p, 3, start=9000)
            check(line[-1][ch] == 0, "%s: state 0 turns the pin off (Hotone's scan takes over again): %s" % (name, line[-1][ch]))
            check(c.rd(LED_APPLIED + ch, 1) == 0, "%s: and marks it as off" % name)
            c.wr(LED_STATE + ch, 3, 1)
            run_scan(p, 5, start=9100)
            c.wr(LED_STATE + ch, 1, 1)
            line, _ = run_scan(p, 3, start=9200)
            check(line[-1][ch] == 1 and c.rd(LED_APPLIED + ch, 1) == 1, "%s: state 1 lights steady after the pulse" % name)
            c.wr(LED_STATE + ch, 0, 1)
            run_scan(p, 3, start=9300)
        # the three colours of an LED pulse together, in a single write per change
        for ch in range(6):
            c.wr(LED_STATE + ch, 3 if ch < 2 else 0, 1)
            c.wr(LED_APPLIED + ch, 0xff, 1)
        line, writes = run_scan(p, 500, start=20000)
        both = [row[0] == row[1] for row in line if row[0] is not None and row[1] is not None]
        check(all(both), "FS1 yellow (two colours): both pulse together")
        masks = {m for m, _ in writes if m & 3}
        check(masks <= {3}, "and go in a single write: %s" % sorted(masks))
        # the two LEDs at the same time each follow their own clock
        c.wr(LED_STATE + 5, 3, 1)
        c.wr(LED_APPLIED + 5, 0xff, 1)
        line, _ = run_scan(p, 500, start=21000)
        check(sum(1 for row in line if row[5]) > 200 and sum(1 for row in line if row[0]) > 200, "FS1 and FS2 pulsing together")
        for ch in range(6):
            c.wr(LED_STATE + ch, 0, 1)
        run_scan(p, 3, start=22000)
    for ch in range(6):
        c.wr(LED_ONLEVEL + ch, 0, 1)
    c.wr(SYS_MS, saved, 4)


def led_pages(p):
    c = p.c
    part("pages 3 and 4 of GLOBAL > EXP/FS: the LED colours and the ACTIVE LED")
    p.watch()
    p.option()
    p.mode(DUAL)
    p.finger(*GLOBAL_BUTTON)
    p.ms(300)
    p.finger(*EXP_TAB)
    p.ms(300)
    p.finger(*RIGHT_ARROW)
    p.ms(300)
    check(p.page() == 1 and ">" in p.seen(), "page 2 now has the > (to 3): page %d %s" % (p.page(), p.seen()))
    p.finger(*RIGHT_ARROW)
    p.ms(300)
    check(p.page() == 2, "the > opens page 3: %d" % p.page())
    seen = p.seen()
    check("FS1 LED" in seen and "FS2 LED" in seen and "GLOBAL LED" in seen
          and "RED" in seen and "BLUE" in seen and "WHITE" in seen and "<" in seen and ">" in seen,
          "page 3: FS1 LED red, FS2 LED blue, GLOBAL LED white: %s" % seen)
    check(p.value() == 0, "nothing stored by default: %x" % p.value())

    def fields():
        v = p.value()
        return (v >> 1 & 7, v >> 10 & 7, v >> 13 & 7)

    p.finger(*ROW0_RIGHT)
    p.ms(200)
    check(fields() == (2, 0, 0) and "GREEN" in p.seen(), "FS1 LED: to the right it goes from red to green: %s" % (fields(),))
    check(c.rd(OPT_MAGIC, 2) == 0x5343 and c.rd(SAVE, 4) == 10, "and asks to store the settings")
    p.finger(*ROW1_RIGHT)
    p.ms(200)
    check(fields() == (2, 4, 0) and "YELLOW" in p.seen(), "FS2 LED: from blue to yellow: %s" % (fields(),))
    p.finger(*ROW2_LEFT)
    p.ms(200)
    check(fields() == (2, 4, 6) and "PURPLE" in p.seen(), "GLOBAL LED: to the left from white to purple: %s" % (fields(),))
    for _ in range(8):
        p.finger(*ROW0_RIGHT)
    p.ms(200)
    check(fields()[0] == 7 and "WHITE" in p.seen(), "FS1 LED stops at the last one, white: %s" % (fields(),))
    for _ in range(8):
        p.finger(*ROW0_LEFT)
    p.ms(200)
    check(fields()[0] == 1 and "RED" in p.seen(), "and at the first one, red: %s" % (fields(),))
    p.drag(0, 100)
    check(fields()[0] == 7, "dragging all the way right: white")
    p.drag(1, 0)
    check(fields()[1] == 1 and "RED" in p.seen(), "dragging all the way left: red: %s" % (fields(),))
    p.drag(2, 50)
    check(fields()[2] == 4 and "YELLOW" in p.seen(), "dragging to the middle: yellow: %s" % (fields(),))
    p.drag(1, 33)
    check(fields()[1] == 3 and "BLUE" in p.seen(), "dragging to a third: blue: %s" % (fields(),))
    check(p.value() & ~(7 << 1 | 7 << 10 | 7 << 13) == 0, "the other options do not change: %x" % p.value())
    # the colour of the idle LED (white by default) changes at once, without pressing anything
    p.finger(*LEFT_ARROW)
    p.ms(300)
    p.finger(*LEFT_ARROW)
    p.ms(300)
    check(p.page() == 0, "the < goes back twice: page %d" % p.page())
    p.finger(*RIGHT_ARROW)
    p.ms(200)
    p.finger(*RIGHT_ARROW)
    p.ms(200)
    p.finger(*RIGHT_ARROW)
    p.ms(300)
    check(p.page() == 3, "the > of page 3 opens 4: %d" % p.page())
    seen = p.seen()
    check("ACTIVE LED" in seen and "PULSE 1" in seen and ">" not in seen and "<" in seen,
          "page 4: ACTIVE LED on PULSE 1, no >: %s" % seen)
    p.finger(*RIGHT_ARROW)
    p.ms(200)
    check(p.page() == 3, "and does not go past 4")
    tap_led_menu(p)

    def level():
        return p.value() >> LED_SHIFT & 7

    before = p.value()
    for want, field in (("PULSE 2", 1), ("STATIC", 2), ("BLINK", 3)):
        p.finger(*ROW0_RIGHT)
        p.ms(200)
        check(level() == field and want in p.seen(), "tapping right: %s (field %d)" % (want, level()))
    check(c.rd(OPT_MAGIC, 2) == 0x5343 and c.rd(SAVE, 4) == 10, "and asks to store the settings")
    p.finger(*ROW0_RIGHT)
    p.ms(200)
    check(level() == 3 and "BLINK" in p.seen(), "BLINK is the end of the scale: field %d" % level())
    p.finger(*ROW0_LEFT)
    p.ms(200)
    check(level() == 2 and "STATIC" in p.seen(), "tapping left goes back to STATIC: field %d" % level())
    p.drag(0, 0)
    check(level() == 0 and "PULSE 1" in p.seen(), "dragging all the way left: PULSE 1: field %d" % level())
    p.finger(*ROW0_LEFT)
    p.ms(200)
    check(level() == 0, "and does not go past PULSE 1")
    p.drag(0, 100)
    check(level() == 3 and "BLINK" in p.seen(), "dragging all the way right: BLINK")
    p.drag(0, 50)
    check(level() == 2 and "STATIC" in p.seen(), "dragging to the middle: STATIC: field %d" % level())
    p.drag(0, 33)
    check(level() == 1 and "PULSE 2" in p.seen(), "dragging to a third: PULSE 2: field %d" % level())
    p.drag(0, 0)
    check(p.value() == before, "the rest of the options did not change: %x" % p.value())
    # a value left by an earlier test build (bit 9) counts as PULSE 1
    kept = p.value()
    c.wr(OPT_VALUE, kept | 4 << LED_SHIFT, 2)
    check("PULSE 1" in p.seen(), "old out-of-range value: PULSE 1")
    c.wr(OPT_VALUE, kept, 2)
    p.finger(*LEFT_ARROW)
    p.ms(300)
    check(p.page() == 2 and "FS1 LED" in p.seen(), "the < of page 4 goes back to 3: %d" % p.page())
    p.finger(*LEFT_ARROW)
    p.ms(300)
    p.finger(*LEFT_ARROW)
    p.ms(300)
    check(p.page() == 0, "and back to 1")
    p.finger(*nav.BACK)
    p.ms(400)
    check(p.state() == 1, "BACK returns to the home screen")
    check((led_after(p, 0), led_after(p, 3)) == ("GR", "GR"),
          "and the idle LEDs are already on the GLOBAL LED the screen left (yellow): %s" % ((led_after(p, 0), led_after(p, 3)),))
    p.option(switch=1, tap=1, hold=3, led=2, fs1=3, fs2=4, idle=5)
    check(p.value() == 1 | 1 << 4 | 3 << HOLD_SHIFT | 2 << LED_SHIFT | 4 << 1 | 5 << 10 | 6 << 13,
          "all the options coexist in the same value: %x" % p.value())
    p.option()


TAP_WORD = 0x20008956                                 # TAP LED: 0x5400 + mode


def tap_led_menu(p):
    """Row 2 of page 4. Called with page 4 open; leaves TAP LED as it found it."""
    c = p.c
    options = p.value()
    c.wr(TAP_WORD, 0, 2)
    seen = p.seen()
    check("TAP LED" in seen and "BLINK" in seen, "page 4 also has TAP LED, BLINK by default: %s" % seen)
    c.wr(SAVE, 0, 4)
    p.finger(*ROW1_RIGHT)
    p.ms(200)
    check(c.rd(TAP_WORD, 2) == 0, "BLINK is the end of the scale, nothing stored: %x" % c.rd(TAP_WORD, 2))
    for want, mode in (("STATIC", 2), ("PULSE 2", 1), ("PULSE 1", 0)):
        c.wr(SAVE, 0, 4)
        p.finger(*ROW1_LEFT)
        p.ms(200)
        check(c.rd(TAP_WORD, 2) == 0x5400 | mode and want in p.seen(), "TAP LED to the left: %s: %x" % (want, c.rd(TAP_WORD, 2)))
    p.finger(*ROW1_LEFT)
    p.ms(200)
    check(c.rd(TAP_WORD, 2) == 0x5400, "and does not go past PULSE 1")
    for want, mode in (("PULSE 2", 1), ("STATIC", 2), ("BLINK", 3)):
        p.finger(*ROW1_RIGHT)
        p.ms(200)
        check(c.rd(TAP_WORD, 2) == 0x5400 | mode and want in p.seen(), "TAP LED to the right: %s" % want)
    for percent, mode in ((0, 0), (33, 1), (50, 2), (100, 3), (0, 0)):
        p.drag(1, percent)
        check(c.rd(TAP_WORD, 2) == 0x5400 | mode, "TAP LED dragged to %d%%: mode %d: %x" % (percent, mode, c.rd(TAP_WORD, 2)))
    c.wr(SAVE, 0, 4)
    p.drag(1, 50)
    check(c.rd(SAVE, 4) == 10, "a change asks to store the settings")
    check(p.value() == options, "TAP LED does not touch the other options: %x %x" % (p.value(), options))
    for garbage in (0xffff, 0x1234, 0x5404, 0x5502):
        c.wr(TAP_WORD, garbage, 2)
        seen = p.seen()
        check("BLINK" in seen and "STATIC" not in seen, "anything else in the word (%x) reads as BLINK: %s" % (garbage, seen))
    c.wr(TAP_WORD, 0, 2)


def tap_led_light(p):
    c = p.c
    part("TAP LED on the FS2 LED while it shows the tap tempo")
    saved = c.rd(SYS_MS, 4)
    redraw = lambda: (c.wr(0x20006178, 0xff, 2), c.wr(0x2000617a, 0xff, 2), c.wr(0x2001362c, 0, 4))
    for ch in range(6):
        c.wr(LED_ONLEVEL + ch, 0, 1)
    p.mode(DUAL)
    c.wr(TEMPO, 500, 2)
    ch = 5                                                # FS2 blue
    for word, name in ((0x5400, "PULSE 1"), (0x5401, "PULSE 2"), (0x5402, "STATIC"), (0x5403, "BLINK"), (0, "factory")):
        for active in (0, 3):                             # ACTIVE LED must not matter
            p.option(hold=0, led=active)
            c.wr(TAP_WORD, word, 2)
            c.wr(LAYER_FS2, 0, 4)
            redraw()
            check(leds(p) == "GRB", "%s: outside the layer the LED is idle white: %s" % (name, leds(p)))
            run_scan(p, 3, start=500)
            c.wr(LAYER_FS2, 1, 4)
            got = leds(p)
            blink = name in ("BLINK", "factory")
            check(got == ("B*250" if blink else "B^"), "%s, ACTIVE LED %d: the LED routine sets %s" % (name, active, got))
            line, _ = run_scan(p, 1000, start=1000)
            on = [1 if row[ch] else 0 for row in line]
            check(not any(row[3] or row[4] for row in line), "%s: green and red of FS2 stay off" % name)
            first = on[:500]
            tail, mean = sum(first[-25:]) / 25, sum(first) / 500
            if name in ("PULSE 1", "PULSE 2"):
                low = 0.2 if name == "PULSE 1" else 0.4
                check(sum(first[:25]) / 25 >= 0.95, "%s: starts at 100%%" % name)
                check(low - 0.05 <= tail <= low + 0.16, "%s: ends near %.0f%%: %.2f" % (name, low * 100, tail))
                check(abs(mean - (1 + low) / 2) <= 0.04, "%s: mean %.2f" % (name, mean))
                check(sum(on[500:525]) >= 24, "%s: the next beat starts at 100%% again" % name)
            elif name == "STATIC":
                check(all(on), "STATIC: lit all the time: %.3f" % (sum(on) / 1000))
            else:
                check(250 <= sum(on) <= 750 and any(not any(on[i:i + 200]) for i in range(800))
                      and any(all(on[i:i + 200]) for i in range(800)), "%s: Hotone's hard blink: %d ms lit" % (name, sum(on)))
            # a new tempo: the LED follows it
            c.wr(TEMPO, 800, 2)
            got = leds(p)
            check(got == ("B*400" if blink else "B^"), "%s at 800 ms: %s" % (name, got))
            if name in ("PULSE 1", "PULSE 2"):
                line, _ = run_scan(p, 800, start=3300)
                on = [1 if row[ch] else 0 for row in line]
                check(sum(on[:40]) >= 37 and sum(on[:200]) > sum(on[-200:]) + 40,
                      "%s: a new tap starts a new beat, as long as the new tempo: %d %d" % (name, sum(on[:200]), sum(on[-200:])))
            c.wr(TEMPO, 500, 2)
            # leaving the layer: Hotone's scan takes the LED back
            c.wr(LAYER_FS2, 0, 4)
            check(leds(p) == "GRB", "%s: back to idle white: %s" % (name, leds(p)))
            line, _ = run_scan(p, 50, start=6000)
            check(all(row[3] == 1 and row[4] == 1 and row[5] == 1 for row in line[5:]), "%s: and stays lit steady" % name)
    # a CTRL on FS2 HOLD keeps following ACTIVE LED, whatever TAP LED says
    for word in (0x5400, 0x5402, 0x5403):
        p.option(hold=1, led=0)
        c.wr(TAP_WORD, word, 2)
        c.wr(CTRL1_STATE, 1, 2)
        c.wr(LAYER_FS2, 1, 4)
        redraw()
        got = leds(p)
        check(got == "B~", "CTRL 1 on with TAP LED %x: ACTIVE LED rules: %s" % (word, got))
        c.wr(CTRL1_STATE, 0, 2)
        check(leds(p) == "B", "CTRL 1 off: steady: %s" % leds(p))
        c.wr(LAYER_FS2, 0, 4)
        redraw()
        leds(p)
    c.wr(TAP_WORD, 0, 2)
    p.option()
    c.wr(SYS_MS, saved, 4)


def pulse_levels(p):
    c = p.c
    part("ACTIVE LED on the LED: PULSE 1 (20%), PULSE 2 (40%), STATIC, BLINK")
    saved = c.rd(SYS_MS, 4)
    ch = 5
    for level in range(4):
        p.option(led=level)
        for x in range(6):
            c.wr(LED_ONLEVEL + x, 0, 1)
            c.wr(LED_STATE + x, 0, 1)
            c.wr(LED_APPLIED + x, 0, 1)
        c.wr(TEMPO, 500, 2)
        c.wr(LED_STATE + ch, 3, 1)
        c.wr(LED_APPLIED + ch, 0xff, 1)
        line, _ = run_scan(p, 1000, start=1000)
        on = [1 if row[ch] else 0 for row in line]
        beat = on[:500]
        name = ("PULSE 1", "PULSE 2", "STATIC", "BLINK")[level]
        if level < 2:
            low = (0.2, 0.4)[level]
            tail, mean = sum(beat[-25:]) / 25, sum(beat) / 500
            check(sum(beat[:25]) / 25 >= 0.95, "%s: starts at 100%%" % name)
            check(low - 0.05 <= tail <= low + 0.16, "%s: ends near %.0f%%: %.2f" % (name, low * 100, tail))
            check(abs(mean - (1 + low) / 2) <= 0.04, "%s: mean over time ~%.0f%%: %.2f" % (name, (1 + low) * 50, mean))
            longest = run = 0
            for v in on:
                run = 0 if v else run + 1
                longest = max(longest, run)
            check(longest <= 6, "%s: never goes out (longest off %d ms)" % (name, longest))
            second = on[500:1000]
            check(all(abs(sum(second[i:i + 100]) - sum(beat[i:i + 100])) <= 8 for i in range(0, 500, 100)),
                  "%s: the second period repeats the first" % name)
        elif level == 2:
            check(all(on), "STATIC: lit all the time, no pulsing or blinking")
            check(sum(1 for row in line if row[ch] is None) == 0, "STATIC: the pin was written already in the first ms")
        else:
            check(all(beat[:245]) and not any(beat[255:495]), "BLINK: lit half the time and off the other half")
            check(abs(sum(beat) / 500 - 0.5) < 0.03, "BLINK: mean 50%%: %.2f" % (sum(beat) / 500))
            check(all(on[500:745]) and not any(on[755:995]), "BLINK: repeats in the next period")
            c.wr(TEMPO, 800, 2)
            c.wr(LED_STATE + ch, 0, 1)
            run_scan(p, 3, start=4990)
            c.wr(LED_STATE + ch, 3, 1)
            line, _ = run_scan(p, 1600, start=5000)
            on = [1 if row[ch] else 0 for row in line]
            check(all(on[:395]) and not any(on[405:795]), "BLINK follows the tap tempo (800 ms)")
        c.wr(LED_STATE + ch, 0, 1)
        run_scan(p, 3, start=9000)
    # STATIC and changing the value while the LED is active: the LED changes at once, without pressing anything
    for level, what in ((2, "steady"), (0, "pulsing")):
        p.option(led=level)
        c.wr(LED_STATE + ch, 3, 1)
        c.wr(LED_APPLIED + ch, 0xff, 1)
        line, _ = run_scan(p, 500, start=12000)
        check((all(1 if row[ch] else 0 for row in line)) == (level == 2), "ACTIVE LED %d with the LED active: %s" % (level, what))
        c.wr(LED_STATE + ch, 0, 1)
        run_scan(p, 3, start=13000)
    p.option()
    c.wr(SYS_MS, saved, 4)


def led_colours(p):
    c = p.c
    part("the LED colours: GLOBAL LED (idle), FS1 LED and FS2 LED (in the hold layers)")
    c.wr(TEMPO, 500, 2)
    for ch in range(6):
        c.wr(LED_ONLEVEL + ch, 0, 1)
    fs = lambda: (led_after(p, 0), led_after(p, 3))
    redraw = lambda: (c.wr(0x20006178, 0xff, 2), c.wr(0x2000617a, 0xff, 2))
    c.wr(LAYER_FS1, 0, 4)
    c.wr(LAYER_FS2, 0, 4)
    c.wr(CTRL1_STATE, 0, 2)
    c.wr(CTRL23_STATE, 0, 4)
    p.option()
    redraw()
    check(fs() == ("GRB", "GRB"), "by default both idle LEDs are white: %s" % (fs(),))
    for idle, want in ((5, "RB"), (0, "R"), (1, "G"), (2, "B"), (3, "GR"), (4, "GB"), (6, "GRB")):
        p.option(idle=idle)
        redraw()
        check(fs() == (want, want), "GLOBAL LED %d: both idle LEDs on %s: %s" % (idle, want, fs()))
    p.option(idle=5)
    redraw()
    c.wr(LAYER_FS1, 1, 4)
    check(led_after(p, 0) == "R" and led_after(p, 3) == "RB", "holding FS1: only FS1 changes colour; FS2 stays on the GLOBAL LED: %s" % (fs(),))
    c.wr(LAYER_FS1, 0, 4)
    redraw()

    names = {0: "R", 1: "G", 2: "B", 3: "GR", 4: "GB", 5: "RB", 6: "GRB"}
    for colour in range(7):
        p.option(fs1=colour)
        c.wr(LAYER_FS1, 1, 4)
        c.wr(CTRL1_STATE, 0, 2)
        got = led_after(p, 0)
        check(got == names[colour], "FS1 LED %d, in the layer, CTRL off: steady %s: %s" % (colour, names[colour], got))
        c.wr(CTRL1_STATE, 1, 2)
        got = led_after(p, 0)
        check(got == names[colour] + "~", "FS1 LED %d, CTRL on: %s pulsing: %s" % (colour, names[colour], got))
        c.wr(CTRL1_STATE, 0, 2)
        c.wr(LAYER_FS1, 0, 4)
        redraw()
    p.option(fs1=1)
    c.wr(LAYER_FS1, 1, 4)
    check(led_after(p, 0) == "G", "FS1 LED green in the layer")
    p.option(fs1=4)
    check(led_after(p, 0) == "GB", "changing the colour with the layer open redraws: %s" % led_after(p, 0))
    c.wr(LAYER_FS1, 0, 4)
    redraw()

    for hold in range(4):
        for colour in range(7):
            p.option(hold=hold, fs2=colour)
            c.wr(LAYER_FS2, 1, 4)
            c.wr(CTRL23_STATE, 0, 4)
            c.wr(CTRL1_STATE, 0, 2)
            got = led_after(p, 3)
            want = names[colour] + ("*250" if hold == 0 else "")
            check(got == want, "FS2 HOLD %d, FS2 LED %d: %s: %s" % (hold, colour, want, got))
            if hold:
                c.wr({1: CTRL1_STATE, 2: CTRL23_STATE, 3: CTRL23_STATE + 2}[hold], 1, 2)
                got = led_after(p, 3)
                check(got == names[colour] + "~", "FS2 HOLD %d, CTRL on, FS2 LED %d: pulsing %s: %s" % (hold, colour, names[colour], got))
            c.wr(LAYER_FS2, 0, 4)
            c.wr(CTRL1_STATE, 0, 2)
            c.wr(CTRL23_STATE, 0, 4)
            redraw()
    p.option(hold=0, fs2=2)
    c.wr(LAYER_FS2, 1, 4)
    check(led_after(p, 3) == "B*250", "FS2 LED blue, TAP TEMPO: strong blink in time")
    p.option(hold=0, fs2=1)
    check(led_after(p, 3) == "G*250", "changing the colour in the layer redraws: %s" % led_after(p, 3))
    c.wr(LAYER_FS2, 0, 4)
    redraw()
    p.option()


def plain(p):
    for address in (0x4744, 0x2b35e, 0x20174):
        p.c.stubs.pop(address, None)
    part("preset without scenes: everything as it was")
    for mode, key in ((DUAL, 2), (DUAL, 3), (SINGLE, 2), (LATCH3, 2), (LATCH4, 3)):
        p.mode(mode)
        p.option(switch=1, tap=1)
        keys = p.stock_keys
        p.ext(key)
        check(p.stock_keys > keys, "mode %d, FS%d without scenes: follows Hotone" % (mode, key + 1))
    p.mode(DUAL)
    keys = p.stock_keys
    p.click(0)
    check(p.stock_keys > keys and p.current() == 0, "FS1 without scenes: follows Hotone")


def behaviour(p):
    c = p.c
    part("SCENE SWITCH in DUAL FS: FS1 to FS4 go straight to scenes 1 to 4")
    p.scenes(4)
    check(p.record()["present"] == 0b1111 and p.current() == 0, "four scenes, on BASE")
    p.mode(DUAL)
    p.option(switch=1)
    keys = p.stock_keys
    for key, scene in ((3, 3), (2, 2), (1, 1), (0, 0), (2, 2), (0, 0), (3, 3), (1, 1)):
        if key < 2:
            p.click(key)
        else:
            p.ext(key)
        check(p.current() == scene, "FS%d goes to scene %d: %d" % (key + 1, scene + 1, p.current()))
    check(p.stock_keys == keys, "and the old footswitch function is not called")
    p.tap(2)
    p.click(0)
    check(p.current() == 0, "FS1 goes straight to scene 1 (without passing through the others)")
    p.click(0)
    check(p.current() == 0, "and on scene 1 it stays on scene 1")
    p.key(2, 4)
    p.key(2, 2)
    check(p.current() == 0 and p.stock_keys == keys, "only FS3's 'pressed' counts")
    p.hold(1)
    check(c.rd(BANK, 2) == 1, "holding FS2 still goes to the next preset: %d" % c.rd(BANK, 2))
    p.run(0x22d68, 0, 1, PRESET)
    p.scenes(4)

    part("SCENE SWITCH in SINGLE FS and in LATCH: FS1 and FS2 and the external pedal")
    for mode, key in ((SINGLE, 2), (LATCH3, 2), (LATCH4, 3)):
        for tap, scene in ((0, 2), (1, 3)):
            p.mode(mode)
            p.option(switch=1, tap=tap)
            p.tap(0)
            keys = p.stock_keys
            p.ext(key)
            check(p.current() == scene, "mode %d, SCENE TAP %d: the pedal goes to scene %d: %d"
                  % (mode, tap, scene + 1, p.current()))
            p.click(0)
            check(p.current() == 0, "mode %d: FS1 goes straight to scene 1: %d" % (mode, p.current()))
            p.ext(key)
            p.click(1)
            check(p.current() == 1, "mode %d: FS2 goes straight to scene 2: %d" % (mode, p.current()))
            p.ext(key)
            p.ext(key)
            check(p.current() == scene, "mode %d: pressing the pedal again stays on scene %d" % (mode, scene + 1))
            check(p.stock_keys == keys, "mode %d: the old function is not called" % mode)
        p.tap(0)

    part("LEDs with SCENE SWITCH: FS1 = BASE, FS2 = scene 2, the active one pulses; scenes 3 and 4: both stay steady")
    p.scenes(4)
    p.mode(DUAL)
    p.option(switch=1)
    colours = ["GB", "GR", "R", "RB"]                 # cyan, yellow, red, purple (the factory colours)
    fs_led = lambda: (led_after(p, 0), led_after(p, 3))
    for scene in range(4):
        p.tap(scene)
        got = fs_led()
        want = (colours[0] + ("~" if scene == 0 else ""), colours[1] + ("~" if scene == 1 else ""))
        check(got == want, "scene %d: FS1 and FS2 show %s: %s" % (scene + 1, want, got))
    p.option(switch=1, idle=5, fs1=1, fs2=2)
    p.tap(0)
    check(fs_led() == ("GB~", "GR"), "the colours of GLOBAL LED, FS1 LED and FS2 LED do not touch the scene LEDs: %s" % (fs_led(),))
    p.option(switch=1)
    p.tap(0)
    p.option(switch=0)
    got = fs_led()
    check(got == (colours[0], colours[0]), "SCENE SWITCH off: both LEDs in the scene colour, steady (as it was): %s" % (got,))
    p.tap(2)
    check(fs_led() == (colours[2], colours[2]), "and on scene 3, both steady: %s" % (fs_led(),))
    p.option(switch=1)
    p.tap(1)
    p.mode(EXP)
    check(fs_led() == (colours[1], colours[1]), "EXP mode has no SCENE SWITCH: both LEDs steady in the colour of scene 2: %s" % (fs_led(),))
    p.mode(DUAL)
    p.tap(0)
    # colours chosen by the user count, and changing scene swaps the pulse without restarting the rest
    p.run(0x22d68, 0, 1, PRESET)
    p.scenes(3)
    p.tap(2)
    check(fs_led() == (colours[0], colours[1]), "three scenes, scene 3: FS1 and FS2 stay on the colours of scenes 1 and 2, steady: %s" % (fs_led(),))
    p.tap(0)
    p.scenes(4)

    part("SCENE SWITCH off: as it was")
    for mode, key in ((SINGLE, 2), (DUAL, 2), (DUAL, 3), (LATCH3, 2), (LATCH4, 3)):
        p.mode(mode)
        p.option(switch=0, tap=1)
        p.tap(2)
        keys = p.stock_keys
        p.ext(key)
        check(p.current() == 2 and p.stock_keys > keys,
              "mode %d, FS%d: follows Hotone and the scene does not change" % (mode, key + 1))
        p.click(0)
        check(p.current() == 1, "mode %d: FS1 only goes back one scene (from 3 to 2): %d" % (mode, p.current()))
        p.click(1)
        p.click(1)
        check(p.current() == 3, "mode %d: FS2 only advances one scene at a time: %d" % (mode, p.current()))
        p.tap(0)

    part("EXP mode: SCENE SWITCH does not apply")
    p.mode(EXP)
    p.option(switch=1, tap=1)
    p.tap(2)
    keys = p.stock_keys
    p.ext(2)
    check(p.current() == 2 and p.stock_keys > keys, "FS3 follows Hotone")
    p.click(0)
    check(p.current() == 1, "FS1 only goes back one scene (from 3 to 2): %d" % p.current())
    p.tap(0)

    part("a scene that does not exist")
    p.run(0x22d68, 0, 1, PRESET)                      # the preset back, without scenes
    p.scenes(3)                                       # only BASE, 2 and 3
    check(p.record()["present"] == 0b0111, "three scenes: %s" % (p.record(),))
    p.mode(DUAL)
    p.option(switch=1)
    keys = p.stock_keys
    p.ext(3)
    check(p.current() == 0 and p.stock_keys == keys, "FS4 without scene 4: does nothing (and does not call the old function)")
    p.ext(2)
    check(p.current() == 2, "FS3 goes to scene 3")
    p.mode(SINGLE)
    p.option(switch=1, tap=1)
    p.ext(2)
    check(p.current() == 2 and p.stock_keys == keys, "SCENE TAP on scene 4, which does not exist: stays where it is")
    p.click(1)
    check(p.current() == 1, "and FS2 still goes to scene 2")

    part("outside the home screen")
    p.mode(SINGLE)
    p.option(switch=1, tap=0)
    p.tap(0)
    c.wr(STATE, 5, 4)                                 # another screen (drums)
    keys = p.stock_keys
    p.ext(2)
    check(p.current() == 0 and p.stock_keys > keys, "on another screen the pedal follows Hotone")
    c.wr(STATE, 1, 4)
    p.ext(2)
    check(p.current() == 2, "and on the home screen it changes scene again")


def main():
    p = Pedals(pedal.NEW)
    p.c.wr(BANK, 0, 2)
    p.symbol = lambda name: pedal.S[name] & ~1
    screens(p)
    led_pages(p)
    plain(p)
    hold_layer(p)
    led_colours(p)
    pulse_engine(p)
    pulse_levels(p)
    tap_led_light(p)
    behaviour(p)
    print("%d checks, %d failures" % (checks, len(fails)))
    for what in fails:
        print("  -", what)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
