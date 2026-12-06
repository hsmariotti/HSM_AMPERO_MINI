/* HSM STUDIO scenes for the Hotone Ampero Mini (Thumb-2, run from SDRAM).
 *
 * A preset has BASE and up to three more scenes. Each scene has its own on/off of
 * the nine effect blocks and its own parameter values; the block models belong to
 * the whole preset. BASE is the preset itself. The other scenes only keep the
 * parameters in which they differ from it, so a later change in BASE reaches
 * whatever a scene never touched. What is changed while a scene is on stage
 * belongs to it, and SAVE writes the scenes with the preset.
 *
 *   - Home screen: a preset without scenes shows the preset name bar and a
 *     "+ SCENE" button. With scenes, the bar gives the whole row to four scene
 *     buttons: a tap goes to a scene, or creates it from the one on stage, and
 *     holding a button opens the scene's menu: name, colour, copy, clear.
 *   - In a preset with scenes, FS1 / FS2 go to the previous / next scene, and
 *     holding them goes to the previous / next preset.
 *   - GLOBAL > EXP/FS page 2 (hsm.c): with SCENE SWITCH on (SINGLE FS, DUAL FS or
 *     LATCH), FS1 and FS2 go straight to scenes 1 and 2, and the external switches
 *     to the others: DUAL FS has FS3 and FS4 for scenes 3 and 4; SINGLE FS and LATCH
 *     have one, which SCENE TAP sends to scene 3 or to scene 4.
 *   - Both LEDs, and the yellow of the HSM theme, take the colour of the scene.
 *   - Presets without scenes behave exactly as before.
 *   - The BPM text of the home screen is a button: each touch is a tap of the tap
 *     tempo, as the TAP footswitch does it.
 *
 * Where it is kept: on/off, names and colours inside the preset; parameter values
 * in one flash sector per user preset, in an area V2.2 never uses.
 *
 * Written for the official V2.2 firmware from the behaviour wanted. The hooks
 * that call these functions are in hsm.s and are installed by build.py.
 * Every address below belongs to that file (build.py checks its SHA-256).
 */
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef signed short s16;
typedef unsigned int u32;

struct message { u32 id; void *window, *source; const void *data; };
struct touch { int x, y; u8 pressed, layer; };

/* -------------------------------------------------------------- firmware --- */

#define FW(type, address) ((type)((address) | 1u))

#define get_state      FW(u32 (*)(void), 0x0001667c)
#define get_preset     FW(u32 (*)(void), 0x00013990)               /* preset number */
#define load_preset    FW(u32 (*)(u32, u32, void *), 0x00022d68)   /* number, 1, to */
#define default_preset FW(void (*)(void *), 0x00009368)
#define block_switch   FW(void (*)(u32, u32, u32), 0x00003054)     /* block, model, on */
#define set_param      FW(void (*)(u32, u32, u32, u32), 0x0002871c) /* block, model, n, value */
#define param_number   FW(u16 (*)(u32, u32), 0x000164f0)           /* block, model */
#define param_max      FW(u16 (*)(u32, u32, u32), 0x00014300)      /* block, model, n */
#define preset_edited  FW(void (*)(void), 0x00028fec)
#define flash_read     FW(void (*)(u32, u32, void *), 0x000204a0)  /* offset, size, to */
#define flash_write    FW(void (*)(const void *, u32, u32), 0x0000d680) /* from, offset, size */
#define change_skin    FW(void (*)(u32), 0x00007158)
#define invalidate     FW(void (*)(void *), 0x0003298c)
#define dialog_item    FW(void *(*)(void *, int), 0x000322c0)       /* window, widget id */
#define show_preset    FW(void (*)(void *, int), 0x0001f11c)        /* write it on home */
#define preset_name    FW(const char *(*)(u32), 0x000138f0)
#define text_width     FW(int (*)(const char *), 0x0001092c)        /* in the font set */
#define window_show    FW(void (*)(void *), 0x000331b6)
#define window_hide    FW(void (*)(void *), 0x00032848)
#define window_create  FW(void *(*)(int, int, int, int, void *, u32, u32, int), 0x00031eb4)
#define window_default FW(void (*)(struct message *), 0x00032018)
#define window_delete  FW(void (*)(void *, int), 0x00010050)
#define home_periodic  FW(u32 (*)(u32, u32, u32, u32), 0x0001f231)
#define set_led        FW(void (*)(u32, u32, u32), 0x00028204)     /* colours, state, ms */
#define tap_tempo      FW(void (*)(void), 0x0001f04c)              /* a press of the TAP footswitch */
#define wm_object      FW(u8 *(*)(void *), 0x0000efcc)             /* window handle to its record */
#define text_stock     FW(void (*)(struct message *), 0x0002b1ac)  /* callback of the text widgets */
#define user_color     FW(u32 (*)(int), 0x00028f68)
#define gui_color      FW(void (*)(u32), 0x000115e2)
#define gui_pen        FW(void (*)(int), 0x0001183c)
#define gui_font       FW(void (*)(const void *), 0x0001161c)
#define gui_text_mode  FW(void (*)(int), 0x00011878)
#define gui_text_in    FW(void (*)(const char *, const s16 *, int), 0x0000fa0c)
#define fill_rect      FW(void (*)(int, int, int, int), 0x00010104)
#define fill_round     FW(void (*)(int, int, int, int, int), 0x0001015c)
#define edge_round     FW(void (*)(int, int, int, int, int), 0x0000e9e4)

#define PRESET         ((volatile u8 *)0x200089e0)                 /* preset on stage */
#define SYS_TIME       (*(volatile u32 *)0x20008ca4)               /* ms since power on */
#define SKIN           (*(volatile u16 *)0x200089b4)               /* screen theme */
#define TOUCH_DOWN     (*(volatile u8 *)0x200130cc)                /* finger on the screen */
#define TWO_SWITCHES   (*(volatile u8 *)0x20005286)                /* both being pressed */
#define LED_SEEN       (*(volatile u16 *)0x20006178)               /* LED routine: FS1 role drawn */
#define LED_NORMAL     (*(volatile u16 *)0x2000615a)               /* 0: draw everything again */
#define FONT_100       ((const void *)0x801da0b0)
#define FONT_80        ((const void *)0x80191ab8)
#define FONT_60        ((const void *)0x801f5ff4)
#define FONT_42        ((const void *)0x80162934)
#define FONT_34        ((const void *)0x803209a8)
#define FONT_30        ((const void *)0x802f7f64)
#define FONT_20        ((const void *)0x80428c6c)

