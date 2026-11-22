/* gomode.c - the goal on the station side (round R2, lane GF; docs/design/m14-goal-station.md). Images with
 * AOF_GOAL_FUSION only (build_combined.py: every image made from a seed, and the Samus playtest mode's, on a MARS
 * base). All addresses are VANILLA Fusion addresses unless marked "MARS address".
 *
 * The lead (2026-11-21): "Either Graham or the Metroid hunt can come first or be intermixed, and the Mimic fight
 * go-mode will not trigger until both and all are finished"; "The player will not be able to return to the rest of the
 * Garden, castle, or station, once they've initiated the destruct sequence on the station".
 *
 * 1. Go mode (m14-goal-station.md 2). MARS's go mode is its Metroid count alone: CheckEvent's case 0x63 (the Operations
 *    Deck's go-mode room state S0-0D => S0-55, the event's spritesets, the go-mode music) and @CheckSaxShouldSpawn (the
 *    SA-X boss's wake, called at MARS address 0x0801A916) compare MARS's PermanentUpgrades_InfantMetroids with the byte
 *    at RequiredMetroidCount (mars-fusion-asm nonlinear/room-states.s, bosses.s). Their literal-pool words are pointed
 *    at fusion_goal_required (patches fusion-mars-req-metroids-event and -sax): the seed's required count when Graham
 *    has been defeated or the seed does not ask for him, else 0xFF, which no count reaches (the count is a byte of at
 *    most 20, and both compare the two as values 0-255 in registers). The three reads that only show the count (the
 *    Metroid pickup's message in common.s and messages.s, the pause screen's in item-select.s) are pointed at
 *    fusion_goal_shown, the seed's required count itself, so the station never names 255. Both bytes are set at every
 *    Fusion start-up with an entry (fusion_arrive calls fusion_goal_arrive first): Graham can be defeated only in the
 *    castle, so the condition cannot change while the hero is on the station. The table is the seed region's
 *    station_goal (tools/rando/patch/goal_fusion.py); a table of another version closes go mode (0xFF).
 *    The message's total ("the last Infant Metroid" at that count; MARS's TotalMetroidCount, which MARS's patcher sets
 *    to the Metroids it places among the station's own locations) is the seed's count itself in images made from a
 *    SeedSpec: patch fusion-mars-total-metroids-message points common.s's literal at the table's +2 (ROM), so a
 *    Metroid placed in the castle (one pool) still counts. No code here.
 * 2. The destruct sequence (m14-goal-station.md 3). OperationsRoomPadStartEscape (mf operations_room_pad.c, 0x08039C1C;
 *    MARS keeps it, only its EventCheckAdvance becomes MARS's SetEvent at 0x08039C42) sets event 0x67
 *    (EVENT_ORBIT_CHANGE_IMPLEMENTED) and spawns message banner 0xB in the same frame. The banner's text hook (lane
 *    S2's TextDrawMessageBanner entry, swap.c fusion_prompt_text) calls fusion_goal_banner at the banner's first
 *    stage: with the event at 0x67 or later it sets world flag bit 1 (KERNEL_WORLD_DESTRUCT) in the live block, once.
 * 3. The point of no return. From event 0x67 on, every area connection the hero touches on the station (a crossing end
 *    or Fusion's own elevator, tube or passage) leads back to where it was: crossing.c fusion_try_exit sends it to the
 *    arrival of that same end (fusion_goal_closed_target), so the hero stays in the Main Deck, where the way to the
 *    Omega is (the Operations Deck and the docking bay are Main Deck rooms, reached without an area connection).
 *    No save and no swap until the Omega is defeated: Fusion's own rule at the save pads, and the ship's (swap.c
 *    escape_window), as built in R1.
 * 4. The flight after the Omega (crossing.c fusion_mode_depart_frame): world flag bits 1 and 2 at its first frame.
 * 5. No swap from the mimic's defeat until the Omega's (the lead, 2026-11-22: "You shouldn't be able to swap characters
 *    between the SA-X/SO-X and Omega fights"; m14-goal-station.md 8). MARS records the mimic's defeat as its story
 *    flag SaxDefeated (MiscProgress +0x0C bit 8, MARS RAM 0x030006B8; nonlinear/bosses.s @SetSaxDefeatedFlag, which
 *    replaces vanilla's EventCheckAdvance(EVENT_SA_X_DEFEATED) in BeamCoreXFlee at 0x0802DF90: the blue core X's
 *    flight, Fusion's own step after the SA-X boss, for Samus and for Soma, whose mimic ends through Fusion's own
 *    SaXBoss). That flag is Fusion's own state, saved and restored with its file, so the station asks it where a swap
 *    could be offered (swap.c: the stations' prompt and the ship's) and offers none from then until event 0x6C (the
 *    Omega defeated). For the castle, world flag bit 3 (KERNEL_WORLD_MIMIC) is set the first time the flag is seen:
 *    at such a prompt and at every write of Fusion's live copy (crossing.c fusion_store_live: every way out of
 *    Fusion, a crossing, a swap, the ship's departure, the flight), so it is in the live block before the hero can be
 *    anywhere else; Aria's statues (src/aria/swap.c) offer no swap while bit 3 is set and bit 2 (the flight after the
 *    Omega) is not. No patch site: there is no banner after the mimic's defeat to hook (mf beam_core_x.c), and the
 *    flag is read where it matters. Saving keeps its rules.
 * 6. The Metroid message says "Defeat Graham." while he is still to be beaten (below, fusion_goal_item_text).
 *
 * RAM: fusion_goal_required and fusion_goal_shown, EWRAM 0x020334F9 and 0x020334FA (the Fusion unit's own slice
 * 0x020334F0-0x020334FF, symbols.txt; granted to lane GF in R2-ram.md); Fusion's start-up zero-fills them.
 *
 * Breakages for the checks (tools/emu_checks/goal_station.py): FUSION_MUT_GOAL_NO_GRAHAM (go mode on the Metroids
 * alone, MARS's rule), FUSION_MUT_GOAL_NO_METROIDS (on Graham alone), FUSION_MUT_PONR_OPEN (the area connections stay
 * open after the destruct sequence), FUSION_MUT_NO_DESTRUCT_FLAG (bit 1 never set), FUSION_MUT_DESTRUCT_ANY_BANNER (bit
 * 1 at any banner, the event not asked), FUSION_MUT_DESTRUCT_EVERY_STAGE (written at every stage of the banner, not
 * once), FUSION_MUT_MIMIC_SWAP (a swap still offered after the mimic), FUSION_MUT_NO_MIMIC_FLAG (world bit 3 never
 * set), FUSION_MUT_GOAL_NO_GRAHAM_TEXT (MARS's "Return to Operations Deck." while Graham is still to be beaten). */
