/* blocks.c - R2 playtest batch 14, lane SW: a swap keeps the room's broken blocks (the lead, 2026-11-26: "If the player
 * stands where a breakable block was and then swaps characters, that character will swap and clip inside the new
 * blocks, causing clipping out of bounds"; docs/design/m15-swap-anywhere.md 14).
 *
 * Why the blocks came back. A swap re-enters Fusion and loads the live copy (Fusion's save file), whose room load
 * rebuilds the room's clipdata from the ROM. Of the blocks the player broke, only the "never reform" ones are kept: the
 * save holds Fusion's own list of them (gNeverReformBlocks, EWRAM 0x02036000: per area entries {room, x, y}, 0xFF
 * ends a list; Main Deck's list at index 0 is twice as long, area n's at n + 1), and the room load clears each of this
 * room's (mf block.c BlockRemoveNeverReformBlocks: the clipdata to air, BG1's tile to 0). Every other broken block (the
 * reforming and the "no reform" shot, bomb, missile, speed, Screw Attack and crumble blocks, the bomb chains) comes back
 * solid, under a hero who may stand in its place.
 *
 * What is done. As a swap leaves (crossing.c fusion_store_live, the exit's target the resume entry), the room's
 * clipdata as the ROM holds it is decompressed (RleDecompress, as RoomLoadBackgrounds does) into the BG0 map's buffer
 * (scratch: the engine is left right after), and every tile that is a breakable block there (MARS's ClipdataTile
 * values 0x50-0x61, 0x6B-0x6D, 0x70-0x77; hidden tanks excluded) and air now is appended to this area's never-reform
 * list, after a marker entry {0xFE, count, 0xA5} (0xFE is no room: the list's readers skip it), and the area's count
 * (gNumberOfNeverReformBlocks, IWRAM 0x03000033 + area: SramWrite_WorldData saves count x 3 bytes of each list, read
 * in mf's disassembly) grows by as many. The live copy written next holds them, so the swap's room load clears them as Fusion's own never-reform blocks: every block broken before
 * the swap is still broken after it. The marker and its entries are taken out again (fusion_swap_blocks_cleanup) at the
 * next ordinary room load (hooks.s fusion_hook_roomreset_loading, gIsLoadingFile clear), before any save (crossing.c
 * fusion_quicksave) and before the next live copy is written, so outside the swap's own room visit the blocks are
 * Fusion's again (they reform as they would after leaving the room).
 * Breakage (tools/emu_checks/swap_menu.py, swap-blocks): FUSION_MUT_SWAP_BLOCKS_BACK (nothing kept: the blocks come
 * back, as before).
 *
 * R2 batch 16, lane K (the lead, 2026-11-27: "Missile block guarding min--fridge re-formed when I went to exit. Ensure
 * blocks that are supposed to stay broken do so"; docs/design/m14-swap.md 11). Fusion keeps one invariant on these
 * lists that the cleanup above broke: a list holds exactly its count of entries and every byte after them is 0xFF
 * (mf block.c BlockStoreSingleNeverReformBlock appends at the first entry whose room is 0xFF and writes no new end;
 * SramWrite_WorldData saves count x 3 bytes, rounded up to 4; SramRead_WorldData fills the lists with 0xFF and reads
 * them back). The cleanup moved the entries after a marker down and ended the list with one 0xFF, leaving the swap's
 * old entries behind it; Fusion's next never-reform block took that end, the old entries became part of the list
 * again past its count, and the next block after them lay past the count: the next store (a swap, a crossing, a save)
 * dropped it, and the block came back (measured in 5/45, Flooded Tower's missile block beside the Mini-Fridge: tools/
 * spikes/batch16-k/nr_probe.py drift). Now the cleanup fills everything after the kept entries with 0xFF and sets the
 * count to them, and a swap's keeping sets the count to the list's own length, so the count and the list agree at
 * every store. Breakage (tools/emu_checks/blocks_stay.py): FUSION_MUT_NR_OLD_CLEANUP (the cleanup of batch 14). */
#include "kernel.h"
#include "crossings.h"

#if AOF_HERO_UNITS && AOF_SAVE_LAYER

typedef unsigned short u16_t;