/* the preset in memory */
#define BLOCKS         9u                                          /* FX1 to REVERB */
#define PARAMS         15u                                         /* room per block */
#define MODELS_AT      0x2e                                        /* u16 model of each block */
#define PARAMS_AT      0x46                                        /* u16 [12][PARAMS] */
#define ON_AT          0x1ae                                       /* u8 on/off of each block */
#define EXP_TYPE_AT    0x1ba                                       /* u16 [2] */
#define EXP_BLOCK_AT   0x1be                                       /* u8 [2][4] */
#define EXP_PARAM_AT   0x1ce                                       /* u8 [2][4] */
#define EXP_ON_PARAMS  1u
/* The scene record lives in the parameter rows of drums, looper and tuner, which
 * have no parameters: V2.2 neither reads nor writes them, but stores them with
 * the preset. */
#define RECORD_AT      0x154

/* flash: user presets end at 0x7856a4 and nothing is kept from there to 0x7f0000;
 * the factory reset erases these sectors together with the user presets */
#define VALUES_FLASH   0x00786000u
#define SECTOR         0x1000u
#define USER_PRESETS   99u

#define SKIN_HSM       7u
#define STATE_HOME     1u
#define STATE_EDIT     2u
#define STATE_LOCKED   13u
#define PRESETS        198u                                        /* 99 user + 99 factory */
#define KEY_MESSAGE    4u
#define KEY_PRESS      1u
#define KEY_HOLD       2u
#define KEY_CLICK      4u
#define WM_DELETE      0x0bu
#define WM_PAINT       0x0fu
#define WM_TOUCH       0x240u                    /* as this emWin numbers it */
#define WM_KNOB_FIRST  0x400u                    /* sent to the home screen by its */
#define WM_KNOB_LAST   0x40fu                    /* touch handler, by position */
#define WINDOW_SHOWN   0x0au                     /* shown, stays on top */
#define ID_VALUE_BAR   0x821                     /* first of the three bars below the name */
#define ID_BIG_TEXT    0x844                     /* the big preset number or name */
#define ID_NAME_BAR    0x845                     /* the sliding preset name bar */
#define ID_BPM_TEXT    0x812                     /* "BPM: 120", at 628,98 to 773,137 */
#define CALLBACK_AT    0x10                      /* the callback inside a window's record */
#define NAME_ROOM      19u                       /* preset name and its end */

/* ---------------------------------------------------------------- scenes --- */

#define SCENES         4u
#define NAMES          14u
#define COLOUR_COUNT   7u
#define MAGIC          0x4854u                                     /* "TH" */
#define VALUES_MAGIC   0x5354u                                     /* "TS" */
#define HOLD_MS        550u                                        /* hold a button: menu */

struct record {                        /* inside the preset */
    u16 magic;
    u16 present;                       /* bit n: scene n exists (BASE always) */
    u16 mask[SCENES];                  /* bit b: block b on in that scene */
    u8 name[SCENES];                   /* 0: none, 1 to NAMES */
    u8 colour[SCENES];                 /* 0: the scene's own, 1 to COLOUR_COUNT */
    u16 stamp;                         /* pairs the record with its flash sector */
    u16 sum;                           /* checksum of that sector's contents */
    u16 check;
};

struct values {                        /* the flash sector of a user preset */
    u16 magic;
    u16 stamp;
    u16 model[BLOCKS];
    u16 changed[SCENES - 1u][BLOCKS];  /* bit p: parameter p differs from BASE */
    u16 value[SCENES - 1u][BLOCKS][PARAMS];
};

_Static_assert(sizeof(struct record) == 26, "record layout");
_Static_assert(sizeof(struct values) == 886, "sector layout");

#define RECORD(preset) ((volatile struct record *)((preset) + RECORD_AT))

static const char *const scene_names[NAMES] = {
    "CLEAN", "DRIVE", "DIST", "BGMFF", "FUZZ", "8FUZZ", "SOLO",
    "8CTVE", "CHRUS", "PHASR", "FLNGR", "TREML", "DELAY", "RVERB",
};
static const char *const scene_titles[SCENES] = {"BASE", "SCENE 2", "SCENE 3", "SCENE 4"};

static struct values scene;            /* scenes 2 to 4 of the preset on stage */
static u16 base[BLOCKS][PARAMS];       /* BASE's parameters while another scene is on stage */
u8 scene_current;                      /* scene on stage, 0 = BASE */
static u8 restore;                     /* 1 + the scene to return to after a save */
static void *home;                     /* the home screen window while it exists */
void *scene_menu;                      /* the scene menu while it is open */
static u8 gui_up;                      /* the home screen has been seen: GUI running */

static struct {                        /* the preset the home screen is showing: */
    u16 number;                        /* the one on stage or one being picked, */
    char other[NAME_ROOM];             /* whose name is then kept here */
} shown;

static struct {                        /* finger on the home screen buttons */
    u8 down, held;                     /* held: 1 + the button it started on */
    u8 bpm;                            /* it started on the BPM text */
    u32 since;
} finger;

static void refresh(void);
static void layout_sync(void);
static void menu_close(void);
static void menu_open(u32 n);

static u16 checksum(const volatile void *data, u32 size)
{
    const volatile u8 *p = data;
    u32 sum = 0xa5c3u;

    for (u32 i = 0; i < size; i++)
        sum = (sum << 5 | sum >> 27) + p[i];
    return (u16)(sum ^ sum >> 16);
}

#define RECORD_SUMMED  ((u32)__builtin_offsetof(struct record, check))

static int record_ok(const volatile u8 *preset)
{
    const volatile struct record *r = RECORD(preset);

    if (r->magic != MAGIC || !(r->present & 1u) || r->present >= (1u << SCENES))
        return 0;
    for (u32 n = 0; n < SCENES; n++)
        if (r->name[n] > NAMES || r->colour[n] > COLOUR_COUNT)
            return 0;
    return r->check == checksum(r, RECORD_SUMMED);
}

static void record_seal(void)
{
    RECORD(PRESET)->check = checksum(RECORD(PRESET), RECORD_SUMMED);
}

static void record_wipe(volatile u8 *preset)
{
    for (u32 i = 0; i < sizeof(struct record); i++)
        preset[RECORD_AT + i] = 0;
}

static u32 scenes_present(void)
{
    return record_ok(PRESET) ? RECORD(PRESET)->present : 1u;
}

static int scene_exists(u32 n)
{
    return (int)(scenes_present() >> n & 1u);
}

static int scenes_active(void)         /* more than BASE */
{
    return scenes_present() > 1u;
}

static int scenes_styled(void)         /* something of ours to show */
{
    return record_ok(PRESET)
        && (RECORD(PRESET)->present > 1u || RECORD(PRESET)->name[0] || RECORD(PRESET)->colour[0]);
}

