/* HSM STUDIO for the Hotone Ampero Mini: C routines (Thumb-2, run from SDRAM).
 *
 *   - LATCH mode in GLOBAL > EXP/FS (latching amp footswitch on the EXP/FS jack);
 *   - EXP/FS page 2: SCENE SWITCH (footswitches go straight to scenes 1 to 4) and,
 *     with SINGLE FS or LATCH, SCENE TAP; both only matter in presets that have
 *     scenes (the footswitch code is in scenes.c);
 *   - global tap tempo (GLOBAL > Display, page 2);
 *   - global EQ screens on GLOBAL > I/O, pages 2 to 4;
 *   - EXP/FS page 2, FS2 HOLD: what FS2 does in the layer that holding it opens
 *     (TAP TEMPO, CTRL 1, CTRL 2 or CTRL 3), and its LED;
 *   - CTRL on FS1: LED fixed red when off, flashing red at the tap tempo when on;
 *   - "HSM" screen theme (the picture and colour data come from theme.py).
 *
 * The hooks that call these functions are in hsm.s and are installed by
 * build.py. After changing either file run:  python3 assemble.py
 *
 * Every address below belongs to the official V2.2 firmware that build.py
 * checks by SHA-256. They are not valid for any other file.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

/* -------------------------------------------------------------- firmware --- */

#define FW(type, address) ((type)((address) | 1u))

#define wm_item        FW(void *(*)(void *, int), 0x000322c0)
#define button_text    FW(void (*)(void *, const char *), 0x00004744)
#define label_text     FW(void (*)(void *, const char *), 0x0002b35e)
#define bar_range      FW(void (*)(void *, int, int), 0x000200c4)
#define bar_value      FW(void (*)(void *, int), 0x00020280)
#define bar_text       FW(void (*)(void *, const char *), 0x00020174)
#define bar_text_color FW(void (*)(void *, int, u32), 0x00020222)
#define user_color     FW(u32 (*)(int), 0x00028f68)
#define load_string    FW(const char *(*)(int), 0x0001bcdc)
#define set_led        FW(void (*)(int, int, int), 0x00028204)   /* colours, state, ms */
#define window_show    FW(void (*)(void *), 0x000331b6)
#define window_hide    FW(void (*)(void *), 0x00032848)
#define invalidate     FW(void (*)(void *), 0x0003298c)

#define fs_get         FW(void (*)(int, u16 *), 0x00013dc4)      /* footswitch function */
#define fs_set         FW(void (*)(int, int), 0x00027cbc)
#define jack_set       FW(void (*)(int), 0x00027838)             /* EXP/FS jack mode */

#define eq_on_get      FW(u16 (*)(void), 0x00013b80)
#define eq_on_set      FW(void (*)(int), 0x0002775c)             /* stores and sends to audio */
#define eq_get         FW(u16 (*)(int), 0x00013e74)
#define eq_set         FW(void (*)(int, int), 0x00027d88)        /* stores and sends to audio */
#define eq_min         FW(u16 (*)(int), 0x00014f94)
#define eq_max         FW(u16 (*)(int), 0x00014eac)
#define eq_default     FW(u16 (*)(int), 0x000141b0)

#define SCREEN         ((volatile u8 *)0x20005c70)               /* GLOBAL screen state */
#define SCR_MAIN       SCREEN[2]                                 /* tab: 0 I/O, 2 EXP/FS, 3 Display */
#define SCR_PAGE       SCREEN[3]
#define SCR_REDRAW     SCREEN[5]
#define WINDOW         (*(void *volatile *)0x20005ca0)
#define JACK_MODE      (*(volatile u16 *)0x20008928)             /* 0 EXP, 1, 2, 3 LATCH/FS3, 4 LATCH/FS4 */
#define SYS_TIME       (*(volatile u32 *)0x20008ca4)             /* ms since power on */
#define SAVE_SOON      (*(volatile u32 *)0x200061a0)             /* 10 = save global settings */
#define TEMPO_NOW      (*(volatile u16 *)0x20008bf2)             /* tap tempo in use, ms */
#define CTRL_ON        (*(volatile u16 *)0x20008bd8)             /* 1 = CTRL (FS1) is on */
#define FS1_DRAWN      (*(volatile u16 *)0x20006170)             /* LED routine: what FS1 shows */
/* Global tap tempo is kept in a part of the global settings that a factory reset
 * clears and the Mini does not use (the ranking table of a game it lacks). */
#define TAP_MAGIC      (*(volatile u16 *)0x2000894c)
#define TAP_STORED     (*(volatile u16 *)0x2000894e)

/* SCENE SWITCH and SCENE TAP: two more words in that same area. A factory reset
 * clears them: switch off, tap on scene 3. */
#define OPT_MAGIC_AT   (*(volatile u16 *)0x20008952)
#define OPT_VALUE_AT   (*(volatile u16 *)0x20008954)
#define OPT_MAGIC      0x5343u
#define OPT_SWITCH     1u                                        /* bit 0: SCENE SWITCH on */
#define OPT_TAP_SHIFT  4u                                        /* bit 4: SCENE TAP, 0 scene 3, 1 scene 4 */
#define OPT_HOLD_SHIFT 5u                                        /* bits 5-6: FS2 HOLD, 0 TAP TEMPO, 1 to 3 CTRL 1 to 3 */
#define OPT_LED_SHIFT  7u                                        /* bits 7-8: ACTIVE LED, see led_level() */
#define OPT_FS1_SHIFT  1u                                        /* bits 1-3, 10-12, 13-15: the colours of the */
#define OPT_FS2_SHIFT  10u                                       /* FS1 LED, the FS2 LED and the GLOBAL LED, */
#define OPT_IDLE_SHIFT 13u                                       /* see led_colour() */
/* TAP LED: one more word of that area, with its own tag in the high byte, so that
 * anything else there (never saved, factory reset) reads as BLINK. Bits 0-1: the
 * same four choices as ACTIVE LED. */
