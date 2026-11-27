/* swap.c - lanes S and S2 of round R1: Fusion's save rooms, their prompt and the swap (docs/design/m14-swap.md 5, 9,
 * 10).
 *
 * The lead (2026-11-21): a swap is possible only in a save room, in either game; every save room gets a dialogue,
 * save or swap characters; whether a swap is allowed is seed data; "One prompt with 3 answers" (answer 3): Save /
 * Swap / Cancel at a station, Save / Swap / Return to castle at the ship; no save and no swap from the destruct
 * sequence until the Omega is defeated (option B: Fusion's own rule, kept unpatched). Built into images with the hero
 * units only (AOF_HERO_UNITS) and the save layer. All addresses are VANILLA Fusion addresses (the same bytes on
 * vanilla, mars and mars-demo at every site used here: guards compared per base).
 *
 * The prompt (lane S2). Fusion asks "Save data?" with the message banner type 0xC (mf sprites_AI/message_banner.c), at
 * a save station (SavePlatformSpawnSavePrompt) and at the ship (GunshipRefill). Three hooks make it ours:
 *  - TextDrawMessageBanner (0x080797D0, swap_hooks.s fusion_banner_text_hook): for message 0xC, at its first stage
 *    (7) the kind of prompt is decided (prompt_kind: a station or the ship, the seed's swap rule, whether the image
 *    has the ship's departure); at stages 5 and 4, the stages that draw the text's two lines into the banner's
 *    graphics, our two lines are drawn instead through Fusion's own TextDrawLocationTextCharacters (MARS's
 *    RenderMessage at the same address on the MARS bases, the same codes): line 1 the question, line 2 the answers
 *    with the x tags (0x83nn) of their places.
 *  - SaveYesNoCursor (0x0802ACEC, fusion_cursor_hook): while our prompt is up the cursor stands at one of our
 *    answers (the text's x - 10, vanilla's rule: Yes at 64, its cursor at 54), LEFT and RIGHT move it with Fusion's
 *    own sound (0x1FA, no wrap, as Fusion's), A answers (sound 0x1FB, the banner closes as on Fusion's A): Save is
 *    vanilla's Yes exactly (Sram_QuickSave(0), then the cursor's own stages 0x38, 0x3A, 0x3C finish the save, which
 *    hook F4 makes the kernel's commit); every other answer is written into the banner's work2 (Cancel 0, Swap 2,
 *    Return to castle 3) and the cursor ends. B is Cancel where Cancel is an answer. The cursor starts on Save, where
 *    Fusion's starts (on Yes), so a player who presses A as before saves as before.
 *  - The answer's reader: at a station SavePlatformSpawnSavePrompt (0x0801F68C, lane S's site and hook) asks
 *    fusion_station_answer; at the ship GunshipSavePrompt (0x0801FEC0) is fusion_gunship_save_prompt below, vanilla's
 *    routine with the two new answers.
 * When the swap rule says never, a station's prompt is vanilla's; so is the ship's in an image without the departure.
 *
 * The swap (fusion_station_swap, lane S): the exit of a crossing with the kernel's resume entry as its target.
 * Fusion's own black fade (ColorFadingStart, as fusion_try_exit), then InGameHandler's case 0 (hooks.s) calls
 * fusion_leave, which writes the live copy and the outgoing hero's record as an exit does, makes the other hero
 * active and hands over to KERNEL_LOCAL_RESUME; Fusion starts again and fusion_resume_swap (crossing.c) loads that
 * live copy: the incoming hero stands where the outgoing one stood. Nothing is committed: the checkpoint stays the last
 * save. The ship's swap is the same.
 *
 * The ship's departure ("Return to castle", images with AOF_SHIP_DEPART): crossing.c fusion_ship_depart, the Samus
 * playtest mode's departure (m7-samus-mode.md 1), now reached through the prompt after Fusion's own refill.
 *
 * RAM: STATE, Fusion IWRAM 0x03006FDC-0x03006FDF (lane S's, r6-ram.md; Fusion's start-up clears it; in Aria the same
 * addresses are the Samus unit's IWRAM code, so nothing here runs there): +0 1 while a swap's fade runs, +1 the kind of
 * the "Save data?" prompt being shown (K_*; lane S2: it was lane S's test answer), +2 swaps begun (diagnostic), +3 1 =
 * Samus is the hero of this start-up's fresh MARS arrival (crossing.c fusion_arrive, read by fusion_mars_exit_pos).
 *
 * Breakages for the checks (tools/emu_checks/swap_station.py, ship_prompt.py): FUSION_MUT_SWAP_SAME_HERO and
 * FUSION_MUT_SWAP_NO_APPLY (crossing.c); FUSION_MUT_PROMPT_VANILLA (Fusion's own Yes/No always); FUSION_MUT_PROMPT_SWAP
 * _IS_CANCEL (the Swap answer read as Cancel); FUSION_MUT_SHIP_WINDOW (the ship's prompt offered from the destruct
 * sequence to the Omega too). */