static u32 colour_of(u32 n)            /* index in the colour tables */
{
    if (record_ok(PRESET) && RECORD(PRESET)->colour[n])
        return RECORD(PRESET)->colour[n] - 1u;
    return n;                          /* cyan, yellow, red, purple */
}

static u32 name_of(u32 n)
{
    return record_ok(PRESET) ? RECORD(PRESET)->name[n] : 0u;
}

/* ---------------------------------------------------- blocks, parameters --- */

static volatile u16 *param(volatile u8 *preset, u32 b, u32 p)
{
    return (volatile u16 *)(preset + PARAMS_AT + 2u * (PARAMS * b + p));
}

static u16 model_of(const volatile u8 *preset, u32 b)
{
    return *(const volatile u16 *)(preset + MODELS_AT + 2u * b);
}

static u32 param_count(const volatile u8 *preset, u32 b)
{
    u32 n = param_number(b, model_of(preset, b));

    return n < PARAMS ? n : PARAMS;
}

static int on_pedal(const volatile u8 *preset, u32 b, u32 p)      /* EXP moves it */
{
    for (u32 e = 0; e < 2u; e++) {
        if (*(const volatile u16 *)(preset + EXP_TYPE_AT + 2u * e) != EXP_ON_PARAMS)
            continue;
        for (u32 k = 0; k < 4u; k++)
            if (preset[EXP_BLOCK_AT + 4u * e + k] == b && preset[EXP_PARAM_AT + 4u * e + k] == p)
                return 1;
    }
    return 0;
}

static u16 blocks_read(const volatile u8 *preset)
{
    u32 mask = 0;

    for (u32 b = 0; b < BLOCKS; b++)
        if (preset[ON_AT + b])
            mask |= 1u << b;
    return (u16)mask;
}

static void blocks_switch(u32 mask, u32 on)    /* the ones that must become `on` */
{
    for (u32 b = 0; b < BLOCKS; b++)
        if ((mask >> b & 1u) == on && PRESET[ON_AT + b] != on)
            block_switch(b, model_of(PRESET, b), on);
}

static void base_capture(volatile u8 *preset)
{
    for (u32 b = 0; b < BLOCKS; b++)
        for (u32 p = 0; p < PARAMS; p++)
            base[b][p] = *param(preset, b, p);
}

static void values_clear(const volatile u8 *preset)   /* no scene differs from BASE */
{
    scene.magic = VALUES_MAGIC;
    scene.stamp = 0;
    for (u32 b = 0; b < BLOCKS; b++) {
        scene.model[b] = model_of(preset, b);
        for (u32 s = 0; s < SCENES - 1u; s++)
            scene.changed[s][b] = 0;
    }
}

/* A block that was given another model starts over in every scene. */
static void models_follow(volatile u8 *preset)
{
    for (u32 b = 0; b < BLOCKS; b++) {
        u16 model = model_of(preset, b);

        if (scene.model[b] == model)
            continue;
        scene.model[b] = model;
        for (u32 s = 0; s < SCENES - 1u; s++)
            scene.changed[s][b] = 0;
        for (u32 p = 0; p < PARAMS; p++)
            base[b][p] = *param(preset, b, p);
    }
}

static u16 target(u32 n, u32 b, u32 p)         /* parameter p of block b in scene n */
{
    if (n && (scene.changed[n - 1u][b] >> p & 1u))
        return scene.value[n - 1u][b][p];
    return base[b][p];
}

static void override(u32 n, u32 b, u32 p, u16 value)              /* n: 1 to 3 */
{
    u32 bit = 1u << p;

    if (value != base[b][p]) {
        scene.value[n - 1u][b][p] = value;
        scene.changed[n - 1u][b] = (u16)(scene.changed[n - 1u][b] | bit);
    } else {
        scene.changed[n - 1u][b] = (u16)(scene.changed[n - 1u][b] & ~bit);
    }
}

/* What is on stage belongs to the scene on stage. */
static void keep(void)
{
    models_follow(PRESET);
    if (!scene_current) {
        base_capture(PRESET);
    } else {
        for (u32 b = 0; b < BLOCKS; b++) {
            u32 count = param_count(PRESET, b);

            for (u32 p = 0; p < count; p++)
                if (!on_pedal(PRESET, b, p))
                    override(scene_current, b, p, *param(PRESET, b, p));
        }
    }
    RECORD(PRESET)->mask[scene_current] = blocks_read(PRESET);
    record_seal();
}

/* Puts scene n into the sound. BASE and the changes must be up to date. */
static void apply(u32 n)
{
    u32 mask = RECORD(PRESET)->mask[n];

    blocks_switch(mask, 0);
    /* twice: a delay's sync switch rewrites the time that depends on it */
    for (u32 pass = 0; pass < 2u; pass++)
        for (u32 b = 0; b < BLOCKS; b++) {
            u32 model = model_of(PRESET, b), count = param_count(PRESET, b);

            for (u32 p = 0; p < count; p++) {
                u16 value = target(n, b, p);

                if (value != *param(PRESET, b, p) && !on_pedal(PRESET, b, p)
                    && value <= param_max(b, model, p))
                    set_param(b, model, p, value);
            }
        }
    blocks_switch(mask, 1);
}

/* Writes scene n into the preset's memory only (no sound yet). */
static void write_memory(volatile u8 *preset, u32 n)
{
    u32 mask = RECORD(preset)->mask[n];

    for (u32 b = 0; b < BLOCKS; b++) {
        u32 count = param_count(preset, b);

        preset[ON_AT + b] = (u8)(mask >> b & 1u);
        for (u32 p = 0; p < count; p++)
            if (!on_pedal(preset, b, p))
                *param(preset, b, p) = target(n, b, p);
    }
}

/* -------------------------------------------------------------- actions ---- */

static void record_start(void)         /* BASE only, from what is on stage */
{
    volatile struct record *r = RECORD(PRESET);

    record_wipe(PRESET);
    r->magic = MAGIC;
    r->present = 1;
    for (u32 n = 0; n < SCENES; n++)
        r->mask[n] = blocks_read(PRESET);
    scene_current = 0;
    values_clear(PRESET);
    base_capture(PRESET);
    record_seal();
}

static void scene_go(u32 n)
{
    if (!record_ok(PRESET) || n == scene_current || !scene_exists(n))
        return;
    keep();
    apply(n);
    scene_current = (u8)n;
    refresh();
}

/* The sound of one scene (blocks and parameters) goes into another one, which is
 * created if needed and keeps its own name and colour. */