#define TAPLED_AT      (*(volatile u16 *)0x20008956)
#define TAPLED_TAG     0x5400u
#define JACK_DUAL      2

#define MAGIC          0x5447u
#define TAP_MIN        240u
#define TAP_MAX        1500u

#define JACK_AMP_FS3   3
#define JACK_AMP_FS4   4
#define FS_TAP_FS3     0x0b                                      /* index of FS3's TAP function */
#define FS_TAP_FS4     0x0d
#define FS_FUN_LAST    22

#define AMP_GAP_MS     80u                                       /* contact bounce */
#define AMP_BOOT_MS    3000u                                     /* ignore the switch at boot */

#define EQ_LAST_PAGE   3                                         /* I/O pages 1..3 are the EQ */

/* ---------------------------------------------------------------- screen --- */

static void arrows(const char *left, const char *right)
{
    button_text(wm_item(WINDOW, 0x80c), left);
    button_text(wm_item(WINDOW, 0x80d), right);
}

static void row(int n, const char *label, int top, int value, const char *text)
{
    void *item = wm_item(WINDOW, 0x811 + n);
    label_text(item, label);
    item = wm_item(WINDOW, 0x814 + n);
    bar_range(item, 0, top);
    bar_value(item, value);
    bar_text(item, text);
    bar_text_color(item, 0, user_color(1));
}

static char *put(char *p, const char *s)
{
    while (*s)
        *p++ = *s++;
    *p = 0;
    return p;
}

static char *number(char *p, u32 value)
{
    char digits[10];
    int n = 0;
    do {
        digits[n++] = (char)('0' + value % 10);
        value /= 10;
    } while (value);
    while (n)
        *p++ = digits[--n];
    *p = 0;
    return p;
}

/* ------------------------------------------------------------- global EQ --- */
/* The V2.2 firmware has the global EQ but no screen for it on the Mini.
 * Stored values are value + 100. Parameters in the firmware's order:
 * 0 low freq, 1 low gain, 2 mid freq, 3 mid Q, 4 mid gain,
 * 5 high freq, 6 high gain, 7 volume. */

static const char *const eq_name[8] = {
    "LOW FREQ", "LOW GAIN", "MID FREQ", "MID Q", "MID GAIN",
    "HIGH FREQ", "HIGH GAIN", "EQ VOLUME",
};

static int eq_is_freq(int p)
{
    return p == 0 || p == 2 || p == 5;
}

/* parameter shown on row n of a page; -1 = the on/off switch */
static int eq_param(int page, int n)
{
    return (page - 1) * 3 + n - 1;
}

static int eq_value(int p)
{
    int v = eq_get(p);
    if (v < eq_min(p) || v > eq_max(p))
        v = eq_default(p);
    return v;
}

static void eq_format(int p, int raw, char *out)
{
    int k = raw - 100;
    if (eq_is_freq(p)) {
        u32 hz = k <= 1000 ? (u32)k : 1000u + (u32)(k - 1000) * 100u;
        if (hz < 1000) {
            put(number(out, hz), " Hz");
        } else {
            char *e = put(number(out, hz / 1000), ".");
            put(number(e, hz % 1000 / 100), " kHz");
        }
    } else if (p == 3) {
        u32 q = (u32)(k + 1);                 /* tenths */
        number(put(number(out, q / 10), "."), q % 10);
    } else if (p == 7) {
        number(out, (u32)k);
    } else {
        int db = k - 12;
        char *e = out;
        if (db > 0)
            e = put(e, "+");
        if (db < 0) {
            e = put(e, "-");
            db = -db;
        }
        put(number(e, (u32)db), " dB");
    }
}

static int eq_step(int p, int raw, int up)
{
    if (!eq_is_freq(p))
        return up ? raw + 1 : raw - 1;
    {
        int k = raw - 100;
        int base = up ? k : k - 1;
        int s = base < 200 ? 5 : base < 1000 ? 25 : base < 1040 ? 1 : 5;
        k = up ? (k / s + 1) * s : (base / s) * s;
        return k + 100;
    }
}

static void eq_apply(int p, int v)
{
    int low = eq_min(p), high = eq_max(p);
    if (v < low)
        v = low;
    if (v > high)
        v = high;
    if (v != eq_get(p)) {
        eq_set(p, v);
        SCR_REDRAW = 1;
    }
}

static void eq_enable(int on)
{
    int p;
    if (on)                                   /* never switch on with an invalid value */
        for (p = 0; p < 8; p++) {
            int v = eq_get(p);
            if (v < eq_min(p) || v > eq_max(p))
                eq_set(p, eq_default(p));
        }
    if (eq_on_get() != on) {
        eq_on_set(on);
        SCR_REDRAW = 1;
    }
}

static void draw_eq(int page)
{
    int n;
    arrows("<", page < EQ_LAST_PAGE ? ">" : " ");
    for (n = 0; n < 3; n++) {
        int p = eq_param(page, n);
        if (p < 0) {
            int on = eq_on_get() != 0;
            row(n, "GLOBAL EQ", 1, on, on ? "ON" : "OFF");
        } else {
            char text[16];
            int v = eq_value(p), low = eq_min(p);
            eq_format(p, v, text);
            row(n, eq_name[p], eq_max(p) - low, v - low, text);
        }
    }
}

/* ------------------------------------------------------------ LATCH mode --- */

static int amp_function_of(int fs4)
{
    u16 value = 0;
    fs_get(fs4 ? FS_TAP_FS4 : FS_TAP_FS3, &value);
    return value <= FS_FUN_LAST ? value : 0;
}

