/* crossing.c - Aria's crossing ends (M1 prototype): the arrival (entry) hook and the exit lookup.
 *
 * Design, evidence and measurements: docs/design/m1-aria-track.md. All addresses here are VANILLA Aria addresses;
 * every engine symbol is named in symbols.txt and translated by the build.
 *
 * Arrival. Aria's start-up runs as from power-on. Two hooks act only when an Aria arrival 1..N is pending:
 *  - aria_boot_blank_hook (hooks.s, prologue of sub_080006CC, the once-per-boot set-up before the main loop) darkens
 *    the hardware blend registers before that function loads a palette whose colour 0 is white, so the backdrop
 *    stays black. It only peeks at the token.
 *  - The dispatcher's (GameModeUpdate, 0x08000500) jump-table entry for game mode 0xD (reset, 0x08000558), the first
 *    mode of every boot, points at aria_mode_reset_case (hooks.s), which calls aria_mode_reset() below on the first
 *    main-loop pass. It takes the pending arrival from the kernel once. With an Aria arrival it sets up what the
 *    vanilla new-game path sets up (the intro cutscene's hand-off to mode 4, sub_08008ED0), with the arrival's room,
 *    camera and position instead of room 00-00, marks the opening scenes as seen, keeps the screen black and
 *    switches to game mode 4 (in game). Mode 4 then loads the room and fades it in through its own code.
 * Otherwise the vanilla reset state runs (licence logo, Konami logo, title); with the save layer, the live copies
 * the kernel no longer flags valid are first cleared, so that Aria's file select cannot offer them
 * (aria_hide_stale_live_copies).
 *
 * Facing. The player entity does not exist yet when the arrival is set up. Mode 4 creates it through the
 * character-init table (entry 0 at 0x084F10AC, patched to aria_player_init). The arrival leaves its local index in
 * the game-mode stage byte, which game mode 4 does not use, and aria_player_init applies the arrival's facing and
 * clears the byte back to the 0 a normal mode change leaves there.
 *
 * Exit. hooks.s cuts into the door loader (0x080104C8) after the door record has been chosen and asks
 * aria_exit_target() for that record's crossing target. Doors that are not listed return CROSSING_NO_ARRIVAL and the
 * vanilla path continues unchanged; a linked door jumps to aria_leave(), which saves the live copy and hands over.
 *
 * Progress (docs/design/m1-shared-save.md section 12, m1-aria-track.md section 11). The live copy of adventure file f
 * is Aria's slot 2f + 1, written and read by Aria's own slot routines (through the kernel's save layer, which moves it
 * into Aria's window on the chip). Leaving through a crossing, aria_leave() writes Soma's complete current state
 * there, as he is (no statue healing), and the kernel's directory then says it is valid. Arriving, aria_mode_reset()
 * resumes from it when the directory says so, and otherwise starts the fresh game as before. The position always
 * comes from the arrival record. "The file in use" of a game that began at an arrival is the kernel's active file:
 * the arrival sets Aria's currentSaveSlot to 2f, so the statue then saves to that file's committed slot 2f.
 *
 * Save points, death, reset (m1-aria-track.md section 12; kernel contract m1-front-end.md section 13). In a boot of the
 * kernel's adventure (an arrival or the continue entry, aria_adventure_word): a statue save is a kernel commit
 * (aria_native_save, hook A5), a death calls kernel_restore_entry instead of GAME OVER, Aria's logo, title and file
 * select modes call kernel_reset_entry (aria_mode_guard), SLEEP is refused (hooks.s aria_sleep_gate), and the
 * continue entry loads the committed slot at the save's position (aria_continue). Any other boot is vanilla Aria.
 */
#include "kernel.h"
#include "crossings.h"

/* Engine code (symbols.txt). */
s32 aria_reset_update(void);
s32 aria_load_slot(s32 slot);
u32 aria_save_slot_raw(s32 slot);           /* hooks.s: vanilla SaveData_SaveSlotToSram, past the A5 longjump */
u32 *aria_room_pointer(s32 area, s32 room);
s32 aria_konami_update(void);
s32 aria_title_update(void);
s32 aria_menu_update(void);
s32 aria_game_over_update(void);
s32 aria_clear_slot(s32 slot);
s32 aria_slot_header(s32 slot, s32 index);
void aria_new_game_player(void);
void aria_set_event_flag(s32 flag);
void aria_soma_init(void *entity);
void aria_statue_position(void *unk60);     /* lane S, R1: the statue save's spot and summary (swap) */
void aria_statue_summary(void *unk60);
void aria_dg_boot(void);                    /* doppel.c (Lane D) */
void aria_dg_status(u8 *st);

/* Engine RAM (symbols.txt). */
extern volatile u8 aria_game_mode, aria_game_mode_stage, aria_game_mode_sub;
extern volatile u8 aria_cur_sector, aria_cur_room;
extern volatile u16 aria_entry_cam_x, aria_entry_cam_y;
extern volatile s16 aria_entry_x, aria_entry_y;
extern volatile u32 aria_entry_room;
extern volatile u8 aria_file_flags;
extern volatile u8 aria_player_flags58;
extern volatile u8 aria_equipped_red_soul;
extern volatile u8 aria_soul_counts[];
extern volatile u16 aria_disp_bldcnt, aria_disp_bldy;
extern volatile u8 aria_current_save_slot;
extern volatile u32 aria_cleared_flags;
extern u32 aria_slot_part2[], aria_player_block[], aria_file_header1[];
extern const u32 aria_soma_start_count;          /* m5: generated (build_combined.py soma_start_asm) */
extern const unsigned short aria_soma_start[];   /* pairs: player block offset, byte */
extern volatile u32 aria_adventure_word;

#define GAME_MODE_SAME_MODE (-1)
#define GAME_MODE_KONAMI_LOGO 0
#define GAME_MODE_TITLE 1
#define GAME_MODE_FILE_SELECT 2
#define GAME_MODE_IN_GAME 4
#define GAME_MODE_GAME_OVER 5
#define ARIA_ADVENTURE_MAGIC 0x41466F41u /* "AoFA" in aria_adventure_word (same value in hooks.s) */
#define ARIA_SAVE_REFUSED 1u             /* a "failing address" for a native write this unit refuses (never 0) */
#define EVENT_OPENING_SEEN 0x20        /* set by the opening scenes in 00-00 (measured; docs/design/m1-aria-track.md) */
#define OPENING_RED_SOUL 1             /* equipped red soul after the opening (1-based) */
#define OPENING_SOUL_COUNT 1           /* count of soul 0 after the opening */
#define FILE_FLAGS_NEW_GAME 0x08      /* bits 3-5 = 1: "NEW GAME" on an empty file (cvaos sub_08007204) */
#define FILE_FLAGS_LOADED 0x10        /* bits 3-5 = 2: the file-select cursor on a used file, as a load leaves them */
#define FILE_FLAGS_MASK 0x38
#define SLOT_PART2_WORDS ((0x380 - 0x94) / 4)  /* 0x02000094-0x0200037F: slot pieces 2 and 3 */
#define PLAYER_BLOCK_WORDS (0x190 / 4)        /* 0x0201325C-0x020133EB: slot piece 1 */
#define COMMITTED_SLOT(file) (2 * (file))     /* the file's own save (statue), Aria slot 2f */
#define LIVE_SLOT(file) (2 * (file) + 1)      /* the file's live copy, Aria slot 2f + 1 */
#define HEADER_WORDS (0x20 / 4)
#define HEADER_PLAY_TIME 6                    /* word 6 of a slot header = the play time (0x020000AC) */
#define BLDCNT_ALL_DARKEN 0x00FF       /* every layer and the backdrop as first target, brightness decrease */
#define BLDY_MAX 16
#define FLIP_LEFT 0x40
#define ARRIVAL_MARK 0x80              /* stage byte = ARRIVAL_MARK | local index while an arrival is pending */

#if AOF_ARRIVALS_ARIA > 0x7F
#error "the arrival marker holds local indexes up to 0x7F"
#endif