static void scene_copy(u32 from, u32 to)
{
    volatile struct record *r = RECORD(PRESET);

    keep();
    r->mask[to] = r->mask[from];
    for (u32 b = 0; b < BLOCKS; b++) {
        u32 count = param_count(PRESET, b);

        for (u32 p = 0; p < count; p++) {
            u16 sound[SCENES];

            if (on_pedal(PRESET, b, p))
                continue;
            for (u32 n = 0; n < SCENES; n++)
                sound[n] = target(n, b, p);
            if (to) {
                override(to, b, p, sound[from]);
            } else {                   /* BASE changes: the others sound as before */
                base[b][p] = sound[from];
                for (u32 n = 1; n < SCENES; n++)
                    override(n, b, p, sound[n]);
            }
        }
    }
    if (!(r->present >> to & 1u)) {
        r->present = (u16)(r->present | 1u << to);
        r->name[to] = 0;
        r->colour[to] = 0;
    }
    record_seal();
    if (to == scene_current)
        apply(scene_current);
}

static void scene_create(u32 n)        /* a copy of the scene on stage, and go there */
{
    if (!record_ok(PRESET))
        record_start();
    if (!n || scene_exists(n))
        return;
    scene_copy(scene_current, n);
    scene_current = (u8)n;
    refresh();
}

static void scene_remove(u32 n)        /* BASE stays */
{
    volatile struct record *r = RECORD(PRESET);

    if (!n || !record_ok(PRESET) || !scene_exists(n))
        return;
    if (scene_current == n)
        scene_go(0);
    else
        keep();
    r->present = (u16)(r->present & ~(1u << n));
    r->name[n] = 0;
    r->colour[n] = 0;
    for (u32 b = 0; b < BLOCKS; b++)
        scene.changed[n - 1u][b] = 0;
    record_seal();
    refresh();
}

static void scene_step(int up)
{
    u32 present = scenes_present(), n = scene_current;

    do
        n = (n + (up ? 1u : SCENES - 1u)) % SCENES;
    while (!(present >> n & 1u));
    scene_go(n);
}

/* ------------------------------------------------------- loading, saving --- */

static void values_load(const volatile u8 *preset, u32 number)
{
    const volatile struct record *r = RECORD(preset);

    flash_read(VALUES_FLASH + number * SECTOR, sizeof scene, &scene);
    if (scene.magic != VALUES_MAGIC || scene.stamp != r->stamp
        || checksum(&scene, sizeof scene) != r->sum) {
        values_clear(preset);          /* only on/off, names and colours are known */
        return;
    }
    for (u32 b = 0; b < BLOCKS; b++)
        if (scene.model[b] != model_of(preset, b)) {
            scene.model[b] = model_of(preset, b);
            for (u32 s = 0; s < SCENES - 1u; s++)
                scene.changed[s][b] = 0;
        }
}

/* A preset is about to be sent to the audio processor (every load). */
void scene_loaded(volatile u8 *preset, u32 number)
{
    menu_close();
    finger.held = 0;
    shown.number = (u16)number;
    scene_current = 0;                       /* what is stored is BASE */
    values_clear(preset);
    if (number < USER_PRESETS && record_ok(preset))
        values_load(preset, number);
    base_capture(preset);
    if (restore && record_ok(preset) && (RECORD(preset)->present >> (restore - 1u) & 1u)) {
        scene_current = (u8)(restore - 1u);  /* reload after a save: stay where we were */
        if (scene_current)
            write_memory(preset, scene_current);
    }
    restore = 0;
    refresh();
}

/* Start of SavePara: the preset that goes to flash is BASE, so that BASE is what a
 * load shows, and the scenes' values go to the preset's own sector. The reload
 * that follows the save brings back the scene on stage. */
void scene_saving(u32 number)
{
    volatile struct record *r = RECORD(PRESET);

    restore = 0;
    if (!record_ok(PRESET))
        return;
    keep();
    if (number < USER_PRESETS) {
        scene.magic = VALUES_MAGIC;
        scene.stamp = (u16)((SYS_TIME ^ SYS_TIME >> 16) + r->stamp + 1u);
        r->stamp = scene.stamp;
        r->sum = checksum(&scene, sizeof scene);
        record_seal();
        flash_write(&scene, VALUES_FLASH + number * SECTOR, sizeof scene);
    }
    restore = (u8)(scene_current + 1u);
    if (scene_current)
        write_memory(PRESET, 0);
}

/* A preset sent by Ampero Editor replaces the slot: the old scenes go. */
u32 scene_import_load(u32 number, u32 flag, void *to)
{
    u32 result = load_preset(number, flag, to);

    record_wipe(to);
    scene_current = 0;
    values_clear(PRESET);
    base_capture(PRESET);
    refresh();
    return result;
}

/* An empty slot gets the default preset: no scenes left over in the buffer. */
void scene_default(void *preset)
{
    default_preset(preset);
    record_wipe(preset);
}

/* ----------------------------------------------------------- footswitches --- */

static int stage_screen(void)          /* where the switches and LEDs follow the scenes */
{
    u32 state = get_state();

    return state == STATE_HOME || state == STATE_EDIT || state == STATE_LOCKED;
}

static void preset_step(int up)
{
    load_preset((get_preset() + (up ? 1u : PRESETS - 1u)) % PRESETS, 1, (void *)PRESET);
}

extern int scene_switch_on(void);      /* hsm.c: SCENE SWITCH is on and the jack has footswitches */
extern u32 scene_external_scene(u32 key);  /* hsm.c: the scene FS3 (key 2) or FS4 (key 3) goes to */

/* FS3 and FS4, the switches on the EXP/FS jack (they only send "pressed"). Only a
 * preset with scenes, and only with SCENE SWITCH on, is touched. */
static int external_switch(u32 key, u32 event)
{
    if (event != KEY_PRESS || !scenes_active() || !scene_switch_on())
        return 0;
    menu_close();
    scene_go(scene_external_scene(key));
    return 1;
}

/* Start of FS_Process. Returns 1 when the key message has been dealt with. */
int scene_footswitch(const u8 *message)
{
    u32 kind = message[7] >> 4, key = message[7] & 15u, event = message[6];

    if (kind != KEY_MESSAGE || key > 3u || !stage_screen())
        return 0;
    if (key > 1u)
        return external_switch(key, event);
    menu_close();
    if (!scenes_active())
        return 0;
    if (event == KEY_CLICK) {
        if (scene_switch_on())
            scene_go(key);             /* FS1 is scene 1 (BASE), FS2 is scene 2 */
        else
            scene_step(key == 1u);
    } else if (event == KEY_HOLD) {
        if (!TWO_SWITCHES)
            preset_step(key == 1u);
    } else {
        return 0;
    }
    return 1;
}