static void amp_function_set(int fs4, int value)
{
    if (value < 0)
        value = 0;
    if (value > FS_FUN_LAST)
        value = FS_FUN_LAST;
    if (value != amp_function_of(fs4))
        fs_set(fs4 ? FS_TAP_FS4 : FS_TAP_FS3, value);
}

static void jack_change(int mode)
{
    if (mode != JACK_MODE)
        jack_set(mode);
}

/* position on the MODE row: 0 EXP, 1 Single FS, 2 Dual FS, 3 LATCH */
static void jack_choose(int position)
{
    int now = JACK_MODE;
    if (position == 3)
        jack_change(now >= JACK_AMP_FS3 ? now : JACK_AMP_FS3);
    else
        jack_change(position);
}

static void draw_amp(int mode)
{
    int fs4 = mode == JACK_AMP_FS4;
    int function = amp_function_of(fs4);
    arrows("", ">");
    row(0, load_string(0x39), 3, 3, "LATCH");
    row(1, "LATCH AS", 1, fs4, fs4 ? "FS4" : "FS3");
    row(2, load_string(fs4 ? 0x37 : 0x33), FS_FUN_LAST, function, load_string(0xa8 + function));
}

/* Called by the external switch scan while the jack is in LATCH mode. A latching
 * switch gives "pressed" when the contact closes and "released" when it opens:
 * both count as one click. Returns the event to send, or 0 to ignore. */
static u32 amp_last;

u32 amp_event(u32 event, u32 mode)
{
    u32 id = event >> 4, state = event & 15u, now;
    if (id != 2 || (state != 1 && state != 4 && state != 5))
        return 0;                             /* only the tip of the plug */
    now = SYS_TIME;
    if (now < AMP_BOOT_MS || now - amp_last < AMP_GAP_MS)
        return 0;
    amp_last = now;
    return ((mode == JACK_AMP_FS4 ? 3u : 2u) << 4) | 1u;
}

/* ------------------------------------------------- scene pedals (EXP/FS) --- */
/* Page 2 of GLOBAL > EXP/FS.
 * SCENE SWITCH (off by default): in a preset with scenes, FS1 and FS2 go straight
 * to scenes 1 and 2. In DUAL FS, FS3 and FS4 go to scenes 3 and 4. In SINGLE FS and
 * LATCH there is one external switch and SCENE TAP says whether it goes to scene 3
 * or to scene 4. The footswitch code is in scenes.c; presets without scenes, and
 * the switch being off, leave everything as it was.
 * FS2 HOLD (any jack mode): what FS2 does in the layer that holding it opens, in
 * presets without scenes: TAP TEMPO (Hotone's) or CTRL 1, 2 or 3. */

static const char *const tap_name[2] = {"SCENE 3", "SCENE 4"};
static const char *const hold_name[4] = {"TAP TEMPO", "CTRL 1", "CTRL 2", "CTRL 3"};
static const char *const led_name[4] = {"PULSE 1", "PULSE 2", "STATIC", "BLINK"};

static u32 options(void)
{
    return OPT_MAGIC_AT == OPT_MAGIC ? OPT_VALUE_AT : 0;
}

static void options_set(u32 value)
{
    if (value == options())
        return;
    OPT_VALUE_AT = (u16)value;
    OPT_MAGIC_AT = OPT_MAGIC;
    SAVE_SOON = 10;
    SCR_REDRAW = 1;
}

static u32 tap_scene(void)                    /* 0: scene 3, 1: scene 4 */
{
    return options() >> OPT_TAP_SHIFT & 1u;
}

/* FS2 HOLD: what a click on FS2 does in the layer that holding FS2 opens
 * (0 TAP TEMPO, as on the Hotone, 1 to 3 toggle CTRL 1 to 3) */
static u32 fs2_hold(void)
{
    return options() >> OPT_HOLD_SHIFT & 3u;
}

/* ACTIVE LED: what the LED of an active function (a scene, a CTRL that is on) does:
 * 0 PULSE 1 (the light falls from 100% to 20% in each beat of the tap tempo),
 * 1 PULSE 2 (to 40%), 2 STATIC (stays on, no pulse), 3 BLINK (on and off, half a
 * beat each). The factory value is 0. The tap tempo light has its own choice, TAP
 * LED. Bits 7 and 8; a value an earlier test build left in bit 9 counts as PULSE 1. */
#define LED_LEVELS     4u
#define LED_BLINK      3u

static u32 led_level(void)
{
    u32 field = options() >> OPT_LED_SHIFT & 7u;

    return field < LED_LEVELS ? field : 0u;
}

static void led_level_set(int level)
{
    if (level < 0)
        level = 0;
    if (level > (int)LED_LEVELS - 1)
        level = (int)LED_LEVELS - 1;
    options_set((options() & ~(7u << OPT_LED_SHIFT)) | (u32)level << OPT_LED_SHIFT);
}

/* TAP LED: what the FS2 LED does while it shows the tap tempo. Same four choices;
 * the factory value is BLINK, the flash of the Hotone. */
static u32 tap_led(void)
{
    u32 word = TAPLED_AT;

    return (word & 0xfffcu) == TAPLED_TAG ? word & 3u : LED_BLINK;
}

/* The colours of the LEDs (GLOBAL > EXP/FS page 3): FS1 LED and FS2 LED are what
 * those LEDs show in the layer that holding FS1 or FS2 opens (in presets without
 * scenes), GLOBAL LED what both show when nothing is held. Three bits each: 0 is the
 * factory colour (red, blue, white), 1 to 7 are the colours of the list plus one. */
#define LED_FS1        0u
#define LED_FS2        1u
#define LED_GLOBAL     2u
#define COLOURS_LED    7u

static const char *const led_colour_name[COLOURS_LED] =
    {"RED", "GREEN", "BLUE", "YELLOW", "CYAN", "PURPLE", "WHITE"};