/* The lead's directive of 2026-11-14, after a deleted scene left the HUD and the music broken: "the Fuse rando
 * simply immobilizes Soma during cutscenes, but uses the New Game+ behavior where all cutscenes can be skipped by
 * pressing start". That skip is Aria's own: its scene update lets START end a scene only when bit 1 of this word
 * is set, which Aria reads from the global save area and sets when a file is cleared. Bit 0, the other half of
 * what clearing a file sets, is left alone: it is what the title and file select read, and this image has
 * neither.
 *
 * Called at **every** entry into the adventure's play, so that a scene can always be ended with START whichever
 * hero is in play and however the boot began. Aria's start-up zeroes all of gEwramData (sub_080006CC), so a boot
 * that continues a checkpoint or resumes a suspend starts with the bit clear exactly as an arrival boot does, and
 * until 2026-11-15 only the arrival set it: the lead met a scene that no number of STARTs would end after a death
 * ("I've lost the ability to skip cutscenes with start, leading to a softlock in clock tower"; m5 40, measured by
 * samus-scenes C). ARIA_MUT_NO_CONTINUE_SKIP is that bug, for the check's mutation; ARIA_MUT_NO_SCENE_SKIP leaves
 * the bit clear everywhere. */
static void aria_scene_skip_on(void)
{
#ifndef ARIA_MUT_NO_SCENE_SKIP
    aria_cleared_flags |= 2;
#endif
}

/* Resume from the live copy of `file`: Aria's own slot load (SaveData_LoadSlotFromSram), which restores everything a
 * slot holds: the player block (level, HP, MP, experience, gold, items, equipment, souls and their counts, buttons)
 * and EWRAM 0x02000094-0x0200037F (file name, sector/room, play time, map, event flags, warp rooms). Returns 1 when
 * loaded. A copy that is flagged valid but does not load (a damaged chip) leaves the slot areas as Aria's start-up
 * left them (zero: sub_080006CC clears gEwramData), so the fresh game below starts exactly as it does without one. */
static unsigned aria_resume(unsigned file)
{
    unsigned i;

    if (!AOF_SAVE_LAYER || !kernel_save_live_valid(KERNEL_ENGINE_ARIA))
        return 0;
    if (aria_load_slot(LIVE_SLOT(file)))
        return 1;
    for (i = 0; i < SLOT_PART2_WORDS; i++)
        aria_slot_part2[i] = 0;
    for (i = 0; i < PLAYER_BLOCK_WORDS; i++)
        aria_player_block[i] = 0;
    return 0;
}

extern volatile u8 aria_swap_state[];          /* swap.c's state (lane S's RAM): +5 the landing's phase (lane S2) */
#define aria_swap_state_landing aria_swap_state[5]

static void aria_arrive(unsigned local, const struct AriaArrival *a)
{
    /* Without the save layer (--no-save-layer: frame-exact comparisons with vanilla) the chip is not shared, so
     * this unit neither reads nor writes it: every arrival is fresh and on file 1, as before the save layer. */
    unsigned file = AOF_SAVE_LAYER ? kernel_save_active_file() : 0;

    if (aria_resume(file)) {
        /* What a load from the file select leaves in the file flags. Mode 4 sees level != 0 and keeps the loaded
         * player (sub_0800C5D8 calls the new-game set-up only for level 0). */
        aria_file_flags = (aria_file_flags & ~FILE_FLAGS_MASK) | FILE_FLAGS_LOADED;
    } else {
        /* What the new-game path does after name entry and the intro (cvaos sub_08008ED0), with the arrival's
         * room: level 1 kit, souls, HP/MP, default buttons; then the room the in-game mode loads. */
        aria_new_game_player();
        aria_file_flags = (aria_file_flags & ~FILE_FLAGS_MASK) | FILE_FLAGS_NEW_GAME;
        /* What the opening scenes in 00-00 leave behind (measured on vanilla, docs/design/m1-aria-track.md): event
         * flag 0x20 and the first red soul, owned once and equipped. Mode 4 recomputes the stats when it loads the
         * room. */
        /* m7 (the Samus playtest mode, docs/design/m7-samus-mode.md 1): an arrival whose record says `opening`
         * leaves them unseen, so that Aria plays them itself: the castle's start, where vanilla's new game puts the
         * hero after the prologue. ARIA_MUT_OPENING_SEEN (a check's breakage) marks them seen there as well. */
#ifndef ARIA_MUT_OPENING_SEEN
        if (!a->opening)
#endif
        {
            aria_set_event_flag(EVENT_OPENING_SEEN);
#if !AOF_ONE_POOL || defined(ARIA_MUT_OPENING_SOUL)    /* lane PB: no opening soul in the randomizer (below) */
            aria_soul_counts[0] = (aria_soul_counts[0] & 0xF0) | OPENING_SOUL_COUNT;
            aria_equipped_red_soul = OPENING_RED_SOUL;
#endif
        }
        /* m5: the image's Soma start (data: tools/build_combined.py --soma-start, the demo images' seeds/
         * soma-demo-100.json; an empty table elsewhere): byte writes on the player block, only when Soma is the hero
         * of this new game. A new game that a Samus first visit starts here keeps Aria's own. */
        if (kernel_hero_active() == KERNEL_HERO_SOMA) {
            unsigned i;
            for (i = 0; i < aria_soma_start_count; i++)
                ((volatile u8 *)aria_player_block)[aria_soma_start[2 * i]] = (u8)aria_soma_start[2 * i + 1];
        }
    }
    aria_scene_skip_on();
    /* The file in use is the kernel's active file (decision D5): the statue saves to its committed slot. */
    aria_current_save_slot = COMMITTED_SLOT(file);
    /* The position always comes from the arrival record, never from the save. */
    aria_cur_sector = a->cur_sector;
    aria_cur_room = a->cur_room;
    aria_entry_cam_x = a->cam_x;
    aria_entry_cam_y = a->cam_y;
    aria_entry_x = a->x;
    aria_entry_y = a->y;
    aria_entry_room = a->room;
    /* Black until mode 4 fades the room in (as the intro leaves it: brightness decrease at maximum). */
    aria_disp_bldcnt = BLDCNT_ALL_DARKEN;
    aria_disp_bldy = BLDY_MAX;
    aria_game_mode = GAME_MODE_IN_GAME;
    aria_game_mode_stage = ARRIVAL_MARK | local;
    aria_game_mode_sub = 0;
#if AOF_HERO_UNITS && AOF_SAVE_LAYER
    /* R1, lane S2: the ship's landing after the Omega (record field "commit"): the castle asks "Swap characters?"
     * once the hero is in play, and saves there (swap.c aria_landing_frame). Every other arrival never commits.
     * ARIA_MUT_COMMIT_ORDINARY (a check's breakage): every arrival acts as the landing. */
#ifdef ARIA_MUT_COMMIT_ORDINARY
    aria_swap_state_landing = 1;
#else
    aria_swap_state_landing = a->commit ? 1 : 0;
#endif
#endif
}

/* Is this boot part of the kernel's adventure? Set on the first main-loop pass of a boot that took an arrival or the
 * continue entry, with the save layer; InitializeGame zeroes all of EWRAM at every boot, so any other boot (Aria's
 * own title: local 0, or nothing pending in a test image) reads 0 here and keeps vanilla behaviour: its statue saves
 * are plain Aria saves, its death reaches GAME OVER and its title. Docs: m1-aria-track.md section 12. */
static unsigned aria_in_adventure(void)
{
    return AOF_SAVE_LAYER && aria_adventure_word == ARIA_ADVENTURE_MAGIC;
}

/* The kernel's "continue from the checkpoint" (local KERNEL_LOCAL_CONTINUE): load the committed copy of the active
 * file the way Aria's file select continues a file (cvaos sub_080074C0: SaveData_LoadSlotFromSram, then the room of
 * the save's current area and room through GetRoomPointer; the save's own room-entry camera and position stand), and
 * go straight into game mode 4 with the screen black, as an arrival does. The kernel has already made the live copy
 * equal to it. A committed copy that does not load (a damaged chip) sends the player back to the kernel's screen
 * rather than into a half-loaded game; nothing is written. */