extern volatile u8 gCurrentArea, gCurrentRoom;
extern u32 RleDecompress(u32 isBg, const u8 *src, u8 *dst);

#define AREA_LEVELS ((const u8 *const *)0x0879B8BC)      /* sAreaRoomEntryPointers (MARS structs.inc AreaLevels) */
#define ROOM_ENTRY_SIZE 0x3C
#define ROOM_CLIPDATA 0x14                                /* struct RoomEntryRom +0x14: the clipdata (w, h, RLE) */
#define LIVE_CLIP (*(u16_t *volatile *)0x0300009C)        /* gBackgroundsData.pClipDecomp (mf linker.ld 0x84 + 0x18) */
#define CLIP_WIDTH (*(volatile u16_t *)0x030000A0)
#define CLIP_HEIGHT (*(volatile u16_t *)0x030000A2)
#define SCRATCH ((u16_t *)0x02029000)                     /* gDecompBg0Map, 12 KiB (mf linker.ld) */
#define SCRATCH_TILES 0x1800u
#define NEVER_REFORM ((u8 *)0x02036000)                   /* gNeverReformBlocks[areas][512] */
#define NR_COUNT ((volatile u8 *)0x03000033)              /* gNumberOfNeverReformBlocks[area]: the save keeps this many */
#define NR_SIZE 512u
#define NR_ENTRY 3u
#define MARK_ROOM 0xFE
#define MARK_TAG 0xA5
#define AREA_MAIN_DECK 0
#define AREA_COUNT 7

static u8 *list_of(u32 area, u32 *max)
{
    u32 i = area, n = NR_SIZE / NR_ENTRY;

    if (i != AREA_MAIN_DECK)
        i++;
    else
        n *= 2;
    *max = n;
    return NEVER_REFORM + i * NR_SIZE;
}

static u32 breakable(u32 clip)
{
    return (clip >= 0x50 && clip <= 0x61 && clip != 0x5F) || (clip >= 0x6B && clip <= 0x6D)
        || (clip >= 0x70 && clip <= 0x77);
}

extern volatile u8 fusion_nr_pending;            /* symbols.txt 0x020334FC: InitializeGame zero-fills it */
void fusion_swap_blocks_cleanup(void);

/* An ordinary room load (hooks.s fusion_hook_roomreset_loading). Markers reach the lists only through a swap: its
 * keeping writes them just before the hand-over, and its re-entry (crossing.c fusion_resume_swap) loads them back
 * and sets fusion_nr_pending; every other copy Fusion loads was stored after a cleanup (an exit's live copy, a save,
 * the checkpoint a death, a Continue or a warp restores). So the first ordinary room load after a swap tidies the
 * lists and every other one does nothing at all: cheaper than batch 14's walk, which ran at every room load. (Lane I,
 * 2026-11-27: the walk to every list's full length made Soma's elevator ride end a frame late on the MARS demo.) With
 * FUSION_MUT_NR_OLD_CLEANUP, batch 14's walk at every room load, as before. */
void fusion_swap_blocks_room_load(void)
{
#ifndef FUSION_MUT_NR_OLD_CLEANUP
    if (!fusion_nr_pending)
        return;
    fusion_nr_pending = 0;
#endif
    fusion_swap_blocks_cleanup();
}