static u32 led_colour(u32 which)              /* index in the list above */
{
    static const u8 shift[3] = {OPT_FS1_SHIFT, OPT_FS2_SHIFT, OPT_IDLE_SHIFT};
    static const u8 factory[3] = {0, 2, 6};
    u32 field = options() >> shift[which] & 7u;

    return field ? field - 1u : factory[which];
}

u32 led_bits(u32 which)                       /* channels G 1, R 2, B 4 of the colour */
{
    static const u8 bits[COLOURS_LED] = {0x02, 0x01, 0x04, 0x03, 0x05, 0x06, 0x07};

    return bits[led_colour(which)];
}

/* Makes the LED routine draw the LEDs again on its next pass */
static void led_redraw(void)
{
    *(volatile u16 *)0x20006178 = 0xff;       /* what the routine remembers of FS1 and FS2 */
    *(volatile u16 *)0x2000617a = 0xff;
    *(volatile u16 *)0x20006170 = 0;          /* and what the CTRL layers drew */
    *(volatile u32 *)0x2001362c = 0;
}

static void tap_led_set(int level)
{
    if (level < 0)
        level = 0;
    if (level > (int)LED_LEVELS - 1)
        level = (int)LED_LEVELS - 1;
    if ((u32)level == tap_led())
        return;
    TAPLED_AT = (u16)(TAPLED_TAG | (u32)level);
    SAVE_SOON = 10;
    SCR_REDRAW = 1;
    led_redraw();
}

static void led_colour_set(u32 which, int colour)
{
    static const u8 shift[3] = {OPT_FS1_SHIFT, OPT_FS2_SHIFT, OPT_IDLE_SHIFT};

    if (colour < 0)
        colour = 0;
    if (colour > (int)COLOURS_LED - 1)
        colour = (int)COLOURS_LED - 1;
    options_set((options() & ~(7u << shift[which])) | ((u32)colour + 1u) << shift[which]);
    led_redraw();
}

/* 1 when SCENE SWITCH is on and the jack has footswitches (SINGLE FS, DUAL FS, LATCH) */
int scene_switch_on(void)
{
    return JACK_MODE != 0 && (options() & OPT_SWITCH) != 0;
}

/* The scene (0 to 3) that FS3 (key 2) or FS4 (key 3) goes to */
u32 scene_external_scene(u32 key)
{
    return JACK_MODE == JACK_DUAL ? key : 2u + tap_scene();
}

/* SCENE TAP only matters with an external switch that is the only one (SINGLE FS
 * and LATCH), and it shows up when SCENE SWITCH is turned on. The FS2 HOLD row is
 * the last one of the page. */
static int has_scene_tap(u32 mode)
{
    return mode != 0 && mode != JACK_DUAL && (options() & OPT_SWITCH) != 0;
}

static int hold_row(u32 mode)
{
    return has_scene_tap(mode) ? 2 : 1;
}

/* Tap on the side of row n (up: right), or a drag on it (percent 0 to 100) */
static void pedal_move(int n, int up, int percent)
{
    u32 mode = JACK_MODE;
    int on = percent < 0 ? up : percent > 50;

    if (n == hold_row(mode)) {
        int hold = (int)fs2_hold();
        if (percent < 0)
            hold += up ? 1 : -1;
        else
            hold = percent < 17 ? 0 : percent < 50 ? 1 : percent < 83 ? 2 : 3;
        if (hold < 0)
            hold = 0;
        if (hold > 3)
            hold = 3;
        options_set((options() & ~(3u << OPT_HOLD_SHIFT)) | (u32)hold << OPT_HOLD_SHIFT);
    } else if (!mode) {
        return;
    } else if (n == 0) {
        options_set(on ? options() | OPT_SWITCH : options() & ~OPT_SWITCH);
    } else if (n == 1) {
        options_set((options() & ~(1u << OPT_TAP_SHIFT)) | (u32)on << OPT_TAP_SHIFT);
    }
}

/* Rows 1 to 2 below `count` are shown, the others go away (page 1 shows all three) */
static void pedal_rows(int count)
{
    for (int n = 1; n < 3; n++)
        for (int base = 0x811; base <= 0x814; base += 3) {
            void *item = wm_item(WINDOW, base + n);
            if (item) {
                if (n < count)
                    window_show(item);
                else
                    window_hide(item);
            }
        }
    if (count < 3)
        invalidate(WINDOW);                   /* the screen paints over what was there */
}

static void draw_pedals(void)
{
    u32 mode = JACK_MODE;
    int on = (options() & OPT_SWITCH) != 0, last = hold_row(mode);

    arrows("<", ">");
    pedal_rows(last + 1);
    row(0, "SCENE SWITCH", 1, on, !mode ? "NEEDS A FS MODE" : on ? "ON" : "OFF");
    if (has_scene_tap(mode))
        row(1, "SCENE TAP", 1, (int)tap_scene(), tap_name[tap_scene()]);
    row(last, "FS2 HOLD", 3, (int)fs2_hold(), hold_name[fs2_hold()]);
}

/* Page 3: the colours of the LEDs. Page 4: ACTIVE LED and TAP LED. */
static void led_pages_move(int page, int n, int up, int percent)
{
    int step = up ? 1 : -1;

    if (page == 2 && n >= 0 && n < 3)
        led_colour_set((u32)n, percent < 0 ? (int)led_colour((u32)n) + step
                                           : (percent * ((int)COLOURS_LED - 1) + 50) / 100);
    else if (page == 3 && n == 0)
        led_level_set(percent < 0 ? (int)led_level() + step : (percent * ((int)LED_LEVELS - 1) + 50) / 100);
    else if (page == 3 && n == 1)
        tap_led_set(percent < 0 ? (int)tap_led() + step : (percent * ((int)LED_LEVELS - 1) + 50) / 100);
}