#include "kernel.h"
#include "crossings.h"

#if AOF_GOAL_FUSION

extern volatile u8 fusion_goal_required, fusion_goal_shown;   /* symbols.txt: the unit's EWRAM slice */
extern volatile u8 gEventCounter;

#define GOAL_CLOSED 0xFF                       /* no Metroid count reaches it */
#define EVENT_ORBIT_CHANGE 0x67                /* EVENT_ORBIT_CHANGE_IMPLEMENTED (MARS's Event_EscapeSequence) */
#define MSG_DESTRUCT 0x0B                      /* OperationsRoomPadStartEscape's TrySpawnMessageBanner(11) */
#define EVENT_OMEGA_DEFEATED 0x6C              /* EVENT_OMEGA_METROID_DEFEATED */
#define MARS_STORY_FLAGS (*(volatile u16 *)(0x030006AC + 0x0C))   /* MARS MiscProgress_StoryFlags (structs.inc) */
#define MARS_STORY_SAX_DEFEATED (1u << 8)      /* MARS StoryFlag_SaxDefeated (enums.inc) */

/* The seed region's table (layout.json seed.tables station_goal; tools/rando/patch/goal_fusion.py FIELDS). */
#define T_VERSION  (*(const volatile u8 *)AOF_SEED_STATION_GOAL_VERSION)
#define T_FLAGS    (*(const volatile u8 *)AOF_SEED_STATION_GOAL_FLAGS)
#define T_REQUIRED (*(const volatile u8 *)AOF_SEED_STATION_GOAL_REQUIRED)

/* At every Fusion start-up with an entry (crossing.c fusion_arrive, before anything else): the two counts MARS's go
 * mode and its displays read. */