#include "kernel.h"
#include "crossings.h"

#if AOF_HERO_UNITS && AOF_SAVE_LAYER

typedef unsigned short u16_t;

extern void ColorFadingStart(u32 type);
extern void ColorEffectCopyPalramToEwramPal2And1(void);
extern void FadeAllSounds(u32 timer);
extern void SoundPlay(u32 sound);
extern u32 TextGetCharacterWidth(u32 code);
extern void TextDrawLocationTextCharacters(u32 line, const u16_t **text);
extern void fusion_quicksave(u32 stage);                 /* crossing.c: Sram_QuickSave as hook F4 makes it */
extern volatile s16 gSubGameMode1;
extern volatile u32 fusion_xing_exit;
extern volatile u8 gEventCounter, gPauseScreenFlag;
extern volatile u16 gChangedInput;
extern volatile u8 gCurrentSprite[];
extern volatile u8 gSpriteData[];
#if AOF_GOAL_FUSION
extern void fusion_goal_banner(u32 id);                  /* gomode.c: the destruct sequence's banner (R2, lane GF) */
extern u32 fusion_goal_swap_locked(void);                /* gomode.c 5: from the mimic's defeat to the Omega's */
#define SWAP_OFFERED() (kernel_swap_rule() != KERNEL_SWAP_NEVER && !fusion_goal_swap_locked())   /* R2 SW */
#else
#define SWAP_OFFERED() (kernel_swap_rule() != KERNEL_SWAP_NEVER)   /* R2 SW: save rooms or anywhere */
#endif
#if AOF_SHIP_DEPART
extern u32 fusion_ship_depart(void);                     /* crossing.c: 1 = the departure has begun */
extern u32 fusion_ship_departing(void);                  /* crossing.c: 1 while it runs */
#endif

#define STATE ((volatile u8 *)0x03006FDC)
#define KIND STATE[1]
#define SUB_GAME_MODE_LOADING_ROOM 3
#define COLOR_FADING_BLACK 2
#define SWAP_SOUND_FADE 16

/* Sprites (mf include/structs/sprite.h, struct SpriteData, 0x38 bytes). */
#define SPRITE_SIZE 0x38
#define SP_STATUS(s) (*(volatile u16 *)(s))
#define SP_X(s) (*(volatile u16 *)((s) + 4))
#define SP_ID(s) ((s)[0x1D])
#define SP_ROOM_SLOT(s) ((s)[0x1E])
#define SP_PRIMARY(s) ((s)[0x23])
#define SP_POSE(s) ((s)[0x24])
#define SP_IGNORE_SAMUS(s) ((s)[0x26])
#define SP_WORK1(s) ((s)[0x2E])
#define SP_WORK2(s) ((s)[0x2F])
#define SP_PROPERTIES(s) ((s)[0x34])
#define SP_SECONDARY 0x80
#define STATUS_EXISTS 0x0001
#define STATUS_SAMUS_DETECTED 0x0400
#define PSPRITE_GUNSHIP 0x1A
#define SPRITE_COUNT 24
#define sprite_at(i) (gSpriteData + SPRITE_SIZE * (i))