static void draw_led_pages(int page)
{
    arrows("<", page == 2 ? ">" : " ");
    if (page == 2) {
        static const char *const label[3] = {"FS1 LED", "FS2 LED", "GLOBAL LED"};

        pedal_rows(3);
        for (u32 n = 0; n < 3; n++)
            row((int)n, label[n], (int)COLOURS_LED - 1, (int)led_colour(n), led_colour_name[led_colour(n)]);
    } else {
        pedal_rows(2);
        row(0, "ACTIVE LED", (int)LED_LEVELS - 1, (int)led_level(), led_name[led_level()]);
        row(1, "TAP LED", (int)LED_LEVELS - 1, (int)tap_led(), led_name[tap_led()]);
    }
}

/* Drawing of the EXP/FS tab. Returns 0 when the stock code draws the page. */
int ui_draw_exp(void)
{
    u32 mode = JACK_MODE;

    if (SCR_PAGE >= 2) {
        draw_led_pages(SCR_PAGE);
        return 1;
    }
    if (SCR_PAGE) {
        draw_pedals();
        return 1;
    }
    pedal_rows(3);
    if (mode >= JACK_AMP_FS3) {
        draw_amp((int)mode);
        return 1;
    }
    return 0;
}

/* ------------------------------------------------------ global tap tempo --- */

static int tap_ok(u32 ms)
{
    return ms >= TAP_MIN && ms <= TAP_MAX;
}

static int tap_is_global(void)
{
    return TAP_MAGIC == MAGIC && tap_ok(TAP_STORED);
}

static void tap_set_mode(int global)
{
    if (global == tap_is_global())
        return;
    if (global) {
        u32 now = TEMPO_NOW;
        TAP_STORED = (u16)(tap_ok(now) ? now : 500u);
        TAP_MAGIC = MAGIC;
    } else {
        TAP_MAGIC = 0;
    }
    SAVE_SOON = 10;
    SCR_REDRAW = 1;
}

/* Every request to change the tap tempo passes through here. `caller` is the
 * return address of who asked. Returns the time to apply, or 0 to change nothing. */
u32 tap_filter(u32 value, u32 caller)
{
    if (!tap_is_global())
        return value;
    switch (caller & ~1u) {
    case 0x00006f18:                          /* first tap: the stock code sets 500 ms */
    case 0x0001f0dc:
    case 0x0002b19a:
        return 0;
    case 0x00022e46:                          /* tempo coming from the loaded preset */
    case 0x00020f66:                          /* or from a preset received over USB */
    case 0x00007968:
    case 0x00023656:
    case 0x000288ac:
        return TAP_STORED;
    default:                                  /* tap, screen or MIDI: new global tempo */
        if (tap_ok(value) && value != TAP_STORED) {
            TAP_STORED = (u16)value;
            SAVE_SOON = 10;
        }
        return value;
    }
}

/* End of Display page 2: adds the TAP TEMPO row */
void ui_display_tail(void *bar, const char *text)
{
    int global = tap_is_global();
    bar_text(bar, text);                      /* the replaced original call */
    row(1, "TAP TEMPO", 1, global, global ? "GLOBAL" : "PRESET");
}

/* --------------------------------------------------------- screen entries --- */

/* Drawing of the I/O tab. Returns 0 on page 1 (the stock code draws it). */
int ui_draw_io(void)
{
    int page = SCR_PAGE;
    if (page == 0)
        return 0;
    draw_eq(page > EQ_LAST_PAGE ? EQ_LAST_PAGE : page);
    return 1;
}

/* Tap on the left (dir 1) or right (dir 2) of a row. 1 = handled. */
int ui_tap(int n, int dir)
{
    int tab = SCR_MAIN, page = SCR_PAGE, up = dir == 2;

    if (tab == 0 && page >= 1) {
        if (n >= 0 && n <= 2 && page <= EQ_LAST_PAGE) {
            int p = eq_param(page, n);
            if (p < 0)
                eq_enable(up);
            else
                eq_apply(p, eq_step(p, eq_value(p), up));
        }
        return 1;
    }
    if (tab == 3 && page == 1 && n == 1) {
        tap_set_mode(up);
        return 1;
    }
    if (tab == 2 && page == 1) {
        pedal_move(n, up, -1);
        return 1;
    }
    if (tab == 2 && page >= 2) {
        led_pages_move(page, n, up, -1);
        return 1;
    }
    if (tab == 2 && page == 0) {
        int mode = JACK_MODE;
        if (n == 0) {
            int position = mode > 3 ? 3 : mode;
            if (up && position < 3)
                position++;
            else if (!up && position > 0)
                position--;
            jack_choose(position);
            return 1;
        }
        if (mode < JACK_AMP_FS3)
            return 0;
        if (n == 1)
            jack_change(up ? JACK_AMP_FS4 : JACK_AMP_FS3);
        else if (n == 2)
            amp_function_set(mode == JACK_AMP_FS4,
                             amp_function_of(mode == JACK_AMP_FS4) + (up ? 1 : -1));
        return 1;
    }
    return 0;
}