static void aria_continue(void)
{
    unsigned file = kernel_save_active_file();

    if (!aria_load_slot(COMMITTED_SLOT(file)))
        kernel_reset_entry();
    aria_file_flags = (aria_file_flags & ~FILE_FLAGS_MASK) | FILE_FLAGS_LOADED;
#ifndef ARIA_MUT_NO_CONTINUE_SKIP
    aria_scene_skip_on();                              /* m5 40: as an arrival does, or START ends no scene */
#endif
    aria_current_save_slot = COMMITTED_SLOT(file);
    aria_entry_room = (u32)aria_room_pointer(aria_cur_sector, aria_cur_room);
    aria_disp_bldcnt = BLDCNT_ALL_DARKEN;
    aria_disp_bldy = BLDY_MAX;
    aria_game_mode = GAME_MODE_IN_GAME;
    aria_game_mode_stage = 0;
    aria_game_mode_sub = 0;
}

/* m5 39, the kernel's "resume the suspend" (local KERNEL_LOCAL_RESUME): the same as the continue above, but the
 * copy loaded is the **live** one, which SLEEP wrote where vanilla writes its own suspend (the odd slot 2f + 1).
 * The kernel has already consumed the record, so this runs once; the file's checkpoint is untouched and a death
 * after it goes there. A live copy that does not load sends the player back to the kernel's screen.
 * Round R1, lane S (docs/design/m14-swap.md 3): a swap at a statue re-enters Aria here as well (aria_swap_leave
 * below), with the other hero active. So the player's create treats this entry as an arrival does: the stage byte
 * carries ARRIVAL_MARK with local 0 (no arrival record, so no facing is applied), and aria_player_init applies Soma's
 * record (soma_native_apply) when he is the hero. After SLEEP that changes nothing (SLEEP wrote his record from the
 * same block); after a swap it gives him what his record holds, as an arrival would. ARIA_MUT_SWAP_NO_APPLY (the
 * check's breakage) leaves the mark out.
 * `left` (the entry KERNEL_LOCAL_RESUME_LEFT, which only a swap uses): the incoming hero faces left, as the outgoing
 * one did (the lead, 2026-11-21: "keep the facing"). It is parked in aria_swap_state +4 (zero at every boot) for
 * aria_player_init, which sets slot 0's facing bit at the create. ARIA_MUT_SWAP_NO_FACING leaves it out. */
extern volatile u8 aria_swap_state[];
#define SWAP_FACE_LEFT aria_swap_state[4]
static void aria_resume_suspend(unsigned left)
{
#if AOF_HERO_UNITS && !defined(ARIA_MUT_SWAP_NO_FACING)
    SWAP_FACE_LEFT = (u8)(left != 0);
#else
    (void)left;
#endif
    unsigned file = kernel_save_active_file();

    if (!aria_resume(file))                            /* the live copy, as a crossing arrival resumes it */
        kernel_reset_entry();
    aria_file_flags = (aria_file_flags & ~FILE_FLAGS_MASK) | FILE_FLAGS_LOADED;
#ifndef ARIA_MUT_NO_CONTINUE_SKIP
    aria_scene_skip_on();                              /* m5 40 */
#endif
    aria_current_save_slot = COMMITTED_SLOT(file);      /* her next statue save is the file's own save, not this */
    aria_entry_room = (u32)aria_room_pointer(aria_cur_sector, aria_cur_room);
    aria_disp_bldcnt = BLDCNT_ALL_DARKEN;
    aria_disp_bldy = BLDY_MAX;
    aria_game_mode = GAME_MODE_IN_GAME;
#if AOF_HERO_UNITS && !defined(ARIA_MUT_SWAP_NO_APPLY)
    aria_game_mode_stage = ARRIVAL_MARK;                /* local 0: the record applied, no facing (lane S, R1) */
#else
    aria_game_mode_stage = 0;
#endif
    aria_game_mode_sub = 0;
}

/* A normal Aria boot (title and file select; no arrival), with the save layer only. Vanilla Aria keeps a suspend
 * ("sleep") save in the odd slot 2f + 1: its file select puts the cursor on a used odd slot, loads it in place of
 * the file's own save and then clears it. In the shared layout (decision D1) the odd slot is the file's live copy,
 * so after a power cycle (which makes every live copy invalid, decision D3) the file select would offer the last
 * crossing state instead of the player's statue save. So every odd slot the directory does not flag valid, and that
 * the file select would show (unlocked, play time not 0, its own test), is cleared with Aria's own slot clear before
 * the title. The header buffer the test reads into is zeroed again, as the start-up left it. Cost: one slot clear
 * (about one frame) on the first normal boot after a crossing; nothing otherwise. */
static void aria_hide_stale_live_copies(void)
{
    unsigned active = kernel_save_active_file(), valid = kernel_save_live_valid(KERNEL_ENGINE_ARIA), f, i;

    for (f = 0; f < KERNEL_SAVE_FILES; f++) {
        if (f == active && valid)
            continue;
        if (aria_slot_header(LIVE_SLOT(f), 1) && aria_file_header1[HEADER_PLAY_TIME] != 0)
            aria_clear_slot(LIVE_SLOT(f));
    }
    for (i = 0; i < HEADER_WORDS; i++)
        aria_file_header1[i] = 0;
}

/* Game mode 0xD (reset), called from the dispatcher's jump table instead of aria_reset_update. Its stage 0 runs
 * exactly once per boot, on the first main-loop pass (sub_080006CC sets the mode just before the loop). The vanilla
 * update runs first in every case, so its stage-0 work (forcing the language word to English) is kept. */
s32 aria_mode_reset(void)
{
    unsigned stage = aria_game_mode_stage;
    s32 next = aria_reset_update();

    if (stage == 0) {
        unsigned local = kernel_take_arrival(KERNEL_ENGINE_ARIA);
        if (local != KERNEL_NO_ARRIVAL && local >= 1 && local <= aria_arrival_count) {
            aria_arrive(local, &aria_arrivals[local - 1]);
            if (AOF_SAVE_LAYER)
                aria_adventure_word = ARIA_ADVENTURE_MAGIC;
            return GAME_MODE_SAME_MODE; /* the mode was set above; the dispatcher leaves stage and sub alone */
        }
        if (AOF_SAVE_LAYER && local == KERNEL_LOCAL_CONTINUE) {
            aria_adventure_word = ARIA_ADVENTURE_MAGIC;
            aria_continue();
            return GAME_MODE_SAME_MODE;
        }
        if (AOF_SAVE_LAYER && (local == KERNEL_LOCAL_RESUME || local == KERNEL_LOCAL_RESUME_LEFT)) {
            aria_adventure_word = ARIA_ADVENTURE_MAGIC;      /* m5 39: the one-shot suspend; R1: a swap's re-entry */
            aria_resume_suspend(local == KERNEL_LOCAL_RESUME_LEFT);
            return GAME_MODE_SAME_MODE;
        }
        /* Started with nothing pending in an image that powers on to the kernel's screen: never Aria's own title. */
        if (AOF_FRONT_END && local == KERNEL_NO_ARRIVAL)
            kernel_reset_entry();
        if (AOF_SAVE_LAYER)
            aria_hide_stale_live_copies();
    }
    return next;
}

/* GameModeUpdate's case for game modes 0 (Konami logo), 1 (title), 2 (file select) and 5 (game over), through
 * aria_mode_guard_case (hooks.s). In a boot of the kernel's adventure none of Aria's own front end may show:
 *  - game over is reached only from the death sequence (cvaos sub_0800C8C8: the screen fades to black, then
 *    sub_0800C7A4 clears the game and selects mode 5); on the first pass of mode 5, before it draws anything, the
 *    kernel restores the checkpoint (kernel_restore_entry: black only, no menu of either game);
 *  - every other route to the title (the end of the credits, SLEEP if it were allowed, anything not found) passes
 *    mode 0, 1 or 2 and goes to the kernel's screen (kernel_reset_entry). This is the backstop of the front-end
 *    design (architecture 4.5).
 * Any other boot runs the vanilla update of the current mode. */
