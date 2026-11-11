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
 */
#include "kernel.h"
#include "crossings.h"

/* Engine code (symbols.txt). */
s32 aria_reset_update(void);
s32 aria_load_slot(s32 slot);
u32 aria_save_slot(s32 slot);
s32 aria_clear_slot(s32 slot);
s32 aria_slot_header(s32 slot, s32 index);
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
extern volatile u8 aria_current_save_slot;
extern u32 aria_slot_part2[], aria_player_block[], aria_file_header1[];

#define GAME_MODE_SAME_MODE (-1)
#define GAME_MODE_IN_GAME 4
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
        aria_set_event_flag(EVENT_OPENING_SEEN);
        aria_soul_counts[0] = (aria_soul_counts[0] & 0xF0) | OPENING_SOUL_COUNT;
        aria_equipped_red_soul = OPENING_RED_SOUL;
    }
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
            return GAME_MODE_SAME_MODE; /* the mode was set above; the dispatcher leaves stage and sub alone */
        }
        if (AOF_SAVE_LAYER)
            aria_hide_stale_live_copies();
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
    kernel_save_clear_live(KERNEL_ENGINE_ARIA);
    file = kernel_save_active_file();
    if (aria_save_slot(LIVE_SLOT(file)) == 0)
        kernel_save_mark_live(KERNEL_ENGINE_ARIA);
    kernel_handover(target);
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
