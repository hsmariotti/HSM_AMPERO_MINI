/* HSM STUDIO for the Hotone Ampero Mini: C routines (Thumb-2, run from SDRAM).
 *
 *   - AMP mode in GLOBAL > EXP/FS (latching amp footswitch on the EXP/FS jack);
 *   - global tap tempo (GLOBAL > Display, page 2);
 *   - global EQ screens on GLOBAL > I/O, pages 2 to 4;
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
#define JACK_MODE      (*(volatile u16 *)0x20008928)             /* 0 EXP, 1, 2, 3 AMP/FS3, 4 AMP/FS4 */
#define SYS_TIME       (*(volatile u32 *)0x20008ca4)             /* ms since power on */
#define SAVE_SOON      (*(volatile u32 *)0x200061a0)             /* 10 = save global settings */
#define TEMPO_NOW      (*(volatile u16 *)0x20008bf2)             /* tap tempo in use, ms */
#define CTRL_ON        (*(volatile u16 *)0x20008bd8)             /* 1 = CTRL (FS1) is on */
#define FS1_DRAWN      (*(volatile u16 *)0x20006170)             /* LED routine: what FS1 shows */
/* Global tap tempo is kept in a part of the global settings that a factory reset
 * clears and the Mini does not use (the ranking table of a game it lacks). */
#define TAP_MAGIC      (*(volatile u16 *)0x2000894c)
#define TAP_STORED     (*(volatile u16 *)0x2000894e)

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

/* -------------------------------------------------------------- AMP mode --- */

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

/* position on the MODE row: 0 EXP, 1 Single FS, 2 Dual FS, 3 AMP */
static void jack_choose(int position)
{
    int now = JACK_MODE;
    if (position == 3)
        jack_change(now >= JACK_AMP_FS3 ? now : JACK_AMP_FS3);
    else
        jack_change(position);
}

void ui_draw_amp(int mode)
{
    int fs4 = mode == JACK_AMP_FS4;
    int function = amp_function_of(fs4);
    arrows("", "");
    row(0, load_string(0x39), 3, 3, "AMP");
    row(1, "AMP AS", 1, fs4, fs4 ? "FS4" : "FS3");
    row(2, load_string(fs4 ? 0x37 : 0x33), FS_FUN_LAST, function, load_string(0xa8 + function));
}

/* Called by the external switch scan while the jack is in AMP mode. A latching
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

/* ------------------------------------------------------------- CTRL LED ---- */

#define FS1_ALL    0x07
#define FS1_RED    0x02
#define LED_OFF    0
#define LED_ON     1
#define LED_FLASH  2
#define DRAWN_OFF  0x4000u                    /* FS1_DRAWN: CTRL off is showing */
#define DRAWN_ON   0x8000u                    /* on, added to the tap tempo */

/* Draws the FS1 LED while it is in the CTRL layer: fixed red when CTRL is off,
 * flashing red once per beat when on. Replaces the stock block that does this
 * and, like it, only redraws when something changes (now also the tempo). */
void fs1_draw(void)
{
    u32 half = 0, key = DRAWN_OFF;

    if (CTRL_ON) {
        half = TEMPO_NOW / 2u;
        key = TEMPO_NOW | DRAWN_ON;
    }
    if (FS1_DRAWN == key)
        return;
    FS1_DRAWN = (u16)key;
    set_led(FS1_ALL, LED_OFF, 0);
    if (half) {
        set_led(FS1_RED, LED_FLASH, 0);       /* restart the count so the new */
        set_led(FS1_RED, LED_FLASH, (int)half); /* period starts right away */
    } else {
        set_led(FS1_RED, LED_ON, 0);
    }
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

/* In the HSM theme the lower fields of the home screen (preset slider and the
 * three quick access parameters) are drawn like the top buttons: dark gold,
 * rounded corners, 3 pixel yellow border and white text. Other themes are
 * left as they were. */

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
#define GOLD_LIT        0x00146a8au        /* #8a6a14: lit or filled, still readable */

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
    field(118, 308, 681, 359, fill, edge);         /* preset slider row */
    for (int i = 2; i < 5; i++)                    /* the three quick access fields */
        field(HOME_RECTS[i][0], HOME_RECTS[i][1], HOME_RECTS[i][2], HOME_RECTS[i][3],
              fill, edge);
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
    gui_color(GOLD_LIT);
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
            props[i] = GOLD_LIT;
            props[4 + i] = user_color(C_NAVY);
        }
        props[8] = user_color(C_EDGE);
    }
    bar_skin_props(props, index);
}