/* ------------------------------------------------------------------ LEDs ---- */

#define LED_MARK       0x80u           /* in LED_SEEN: a scene colour is shown */
#define LED_SWITCH     0x1000u         /* ... and with SCENE SWITCH: the colours of scenes 1 and 2 */
#define LED_PULSE      3               /* LED state: 100% to 30% in the beat of the tap tempo (hsm.c) */

static u8 leds_ours;

/* Inside the LED routine, on normal screens. Returns 1 when the scenes drew.
 * Normally both LEDs show the colour of the scene that is on. With SCENE SWITCH on
 * FS1 shows the colour of BASE and FS2 the one of scene 2 (off when there is no
 * scene 2), and the LED of the scene that is on pulses. The footswitches of the
 * scenes 3 and 4 are on the external jack, which has no LED: when one of those is
 * on, FS1 and FS2 keep the colours of scenes 1 and 2, steady, so that it is clear
 * where they go (the screen takes the colour of scene 3 or 4). */
int scene_leds(void)
{
    static const u8 bits[COLOUR_COUNT] = {0x05, 0x03, 0x02, 0x06, 0x01, 0x04, 0x07};  /* G R B */

    if (!stage_screen() || !scenes_active()) {
        if (leds_ours) {
            leds_ours = 0;
            LED_NORMAL = 0;            /* the stock routine draws everything again */
        }
        return 0;
    }
    u32 colour = colour_of(scene_current), first = colour, second = colour;
    u32 seen = LED_MARK + colour, pulse = 0, second_on = 1;
    if (scene_switch_on()) {
        first = colour_of(0);
        second = colour_of(1);
        second_on = (u32)scene_exists(1);
        pulse = scene_current < 2u ? 1u << scene_current : 0u;   /* none on scenes 3 and 4 */
        seen = LED_SWITCH | first | second << 3 | second_on << 6 | pulse << 7;
    }
    if (!leds_ours || LED_SEEN != seen) {
        set_led(0x07, 0, 0);
        set_led(bits[first], pulse & 1u ? LED_PULSE : 1, 0);
        set_led(0x38, 0, 0);
        if (second_on)
            set_led((u32)bits[second] << 3, pulse & 2u ? LED_PULSE : 1, 0);
        LED_SEEN = (u16)seen;
        leds_ours = 1;
    }
    return 1;
}

/* ------------------------------------------------------- interface colour --- */

#define COLOURS        32u
#define YELLOW         1u              /* HSM's own */

/* Filled by theme.py: the HSM row of the colour table (in SDRAM) and, for each
 * scene colour, the 32 colours plus the one of filled parts. */
struct scene_theme {
    u32 *row;
    u32 palette[COLOUR_COUNT][COLOURS + 1u];
};

const struct scene_theme *volatile scene_theme_data;
u32 scene_lit = 0x00146a8au;           /* filled parts of bars and slider */
static u8 palette_shown = YELLOW;

static void interface_colour(void)
{
    const struct scene_theme *t = scene_theme_data;
    u32 wanted = scenes_styled() ? colour_of(scene_current) : YELLOW;

    if (!t || SKIN != SKIN_HSM || wanted == palette_shown)
        return;
    palette_shown = (u8)wanted;
    for (u32 i = 0; i < COLOURS; i++)
        t->row[i] = t->palette[wanted][i];
    scene_lit = t->palette[wanted][COLOURS];
    change_skin(SKIN_HSM);
    if (home && get_state() == STATE_HOME)
        for (int i = 0; i < 3; i++) {  /* the bars do not repaint by themselves */
            void *bar = dialog_item(home, ID_VALUE_BAR + i);
            if (bar)
                invalidate(bar);
        }
}

/* The preset or a scene changed. The colour is set on any screen, so that the
 * next one is built with it; before the GUI runs (power on) nothing is touched. */
static void refresh(void)
{
    if (!gui_up)
        return;
    interface_colour();
    if (home && get_state() == STATE_HOME) {
        layout_sync();
        invalidate(home);
    }
    if (scene_menu)
        invalidate(scene_menu);
}

/* --------------------------------------------------------------- drawing ---- */

#define WHITE          0x00ffffffu     /* colours are 0x00BBGGRR */
#define NAVY           0x00221711u
#define PANEL          0x0035251du
#define OUTLINE        0x00685648u
#define GREY_INK       0x00a89a90u
#define EMPTY_FILL     0x0032221au
#define EMPTY_INK      0x00857a70u
#define DANGER         0x001d1f8fu
#define TEXT_TRANSPARENT 2
#define LEFT           0x0c
#define CENTRE         0x0e
#define RIGHT          0x0d

static const u32 bright[COLOUR_COUNT] = {       /* cyan, yellow, red, purple, green, blue, white */
    0x00e0c800u, 0x0012b7fcu, 0x003539e5u, 0x00f56aaeu, 0x0054cc2eu, 0x00ff8034u, 0x00f2eeecu,
};
static const u32 deep[COLOUR_COUNT] = {
    0x00907f00u, 0x00146a8au, 0x001d1f8fu, 0x00962a5fu, 0x00307016u, 0x00a84216u, 0x00786c68u,
};

static void text(const char *s, int x0, int y0, int x1, int y1, int align,
                 const void *font, u32 ink)
{
    const s16 box[4] = {(s16)x0, (s16)y0, (s16)x1, (s16)y1};

    gui_color(ink);
    gui_font(font);
    gui_text_mode(TEXT_TRANSPARENT);
    gui_text_in(s, box, align);
}

/* A rounded button; `thick` lines of `edge` around `fill`. */
static void panel(int x0, int y0, int x1, int y1, u32 fill, u32 edge, int thick)
{
    gui_pen(1);
    gui_color(fill);
    fill_round(x0, y0, x1, y1, 3);
    if (edge == fill)
        return;
    gui_color(edge);
    for (int i = thick - 1; i >= 0; i--)
        edge_round(x0 + i, y0 + i, x1 - i, y1 - i, 3);
}

/* ------------------------------------------------------------ home screen --- */

/* Without scenes: the stock preset display, then a row with the preset name bar
 * (118 to 539, its width patched by build.py) and "+ SCENE". With scenes: the
 * "PRESET NAME / SCENE" line, as big as it fits, and four scene buttons. */
#define VIEW_TOP       158                       /* where the stock big text is */
#define VIEW_BOTTOM    307
#define ROW_TOP        308
#define ROW_BOTTOM     359
#define ROW_LEFT       118
#define ROW_RIGHT      681
#define PLUS_LEFT      542                       /* the last quarter of the row */
#define BUTTON_WIDTH   138
#define BUTTON_STEP    142
#define BPM_LEFT       628                       /* the BPM text, right of the lock button */
#define BPM_TOP        86
#define BPM_BOTTOM     152

