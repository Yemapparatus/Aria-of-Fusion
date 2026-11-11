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
 * Otherwise the vanilla reset state runs unchanged (licence logo, Konami logo, title).
 *
 * Facing. The player entity does not exist yet when the arrival is set up. Mode 4 creates it through the
 * character-init table (entry 0 at 0x084F10AC, patched to aria_player_init). The arrival leaves its local index in
 * the game-mode stage byte, which game mode 4 does not use, and aria_player_init applies the arrival's facing and
 * clears the byte back to the 0 a normal mode change leaves there.
 *
 * Exit. hooks.s cuts into the door loader (0x080104C8) after the door record has been chosen and asks
 * aria_exit_target() for that record's crossing target. Doors that are not listed return CROSSING_NO_ARRIVAL and the
 * vanilla path continues unchanged.
 *
 * No persistence yet: every arrival starts from a fresh new-game state (shared save work pending).
 */
#include "kernel.h"
#include "crossings.h"

/* Engine code (symbols.txt). */
s32 aria_reset_update(void);
void aria_new_game_player(void);
void aria_set_event_flag(s32 flag);
void aria_soma_init(void *entity);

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

#define GAME_MODE_SAME_MODE (-1)
#define GAME_MODE_IN_GAME 4
#define EVENT_OPENING_SEEN 0x20        /* set by the opening scenes in 00-00 (measured; docs/design/m1-aria-track.md) */
#define OPENING_RED_SOUL 1             /* equipped red soul after the opening (1-based) */
#define OPENING_SOUL_COUNT 1           /* count of soul 0 after the opening */
#define FILE_FLAGS_NEW_GAME 0x08      /* bits 3-5 = 1: "NEW GAME" on an empty file (cvaos sub_08007204) */
#define BLDCNT_ALL_DARKEN 0x00FF       /* every layer and the backdrop as first target, brightness decrease */
#define BLDY_MAX 16
#define FLIP_LEFT 0x40
#define ARRIVAL_MARK 0x80              /* stage byte = ARRIVAL_MARK | local index while an arrival is pending */

#if AOF_ARRIVALS_ARIA > 0x7F
#error "the arrival marker holds local indexes up to 0x7F"
#endif

static void aria_arrive(unsigned local, const struct AriaArrival *a)
{
    /* What the new-game path does after name entry and the intro (cvaos sub_08008ED0), with the arrival's room:
     * level 1 kit, souls, HP/MP, default buttons; then the room the in-game mode loads. */
    aria_new_game_player();
    aria_file_flags = (aria_file_flags & ~0x38) | FILE_FLAGS_NEW_GAME;
    /* What the opening scenes in 00-00 leave behind (measured on vanilla, docs/design/m1-aria-track.md): event flag
     * 0x20 and the first red soul, owned once and equipped. Mode 4 recomputes the stats when it loads the room. */
    aria_set_event_flag(EVENT_OPENING_SEEN);
    aria_soul_counts[0] = (aria_soul_counts[0] & 0xF0) | OPENING_SOUL_COUNT;
    aria_equipped_red_soul = OPENING_RED_SOUL;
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
            return GAME_MODE_SAME_MODE; /* the mode was set above; the dispatcher leaves stage and sub alone */
        }
    }
    return next;
}

/* Character-init table entry 0 (Soma). Runs when mode 4 creates the player entity (sub_0801487C). */
void aria_player_init(void *entity)
{
    unsigned st = aria_game_mode_stage;

    aria_soma_init(entity);
    if (aria_game_mode == GAME_MODE_IN_GAME && (st & ARRIVAL_MARK)) {
        unsigned local = st & ~ARRIVAL_MARK;
        if (local >= 1 && local <= aria_arrival_count && aria_arrivals[local - 1].facing)
            aria_player_flags58 |= FLIP_LEFT;
        aria_game_mode_stage = 0;
    }
}

/* The crossing target of a door record (an image address), or CROSSING_NO_ARRIVAL for a door that is not an exit
 * or not linked. Called by aria_door_exit_hook (hooks.s) with r4 of the door loader. */
unsigned aria_exit_target(u32 door)
{
    u32 i;

    for (i = 0; i < aria_exit_count; i++) {
        if (aria_exits[i].door == door) {
#ifdef AOF_ARIA_TEST_EXIT_TARGET
            /* TEST ONLY (emulator checks): send every listed exit to this arrival instead of its link. */
            if (aria_exits[i].target != CROSSING_NO_ARRIVAL)
                return AOF_ARIA_TEST_EXIT_TARGET;
#endif
            return aria_exits[i].target;
        }
    }
    return CROSSING_NO_ARRIVAL;
}