s32 aria_mode_guard(void)
{
    unsigned mode = aria_game_mode;

    if (aria_in_adventure()) {
        if (mode == GAME_MODE_GAME_OVER)
            kernel_restore_entry();
        kernel_reset_entry();
    }
    switch (mode) {
    case GAME_MODE_KONAMI_LOGO:
        return aria_konami_update();
    case GAME_MODE_TITLE:
        return aria_title_update();
    case GAME_MODE_FILE_SELECT:
        return aria_menu_update();
    default:
        return aria_game_over_update();
    }
}

/* The visitor hook (docs/design/m3-samus-in-aria.md). With --hero-units the Samus unit registers a function here when
 * she is the hero in this boot of Aria (it is set at her create and the word is zero at every boot). The Aria unit
 * calls it around its own slot writes: VISITOR_HOST before the slot write (Soma's player block back to what it was
 * when she arrived, decision H2), VISITOR_RECORD to give her record to the kernel (kernel_hero_write). Without hero
 * units, or with Soma as the hero, the word is zero and nothing is called: the native path is unchanged. */
#define VISITOR_MAGIC 0x56495331u
#define VISITOR_HOST 1u
#define VISITOR_RECORD 2u
#define VISITOR_STATUE 3u               /* m4-samus-life.md: a statue save follows; the statue heals whoever saves */
extern volatile u32 aria_visitor_hook[2];
static unsigned aria_visitor(unsigned ev)
{
#if AOF_HERO_UNITS
    if (aria_visitor_hook[0] == VISITOR_MAGIC && aria_visitor_hook[1])
        return ((unsigned (*)(unsigned))aria_visitor_hook[1])(ev);
#else
    (void)ev;
#endif
    return 0;
}

/* Soma's own record (integration, docs/design/m3-heroes.md 3; kernel contract m3-hero-kernel.md 7.1-7.3), so that
 * his HP and MP cross onto the station and what the station did to them crosses back. Format as port-hero-records.md
 * and the hero-rec test unit (src/kernel/testhooks/hero-rec/herorec.c, aria_soma_to_record): header 0x10 (hero id 2,
 * version 1, payload 0x1A0, CRC-16 CCITT, writer 0xA0), payload the player block 0x0201325C (0x190) and 0x10 zeros.
 * Written while Soma is the hero (no visitor registered) at an exit after the live slot write and at a statue before
 * kernel_save_commit_begin. At an arrival only his current HP (block +0x1E) and MP (+0x20) are taken from a valid
 * record, capped by the block's own maxima (+0x22, +0x24): the station changes nothing else of his (the Soma unit
 * in Fusion writes only those two, src/soma/hero.c), and the rest of the block is the slot's. */
/* AOF_NO_NATIVE_RECORD (test images only, never a shipping build): compiled out, so that the checks that compare the
 * native hero with and without the hero units (soma-native, samus-native-*) keep comparing only the units' own
 * effect; the record's own cost (kernel calls at an arrival, one frame later to light) is by design. */
#if AOF_HERO_UNITS && !defined(AOF_NO_NATIVE_RECORD)
#define SR_HDR 0x10
#define SR_PAYLOAD 0x1A0
static u32 sr_crc16(const u8 *p, u32 n)
{
    u32 c = 0xFFFF, i, b;
    for (i = 0; i < n; i++) {
        c ^= (u32)p[i] << 8;
        for (b = 0; b < 8; b++)
            c = (c & 0x8000) ? ((c << 1) ^ 0x1021) & 0xFFFF : (c << 1) & 0xFFFF;
    }
    return c;
}

#if AOF_ONE_POOL
static __attribute__((unused)) u32 sr_valid(const u8 *b)
{
    return b[0] == 2 && b[1] == 1 && (b[2] | (u32)b[3] << 8) == SR_PAYLOAD
        && (b[4] | (u32)b[5] << 8) == sr_crc16(b + SR_HDR, SR_PAYLOAD);
}
#endif

/* m14, the one item pool (docs/design/m14-foreign-items.md 5; --one-pool only): Aria's player block is Soma's state
 * in the castle whoever plays, and his record is his state everywhere, so the two are kept as one.
 *  - At every store (an exit, a statue, SLEEP), whoever is the hero, his record is written from the block (after
 *    VISITOR_HOST has put back what Samus's port used of it, H2), so that what Samus took for him in the castle
 *    (Aria's own pickups, souls, gold) is in his record when he next plays on the station. While she is the hero the
 *    record's status bytes (lane D's sets, lane C's charged swing) are kept as they were: doppel.c knows them only
 *    while he plays.
 *  - At every arrival, whoever is the hero, the whole block (but +0x0A, the character) comes from his valid record
 *    (soma_native_apply, before doppel.c's boot reads it), so that what the station gave him (its pickups, its
 *    experience, his menu) is his in the castle too: the open question of m10-doppelganger.md 9. */
static void soma_native_store(void)
{
    u32 r[KERNEL_HERO_SOMA_SIZE / 4];
    u8 *b = (u8 *)r, *p = b + SR_HDR;
    const u8 *blk = (const u8 *)aria_player_block;
    u32 i, c;

#if AOF_ONE_POOL && !defined(ARIA_MUT_FR_NO_SYNC)   /* the foreign-items check's breakage: as before m14 */
    if (aria_visitor_hook[0] == 0x56495331u || kernel_hero_active() != KERNEL_HERO_SOMA) {
        u32 had = kernel_hero_read(KERNEL_HERO_SOMA, r) && sr_valid(b);
        u8 st[16];
        for (i = 0; i < 16; i++)
            st[i] = had ? p[0x190 + i] : 0;
        for (i = 0; i < 0x190; i++)
            p[i] = blk[i];
        for (i = 0; i < 16; i++)
            p[0x190 + i] = st[i];
        {
            /* lane D, 2026-11-22: the charged swing Samus took for him at a castle pickup (src/samus/pickups.c
             * pk_swing_take: struct Dg +0xF bit 0, set this boot) goes into his record's status byte +8 */
            u8 mine[16];
            aria_dg_status(mine);
            p[0x190 + 8] |= (u8)(mine[8] & 1);
        }
    } else
#else
    if (aria_visitor_hook[0] == 0x56495331u || kernel_hero_active() != KERNEL_HERO_SOMA)
        return;
#endif
    {
        for (i = 0; i < 0x190; i++)
            p[i] = blk[i];
        aria_dg_status(p + 0x190);                  /* Lane D: the other set (doppel.c), the rest zeros */
    }
    c = sr_crc16(p, SR_PAYLOAD);
    b[0] = 2; b[1] = 1; b[2] = (u8)SR_PAYLOAD; b[3] = (u8)(SR_PAYLOAD >> 8); b[4] = (u8)c; b[5] = (u8)(c >> 8);
    b[6] = 0xA0;
    for (i = 7; i < SR_HDR; i++)
        b[i] = 0;
    kernel_hero_write(KERNEL_ENGINE_ARIA, KERNEL_HERO_SOMA, b);
}

static void soma_native_apply(void)
{
    u32 r[KERNEL_HERO_SOMA_SIZE / 4];
    const u8 *b = (const u8 *)r, *p = b + SR_HDR;
    volatile u16 *blk = (volatile u16 *)aria_player_block;
    u32 hp, mp;

#if AOF_ONE_POOL && !defined(ARIA_MUT_FR_NO_SYNC)
    {
        volatile u8 *pb = (volatile u8 *)aria_player_block;
        u32 i;
        if (!kernel_hero_read(KERNEL_HERO_SOMA, r) || !sr_valid(b))
            return;
        for (i = 0; i < 0x190; i++)
            if (i != 0x0A)                      /* currentCharacter: the castle's (0 while the hero units are in) */
                pb[i] = p[i];
        (void)blk; (void)hp; (void)mp;
        return;
    }
#endif
    if (kernel_hero_active() != KERNEL_HERO_SOMA || !kernel_hero_read(KERNEL_HERO_SOMA, r))
        return;
    if (b[0] != 2 || b[1] != 1 || (b[2] | (u32)b[3] << 8) != SR_PAYLOAD
        || (b[4] | (u32)b[5] << 8) != sr_crc16(p, SR_PAYLOAD))
        return;
    hp = p[0x1E] | (u32)p[0x1F] << 8;
    mp = p[0x20] | (u32)p[0x21] << 8;
    if (hp > blk[0x22 / 2])
        hp = blk[0x22 / 2];
    if (mp > blk[0x24 / 2])
        mp = blk[0x24 / 2];
    blk[0x1E / 2] = (u16)hp;
    blk[0x20 / 2] = (u16)mp;
}
#else
static void soma_native_store(void) {}
static void soma_native_apply(void) {}
#endif