void home_original(struct message *message);                      /* in hsm.s */

static void show_when(int id, int wanted)
{
    void *item = home ? dialog_item(home, id) : 0;

    if (!item)
        return;
    if (wanted)                        /* both do nothing when already so */
        window_show(item);
    else
        window_hide(item);
}

static void layout_sync(void)          /* with scenes, their display replaces these */
{
    show_when(ID_NAME_BAR, !scenes_active());
    show_when(ID_BIG_TEXT, !scenes_active());
}

static char *append(char *at, const char *s)
{
    while (*s)
        *at++ = *s++;
    *at = 0;
    return at;
}

/* Copies a preset name without trailing blanks; returns its end. */
static char *copy_name(char *to, const volatile char *from)
{
    u32 n = 0, end = 0;

    for (; n < NAME_ROOM - 1u && from[n]; n++) {
        to[n] = from[n];
        if (from[n] != ' ')
            end = n + 1u;
    }
    to[end] = 0;
    return to + end;
}

/* The stock code writes preset `number` on the home screen. */
void scene_preset_shown(void *window, int number)
{
    show_preset(window, number);
    if (!window)
        return;
    shown.number = (u16)number;
    if ((u32)number != get_preset())   /* one being picked, not loaded yet */
        copy_name(shown.other, preset_name((u32)number));
    home = window;
    layout_sync();
    invalidate(window);
}

static int width_in(const void *font, const char *s)
{
    gui_font(font);
    return text_width(s);
}

/* On BASE the preset name; on the other scenes "PRE / DRIVE": the first three
 * letters of the name, then the scene's name or "SCENE n". As big as fits. */
static void preset_paint(void)
{
    static const void *const fonts[5] = {FONT_100, FONT_80, FONT_60, FONT_42, FONT_34};
    char line[NAME_ROOM + 4];
    int here = shown.number == (u16)get_preset();
    u32 white = user_color(1);
    u32 name = name_of(scene_current);
    const char *scene_text = name ? scene_names[name - 1u] : scene_titles[scene_current];
    const int room = ROW_RIGHT - ROW_LEFT - 7;

    gui_color(user_color(30));         /* the stock text's background */
    fill_rect(ROW_LEFT, VIEW_TOP, ROW_RIGHT, VIEW_BOTTOM);
    char *end = copy_name(line, here ? (const volatile char *)PRESET : shown.other);
    if (!here || !scene_current) {     /* BASE, or one being picked: the whole name */
        u32 k = 4;
        while (k && width_in(fonts[k - 1u], line) <= room)
            k--;
        text(line, ROW_LEFT, VIEW_TOP, ROW_RIGHT, VIEW_BOTTOM, CENTRE, fonts[k], white);
        return;
    }
    if (end - line > 3)
        end = line + 3;
    while (end > line && end[-1] == ' ')
        end--;
    *end = 0;
    if (end != line)
        append(end, " / ");
    int first, second;
    u32 k = 0;
    for (;; k++) {                     /* the biggest of the first four that fits */
        first = width_in(fonts[k], line);
        second = text_width(scene_text);
        if (first + second <= room || k == 3u)
            break;
    }
    int x = (ROW_LEFT + ROW_RIGHT + 1 - first - second) / 2;
    text(line, x, VIEW_TOP, x + first, VIEW_BOTTOM, LEFT, fonts[k], white);
    text(scene_text, x + first, VIEW_TOP, x + first + second, VIEW_BOTTOM, LEFT, fonts[k],
         SKIN == SKIN_HSM ? bright[colour_of(scene_current)] : white);
}

static void button(u32 n, u32 fill, u32 edge, u32 ink)
{
    static const char *const short_name[SCENES] = {"BASE", "2", "3", "4"};
    u32 name = name_of(n);
    int x0 = ROW_LEFT + (int)n * BUTTON_STEP, x1 = x0 + BUTTON_WIDTH - 1;

    panel(x0, ROW_TOP, x1, ROW_BOTTOM, fill, edge, 3);
    text(name ? scene_names[name - 1u] : short_name[n], x0, ROW_TOP, x1, ROW_BOTTOM, CENTRE,
         FONT_42, ink);
}

static void buttons_paint(void)
{
    u32 present = scenes_present();

    gui_color(user_color(0));
    if (present <= 1u) {
        fill_rect(PLUS_LEFT - 2, ROW_TOP, ROW_RIGHT, ROW_BOTTOM);
        panel(PLUS_LEFT, ROW_TOP, ROW_RIGHT, ROW_BOTTOM, EMPTY_FILL, OUTLINE, 1);
        text("+ SCENE", PLUS_LEFT, ROW_TOP, ROW_RIGHT, ROW_BOTTOM, CENTRE, FONT_34, WHITE);
        return;
    }
    preset_paint();
    gui_color(user_color(0));
    fill_rect(ROW_LEFT, ROW_TOP, ROW_RIGHT, ROW_BOTTOM);
    for (u32 n = 0; n < SCENES; n++) {
        u32 colour = colour_of(n);

        if (n == scene_current)
            button(n, deep[colour], WHITE, WHITE);
        else if (present >> n & 1u)
            button(n, user_color(0), bright[colour], bright[colour]);
        else
            button(n, EMPTY_FILL, EMPTY_FILL, EMPTY_INK);
    }
}

static int button_at(int x, int y)     /* "+ SCENE" is the button of scene 2 */
{
    if (y < ROW_TOP - 6 || y > ROW_BOTTOM + 6 || x > ROW_RIGHT + 4)
        return -1;
    if (!scenes_active())
        return x >= PLUS_LEFT - 1 ? 1 : -1;
    if (x < ROW_LEFT - 4)
        return -1;
    int n = (x - (ROW_LEFT - 2)) / BUTTON_STEP;
    return n < (int)SCENES ? n : (int)SCENES - 1;
}

static void button_tapped(u32 n)
{
    if (!n || scene_exists(n))
        scene_go(n);
    else
        scene_create(n);
}

static void button_held(u32 n)
{
    if (!record_ok(PRESET))
        record_start();
    if (n && !scene_exists(n))
        scene_create(n);
    menu_open(n);
}

static int on_bpm(const struct touch *t)
{
    return t->x >= BPM_LEFT && t->y >= BPM_TOP && t->y <= BPM_BOTTOM;
}

/* A finger went down on the BPM: one tap of the tempo, however it got here. */
static void bpm_press(void)
{
    if (!finger.bpm && get_state() == STATE_HOME) {
        finger.bpm = 1;
        tap_tempo();
    }
}