/* Drag on a bar. info[3] = finger position, 0 to 100. 1 = handled. */
int ui_drag(u32 message, const int *info, u32 unused, u32 tab)
{
    int page = SCR_PAGE, n, percent, move;
    u32 k = message - 0x400u;
    (void)unused;

    move = k < 12 && (k & 2);                 /* 0x402/3, 0x406/7, 0x40a/b */
    if (tab == 0 && page >= 1) {
        if (!move || page > EQ_LAST_PAGE)
            return 1;
    } else if (tab == 2 && page >= 1) {
        if (move) {
            percent = info[3];
            percent = percent < 0 ? 0 : percent > 100 ? 100 : percent;
            if (page == 1)
                pedal_move((int)(k >> 2), 0, percent);
            else
                led_pages_move(page, (int)(k >> 2), 0, percent);
        }
        return 1;
    } else if (!((tab == 3 && page == 1) || (tab == 2 && page == 0)) || !move) {
        return 0;
    }
    n = (int)(k >> 2);
    percent = info[3];
    if (percent < 0)
        percent = 0;
    if (percent > 100)
        percent = 100;

    if (tab == 0) {
        int p = eq_param(page, n);
        if (p < 0) {
            eq_enable(percent > 50);
        } else {
            int low = eq_min(p);
            eq_apply(p, low + ((eq_max(p) - low) * percent + 50) / 100);
        }
        return 1;
    }
    if (tab == 3) {
        if (n != 1)
            return 0;
        tap_set_mode(percent > 50);
        return 1;
    }
    if (n == 0) {
        jack_choose(percent < 17 ? 0 : percent < 50 ? 1 : percent < 83 ? 2 : 3);
        return 1;
    }
    if (JACK_MODE < JACK_AMP_FS3)
        return 0;
    if (n == 1)
        jack_change(percent > 50 ? JACK_AMP_FS4 : JACK_AMP_FS3);
    else
        amp_function_set(JACK_MODE == JACK_AMP_FS4, (FS_FUN_LAST * percent + 50) / 100);
    return 1;
}

/* ------------------------------------------------------------- LED pulse ---- */

/* LED state 3 = "active": what the LED does is ACTIVE LED: PULSE 1 and 2 take the
 * light from 100% down to 20% or 40% once per beat of the tap tempo and back to
 * 100%, STATIC stays on, BLINK is on and off. The LEDs are only on or off (a shift
 * register), so the light is made by switching them very fast: the scan routine
 * runs once per millisecond and this runs just before it, with a sigma-delta count
 * that decides on or off. State 4 is the same thing for the tap tempo light and
 * follows TAP LED (its BLINK is the stock flash, state 2). The stock scan ignores
 * states 3 and 4. */
#define LED_PULSE      3
#define LED_TAP        4
#define LED_STATE      ((volatile u8 *)0x20004c78)          /* what each of the 6 channels shows */
#define LED_ONLEVEL    ((volatile u8 *)0x20004c84)          /* pin level that lights it */
#define LED_APPLIED    ((volatile u8 *)0x20004c8a)          /* what the scan drew last */
#define SYS_MS         (*(volatile u32 *)0x20008ca4)        /* milliseconds since power on */
#define led_pins       FW(void (*)(u32, u32, u32), 0x000268d4)  /* channel mask, level, 1 */
#define PULSE_FULL     256u

static struct pulse {
    u32 phase, count;                  /* ms into the beat; the sigma-delta remainder */
    u8 live, level;                    /* running; 0/1 what the pins show now, 2 unknown */
} pulse[2];                            /* FS1 (channels 0 to 2) and FS2 (3 to 5) */
static u32 pulse_ms;

/* Called by the timer interrupt right before the stock LED scan */
void pulse_scan(void)
{
    u32 now = SYS_MS, elapsed = now - pulse_ms, beat = TEMPO_NOW;

    pulse_ms = now;
    if (beat < 100u)
        beat = 100u;
    for (u32 g = 0; g < 2u; g++) {
        struct pulse *p = &pulse[g];
        u32 mask = 0, high = 0, fresh = 0, tap = 0;

        for (u32 i = 3u * g; i < 3u * g + 3u; i++) {
            u8 state = LED_STATE[i];

            if (state != LED_PULSE && state != LED_TAP)
                continue;
            mask |= 1u << i;
            if (state == LED_TAP)
                tap = 1;
            if (LED_ONLEVEL[i])
                high |= 1u << i;
            if (LED_APPLIED[i] != state) {       /* the stock scan draws it again */
                LED_APPLIED[i] = state;          /* when the state changes */
                fresh = 1;
            }
        }
        if (!mask) {
            p->live = 0;
            continue;
        }
        if (!p->live || fresh) {
            p->live = 1;
            p->phase = 0;
            p->count = 0;
            p->level = 2;
        } else {
            p->phase += elapsed;
            if (p->phase >= beat)
                p->phase %= beat;
        }
        u32 level = tap ? tap_led() : led_level();
        u32 low = level ? PULSE_FULL * 2u / 5u : PULSE_FULL / 5u;   /* 40%, 20% */

        if (level == LED_BLINK)                /* on half a beat, off the other half */
            p->count += p->phase * 2u < beat ? PULSE_FULL : 0u;
        else if (level == 2u)                  /* STATIC: always on */
            p->count += PULSE_FULL;
        else
            p->count += PULSE_FULL - p->phase * (PULSE_FULL - low) / beat;
        u32 lit = p->count >= PULSE_FULL;
        if (lit)
            p->count -= PULSE_FULL;
        if (lit == p->level)
            continue;
        p->level = (u8)lit;
        if (high)
            led_pins(high, lit, 1);
        if (mask & ~high)
            led_pins(mask & ~high, !lit, 1);
    }
}

/* ------------------------------------------------------------- CTRL LED ---- */

#define FS1_ALL    0x07
#define LED_OFF    0
#define LED_ON     1
#define LED_FLASH  2
#define DRAWN_OFF  0x4000u                    /* FS1_DRAWN: CTRL off is showing */
#define DRAWN_ON   0x8000u                    /* on is showing */

/* Draws the FS1 LED while it is in the CTRL layer: fixed in the colour of FS1 LED
 * (red) when CTRL is off, pulsing (in the tap tempo) when on. Replaces the stock
 * block that does this and, like it, only redraws when something changes. */
void fs1_draw(void)
{
    u32 key = (CTRL_ON ? DRAWN_ON : DRAWN_OFF) | led_colour(LED_FS1);

    if (FS1_DRAWN == key)
        return;
    FS1_DRAWN = (u16)key;
    set_led(FS1_ALL, LED_OFF, 0);
    set_led((int)led_bits(LED_FS1), CTRL_ON ? LED_PULSE : LED_ON, 0);
}