/* m14 (docs/design/m14-foreign-items.md 4; --one-pool only): at every boot of the castle in play, whoever is the
 * hero, the station spots the foreign record says Samus took for him give him their things now, into the player
 * block (his castle state), as Aria's own room pickup adds them (cvaos sub_080441F8, read; the same rule as the Soma
 * unit's on the station, src/soma/pickups.c give): an item, weapon or armour count under 9 up by one; a soul's owned
 * nibble likewise while its two groups together are under 9; an ability soul also switched on. The station table is
 * the Soma unit's, built into this unit too (build_combined.py --one-pool). A spot with a thing the castle has no
 * place for (the station's own "special" things: the charged swing) is left for his next station arrival. The block
 * goes into his record at the next store (soma_native_store), and the bits are cleared in the kernel's live copy at
 * once (a death before that brings back the checkpoint's bits and block together). */
#if AOF_ONE_POOL
#include "foreign.h"
extern const u32 soma_pk_count;
extern const u8 soma_pk_minor[], soma_pk_major[], soma_pk_things[];
#define FR_MAJOR_COUNT 24u                          /* MARS's MajorLocation enum, as pickups.c MAJOR_COUNT */
static const u16 FR_OWN[8] = {0, 0x38, 0x58, 0x93, 0xC0, 0xF8, 0x112, 0x136};
static const u16 FR_OWN2[8] = {0, 0, 0, 0, 0xDC, 0x105, 0x124, 0};

static u32 fr_nib(volatile const u8 *pb, u32 off, u32 i)
{
    return (pb[off + i / 2] >> (i & 1 ? 4 : 0)) & 0x0F;
}

static void fr_give(volatile u8 *pb, u32 kind, u32 i)
{
    if (kind < 4) {
        if (pb[FR_OWN[kind] + i] < 9)
            pb[FR_OWN[kind] + i]++;
        return;
    }
    if (kind == 5 && i)
        i--;                                        /* a blue soul's nibble is its byte - 1 (m9-soma-menu.md 4) */
    if (fr_nib(pb, FR_OWN[kind], i) + (FR_OWN2[kind] ? fr_nib(pb, FR_OWN2[kind], i) : 0) < 9)
        pb[FR_OWN[kind] + i / 2] = (u8)(pb[FR_OWN[kind] + i / 2] + (i & 1 ? 0x10 : 0x01));
    if (kind == 7)
        pb[0x13A + (i >> 3)] |= (u8)(1u << (i & 7));
}

static void aria_foreign_drain(void)
{
    u32 r32[FR_SIZE / 4];
    u8 *r = (u8 *)r32;
    volatile u8 *pb = (volatile u8 *)aria_player_block;
    u32 j, k, n, ok, given = 0;
    const u8 *t;

#ifdef ARIA_MUT_FR_NO_DRAIN             /* the foreign-items check's breakage: he never gets them in the castle */
    return;
#endif
    if (!kernel_hero_read(KERNEL_HERO_FOREIGN, r) || !fr_soma_pending(r))
        return;
    for (j = 0; j < FR_SOMA_MINOR_BITS + FR_SOMA_MAJOR_BITS; j++) {
        u32 off = j < FR_SOMA_MINOR_BITS ? FR_SOMA_MINORS : FR_SOMA_MAJORS;
        u32 b = j < FR_SOMA_MINOR_BITS ? j : j - FR_SOMA_MINOR_BITS;
        if (!(r[off + b / 8] >> (b & 7) & 1))
            continue;
        if (off == FR_SOMA_MINORS) {
            n = b < soma_pk_count ? soma_pk_minor[2 * b + 1] : 0;
            t = soma_pk_things + 2 * soma_pk_minor[2 * b];
        } else {
            n = b < FR_MAJOR_COUNT ? soma_pk_major[2 * b + 1] : 0;
            t = soma_pk_things + 2 * soma_pk_major[2 * b];
        }
        for (k = 0, ok = 1; k < n; k++)
            if (t[2 * k] < 1 || t[2 * k] > 7)
                ok = 0;
        if (!ok)
            continue;
        for (k = 0; k < n; k++)
            fr_give(pb, t[2 * k], t[2 * k + 1]);
        r[off + b / 8] &= (u8)~(1u << (b & 7));
        given++;
    }
    if (!given)
        return;
    fr_inc8(r, FR_N_DRAIN_SOMA_A);
    kernel_hero_write(KERNEL_ENGINE_ARIA, KERNEL_HERO_FOREIGN, r);
}
#endif

/* SaveData_SaveSlotToSram (0x08013620) as every native caller now reaches it (patches.json "save-slot-commit", the
 * native-save commit hook A5 of m1-sram-findings.md 5.1). Outside the kernel's adventure: the vanilla routine,
 * unchanged. In the adventure:
 *  - slot 2f, f the active file (the statue, and any other native save of the file's committed slot): a save point.
 *    The statue has already healed Soma and updated the summary when it calls this, so the committed copy is
 *    exactly what vanilla's statue save writes. kernel_save_commit_begin first (nothing of this save is written
 *    before: the lock-bit store is inside the slot routine), then Aria's own write and verify of slot 2f, then
 *    kernel_save_commit (the other engine's committed copy := its live copy, the checkpoint recorded), or
 *    kernel_save_commit_abort if Aria's write failed. One commit per call, so one per statue save.
 *    If a commit is already open on this file (a caller that called begin itself, such as the kernel's test probe),
 *    the write is part of it: the plain routine.
 *  - the **live** slot 2f + 1 of the active file: that is SLEEP, vanilla's own suspend (m5 39, the lead's
 *    "vanilla's one shot restore"). Aria's own write stands -- the live copy is where vanilla keeps its suspend
 *    and where the kernel's resume reads it -- and the kernel records a one-shot suspend made in Aria, which the
 *    screen's Continue uses once and clears. The visitor events are the statue's; a suspend is not a save point,
 *    so none of them runs and no checkpoint is touched.
 *  - any other odd slot (another file's live copy): refused without a store, so no native writer can overwrite
 *    one. The crossing exit writes the live copy through aria_save_slot_raw, not through here.
 *  - any other slot (cannot happen: every boot of the adventure sets currentSaveSlot to 2f): the plain routine. */
u32 aria_native_save(s32 slot)
{
    unsigned file;
    u32 r;

    if (!aria_in_adventure())
        return aria_save_slot_raw(slot);
    file = kernel_save_active_file();
    if (slot & 1) {
        if ((unsigned)slot != LIVE_SLOT(file))
            return ARIA_SAVE_REFUSED;
        aria_visitor(VISITOR_RECORD);               /* m5 39: whoever is the hero, her record goes in the copy */
        aria_visitor(VISITOR_HOST);
        soma_native_store();
        r = aria_save_slot_raw(slot);               /* SLEEP's own write, where vanilla keeps its suspend */
        if (r == 0)
            kernel_save_suspend(KERNEL_ENGINE_ARIA);
        return r;
    }
    if ((unsigned)slot != COMMITTED_SLOT(file) || (kernel_save_file_state(file) >> 24) != 0)
        return aria_save_slot_raw(slot);
    /* A visitor (m3-hero-kernel.md 7.3): her record before the commit begins, Soma's block back before the slot. */
    aria_visitor(VISITOR_STATUE);                   /* m4: she is healed first, so her record holds her healed */
    aria_visitor(VISITOR_RECORD);
    aria_visitor(VISITOR_HOST);
    soma_native_store();                            /* or Soma's own record, while he is the hero */
    kernel_save_commit_begin(KERNEL_ENGINE_ARIA);
    r = aria_save_slot_raw(slot);
    if (r == 0)
        kernel_save_commit(KERNEL_ENGINE_ARIA);
    else
        kernel_save_commit_abort(KERNEL_ENGINE_ARIA);
    return r;
}