/* The BPM text is a widget of its own, and takes the touch before the home screen
 * sees it: its callback is replaced by this one (see bpm_patch). */
static void bpm_window(struct message *m)
{
    const struct touch *t = m->data;

    if (m->id != WM_TOUCH) {
        text_stock(m);
        return;
    }
    if (t && t->pressed) {
        finger.down = 1;
        bpm_press();
    } else if (!TOUCH_DOWN) {          /* lifted; a finger that only left the text goes on */
        finger.down = finger.held = finger.bpm = 0;
    }
}

static void bpm_patch(void)            /* the widget is new every time the home screen is built */
{
    void *item = dialog_item(home, ID_BPM_TEXT);
    volatile u32 *callback = item ? (volatile u32 *)(wm_object(item) + CALLBACK_AT) : 0;

    if (callback && *callback == ((u32)text_stock | 1u))
        *callback = (u32)bpm_window | 1u;
}

static int on_view(const struct touch *t)    /* on our preset display */
{
    return scenes_active() && t->x >= ROW_LEFT && t->x <= ROW_RIGHT
        && t->y >= VIEW_TOP && t->y < ROW_TOP - 6;
}

static int buttons_touch(const struct touch *t)
{
    if (!t) {
        finger.down = finger.held = 0;
        if (!TOUCH_DOWN)
            finger.bpm = 0;
        return 0;
    }
    int n = button_at(t->x, t->y);
    if (t->pressed) {
        if (!finger.down) {
            finger.down = 1;
            if (n >= 0 && get_state() == STATE_HOME) {
                finger.held = (u8)(n + 1);
                finger.since = SYS_TIME;
            } else if (on_bpm(t)) {
                bpm_press();           /* each touch is a tap of the tempo */
            }
        } else if (finger.held && n != finger.held - 1) {
            finger.held = 0;           /* slid away */
        }
        return finger.held != 0 || finger.bpm || on_view(t);
    }
    finger.down = 0;
    if (finger.bpm) {
        finger.bpm = 0;
        return 1;
    }
    if (!finger.held)
        return on_view(t);
    if (n == finger.held - 1) {
        finger.held = 0;
        if (SYS_TIME - finger.since >= HOLD_MS)
            button_held((u32)n);
        else
            button_tapped((u32)n);
    }
    finger.held = 0;
    return 1;
}

/* ------------------------------------------------------------ scene menu ---- */

/* Items: 0 close, 1 to 14 names, 15 to 21 colours, 22 to 24 the other scenes
 * (copy), 25 clear. */
#define ITEM_CLOSE     0
#define ITEM_NAME      1
#define ITEM_COLOUR    (ITEM_NAME + (int)NAMES)
#define ITEM_COPY      (ITEM_COLOUR + (int)COLOUR_COUNT)
#define ITEM_CLEAR     (ITEM_COPY + (int)SCENES - 1)
#define ITEMS          (ITEM_CLEAR + 1)

static struct {
    u8 scene;                          /* the one being edited */
    u8 armed;                          /* the finger that opened the menu has left */
    u8 down, closing, confirm;
    u8 copied;                         /* bit n: just copied into scene n */
    s8 held;                           /* item under the finger, -1 none */
} panel_state;

static void item_box(int item, s16 box[4])
{
    int x, y, w, h;

    if (item == ITEM_CLOSE) {
        x = 640, y = 14, w = 140, h = 58;
    } else if (item < ITEM_COLOUR) {                           /* two rows of seven */
        int i = item - ITEM_NAME;
        x = 20 + 109 * (i % 7), y = 108 + 54 * (i / 7), w = 104, h = 49;
    } else if (item < ITEM_COPY) {
        x = 20 + 109 * (item - ITEM_COLOUR), y = 248, w = 104, h = 51;
    } else if (item < ITEM_CLEAR) {
        x = 20 + 255 * (item - ITEM_COPY), y = 336, w = 250, h = 55;
    } else {
        x = 20, y = 410, w = 760, h = 55;
    }
    box[0] = (s16)x;
    box[1] = (s16)y;
    box[2] = (s16)(x + w - 1);
    box[3] = (s16)(y + h - 1);
}

static int item_at(int x, int y)
{
    for (int item = 0; item < ITEMS; item++) {
        s16 box[4];

        item_box(item, box);
        if (x >= box[0] && x <= box[2] && y >= box[1] && y <= box[3])
            return item;
    }
    return -1;
}

static u32 copy_target(int item)       /* the (item - ITEM_COPY)th other scene */
{
    u32 k = (u32)(item - ITEM_COPY);

    return k < panel_state.scene ? k : k + 1u;
}

static void scene_label(char *at, u32 n)
{
    u32 name = name_of(n);

    at = append(at, scene_titles[n]);
    if (name) {
        at = append(at, " - ");
        append(at, scene_names[name - 1u]);
    }
}

static void item_button(int item, u32 fill, u32 edge, int thick, const char *label,
                        const void *font, u32 ink)
{
    s16 box[4];

    item_box(item, box);
    panel(box[0], box[1], box[2], box[3], fill, edge, thick);
    if (label)
        text(label, box[0], box[1], box[2], box[3], CENTRE, font, ink);
}