/* ------------------------------------------------------------- FS2 HOLD --- */

#define FS2_ALL    0x38
#define FS2_CACHE  (*(volatile u32 *)0x2001362c)  /* LED routine: tempo last drawn, 0 after a change */
#define ctrl1_get  FW(void (*)(u16 *), 0x00013b04)                /* on/off state of each CTRL */
#define ctrl2_get  FW(void (*)(u16 *), 0x00013a08)
#define ctrl3_get  FW(void (*)(u16 *), 0x00013a18)
#define FS_CTRL1   0x0000d1e3                     /* what FS3 TAP does when set to CTRL 1, 2, 3 */
#define FS_CTRL2   0x0000d241
#define FS_CTRL3   0x0000d29f
#define FS_TAP     0x0002b0fd                     /* what a click on FS2 did in that layer */

/* The routine that a click on FS2 runs in the layer opened by holding FS2 (the
 * stock code goes to the tap tempo): returns its address, in a Thumb call. */
u32 fs2_layer_target(void)
{
    static const u32 target[4] = {FS_TAP, FS_CTRL1, FS_CTRL2, FS_CTRL3};

    return target[fs2_hold()];
}

static int ctrl_is_on(u32 hold)               /* hold: 1 to 3 */
{
    u16 value = 0;

    if (hold == 1)
        ctrl1_get(&value);
    else if (hold == 2)
        ctrl2_get(&value);
    else
        ctrl3_get(&value);
    return value != 0;
}

/* Draws the FS2 LED while it is in that layer, in the colour of FS2 LED (blue):
 * for TAP TEMPO what TAP LED says (factory BLINK: Hotone's hard flash once per
 * beat); for a CTRL fixed when it is off and pulsing when it is on. Replaces the stock block, and like it redraws only
 * when something changes (for the tap tempo, the tempo too). */
void fs2_draw(void)
{
    u32 hold = fs2_hold(), tempo = TEMPO_NOW, colour = led_colour(LED_FS2) << 16;
    u32 key = (hold == 0 ? tempo | DRAWN_ON : ctrl_is_on(hold) ? DRAWN_ON : DRAWN_OFF) | colour;
    int bits = (int)led_bits(LED_FS2) << 3;

    if (FS2_CACHE == key)
        return;
    FS2_CACHE = key;
    set_led(FS2_ALL, LED_OFF, 0);
    if (hold != 0) {
        set_led(bits, (key & 0xffffu) == DRAWN_ON ? LED_PULSE : LED_ON, 0);
    } else if (tap_led() == LED_BLINK) {
        set_led(bits, LED_FLASH, (int)(tempo / 2u));
    } else {
        set_led(bits, LED_TAP, 0);
        for (u32 i = 3; i < 6; i++)           /* a new tempo starts a new beat */
            if (bits & 1 << i)
                LED_APPLIED[i] = 0;
    }
}

/* The two places where the stock routine lights both LEDs white when nothing is
 * held (it asks for 0x07 for FS1 and 0x38 for FS2): the colour is GLOBAL LED. */
void led_idle(u32 mask, u32 state, u32 ms)
{
    set_led((int)(led_bits(LED_GLOBAL) << (mask == FS2_ALL ? 3 : 0)), (int)state, (int)ms);
}

/* ------------------------------------------------------------ HSM theme ---- */

#define SKIN           (*(volatile u16 *)0x200089b4)          /* screen theme, 0 to 7 */
#define SKIN_HSM       7u
/* "The HSM theme has already been switched on once" mark, in the same unused
 * area as the global tap tempo. A factory reset clears it. */
#define SKIN_MARK_AT   0x6a                                   /* from the settings base */
#define SKIN_AT        0xce
#define SKIN_MARK      0x4d48u
#define DCCMVAC        (*(volatile u32 *)0xe000ef68)          /* clean a cache line */

struct picture { u8 *data; u32 pixels; };

struct group {                   /* dark-background pictures sharing the same swaps */
    u32 color_bytes;             /* 2: emWin 16 bit RLE; 3: uncompressed */
    u32 count;
    const struct picture *list;
    u32 pairs;                   /* {from, to} swaps, sorted by "from" */
    const u32 *to_hsm, *to_stock;
};

struct theme { u32 groups; struct group group[]; };

const struct theme *volatile theme_data;                      /* filled by build.py */
static u32 pictures_hsm;                                      /* 1: pictures are navy */

const char theme_hsm_name[] = "HSM";

/* Colours the firmware writes straight into its code instead of the theme. */
u32 theme_color(u32 which)
{
    static const u32 stock[] = {0x0e0e0e, 0x212426, 0x0e0e0d, 0x000000};
    static const u32 hsm[] = {0x221711, 0x35251d, 0x221711, 0x221711};

    return SKIN == SKIN_HSM ? hsm[which] : stock[which];
}

/* Theme range check when the settings are loaded (the stock one stopped at 6):
 * the first time this firmware runs, it switches the HSM theme on. */
void theme_check(u8 *settings)
{
    volatile u16 *mark = (volatile u16 *)(settings + SKIN_MARK_AT);
    volatile u16 *skin = (volatile u16 *)(settings + SKIN_AT);

    if (*mark != SKIN_MARK) {
        *mark = SKIN_MARK;
        *skin = SKIN_HSM;
    } else if (*skin > SKIN_HSM) {
        *skin = 0;
    }
}

static u32 translate(const u32 *pairs, u32 count, u32 color)
{
    u32 low = 0, high = count;

    while (low < high) {
        u32 middle = (low + high) / 2;
        if (pairs[2 * middle] < color)
            low = middle + 1;
        else if (pairs[2 * middle] > color)
            high = middle;
        else
            return pairs[2 * middle + 1];
    }
    return color;
}