/* Character-init table entry 0 (Soma). Runs when mode 4 creates the player entity (sub_0801487C). */
void aria_player_init(void *entity)
{
    unsigned st = aria_game_mode_stage;

#if AOF_ONE_POOL
    /* m14: his whole block from his record at an arrival (whoever is the hero), before doppel.c reads it; then what
     * Samus took for him on the station, at every boot in play */
    if (aria_game_mode == GAME_MODE_IN_GAME && (st & ARRIVAL_MARK))
        soma_native_apply();
    if (aria_game_mode == GAME_MODE_IN_GAME)
        aria_foreign_drain();
    aria_dg_boot();
#else
    aria_dg_boot();                                 /* Lane D: his two sets from his record, once a boot (doppel.c) */
    if (aria_game_mode == GAME_MODE_IN_GAME && (st & ARRIVAL_MARK))
        soma_native_apply();                        /* his HP and MP from his record, before his entity reads them */
#endif
    aria_soma_init(entity);
    if (aria_game_mode == GAME_MODE_IN_GAME && (st & ARRIVAL_MARK)) {
        unsigned local = st & ~ARRIVAL_MARK;
        if (local >= 1 && local <= aria_arrival_count && aria_arrivals[local - 1].facing)
            aria_player_flags58 |= FLIP_LEFT;
#if AOF_HERO_UNITS
        if (local == 0 && SWAP_FACE_LEFT)           /* lane S, R1: a swap's re-entry facing left */
            aria_player_flags58 |= FLIP_LEFT;
        SWAP_FACE_LEFT = 0;
#endif
        aria_game_mode_stage = 0;
    }
}

/* Leaving through a crossing (the exit hook in hooks.s jumps here with the target; the screen is already black).
 * The kernel's order (m1-shared-save.md section 12): carry the file index, clear the flag, write the complete live
 * copy, mark it valid, hand over. A torn or failed write therefore leaves the flag clear, never a damaged copy
 * flagged valid. The live copy is Aria's slot as Aria's own slot save writes it (SaveData_SaveSlotToSram), from the
 * live EWRAM state: no statue healing, no summary update (the summary fields are saved as they stand). Only slot
 * 2f + 1 and the lock bits at Aria offset 0x0010 are written (the lock bit of that slot is set and cleared again,
 * as in every Aria slot write), so the committed slot 2f stays as the player's last statue save left it. */
void aria_leave(unsigned target) __attribute__((noreturn));
void aria_leave(unsigned target)
{
    unsigned file = aria_current_save_slot >> 1;

    if (!AOF_SAVE_LAYER)
        kernel_handover(target);
    /* Decision D5: a game started from Aria's own file select carries its file. Aria's file 3 (slot 4) has no
     * place in the two-file layout: set_active_file refuses it and the current active file is kept. */
    if (file < KERNEL_SAVE_FILES)
        kernel_save_set_active_file(file);
    aria_visitor(VISITOR_HOST);                     /* a visitor: Soma's block as he was left (H2) */
    kernel_save_clear_live(KERNEL_ENGINE_ARIA);
    file = kernel_save_active_file();
    if (aria_save_slot_raw(LIVE_SLOT(file)) == 0) { /* past the A5 hook: a crossing does not save (L2) */
        aria_visitor(VISITOR_RECORD);               /* her record into the live block (m3-hero-kernel.md 7.2) */
        soma_native_store();                        /* or Soma's own record, while he is the hero */
        kernel_save_mark_live(KERNEL_ENGINE_ARIA);
    }
    kernel_handover(target);
}

#if AOF_HERO_UNITS
/* Round R1, lane S: the swap at a save statue (swap.c, after "Swap" and the darkening; docs/design/m14-swap.md 3). One
 * body: the hero standing at the statue becomes the other one, in place. It is an exit into the same room, through
 * the kernel, with the other hero active:
 *  1. the hero's spot as the statue's own save records it (sub_08012688: area, room, the player's room-entry screen
 *     position and the camera; sub_080135C0: the summary), so that the resume below puts the incoming hero where the
 *     outgoing one stood, as a Continue puts the hero where the save was made;
 *  2. a visitor is healed as the statue heals whoever uses it (VISITOR_STATUE; Soma was healed by the statue's touch);
 *  3. aria_leave's order: Soma's block as she found it (VISITOR_HOST), the live flag cleared, Aria's live copy written
 *     (past the A5 hook: nothing is committed, the checkpoint stays the last save), the outgoing hero's record
 *     (VISITOR_RECORD, or soma_native_store while he is the hero), the live flag set;
 *  4. kernel_hero_set_active(the other hero), then the hand-over into Aria with KERNEL_LOCAL_RESUME: aria_mode_reset
 *     loads that live copy at that spot (aria_resume_suspend), mode 4 creates the incoming hero, who takes his or her
 *     record as at an arrival.
 * A live copy that cannot be written leaves the swap undone and the player at the last save (kernel_restore_entry, as
 * a death): the live copy is no longer valid then, and play cannot go on from it.
 * Breakages for the check: ARIA_MUT_SWAP_SAME_HERO (the active hero is not changed) and ARIA_MUT_SWAP_COMMITS (the
 * swap also saves: a statue save and its kernel commit first). */
void aria_swap_leave(void) __attribute__((noreturn));
/* The lead, 2026-11-21 (answer 6): "heal whoever stands there": at a statue the incoming hero is healed too. Done in
 * the incoming hero's record before the re-entry, which applies it (Soma: soma_native_apply; Samus: her create): Soma's
 * HP and MP to their maxima (block +0x1E/+0x20 := +0x22/+0x24), Samus as the statue fills her (sm_life_statue: energy,
 * missiles and power bombs to their maxima, the low-health flag off; her record's gEquipment +0/+2, +4/+6, +8/+9,
 * +0x0F). A record that is not valid (that hero has not been in play in this adventure) is left alone: the hero then
 * comes fresh, which is full. ARIA_MUT_SWAP_NO_HEAL leaves the incoming hero as his or her record has them. */
#if !defined(AOF_NO_NATIVE_RECORD)
static void swap_heal(unsigned hero)
{
    u32 r[KERNEL_HERO_SOMA_SIZE / 4];
    u8 *b = (u8 *)r, *p = b + SR_HDR;
    u32 n = hero == KERNEL_HERO_SOMA ? SR_PAYLOAD : 0x20, c, i;

    if (!kernel_hero_read(hero, r) || b[0] != hero + 1 || b[1] != 1 || (b[2] | (u32)b[3] << 8) != n
        || (b[4] | (u32)b[5] << 8) != sr_crc16(p, n))
        return;
    if (hero == KERNEL_HERO_SOMA) {
        for (i = 0; i < 4; i++)
            p[0x1E + i] = p[0x22 + i];
    } else {
        p[0] = p[2]; p[1] = p[3];
        p[4] = p[6]; p[5] = p[7];
        p[8] = p[9];
        p[0x0F] = 0;
    }
    c = sr_crc16(p, n);
    b[4] = (u8)c;
    b[5] = (u8)(c >> 8);
    b[6] = 0xA0;
    kernel_hero_write(KERNEL_ENGINE_ARIA, hero, b);
}
/* The lead, 2026-11-24: "Recharge rooms and Aria save rooms should heal both Soma and Samus" (lane SW,
 * docs/design/m15-swap-anywhere.md 12). At a statue's touch (its prompt opening: swap.c aria_swap_prompt, every rule)
 * the hero standing there is healed by the statue as always; the other hero's record is healed as swap_heal heals the
 * incoming hero's, written only when something changes (a full record costs no chip store). ARIA_MUT_NO_HEAL_OTHER (a
 * check's breakage): the other hero is left as recorded. */