/* Take every marker and its entries out of every area's list (the list compacted, its end mark moved). */
void fusion_swap_blocks_cleanup(void)
{
    u32 a, max, r, w;

#ifndef FUSION_MUT_NR_OLD_CLEANUP
    for (a = 0; a < AREA_COUNT; a++) {
        u8 *l = list_of(a, &max);
        u32 n = NR_COUNT[a], e;

        if (n > max)
            n = max;
        for (r = w = 0; r < n && l[r * NR_ENTRY] != 0xFF; ) {
            if (l[r * NR_ENTRY] == MARK_ROOM && l[r * NR_ENTRY + 2] == MARK_TAG) {
                r += 1u + l[r * NR_ENTRY + 1];
                continue;
            }
            if (w != r) {
                l[w * NR_ENTRY] = l[r * NR_ENTRY];
                l[w * NR_ENTRY + 1] = l[r * NR_ENTRY + 1];
                l[w * NR_ENTRY + 2] = l[r * NR_ENTRY + 2];
            }
            w++;
            r++;
        }
        /* Fusion's invariant: nothing but 0xFF after the count. Only the entries the walk vacated ([w, r): a marker's
         * run moved down over) can hold anything else: past r the list ended in 0xFF already (the keeping writes its
         * end after its run). So an ordinary room load with no marker costs only the walk to the list's end, as
         * batch 14's did (filling every list to its full length made a room load miss a VBlank: lane I's measure,
         * 2026-11-27, 16 checks a frame late). */
        if (r > max)
            r = max;
        for (e = w * NR_ENTRY; e < r * NR_ENTRY; e++)
            l[e] = 0xFF;
        if (NR_COUNT[a] != w)
            NR_COUNT[a] = (u8)w;
    }
    return;
#endif
    for (a = 0; a < AREA_COUNT; a++) {
        u8 *l = list_of(a, &max);
        for (r = w = 0; r < max && l[r * NR_ENTRY] != 0xFF; ) {
            if (l[r * NR_ENTRY] == MARK_ROOM && l[r * NR_ENTRY + 2] == MARK_TAG) {
                r += 1u + l[r * NR_ENTRY + 1];
                continue;
            }
            if (w != r) {
                l[w * NR_ENTRY] = l[r * NR_ENTRY];
                l[w * NR_ENTRY + 1] = l[r * NR_ENTRY + 1];
                l[w * NR_ENTRY + 2] = l[r * NR_ENTRY + 2];
            }
            w++;
            r++;
        }
        if (w < r && w < max)
            l[w * NR_ENTRY] = 0xFF;
        if (w < r)
            NR_COUNT[a] = (u8)(NR_COUNT[a] > r - w ? NR_COUNT[a] - (r - w) : 0);
    }
}

/* As a swap leaves: this room's broken blocks into the never-reform list, behind a marker. */
void fusion_swap_keep_blocks(void)
{
    const u8 *entry, *src;
    u32 area = gCurrentArea, room = gCurrentRoom, w, h, max, used, mark, n = 0, x, y;
    u16_t *live = LIVE_CLIP;
    u8 *l;

#ifdef FUSION_MUT_SWAP_BLOCKS_BACK
    return;
#endif
    if (area >= AREA_COUNT || !live)
        return;
    entry = AREA_LEVELS[area] + room * ROOM_ENTRY_SIZE;
    src = *(const u8 *const *)(entry + ROOM_CLIPDATA);
    w = src[0];
    h = src[1];
    if (w != CLIP_WIDTH || h != CLIP_HEIGHT || w * h > SCRATCH_TILES)
        return;
    RleDecompress(1, src + 2, (u8 *)SCRATCH);
    l = list_of(area, &max);
    for (used = 0; used < max && l[used * NR_ENTRY] != 0xFF; used++)
        ;
    if (used + 2 > max)
        return;
    mark = used++;
    for (y = 0; y < h; y++)
        for (x = 0; x < w; x++) {
            u32 i = y * w + x;
            if (live[i] != 0 || !breakable(SCRATCH[i]))
                continue;
            if (used >= max - 1 || n >= 0xFF || NR_COUNT[area] + n + 2 > 0xFF)
                break;
            l[used * NR_ENTRY] = (u8)room;
            l[used * NR_ENTRY + 1] = (u8)x;
            l[used * NR_ENTRY + 2] = (u8)y;
            used++;
            n++;
        }
    if (!n) {
        l[mark * NR_ENTRY] = 0xFF;                     /* nothing broken: no marker either */
        return;
    }
    l[mark * NR_ENTRY] = MARK_ROOM;
    l[mark * NR_ENTRY + 1] = (u8)n;
    l[mark * NR_ENTRY + 2] = MARK_TAG;
    if (used < max)
        l[used * NR_ENTRY] = 0xFF;
#ifndef FUSION_MUT_NR_OLD_CLEANUP
    NR_COUNT[area] = (u8)used;                         /* lane K: the count is the list's length, the marker's run in it */
#else
    NR_COUNT[area] = (u8)(NR_COUNT[area] + 1 + n);     /* SramWrite_WorldData saves count * 3 bytes of the list */
#endif
}

#endif