#define MSG_SAVE 0x0C                  /* the banner's "Save data?" (its roomSlot) */
#define BANNER_REMOVAL_INIT 0x19
#define CURSOR_ANSWERING 2
#define CURSOR_SAVING 0x38
#define GUNSHIP_SAVE_PROMPT 0x3A
#define GUNSHIP_SAVED_PROMPT 0x3B
#define GUNSHIP_NAVIGATION 0x18
#define SOUND_CURSOR_MOVE 0x1FA
#define SOUND_CURSOR_ANSWER 0x1FB
#define KEY_A 0x0001
#define KEY_B 0x0002
#define KEY_RIGHT 0x0010
#define KEY_LEFT 0x0020
#define EVENT_ORBIT_CHANGE 0x67        /* EVENT_ORBIT_CHANGE_IMPLEMENTED: the destruct sequence */
#define EVENT_OMEGA_DEFEATED 0x6C      /* EVENT_OMEGA_METROID_DEFEATED */

/* The answers, as the banner's work2 holds them once it has closed. Save (1) is Fusion's own Yes. */
enum { A_CANCEL = 0, A_SAVE = 1, A_SWAP = 2, A_DEPART = 3 };
/* The kinds of prompt (KIND). */
enum { K_VANILLA = 0, K_STATION = 1, K_SHIP = 2, K_SHIP_STAY = 3, K_SHIP_NO_SWAP = 4, K_COUNT };

/* Fusion's character codes of ASCII text (the Soma unit's fcode, src/soma/pickups.c), and its question mark. */
#define F_QUESTION 0x041F
#define F_NEW_LINE 0xFE00
#define F_END 0xFF00
#define F_INDENT 0x8300
#define F_ADVANCE 0x8000
#define BOX_W 224                      /* the banner's text, 28 tiles wide (its DMA of 0xE0 words a row) */
#define GAP_MAX 32                     /* between two answers: room for the cursor and a margin */
#define GAP_MIN 22
/* The cursor's x for an answer at text x: measured (tools/spikes/swap/ship_probe.py), a text x shows at screen x + 9 and
 * the cursor's arrow at its x - 2 to x + 5; vanilla's x - 10 (Yes at 64, its cursor at 54) leaves 14 px between the
 * arrow and its answer, which with three answers brings the arrow nearer the answer before it than its own. With
 * x - 6 the arrow ends 8 px before its answer. */
#define CURSOR_DX 6
#define MARGIN (CURSOR_DX + 14)        /* the first answer's x at least: its cursor inside the banner */

static u32 fcode(u32 c)
{
    if (c == '?')
        return F_QUESTION;
    if (c >= 0x20 && c < 0x40)
        return c + 0x20;
    if (c >= 'A' && c <= 'Z')
        return c + 0x40;
    if (c >= 'a' && c <= 'z')
        return c + 0x60;
    return 0;
}

/* The lead's wording (2026-11-21, answer 4): "Save, or swap characters?" with Save / Swap / Cancel; the ship's third
 * answer, the lead's "return to the castle", is "To castle": Fusion's font is 8 px a letter and the banner's line 224 px
 * (28 letters), and "Return to castle" with Save and Swap does not fit (measured: tools/spikes/swap/ship_probe.py). */
static const char Q_SWAP[] = "Save, or swap characters?";
static const char Q_NO_SWAP[] = "Save, or go to the castle?";
static const char T_SAVE[] = "Save", T_SWAP[] = "Swap", T_CANCEL[] = "Cancel", T_DEPART[] = "To castle";

struct Prompt {
    const char *question;
    u8 n, cancel;                      /* answers; cancel: 1 when B answers Cancel */
    u8 answer[3];
    const char *label[3];
};

static const struct Prompt PROMPTS[K_COUNT] = {
    [K_STATION]     = { Q_SWAP, 3, 1, { A_SAVE, A_SWAP, A_CANCEL }, { T_SAVE, T_SWAP, T_CANCEL } },
    [K_SHIP]        = { Q_SWAP, 3, 0, { A_SAVE, A_SWAP, A_DEPART }, { T_SAVE, T_SWAP, T_DEPART } },
    [K_SHIP_STAY]   = { Q_SWAP, 3, 1, { A_SAVE, A_SWAP, A_CANCEL }, { T_SAVE, T_SWAP, T_CANCEL } },
    [K_SHIP_NO_SWAP] = { Q_NO_SWAP, 2, 0, { A_SAVE, A_DEPART }, { T_SAVE, T_DEPART } },
};