void aria_heal_other(void)
{
    u32 r[KERNEL_HERO_SOMA_SIZE / 4];
    u8 *b = (u8 *)r, *p = b + SR_HDR;
    unsigned hero = kernel_hero_active() == KERNEL_HERO_SOMA ? KERNEL_HERO_SAMUS : KERNEL_HERO_SOMA;
    u32 n = hero == KERNEL_HERO_SOMA ? SR_PAYLOAD : 0x20;

#ifdef ARIA_MUT_NO_HEAL_OTHER
    return;
#endif
    if (!aria_in_adventure() || !kernel_hero_read(hero, r) || b[0] != hero + 1 || b[1] != 1
        || (b[2] | (u32)b[3] << 8) != n || (b[4] | (u32)b[5] << 8) != sr_crc16(p, n))
        return;
    if (hero == KERNEL_HERO_SOMA ? (p[0x1E] == p[0x22] && p[0x1F] == p[0x23] && p[0x20] == p[0x24] && p[0x21] == p[0x25])
                                 : (p[0] == p[2] && p[1] == p[3] && p[4] == p[6] && p[5] == p[7] && p[8] == p[9]))
        return;
    swap_heal(hero);
}
#else
static void swap_heal(unsigned hero) { (void)hero; }
void aria_heal_other(void) {}
#endif

/* R2 batch 16, lane K (the lead, 2026-11-27: "Any heal, like a save or Orb in the castle ... should heal both characters
 * back to full"; docs/design/m14-swap.md 11.1). The boss orb's touch (Create_BossOrb's entity, its main update
 * sub_080D6B0C at 0x080D6DE4; swap_hooks.s aria_orb_heal_hook, patch "orb-heal-both"): Aria's own full restore as the
 * orb makes it (sub_080213BC: HP and MP to their maxima; with Samus the hero, her energy and missiles through Aria's
 * words), then Samus in play to full as a statue fills her (VISITOR_STATUE: energy, missiles, power bombs, the
 * low-health flag), then the other hero's record (aria_heal_other). ARIA_MUT_ORB_NO_HEAL (heal-both's breakage): the
 * orb's own restore only, as before. */
extern void aria_full_restore(void);
void aria_orb_heal(void)
{
    aria_full_restore();
#ifndef ARIA_MUT_ORB_NO_HEAL
    if (aria_visitor_hook[0] == VISITOR_MAGIC)
        aria_visitor(VISITOR_STATUE);
    aria_heal_other();
#endif
}

/* The outgoing hero faces left? Soma: slot 0's +0x58 bit 6. Samus: her own gSamusData.direction (KEY_LEFT 0x20), in
 * the Samus unit's swap buffer while Aria runs (Fusion IWRAM 0x03001256 at 0x02035800 + 0x1256; m3-heroes.md 6). */
static unsigned swap_facing_left(unsigned out)
{
    if (out == KERNEL_HERO_SAMUS)
        return *(volatile u16 *)(0x02035800u + 0x1256u) == 0x20;
    return (aria_player_flags58 & FLIP_LEFT) != 0;
}

/* The swap's body, re-entering through `target` (0: the resume entry, facing as the outgoing hero faced). */
static void swap_leave_to(unsigned target) __attribute__((noreturn));
void aria_swap_leave(void)
{
    swap_leave_to(0);
}

#if AOF_SAVE_LAYER
/* R1, lane S2 (swap.c aria_landing_frame; docs/design/m14-swap.md 10): the landing's Swap. The statue's swap, but the
 * re-entry is the landing's own arrival (the first arrival record with "commit"), so that the incoming hero stands at
 * the record's place and is asked again; nothing is committed until a Stay. */
static unsigned landing_local(void)               /* the first arrival record with "commit" (1-based), or 0 */
{
    unsigned i;

    for (i = 0; i < aria_arrival_count; i++)
        if (aria_arrivals[i].commit)
            return i + 1;
    return 0;
}

void aria_landing_swap(void) __attribute__((noreturn));
void aria_landing_swap(void)
{
    unsigned local = landing_local();

    swap_leave_to(local ? KERNEL_ARRIVAL(KERNEL_ENGINE_ARIA, local) : 0);
}

/* R1, lane S2: the landing's Stay, the save of the ship after the Omega (the lead, 2026-11-21: "treat that moment as a
 * save"), made in the castle where the flight landed, with the hero standing there:
 *  - the spot is the landing's arrival record's (its sector and room, camera and position, into the room-entry fields
 *    a save keeps and a Continue enters by: aria_continue), as the arrival itself set them. Not sub_08012688, the
 *    statue's own: measured (tools/spikes/swap/landing_probe.py) a save made with it in 00-00 came back with the hero
 *    outside the room's bounds, a door transition that never ended (that routine takes 0x30 off the camera's y only
 *    in some rooms; the statue rooms are among them);
 *  - the summary as a statue's save makes it (sub_080135C0);
 *  - the hero healed (the lead: the ship is a recharge room; Soma's HP and MP to their maxima here, Samus by
 *    VISITOR_STATUE inside aria_native_save, as a statue heals her);
 *  - the save itself: aria_native_save of the file's committed slot, the kernel's commit (both worlds and both heroes'
 *    records, as at a statue). A death later restores it: the hero comes back where the flight landed. */
void aria_landing_commit(void)
{
    unsigned file = aria_current_save_slot >> 1, local = landing_local();
    volatile u16 *blk = (volatile u16 *)aria_player_block;

    if (file < KERNEL_SAVE_FILES)
        kernel_save_set_active_file(file);
    file = kernel_save_active_file();
#ifdef ARIA_MUT_LANDING_STATUE_SPOT                 /* the check's breakage: the statue's own spot routine */
    aria_statue_position((void *)0x02000060);
    local = 0;
#endif
    if (local) {
        const struct AriaArrival *a = &aria_arrivals[local - 1];
        aria_cur_sector = a->cur_sector;
        aria_cur_room = a->cur_room;
        aria_entry_cam_x = a->cam_x;
        aria_entry_cam_y = a->cam_y;
        aria_entry_x = a->x;
        aria_entry_y = a->y;
    }
    aria_statue_summary((void *)0x02000060);
    if (kernel_hero_active() == KERNEL_HERO_SOMA && aria_visitor_hook[0] != VISITOR_MAGIC) {
        blk[0x1E / 2] = blk[0x22 / 2];
        blk[0x20 / 2] = blk[0x24 / 2];
    }
    aria_heal_other();              /* lane X2, 2026-11-26: the ship refills both heroes, as a save room does */
    aria_native_save(COMMITTED_SLOT(file));
}

/* Lane X2 (2026-11-26, "the ship's landing before Julius"; ship.c): touching the castle's ship refills the hero in play
 * as the ship's save does (Soma's HP and MP to their maxima; Samus by VISITOR_STATUE, as a statue heals her) and the
 * other hero's record (aria_heal_other), before its question; nothing is saved here (Stay saves, aria_landing_commit).
 * ARIA_MUT_SHIP_NO_REFILL (ship-refill's breakage): nothing refilled. */
void aria_ship_refill(void)
{
    volatile u16 *blk = (volatile u16 *)aria_player_block;

#ifdef ARIA_MUT_SHIP_NO_REFILL
    return;
#endif
    if (!aria_in_adventure())
        return;
    if (kernel_hero_active() == KERNEL_HERO_SOMA && aria_visitor_hook[0] != VISITOR_MAGIC) {
        blk[0x1E / 2] = blk[0x22 / 2];
        blk[0x20 / 2] = blk[0x24 / 2];
    } else {
        aria_visitor(VISITOR_STATUE);
    }
    aria_heal_other();
}
#endif