void fusion_goal_arrive(void)
{
    u32 req = GOAL_CLOSED, shown = GOAL_CLOSED;

    if (T_VERSION == AOF_SEED_GOAL_TABLE_VERSION) {
        shown = req = T_REQUIRED;
#ifdef FUSION_MUT_GOAL_NO_METROIDS
        req = 0;
#endif
#ifndef FUSION_MUT_GOAL_NO_GRAHAM
        if ((T_FLAGS & AOF_SEED_GOAL_GRAHAM) && !(kernel_world_flags() & KERNEL_WORLD_GRAHAM))
            req = GOAL_CLOSED;
#endif
    }
    fusion_goal_required = (u8)req;
    fusion_goal_shown = (u8)shown;
}

/* swap.c fusion_prompt_text, at a message banner's first stage (7): the destruct sequence's banner sets bit 1. */
void fusion_goal_banner(u32 id)
{
#ifndef FUSION_MUT_NO_DESTRUCT_FLAG
#ifdef FUSION_MUT_DESTRUCT_ANY_BANNER
    (void)id;
#else
    if ((id & 0xFF) != MSG_DESTRUCT || gEventCounter < EVENT_ORBIT_CHANGE)
        return;
#endif
#ifndef FUSION_MUT_DESTRUCT_EVERY_STAGE
    if (!(kernel_world_flags() & KERNEL_WORLD_DESTRUCT))
#endif
        kernel_world_set(KERNEL_ENGINE_FUSION, KERNEL_WORLD_DESTRUCT);
#else
    (void)id;
#endif
}

/* 5: 1 once the mimic is beaten (MARS's story flag), and then world flag bit 3 is in the live block. crossing.c
 * fusion_store_live and swap.c call it; it reads the chip only once the flag is set. */
u32 fusion_goal_mimic_seen(void)
{
    if (!(MARS_STORY_FLAGS & MARS_STORY_SAX_DEFEATED))
        return 0;
#ifndef FUSION_MUT_NO_MIMIC_FLAG
    if (!(kernel_world_flags() & KERNEL_WORLD_MIMIC))
        kernel_world_set(KERNEL_ENGINE_FUSION, KERNEL_WORLD_MIMIC);
#endif
    return 1;
}

/* 5: 1 while no swap may be offered on the station: from the mimic's defeat until the Omega's. */
u32 fusion_goal_swap_locked(void)
{
#ifdef FUSION_MUT_MIMIC_SWAP
    return 0;
#endif
    return fusion_goal_mimic_seen() && gEventCounter < EVENT_OMEGA_DEFEATED;
}

/* crossing.c fusion_try_exit, for the area connection door `door` of (area, room) the hero touches: from the destruct
 * sequence on, the arrival of that same end (the hero goes back to where it was); CROSSING_NO_ARRIVAL before it, or if
 * no arrival names that door (then the door does what it did). */
u32 fusion_goal_closed_target(u32 area, u32 room, u32 door)
{
    u32 n;

#ifdef FUSION_MUT_PONR_OPEN
    return CROSSING_NO_ARRIVAL;
#endif
    if (gEventCounter < EVENT_ORBIT_CHANGE)
        return CROSSING_NO_ARRIVAL;
    for (n = 0; n < fusion_arrival_count; n++) {
        const struct FusionArrival *a = &fusion_arrivals[n];
        if (a->area == area && a->room == room && a->door == door)
            return a->id;
    }
    return CROSSING_NO_ARRIVAL;
}

/* 6. The Metroid message while Graham is still to be beaten (the lead, 2026-11-22, question 1: "Yes";
 *    m14-goal-station.md 2.1). MARS's messages "Enough Infant Metroids found." and "Found the last Infant Metroid."
 *    (Message_SufficientInfantMetroids 0x1A, Message_LastInfantMetroid 0x1B, nonlinear/messages/english-messages.s)
 *    both say "Return to Operations Deck." on their second line. While the seed asks for Graham and he is not yet
 *    defeated, that line is "Defeat Graham." instead: go mode waits for him (section 1). MARS's item box is Fusion's
 *    message banner of roomSlot 0 (mf message_banner.c), drawn by TextDisplayMessage(gfxSlot, stage) (0x080798E0; MARS
 *    takes its index from LastAbility, 0x080798F8); stage 4 draws the second line through MARS's RenderMessage (the
 *    same address as vanilla's TextDrawLocationTextCharacters, the same codes). Patch fusion-goal-item-text enters
 *    fusion_goal_item_text_entry at the routine's entry; at stage 4 of those two messages, with Graham pending
 *    (fusion_goal_required at GOAL_CLOSED while the table is valid, so fusion_goal_shown is not), our line is drawn
 *    there, in Fusion's own character codes, centred by Fusion's own glyph widths, and the routine returns, as
 *    vanilla's stage 4 does after its one call. Images made from a SeedSpec only (AOF_GOAL_SEED): only a seed asks for
 *    Graham. Breakage FUSION_MUT_GOAL_NO_GRAHAM_TEXT: MARS's line always. */