static u32 text_width(const char *s)
{
    u32 w = 0, c;

    for (; *s; s++)
        if ((c = fcode((u8)*s)) != 0)
            w += TextGetCharacterWidth(c);
    return w;
}

/* The answers' text x in the banner (pos[i]): as wide apart as fits (GAP_MIN to GAP_MAX between two), centred, the
 * first far enough in for its cursor. Returns their number. */
static u32 layout(const struct Prompt *pr, u32 pos[3])
{
    u32 w[3], words = 0, gap = GAP_MAX, total, i, x;

    for (i = 0; i < pr->n; i++)
        words += w[i] = text_width(pr->label[i]);
    if (pr->n > 1 && words + (pr->n - 1) * gap + 2 * MARGIN > BOX_W)
        gap = words + 2 * MARGIN < BOX_W ? (BOX_W - 2 * MARGIN - words) / (pr->n - 1) : 0;
    if (gap < GAP_MIN)
        gap = GAP_MIN;
    total = words + (pr->n - 1) * gap;
    x = total < BOX_W ? (BOX_W - total) / 2 : 0;
    if (x < MARGIN)
        x = MARGIN;
    for (i = 0; i < pr->n; i++) {
        pos[i] = x;
        x += w[i] + gap;
    }
    return pr->n;
}

static u32 put(u16_t *t, u32 n, const char *s)
{
    u32 c;

    for (; *s; s++)
        if ((c = fcode((u8)*s)) != 0)
            t[n++] = (u16_t)c;
    return n;
}

/* Both lines: the question centred, then each answer at its place. */
static void build(const struct Prompt *pr, u16_t *t)
{
    u32 pos[3], n = 0, i, w = text_width(pr->question);

    t[n++] = (u16_t)(F_ADVANCE | (w < BOX_W ? (BOX_W - w) / 2 : 0));
    n = put(t, n, pr->question);
    t[n++] = F_NEW_LINE;
    layout(pr, pos);
    for (i = 0; i < pr->n; i++) {
        t[n++] = (u16_t)(F_INDENT | pos[i]);
        n = put(t, n, pr->label[i]);
    }
    t[n++] = F_END;
}

/* The ship asks (GunshipRefill has just spawned the banner and set its pose 0x3A)? */
static u32 ship_asking(void)
{
    u32 i;

    for (i = 0; i < SPRITE_COUNT; i++) {
        volatile u8 *s = sprite_at(i);
        if ((SP_STATUS(s) & STATUS_EXISTS) && !(SP_PROPERTIES(s) & SP_SECONDARY) && SP_ID(s) == PSPRITE_GUNSHIP
            && SP_POSE(s) == GUNSHIP_SAVE_PROMPT)
            return 1;
    }
    return 0;
}

/* From the destruct sequence until the Omega is defeated: the lead's option B (no save, no swap), and the castle is
 * then out of reach (the destruct sequence is the point of no return). */
static u32 escape_window(void)
{
#ifdef FUSION_MUT_SHIP_WINDOW
    return 0;
#else
    return gEventCounter >= EVENT_ORBIT_CHANGE && gEventCounter < EVENT_OMEGA_DEFEATED;
#endif
}

static u32 prompt_kind(void)
{
    u32 swap = SWAP_OFFERED();             /* R2 (lane GF): and not between the mimic and the Omega (gomode.c 5) */

#ifdef FUSION_MUT_PROMPT_VANILLA
    return K_VANILLA;
#endif
    if (!ship_asking())
        return swap ? K_STATION : K_VANILLA;
    if (escape_window())
        return K_VANILLA;
#if AOF_SHIP_DEPART
    return swap ? K_SHIP : K_SHIP_NO_SWAP;
#else
    return swap ? K_SHIP_STAY : K_VANILLA;
#endif
}