static u8 *repaint_color(u8 *p, const struct group *g, const u32 *pairs)
{
    u32 color = p[0] | (u32)p[1] << 8;

    if (g->color_bytes == 3)
        color |= (u32)p[2] << 16;
    color = translate(pairs, g->pairs, color);
    p[0] = (u8)color;
    p[1] = (u8)(color >> 8);
    if (g->color_bytes == 3)
        p[2] = (u8)(color >> 16);
    return p + g->color_bytes;
}

/* Changes the picture colours in memory. build.py chooses the swaps so that
 * going back restores the original bytes exactly. */
static void repaint(const struct group *g, const u32 *pairs)
{
    for (u32 i = 0; i < g->count; i++) {
        u8 *p = g->list[i].data;
        u32 left = g->list[i].pixels;

        while (left) {
            u32 pixels = 1, colors = 1;
            if (g->color_bytes == 2) {          /* n equal, or 0 and m different */
                pixels = *p++;
                if (!pixels) {
                    pixels = *p++;
                    colors = pixels;
                }
                if (!pixels || pixels > left)
                    break;
            }
            left -= pixels;
            while (colors--)
                p = repaint_color(p, g, pairs);
        }
        for (u32 line = (u32)g->list[i].data & ~31u; line < (u32)p; line += 32)
            DCCMVAC = line;
    }
    __asm__ volatile("dsb");
}

/* Called every time the firmware applies the theme (at boot and on change). */
void theme_images(void)
{
    const struct theme *t = theme_data;
    u32 hsm = SKIN == SKIN_HSM;

    if (!t || hsm == pictures_hsm)
        return;
    pictures_hsm = hsm;
    for (u32 i = 0; i < t->groups; i++)
        repaint(&t->group[i], hsm ? t->group[i].to_hsm : t->group[i].to_stock);
}

/* ------------------------------------ lower fields of the home screen ------ */

/* In the HSM theme the preset slider row of the home screen is drawn like the
 * top buttons: dark gold, rounded corners, 3 pixel yellow border and white text.
 * The three quick access parameters have no box of their own: only their value
 * bar has a background and a border. Other themes are left as they were. */

#define gui_color       FW(void (*)(u32), 0x000115e2)
#define gui_pen         FW(void (*)(int), 0x0001183c)
#define fill_round      FW(void (*)(int, int, int, int, int), 0x0001015c)
#define outline_round   FW(void (*)(int, int, int, int, int), 0x0000ff9c)
#define edge_round      FW(void (*)(int, int, int, int, int), 0x0000e9e4)   /* the buttons' */
#define draw_line       FW(void (*)(int, int, int, int), 0x0000fe4c)
#define bar_skin_props  FW(void (*)(u32 *, int), 0x0002015c)

#define HOME_RECTS      ((const u16 (*)[4])0x8000044c)    /* home screen frames */

/* Theme colours, by index in the table (theme.py). */
#define C_NAVY          0
#define C_FILL          5                  /* inside of the top buttons */
#define C_EDGE          7                  /* border of the top buttons */
#define C_FRAME         20                 /* thin frames */
extern u32 scene_lit;                      /* lit or filled parts: scenes.c */

struct draw { void *window; int command, item, reserved, x0, y0, x1, y1; };

static void field(int x0, int y0, int x1, int y1, u32 fill, u32 edge)
{
    gui_pen(1);
    gui_color(fill);
    fill_round(x0, y0, x1, y1, 3);
    gui_color(edge);
    edge_round(x0 + 1, y0 + 1, x1 - 1, y1 - 1, 3);
    edge_round(x0 + 2, y0 + 2, x1 - 2, y1 - 2, 3);
    edge_round(x0, y0, x1, y1, 3);
}

/* Home screen paint (in place of the stock one). Returns 0 outside the HSM
 * theme so that the stock code runs. */
int theme_home_paint(void)
{
    if (SKIN != SKIN_HSM)
        return 0;
    u32 fill = user_color(C_FILL), edge = user_color(C_EDGE);

    gui_pen(1);
    gui_color(user_color(C_FRAME));                /* upper frames: as before */
    outline_round(20, 86, 320, 150, 3);
    outline_round(326, 86, 780, 150, 3);
    outline_round(HOME_RECTS[0][0], HOME_RECTS[0][1], HOME_RECTS[0][2], HOME_RECTS[0][3], 3);
    field(118, 308, 539, 359, fill, edge);         /* preset slider row; "+ SCENE" beside it */
    gui_pen(2);
    gui_color(user_color(C_FRAME));
    draw_line(170, 98, 170, 138);
    draw_line(496, 98, 496, 138);
    draw_line(628, 98, 628, 138);
    return 1;
}

/* Moving part of the preset slider: a little smaller, to keep the border
 * visible. Returns 0 when the stock drawing should run. */
int theme_slider_thumb(const struct draw *d)
{
    if (SKIN != SKIN_HSM || d->command != 0x13)
        return 0;
    gui_color(scene_lit);
    fill_round(d->x0 + 4, d->y0 + 4, d->x1 - 4, d->y1 - 4, 3);
    return 1;
}

/* Value bars (in place of PROGBAR_SetSkinFlexProps in ChangeSkin): in the HSM
 * theme the filled part is not bright yellow, so the white text can be read.
 * props = 4 colours of the filled part, 4 of the empty one, frame and text. */
void theme_bar_props(u32 *props, int index)
{
    if (SKIN == SKIN_HSM) {
        for (int i = 0; i < 4; i++) {
            props[i] = scene_lit;
            props[4 + i] = user_color(C_NAVY);
        }
        props[8] = user_color(C_EDGE);
    }
    bar_skin_props(props, index);
}