static void menu_paint(void)
{
    u32 n = panel_state.scene, colour = colour_of(n);
    char label[32];

    gui_color(NAVY);
    fill_rect(0, 0, 799, 479);
    gui_color(bright[colour]);
    fill_rect(20, 18, 31, 67);
    scene_label(label, n);
    text(label, 48, 14, 620, 71, LEFT, FONT_34, WHITE);
    item_button(ITEM_CLOSE, PANEL, OUTLINE, 1, "CLOSE", FONT_30, WHITE);

    text("NAME", 20, 80, 200, 105, LEFT, FONT_20, GREY_INK);
    text("SAVE THE PRESET TO KEEP CHANGES", 300, 80, 779, 105, RIGHT, FONT_20, GREY_INK);
    for (u32 name = 1; name <= NAMES; name++) {
        int selected = name_of(n) == name;

        item_button(ITEM_NAME + (int)name - 1, selected ? deep[colour] : PANEL,
                    selected ? WHITE : OUTLINE, selected ? 3 : 1,
                    scene_names[name - 1u], FONT_30, WHITE);
    }

    text("COLOR", 20, 220, 200, 245, LEFT, FONT_20, GREY_INK);
    for (u32 k = 0; k < COLOUR_COUNT; k++) {
        s16 box[4];
        int item = ITEM_COLOUR + (int)k;

        item_button(item, bright[k], bright[k], 1, 0, 0, 0);
        if (k == colour) {             /* a frame: white, then dark */
            item_box(item, box);
            gui_color(WHITE);
            for (int i = 0; i < 4; i++)
                edge_round(box[0] + i, box[1] + i, box[2] - i, box[3] - i, 3);
            gui_color(NAVY);
            for (int i = 4; i < 8; i++)
                edge_round(box[0] + i, box[1] + i, box[2] - i, box[3] - i, 3);
        }
    }

    text("COPY THIS SCENE TO", 20, 308, 400, 333, LEFT, FONT_20, GREY_INK);
    for (int item = ITEM_COPY; item < ITEM_CLEAR; item++) {
        u32 to = copy_target(item);
        int exists = scene_exists(to), done = panel_state.copied >> to & 1;
        u32 edge = exists ? bright[colour_of(to)] : OUTLINE;

        if (done)
            append(append(label, scene_titles[to]), ": COPIED");
        else if (exists)
            scene_label(label, to);
        else
            append(append(label, scene_titles[to]), " (NEW)");
        item_button(item, done ? deep[colour_of(to)] : PANEL, edge, 2, label, FONT_30, WHITE);
    }

    if (!n) {
        item_button(ITEM_CLEAR, EMPTY_FILL, EMPTY_FILL, 1, "BASE CANNOT BE CLEARED",
                    FONT_30, EMPTY_INK);
    } else if (panel_state.confirm) {
        item_button(ITEM_CLEAR, DANGER, WHITE, 3, "TAP AGAIN TO CLEAR", FONT_30, WHITE);
    } else {
        append(append(label, "CLEAR "), scene_titles[n]);
        item_button(ITEM_CLEAR, PANEL, DANGER, 3, label, FONT_30, WHITE);
    }
}

static void menu_action(int item)
{
    volatile struct record *r = RECORD(PRESET);
    u32 n = panel_state.scene;

    if (item != ITEM_CLEAR)
        panel_state.confirm = 0;
    if (item == ITEM_CLOSE) {
        panel_state.closing = 1;       /* deleted from the periodic routine */
        return;
    }
    if (!record_ok(PRESET) || !scene_exists(n)) {
        panel_state.closing = 1;
        return;
    }
    if (item < ITEM_COLOUR) {
        u32 name = (u32)(item - ITEM_NAME + 1);

        r->name[n] = (u8)(r->name[n] == name ? 0u : name);     /* again: no name */
        record_seal();
    } else if (item < ITEM_COPY) {
        r->colour[n] = (u8)(item - ITEM_COLOUR + 1);
        record_seal();
    } else if (item < ITEM_CLEAR) {
        u32 to = copy_target(item);

        scene_copy(n, to);
        panel_state.copied = (u8)(panel_state.copied | 1u << to);
    } else {
        if (!n)
            return;
        if (!panel_state.confirm) {
            panel_state.confirm = 1;
        } else {
            scene_remove(n);
            panel_state.closing = 1;
        }
    }
    preset_edited();
    refresh();
}

static void menu_touch(const struct touch *t)
{
    if (panel_state.closing)
        return;
    if (!t || !t->pressed) {
        int item = t && panel_state.armed && panel_state.down ? item_at(t->x, t->y) : -1;

        panel_state.armed = 1;
        panel_state.down = 0;
        if (item >= 0 && item == panel_state.held)
            menu_action(item);
        return;
    }
    if (!panel_state.armed)
        return;
    int item = item_at(t->x, t->y);
    if (!panel_state.down) {
        panel_state.down = 1;
        panel_state.held = (s8)item;
    } else if (item != panel_state.held) {
        panel_state.held = -1;
    }
}

static void menu_window(struct message *m)
{
    if (m->id == WM_PAINT) {
        menu_paint();
        return;
    }
    if (m->id == WM_TOUCH) {
        menu_touch(m->data);
        return;
    }
    if (m->id == WM_DELETE && scene_menu == m->window)
        scene_menu = 0;
    window_default(m);
}

static void menu_open(u32 n)
{
    if (scene_menu || !home || get_state() != STATE_HOME)
        return;
    finger.down = finger.held = finger.bpm = 0;     /* the rest of that touch is the menu's */
    panel_state.scene = (u8)n;
    panel_state.armed = panel_state.down = panel_state.closing = 0;
    panel_state.confirm = panel_state.copied = 0;
    panel_state.held = -1;
    scene_menu = window_create(0, 0, 800, 480, home, WINDOW_SHOWN, (u32)menu_window | 1u, 0);
}

static void menu_close(void)
{
    void *window = scene_menu;

    if (!window)
        return;
    scene_menu = 0;
    window_delete(window, 0);
    if (home && get_state() == STATE_HOME)
        invalidate(home);
}

/* The home screen's periodic routine, then ours: the long press and the menu. */
u32 scene_tick(u32 a, u32 b, u32 c, u32 d)
{
    u32 result = home_periodic(a, b, c, d);

    if (!TOUCH_DOWN)
        finger.bpm = 0;                /* whoever got the end of the touch */
    if (get_state() == STATE_HOME)     /* or it has just left for another screen */
        layout_sync();
    if (scene_menu) {
        if (!TOUCH_DOWN)
            panel_state.armed = 1;
        if (panel_state.closing)
            menu_close();
    } else if (finger.held && TOUCH_DOWN && SYS_TIME - finger.since >= HOLD_MS
               && get_state() == STATE_HOME) {
        u32 n = finger.held - 1u;

        finger.held = 0;
        button_held(n);
    }
    return result;
}

/* Start of the home screen callback. Returns 1 when the message is done. */
int scene_home(struct message *m)
{
    if (m->id == WM_DELETE) {          /* the menu is its child and goes with it */
        home = 0;
        scene_menu = 0;
        finger.down = finger.held = finger.bpm = 0;
        return 0;
    }
    gui_up = 1;
    /* Only these two prove that the window is alive. After WM_DELETE it still
     * gets one notice for each child deleted with it: keeping its handle from
     * one of those, and using it later, stops the whole pedal. */
    if (m->id == WM_PAINT || m->id == WM_TOUCH)
        home = m->window;
    if (m->id == WM_PAINT) {
        interface_colour();            /* the preset may have changed elsewhere */
        layout_sync();
        bpm_patch();
        home_original(m);
        buttons_paint();
        return 1;
    }
    if (scene_menu && (m->id == WM_TOUCH || (m->id >= WM_KNOB_FIRST && m->id <= WM_KNOB_LAST)))
        return 1;
    if (m->id == WM_TOUCH)
        return buttons_touch(m->data);
    return 0;
}