/* swap_hooks.s, TextDrawMessageBanner's entry (id, the banner's graphics slot, the stage 7..0): 1 = our text is drawn
 * (the routine returns), 0 = vanilla's stage. */
u32 fusion_prompt_text(u32 id, u32 slot, u32 stage)
{
    u16_t t[96];
    const u16_t *p = t;

    (void)slot;
    id &= 0xFF;
    stage &= 0xFF;
#if AOF_GOAL_FUSION
#ifndef FUSION_MUT_DESTRUCT_EVERY_STAGE
    if (stage == 7)
#endif
        fusion_goal_banner(id);                        /* R2: world flag bit 1 at the destruct sequence's banner */
#endif
    if (id != MSG_SAVE)
        return 0;
    if (stage == 7)
        KIND = (u8)prompt_kind();
    if (KIND == K_VANILLA || KIND >= K_COUNT || (stage != 4 && stage != 5))
        return 0;
    build(&PROMPTS[KIND], t);
    TextDrawLocationTextCharacters(stage == 5 ? 1 : 2, &p);
    return 1;
}

/* The cursor's banner, when it is our prompt's. */
static volatile u8 *our_banner(volatile u8 *c)
{
    volatile u8 *b = sprite_at(SP_PRIMARY(c));

    if (KIND == K_VANILLA || KIND >= K_COUNT || SP_ROOM_SLOT(b) != MSG_SAVE)
        return 0;
    return b;
}

/* swap_hooks.s, SaveYesNoCursor's entry: 0 = vanilla's routine; 1 = done here (the routine returns); 2 = vanilla's
 * routine, then fusion_prompt_cursor_placed (its first frame, which places the cursor). */
u32 fusion_prompt_cursor(void)
{
    volatile u8 *c = gCurrentSprite, *b = our_banner(gCurrentSprite);
    const struct Prompt *pr;
    u32 pos[3], n, i, in = gChangedInput, a;

    if (b == 0)
        return 0;
    if (SP_POSE(c) == 0)
        return 2;
    if (SP_POSE(c) != CURSOR_ANSWERING)
        return 0;                                      /* the save's stages 0x38-0x3C: vanilla's */
    pr = &PROMPTS[KIND];
    n = layout(pr, pos);
    SP_IGNORE_SAMUS(c) = 1;                            /* as the routine does on every frame */
    for (i = 0; i < n && SP_X(c) != pos[i] - CURSOR_DX; i++)
        ;
    if (i == n) {
        i = 0;
        SP_X(c) = (u16)(pos[0] - CURSOR_DX);
    }
    if (in & KEY_LEFT) {
        if (i > 0) {
            SoundPlay(SOUND_CURSOR_MOVE);
            SP_X(c) = (u16)(pos[i - 1] - CURSOR_DX);
        }
        return 1;
    }
    if (in & KEY_RIGHT) {
        if (i + 1 < n) {
            SoundPlay(SOUND_CURSOR_MOVE);
            SP_X(c) = (u16)(pos[i + 1] - CURSOR_DX);
        }
        return 1;
    }
    if (in & KEY_A)
        a = pr->answer[i];
    else if ((in & KEY_B) && pr->cancel)
        a = A_CANCEL;
    else
        return 1;
    SoundPlay(SOUND_CURSOR_ANSWER);
    SP_POSE(b) = BANNER_REMOVAL_INIT;
    if (a == A_SAVE) {
        fusion_quicksave(0);                           /* Sram_QuickSave(0), vanilla's Yes */
        SP_POSE(c) = CURSOR_SAVING;
        return 1;
    }
#ifdef FUSION_MUT_PROMPT_SWAP_IS_CANCEL
    if (a == A_SWAP)
        a = A_CANCEL;
#endif
    SP_WORK2(b) = (u8)a;
    SP_STATUS(c) = 0;
    return 1;
}

/* After vanilla's first frame of the cursor (its set-up, which puts it on Yes): on our first answer. */
void fusion_prompt_cursor_placed(void)
{
    u32 pos[3];

    if (our_banner(gCurrentSprite) == 0)
        return;
    layout(&PROMPTS[KIND], pos);
    SP_X(gCurrentSprite) = (u16)(pos[0] - CURSOR_DX);
}