static void swap_leave_to(unsigned target)
{
    unsigned out = kernel_hero_active(), file = aria_current_save_slot >> 1, ok, left = swap_facing_left(out);
    unsigned in = out == KERNEL_HERO_SOMA ? KERNEL_HERO_SAMUS : KERNEL_HERO_SOMA;

    if (file < KERNEL_SAVE_FILES)
        kernel_save_set_active_file(file);
    file = kernel_save_active_file();
    aria_statue_position((void *)0x02000060);       /* gEwramData->unk_60 */
    aria_statue_summary((void *)0x02000060);
#ifdef ARIA_MUT_SWAP_COMMITS
    aria_native_save(COMMITTED_SLOT(file));         /* the breakage: the swap also saves (a commit) */
#endif
    aria_visitor(VISITOR_STATUE);
    aria_visitor(VISITOR_HOST);
    kernel_save_clear_live(KERNEL_ENGINE_ARIA);
    ok = aria_save_slot_raw(LIVE_SLOT(file)) == 0;
    if (ok) {
        aria_visitor(VISITOR_RECORD);
        soma_native_store();
        kernel_save_mark_live(KERNEL_ENGINE_ARIA);
    }
    if (!ok)
        kernel_restore_entry();
#ifndef ARIA_MUT_SWAP_NO_HEAL
    swap_heal(in);
#endif
#ifndef ARIA_MUT_SWAP_SAME_HERO
    kernel_hero_set_active(KERNEL_ENGINE_ARIA, in);
#endif
    if (target == 0)
        target = KERNEL_ARRIVAL(KERNEL_ENGINE_ARIA, left ? KERNEL_LOCAL_RESUME_LEFT : KERNEL_LOCAL_RESUME);
    kernel_handover(target);
}

/* ---- R2 playtest, lane SW (docs/design/m15-swap-anywhere.md 3): the pause menu's Swap (menu_swap.c), kept apart
 * from the statue's path above. The same steps and the same re-entry (KERNEL_LOCAL_RESUME, or _LEFT: the facing
 * kept), with two differences:
 *  - the spot is the one every room entry records (sub_0801083C: the camera's y less 0x30 in every room), not the
 *    statue's (sub_08012688 takes the 0x30 off only in rooms one screen tall, the statue rooms among them; elsewhere
 *    its spot comes back outside the room's bounds: m14-swap.md 10.3, landing_probe.py), so the incoming hero stands
 *    where the outgoing one stood in any room;
 *  - nobody is healed: a swap away from a save room is not a save room's rest (no VISITOR_STATUE, no swap_heal).
 * Nothing is committed. ARIA_MUT_MENU_SAME_HERO (a check's breakage): the active hero is not changed. */
void aria_room_spot(void *unk60);
void aria_menu_swap_leave(void) __attribute__((noreturn));
void aria_menu_swap_leave(void)
{
    unsigned out = kernel_hero_active(), file = aria_current_save_slot >> 1, ok, left = swap_facing_left(out);
    unsigned in = out == KERNEL_HERO_SOMA ? KERNEL_HERO_SAMUS : KERNEL_HERO_SOMA;

    if (file < KERNEL_SAVE_FILES)
        kernel_save_set_active_file(file);
    file = kernel_save_active_file();
    aria_room_spot((void *)0x02000060);             /* gEwramData->unk_60 */
    aria_statue_summary((void *)0x02000060);
    aria_visitor(VISITOR_HOST);
    kernel_save_clear_live(KERNEL_ENGINE_ARIA);
    ok = aria_save_slot_raw(LIVE_SLOT(file)) == 0;
    if (ok) {
        aria_visitor(VISITOR_RECORD);
        soma_native_store();
        kernel_save_mark_live(KERNEL_ENGINE_ARIA);
    }
    if (!ok)
        kernel_restore_entry();
#ifndef ARIA_MUT_MENU_SAME_HERO
    kernel_hero_set_active(KERNEL_ENGINE_ARIA, in);
#endif
    kernel_handover(KERNEL_ARRIVAL(KERNEL_ENGINE_ARIA, left ? KERNEL_LOCAL_RESUME_LEFT : KERNEL_LOCAL_RESUME));
}

/* ---- R2 playtest batch 14, lane SW (the lead, 2026-11-26: warp to the castle's start, and "Warp to start loses
 * anything not done since the last save"; m15-swap-anywhere.md 14): the START menu's WARP (menu_swap.c). Nothing is
 * written here: the kernel's warp (kernel_warp_entry) restores the checkpoint as a death does, keeps the hero, and
 * enters the castle's start arrival (layout.json front_end.warp_arrival_castle: 00-00 through its door), as a crossing
 * enters Aria, from the restored live copy (or Aria's new game where the checkpoint has none). ARIA_MUT_WARP_IN_PLACE
 * (a check's breakage): the entry is the resume, so the hero comes back where the checkpoint's copy holds him. */
void aria_menu_warp_leave(void) __attribute__((noreturn));
void aria_menu_warp_leave(void)
{
    unsigned file = aria_current_save_slot >> 1;

    if (file < KERNEL_SAVE_FILES)
        kernel_save_set_active_file(file);
#ifdef ARIA_MUT_WARP_IN_PLACE
    kernel_warp_entry(KERNEL_ARRIVAL(KERNEL_ENGINE_ARIA, KERNEL_LOCAL_RESUME));
#endif
    kernel_warp_entry(AOF_WARP_ARRIVAL_CASTLE);
}
#endif

#if AOF_ONE_POOL
/* Lane PB (docs/design/m15-playtest-station.md 2; the lead, 2026-11-22: "Soma shouldn't have a starting red soul
 * anymore, since red souls act as missiles now"). In the randomizer's images (the one item pool) the opening's first
 * red soul (soul 0, owned once and worn: the opening scenes in 00-00 grant it, m1-aria-track.md 2.3) is not his. A new
 * game that starts elsewhere skips it above; at the castle's start the opening plays (its arrival's `opening`) and
 * grants it itself, inside a step of its script (script 3): mode.c's scene hook takes soul 0's count and the worn red
 * soul before each such step (n0, w0) and calls this after it, which undoes what that step gave of them. Since the
 * lead's answer of 2026-11-22 ("Yes": the Winged Skeleton goes into the pool) soul 0 can be a seed's item, given by a
 * pickup or a drop and never by the scene's script, so only the step's own change is undone. ARIA_MUT_OPENING_SOUL (a
 * check's breakage): the soul kept, as before. */
void aria_opening_soul_undo(u32 n0, u32 w0)
{
#if defined(ARIA_MUT_OPENING_DROP_ALL)    /* soma-own-moves' breakage: soul 0 dropped whoever gave it (as before) */
    (void)n0;
    (void)w0;
    aria_soul_counts[0] &= 0xF0;
    if (aria_equipped_red_soul == OPENING_RED_SOUL)
        aria_equipped_red_soul = 0;
#elif !defined(ARIA_MUT_OPENING_SOUL)
    if ((aria_soul_counts[0] & 0x0F) > (n0 & 0x0F))
        aria_soul_counts[0] = (u8)((aria_soul_counts[0] & 0xF0) | (n0 & 0x0F));
    if (aria_equipped_red_soul != w0 && aria_equipped_red_soul == OPENING_RED_SOUL)
        aria_equipped_red_soul = (u8)w0;
#else
    (void)n0;
    (void)w0;
#endif
}
#endif

/* The crossing target of a door record (an image address), or CROSSING_NO_ARRIVAL for a door that is not an exit
 * or not linked. Called by aria_door_exit_hook (hooks.s) with r4 of the door loader. */
unsigned aria_exit_target(u32 door)
{
    u32 i;

    for (i = 0; i < aria_exit_count; i++) {
        /* Several exit records may name the same door (the systematic boundary ends of m2-boundaries-aria.md repeat
         * the first prototype's records): the first LINKED one wins, an unlinked one does not hide a later link. */
        if (aria_exits[i].door == door && aria_exits[i].target != CROSSING_NO_ARRIVAL) {
#ifdef AOF_ARIA_TEST_EXIT_TARGET
            /* TEST ONLY (emulator checks): send every listed exit to this arrival instead of its link. */
            return AOF_ARIA_TEST_EXIT_TARGET;
#endif
            return aria_exits[i].target;
        }
    }
    return CROSSING_NO_ARRIVAL;
}