#if AOF_GOAL_SEED
#define LAST_ABILITY (*(volatile u8 *)0x0300001B)  /* MARS LastAbility (inc/structs.inc): the item box's message */
#define MSG_SUFFICIENT_METROIDS 0x1A
#define MSG_LAST_METROID 0x1B
#define STAGE_LINE_2 4
#define F_NEW_LINE 0xFE00
#define F_END 0xFF00
#define F_ADVANCE 0x8000                       /* MARS's 0x80nn: x += nn (nonlinear/messages.s) */
#define BOX_W 224                              /* the banner's line, 28 tiles (its DMA of 0xE0 words a row) */

extern u32 TextGetCharacterWidth(u32 c);
extern void TextDrawLocationTextCharacters(u32 line, const u16 **pp);

static const char T_DEFEAT_GRAHAM[] = "Defeat Graham.";

/* Fusion's character code of a letter, space or full stop (swap.c's fcode, the part this line needs). */
static u32 goal_fcode(u32 c)
{
    if (c >= 0x20 && c < 0x40)
        return c + 0x20;
    if (c >= 'A' && c <= 'Z')
        return c + 0x40;
    if (c >= 'a' && c <= 'z')
        return c + 0x60;
    return 0;
}

/* From fusion_goal_item_text_entry: 1 = the second line is drawn here (the routine returns), 0 = MARS's stage. */
u32 fusion_goal_item_text(u32 slot, u32 stage)
{
    u16 t[4 + sizeof T_DEFEAT_GRAHAM];
    const u16 *p = t;
    u32 n = 0, w = 0, i, msg = LAST_ABILITY;

    (void)slot;
    if ((stage & 0xFF) != STAGE_LINE_2 || (msg != MSG_SUFFICIENT_METROIDS && msg != MSG_LAST_METROID))
        return 0;
    if (fusion_goal_required != GOAL_CLOSED || fusion_goal_shown == GOAL_CLOSED)
        return 0;                                  /* Graham defeated, not asked for, or no valid table */
#ifdef FUSION_MUT_GOAL_NO_GRAHAM_TEXT
    return 0;
#endif
    for (i = 0; T_DEFEAT_GRAHAM[i]; i++)
        w += TextGetCharacterWidth(goal_fcode((u8)T_DEFEAT_GRAHAM[i]));
    t[n++] = F_NEW_LINE;                           /* line 2 is what follows the first new line */
    t[n++] = (u16)(F_ADVANCE | (w < BOX_W ? (BOX_W - w) / 2 : 0));
    for (i = 0; T_DEFEAT_GRAHAM[i]; i++)
        t[n++] = (u16)goal_fcode((u8)T_DEFEAT_GRAHAM[i]);
    t[n] = F_END;
    TextDrawLocationTextCharacters(2, &p);
    return 1;
}

/* Patch fusion-goal-item-text (TextDisplayMessage 0x080798E0, its first eight bytes: push {r4-r7, lr}; sub sp, #8;
 * lsls r0, r0, #24; lsrs r5, r0, #24), r3 free at the entry (written at 0x080798EA before it is read). */
__attribute__((naked)) void fusion_goal_item_text_entry(void)
{
    __asm__ volatile(
        "push {r0, r1, lr}\n"
        "ldr r3, =fusion_goal_item_text\n"
        "bl 9f\n"
        "cmp r0, #0\n"
        "pop {r0, r1}\n"
        "pop {r3}\n"
        "mov lr, r3\n"                             /* flags kept: pop and a high-register mov set none */
        "bne 1f\n"
        "push {r4, r5, r6, r7, lr}\n"
        "sub sp, #8\n"
        "lsl r0, r0, #24\n"
        "lsr r5, r0, #24\n"
        "ldr r3, =fusion_text_display_resume\n"
        "bx r3\n"
        "1: bx lr\n"
        "9: bx r3\n"
        ".ltorg\n");
}
#endif /* AOF_GOAL_SEED */

#endif