/* Start the swap: an exit's fade, with the resume entry as the exit's target (fusion_leave does the rest). */
static void fusion_station_swap(void)
{
    STATE[0] = 1;
    STATE[2]++;
    fusion_xing_exit = 0x10000u | KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_RESUME);
    gSubGameMode1 = SUB_GAME_MODE_LOADING_ROOM;
    ColorFadingStart(COLOR_FADING_BLACK);
    ColorEffectCopyPalramToEwramPal2And1();
    FadeAllSounds(SWAP_SOUND_FADE);
}

enum { STATION_SAVE = 0, STATION_CANCEL = 1, STATION_SWAP = 2 };   /* swap_hooks.s fusion_station_answer_hook */

/* swap_hooks.s, at SavePlatformSpawnSavePrompt's read of the banner's answer (`a`, its work2): STATION_SAVE (the
 * vanilla yes path; Fusion's banner has already saved), STATION_CANCEL (the vanilla no path) or STATION_SWAP (the swap
 * has begun; the no path then lets the pad go while the picture darkens). A swap the seed's rule does not allow is a
 * Cancel (it is never offered then). */
u32 fusion_station_answer(u32 a)
{
    a &= 0xFF;
    if (a == A_SAVE)
        return STATION_SAVE;
    if (a == A_SWAP && SWAP_OFFERED()) {
        fusion_station_swap();
        return STATION_SWAP;
    }
    return STATION_CANCEL;
}

/* GunshipSavePrompt (0x0801FEC0, patch swap-ship-prompt: a long jump to here, the routine's whole body): the ship
 * waits while the "Save data?" banner is up (its slot in the ship's work1), then reads its answer. Vanilla's two:
 * Yes (1) shows "saved" (pose 0x3B); anything else lets her go (pose 0x18, the ship's navigation screen: the pause
 * screen's flag 3 and the next sub-mode). Ours: Swap (2) begins the swap (fusion_station_swap, the ship held while the
 * picture darkens); Return to castle (3) begins the departure (crossing.c fusion_ship_depart). mf gunship.c. */
void fusion_gunship_save_prompt(void)
{
    volatile u8 *g = gCurrentSprite, *b;
    u32 a;

    SP_STATUS(g) |= STATUS_SAMUS_DETECTED;
    if (STATE[0])
        return;                                        /* a swap's fade is under way */
#if AOF_SHIP_DEPART
    if (fusion_ship_departing())
        return;                                        /* the departure's fade */
#endif
    b = sprite_at(SP_WORK1(g));
    if (escape_window()) {
        /* From the destruct sequence to the Omega the ship saves nothing and offers nothing (option B): the banner
         * GunshipRefill has just spawned is ended before its pop-up has drawn anything (its first 8 frames draw no
         * picture, mf MessageBannerPopUp; this is the frame after its spawn), and she is let go as after vanilla's No.
         * Measured: with the event poked to 0x67 the ship still takes her and asks (tools/spikes/swap/ship_probe.py
         * window), so Fusion's own rule does not cover the ship. */
        if (SP_WORK1(g) < SPRITE_COUNT && SP_ROOM_SLOT(b) == MSG_SAVE)
            SP_STATUS(b) = 0;
        SP_POSE(g) = GUNSHIP_NAVIGATION;
        gPauseScreenFlag = 3;
        gSubGameMode1++;
        return;
    }
    if (SP_STATUS(b) != 0)
        return;
    a = SP_WORK2(b);
    if (a == A_SAVE) {
        SP_POSE(g) = GUNSHIP_SAVED_PROMPT;
        return;
    }
    if (a == A_SWAP && SWAP_OFFERED() && !escape_window()) {
        fusion_station_swap();
        return;
    }
#if AOF_SHIP_DEPART
    if (a == A_DEPART && !escape_window() && fusion_ship_depart())
        return;
#endif
    SP_POSE(g) = GUNSHIP_NAVIGATION;
    gPauseScreenFlag = 3;
    gSubGameMode1++;
}

#endif
