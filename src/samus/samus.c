/* The Samus unit (shipping; built with build_combined.py --hero-units): Samus as the hero inside Aria, behind the
 * kernel's active-hero byte. Design, hooks, costs and faults: docs/design/m3-samus-in-aria.md. Copied from the test
 * unit samus-all (src/kernel/testhooks/samus-all, left as it is) with these changes (search "m3:"):
 *   - who plays: the create-table selector asks kernel_hero_active() once per boot (at the first player create of
 *     the arrival or Continue) instead of the unit byte CTL+0xBA;
 *   - her state: her record (port-hero-records.md) is read from the kernel at that create and applied after
 *     SamusInit; a first visit starts from Fusion's vanilla new game (99 of 99 energy, nothing else). The record is
 *     written at every exit and at every statue save, before the commit, through the visitor hook the Aria unit
 *     calls (src/aria/crossing.c, word aria_visitor_hook);
 *   - the host's hero (H2): Soma's player block (0x190 bytes) is copied when she arrives and put back before every
 *     Aria slot write (exit and statue), so Aria's save holds Soma as he was left; while she plays, his HP word
 *     stands for her energy and a drop is an enemy hit on her, scaled into her energy (H4);
 *   - her death: at energy 0 slot 0 is handed to Soma's update with HP 0, so Aria's death, game over and the
 *     kernel's restore run (drawn as Soma's death: a known fault);
 *   - her shots: scaled into the enemy's HP before the enemy's own hit handler runs (H4);
 *   - Fusion's collision routines are gated like the sound routines: they answer from Aria's cells only inside her
 *     swap, so an image that also runs Fusion keeps Fusion's own collision (patches.json, hook.s).
 *   - Soma's HP word shows her energy in his units while she plays (2 x energy, at most his max HP).
 *
 * History, the test unit's header: samus-all (docs/design/port-samus-all.md): one unit with all four Samus-in-Aria prototypes merged.
 *   - samus-hero: Samus is THE player. Since stage 1 of the hero ports: hero byte left at 0 and a selector in the
 *     create table (decision H3), one swap a frame, Soma's OAM place and priority, the enemy's own hit handler,
 *     Fusion's sound gated (docs/design/port-samus-all.md). Text below is samus-hero's original header.
 *   - samus-moves: her projectiles (Fusion's ProjectileUpdate, ProjectileDrawAll_False/_True, beam and missile tile
 *     loaders) inside the same swap; the swap window 0x0000-0x0C00 whole (gSpriteData etc. travel with her).
 *   - samus-slopes: exact ground: SamusCheckCollisionAtPosition and ClipdataProcessForSamus replaced (patches.json) by
 *     the bridge of tools/spikes/samus-collision/aria_clip.c, with the samus-hero X_OFF shift applied in cell().
 *   - fix: gSamusUseYVelocityForX (IWRAM 0x03004810, cleared by Fusion's physics every frame; in Aria that word is
 *     IWRAM code) is in the swap window, so Aria's instruction there is no longer overwritten.
 * Extra control (beyond samus-hero's map): CTL+0x40 u8 projectile flags (bit0 update+draw, bit1 one-shot load of
 *   her shot graphics, bit2 hits against Aria enemies; set to 3 at create); CTL+0x41 bit0 slope height under her
 *   centre, bit1 (test) leave 0x03004810 out of the swap as the earlier units did; CTL+0x42 u16 hits; +0x44 s16 HP after the last hit; +0x46 u8 last return; +0x47 u8 last slot;
 *   +0x48 u16 attack type; +0x50 the 8-byte hit record.
 *
 * samus-hero header: */
/* TEST ONLY. Samus as THE player in Aria (docs/design/port-samus-hero.md). Built from samus-proto (Fusion's own Samus
 * code with a narrowed IWRAM swap) and samus-dummy (a third hero through three-entry create and update tables).
 *
 * (Superseded: the hero byte is no longer set to 2.) The first player create (entry 0 of our create table) runs Soma's create for
 * the default fields of slot 0 (sprite, hitbox, flags); slot 0's update is then sm_update, and Soma's update never
 * runs. sm_update, once a frame, from Aria's entity pass:
 *   - reads slot 0's room position; if the engine moved slot 0 since our last write (a door, a room load), Samus is
 *     put there;
 *   - swaps Fusion's IWRAM ranges in (IME 0), feeds Aria's keys, runs SamusUpdatePhysics, SamusUpdateCollisionData
 *     (clipdata answered from Aria's collision map), SamusCallUpdateGraphics and SamusDraw, swaps back;
 *   - writes her position to slot 0 (+0x40/+0x44 screen 16.16, +0x48/+0x4C velocity), scrolls the camera to her,
 *     moves the entities by the scroll, streams the room, runs Aria's animation step and publishes the hurtbox
 *     (IWRAM 0x03001A50), and hides Soma's sprite (+0x58 |= 0x20).
 * The per-frame draw hook (sm_aria_draw; m3: at sub_0803DB6C, no longer SoftResetCheck) then copies her OAM from her buffer into Aria's OAM, but only on frames
 * where the update ran (so not over the pause menu).
 *
 * Control block CTL (EWRAM 0x0203B000):
 *   +0x00 u8 enable (0 = Samus's update only keeps slot 0 still); the unit sets it to 1 at create
 *   +0x01 u8 flags: bit0 init next update; bit4 keys from +0x18 (test) instead of Aria's
 *   +0x04 u32 updates run   +0x08 u16 cost (scanlines)   +0x0A max cost   +0x0C keys fed
 *   +0x10 u32 resyncs (the engine moved slot 0)   +0x14 u8 oam entries   +0x15 u8 updates since the last draw
 *   +0x16 u8 breadcrumb   +0x18 u16 test keys  +0x1A previous   +0x20 s16 last room x written  +0x22 last room y
 *   +0x28 u32 creates   +0x2C u32 updates skipped (not in play)   +0x34 u16 HP last update   +0x38 u32 hurt poses
 *   +0x3C u32 zero word (DMA fill source) */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;
typedef void (*entity_fn)(u8 *e);
#include "kernel.h"
#include "iwram.h"

/* m3: decision H4, the numbers, in one place (port-samus-hud-items.md 3.3 and 3.4, as corrected by its verifier).
 * Enemy hit on her: energy loss = max(1, d * HIT_K_NUM / HIT_K_DEN), d = what Aria's DamagePlayer took off Soma's
 * HP word (2 ATK - Soma's DEF, so DEF_samus 0 is approximated by Soma's DEF: INFERRED close for an early Soma).
 * Her shot on an enemy: Aria HP loss = Fusion damage * SHOT_S (the enemy's own handler then takes its usual >= 1 more,
 * Aria's DEF step is skipped as the study suggests for late enemies). Suits are not applied (none in a fresh record). */
#define HIT_K_NUM      1u
#define HIT_K_DEN      2u                /* k = 0.5, the study's default */
#define SHOT_S         17                /* s = 17, the study's default */
#define FRESH_ENERGY   99u               /* a first visit: Fusion's new game (99 of 99, nothing else) */

/* m3: the visitor's own RAM, EWRAM 0x0203F400-0x0203F5FF: inside the kernel front end's area (0x0203F000-0x0203FFFF),
 * which only the front end uses while no engine runs, and which vanilla Aria never uses (m1-aria-track.md 12; the
 * Aria unit's adventure word 0x0203F7FC is the same case). Aria's start-up clears it at every boot. */
#define VIS            0x0203F400u
#define VIS_HOST_BLOCK (VIS + 0x000)     /* 0x190: Soma's player block as she found it */
#define VIS_RECORD     (VIS + 0x190)     /* 0x30: her record, as read at the arrival and as written */
#define VIS8(o)        (*(volatile u8 *)(VIS + 0x1C0 + (o)))
#define VIS16(o)       (*(volatile u16 *)(VIS + 0x1C0 + (o)))
#define VIS32(o)       (*(volatile u32 *)(VIS + 0x1C0 + (o)))
/* VIS8(0) asked (1 = the kernel was asked this boot); VIS8(1) hero (0 Samus, 1 Soma); VIS8(2) record valid at the
 * arrival; VIS8(3) host block saved; VIS8(4) record applied; VIS32(8) records written; VIS32(0xC) host restores;
 * VIS32(0x10) hits taken; VIS16(0x14) last loss; VIS32(0x18) deaths; VIS16(0x1C) her energy seen last update;
 * VIS32(0x20) shots scaled; VIS32(0x24) last kernel_hero_write result | 0x100; VIS8(6) Aria's byte at 0x03006000
 * while her swap is in (sm_update). */
#define ARIA_PLAYER_BLOCK 0x0201325Cu
#define ARIA_PLAYER_SIZE  0x190u
#define ARIA_MAXHP     (*(volatile u16 *)0x0201327Eu)
#define REC_HDR        0x10u
#define REC_PAYLOAD    0x20u
#define REC_HERO_SAMUS 1u                /* port-hero-records.md: hero id 1 Samus, 2 Soma */
#define REC_WRITER_ARIA 0xA0u
#define VISITOR_MAGIC  0x56495331u        /* "1SIV": the Aria unit's hook word holds this, then the function */
extern volatile u32 sm_visitor_hook[2];  /* aria_visitor_hook (src/aria/symbols.txt): {magic, function} */

#define IWRAM_WIN      0x03000000u
#define ARIA_SAVE      0x02030000u
#define SAMUS_BUF      0x02035800u
#define CTL            ((volatile u8 *)0x0203B000u)
#define CTL16(o)       (*(volatile u16 *)(0x0203B000u + (o)))
#define CTLS16(o)      (*(volatile s16 *)(0x0203B000u + (o)))
#define CTL32(o)       (*(volatile u32 *)(0x0203B000u + (o)))
#define ZERO_CLIP      0x0203B100u
#define ZERO_TABLE     0x0203D200u

#define REG_VCOUNT     (*(volatile u16 *)0x04000006u)
#define REG_IME        (*(volatile u16 *)0x04000208u)
#define REG_DMA3SAD    (*(volatile u32 *)0x040000D4u)
#define REG_DMA3DAD    (*(volatile u32 *)0x040000D8u)
#define REG_DMA3CNT    (*(volatile u32 *)0x040000DCu)

/* Aria's input (cvaos struct InputData at 0x02000014). The first two are the keys the hardware gave this frame;
 * the PLAYER ones are what Aria's own hero is allowed to act on, which SetPlayerInput (cvaos 0x080009A0) forces to
 * 0 for as long as anything holds the player: a conversation, a cutscene, a warp, a room change. Soma reads the
 * player pair, so he stands still through all of those; she read the raw pair until 2026-11-13 and walked through
 * them (the lead: "Samus is not immobilized during cutscenes"), which also left Aria's own sequences waiting for a
 * player who had wandered off. She reads the player pair now. UpdateInput (0x080008B0) refills both every frame
 * and clears the override, so a hold lasts only while it is re-asserted. */
#define ARIA_HELD      (*(volatile u16 *)0x0200001Cu)
#define ARIA_NEW       (*(volatile u16 *)0x0200001Eu)
#define ARIA_RAW_HELD  (*(volatile u16 *)0x02000014u)
#define ARIA_RAW_NEW   (*(volatile u16 *)0x02000016u)
#ifdef SM_MUT_RAW_KEYS                   /* the samus-castle check's breakage: the raw keys again */
#undef ARIA_HELD
#undef ARIA_NEW
#define ARIA_HELD      ARIA_RAW_HELD
#define ARIA_NEW       ARIA_RAW_NEW
#endif
#define ARIA_OAM       0x03000C58u
#define CAM_X          (*(volatile u16 *)0x0200A09Au)
#define CAM_Y          (*(volatile u16 *)0x0200A09Eu)
#define PLAYER         ((u8 *)0x020004E4u)

#define F8(a)          (*(volatile u8 *)(a))
#define F16(a)         (*(volatile u16 *)(a))
#define F32(a)         (*(volatile u32 *)(a))
#define E32(e, o)      (*(volatile s32 *)((e) + (o)))
#define gBackgroundsData_pClip   0x0300009Cu
#define gBackgroundsData_clipW   0x030000A0u
#define gBackgroundsData_clipH   0x030000A2u
#define gSubGameMode1            0x03000BE0u
#define gOamData                 0x03000DE8u
#define gButtonInput             0x030011E8u
#define gChangedInput            0x030011ECu
#define gNextOamSlot             0x030011EEu
#define gSamusData               0x03001244u
#define SPARK_TIMER              (*(volatile u8 *)0x030012DCu)  /* gSamusAnimationInfo.shinesparkTimer (live) */
/* m7: Aria held the player in the frame before this one. Aria's hold is SetPlayerInput's priority (cvaos: bits 2-7
 * of 0x0200001B), set by the holding object's update, after hers, and cleared by UpdateInput at the top of the next
 * frame, which then leaves the forced keys in place (cvaos main.c); her update never sees it set (measured: the
 * statue's save, 2026-11-16). sm_aria_draw runs before UpdateInput (AgbMain), so it copies it here for the next
 * update. The weapons block's +0x2F6. */
#define SPARK_HELD               (*(volatile u8 *)0x0203DFF6u)
#define gPreventMovementTimer    0x03001348u
#define gTilemapAndClipPointers  0x03004DDCu
#define gClipdataCodePointer     0x03005318u
#define CLIP_SOLID     0x01000001u
#define SALL_MAGIC     0x53414D55u      /* CTL+0xBC while her swap is in: Fusion's sound gates return (hook.s) */
#define SOMA_FLAG      0x03006000u      /* the Soma unit's switch byte (src/soma soma.c S.on), read by its Fusion hooks */

#define SB(a)          (SAMUS_BUF + ((a) - IWRAM_WIN))
#define S_X            (*(volatile u16 *)SB(gSamusData + 0x16))
#define S_Y            (*(volatile u16 *)SB(gSamusData + 0x18))
#define S_DIR          (*(volatile u16 *)SB(gSamusData + 0x12))
/* Samus's feet (sub-pixel y / 4) sit 1 px above the floor, and so does slot 0's y under Aria's own Soma. Until the
 * stage 4 integration this was 2 ("slot 0's y sits 3 px above the floor", samus-dummy FEET, measured in one room on
 * a floor cell with a 2 px base). Measured at the integration on three flat floors with both heroes (00-04, 00-00,
 * 00-05; a scratch probe, m3-heroes.md section 7.2): Soma's slot y is the floor's top - 1 (159 over a floor at 160)
 * and hers was 2 px above his (157). That put the wooden door beside every transition room outside the 2 px window
 * of its own "open" test (vanilla 0x0804DAB4: the door's y within the hero's y .. y + 2), so no such door opened
 * for her from inside a room (the trap of m4-demo-world.md 4). Her slot y is now her feet's pixel row, as his is. */
#define Y_OFF          0
/* Her x is Aria's room x + X_OFF (4 Fusion blocks): Fusion's own code kept her 7 px from the room's left edge
 * (measured at 03-21's left door), so the room is shifted right in her coordinates. */
#define X_OFF          64

extern void sm_SamusInit(void);
extern void sm_SamusUpdatePhysics(void);
extern void sm_SamusUpdateCollisionData(void);
extern void sm_SamusCallUpdateGraphics(void);
extern void sm_SamusDraw(void);
extern void sm_SamusSetPose(u32 pose);
#define ARIA_HP        (*(volatile u16 *)0x0201327Au)
#define SPOSE_HURT_REQUEST 0xFA
extern unsigned sm_aria_collision_at(int x, int y);
extern entity_fn const sm_create_orig[2];
extern void sm_soma_update(u8 *e);
extern void sm_aria_death_a(u32 n);          /* cvaos sub_08021E50 */
extern void sm_aria_death_b(u32 n);          /* cvaos sub_0800C5A8 */          /* cvaos sub_0801B0D8: Soma's update (slot 0 in a plain image) */

/* m4: her life in the castle (life.c, docs/design/m4-samus-life.md). */
extern unsigned sm_life_sync(void);
extern unsigned sm_life_dying(u8 *e);
extern void sm_life_host(void);
extern void sm_life_settle(void);
extern void sm_life_statue(void);
extern void sm_life_gfx_before(void);
extern void sm_life_gfx_after(void);
extern void sm_life_frame(void);
extern void sm_life_hud(void);

extern s16 sm_room_x(u8 *e);
extern s16 sm_room_y(u8 *e);
extern void sm_bg_scroll(s32 bg, s32 dx, s32 dy);
extern void sm_entities_scroll(s32 bg);
extern void sm_room_stream(void);
extern void sm_animate(u8 *e);
extern void sm_player_hurtbox(void);
extern s32 sm_aria_camera_follow(s32 prio, s32 dx, s32 dy);   /* cvaos sub_0800ED24 */
static void her_hurtbox(void);
extern void sm_aria_play_song(u32 id);         /* cvaos PlaySong */
extern void sm_ProjectileUpdate(void);
extern int sm_aria_damage_enemy(u32 enemy, u32 attacker, const u16 *hit);   /* cvaos sub_0806E218 */
extern void sm_ProjectileDrawAll_False(void);
extern void sm_ProjectileDrawAll_True(void);
extern void sm_ProjectileLoadBeamGraphics(void);
extern void sm_ProjectileLoadMissileGraphics(void);
extern u32 sm_aria_sqrt(u32 v);                                            /* cvaos 0x080D8158: the BIOS Sqrt */
/* m5 section 25. An Aria OBJ slot is **sixteen tiles wide and four rows tall** in the 32-tile-wide OBJ grid, so
 * its tiles are four strips of sixteen and not sixty-four in a row. Read from the ROM (cvaos GetVRAMOffset
 * 0x0803D8B4 with the flags halfword at 0x02012FEC, measured 0x0001 in every castle room): the base of slot n is
 * the u16 at 0x080E2B04 + 2n, which is 0x000, 0x080, 0x100, 0x180, 0x010, 0x090, 0x110, 0x190, 0x200, 0x280,
 * 0x300, 0x380, 0x210, 0x290, 0x310, 0x390.
 *
 * A window of hers that is sixty-four tiles in a row therefore covers two whole rows of the grid -- half of one
 * slot and half of another. That is what 0x0C0 was: 0x0C0-0x0CF and 0x0E0-0x0EF are slot 1's, but 0x0D0-0x0DF
 * and 0x0F0-0x0FF are **slot 5's**, which Aria hands out in every castle room measured, and her load wrote over
 * whatever had it (the lead, 2026-11-14: "broken graphics all over now. The boss doors, many parts of enemy
 * sprites, canisters, breakable objects" -- reproduced as a wall torch's flame drawn as a beige blob).
 *
 * The window is laid out the way Aria lays a slot out instead, four strips of sixteen, and it is one whole slot
 * that the unit **claims** from Aria's allocator, so Aria can never hand those tiles to anything. Slots 0-3 were
 * tried first and are not free: Aria draws a wall candle out of slot 2 while she plays, and her window mangled
 * it (measured, 00-05). The lead's rule (2026-11-14) -- "You should be swapping out Soma specific graphics only,
 * since he's the only thing guaranteed not to appear while Samus is in use" -- holds for slot 15, where Soma's
 * own animation frame is uploaded and where her body already lives; it does not hold for the rest of the
 * player's four, which Aria draws from as well. */
#define PROJ_SLOT      14u              /* the slot the unit claims for them (base 0x310) */
#ifdef SM_MUT_PROJ_TILES_IN_POOL
#define PROJ_TILE      0x0C0u           /* the breakage: sixty-four in a row again, half of it Aria's slot 5 */
#define PROJ_STRIPS    0
#else
#define PROJ_TILE      0x310u           /* slot 14, claimed below (strips 0x310, 0x330, 0x350, 0x370) */
#define PROJ_STRIPS    1
#endif
#if PROJ_STRIPS
/* Fusion's projectile tiles 0x80-0xBF are two rows of thirty-two in Fusion's own OBJ grid; the slot is four
 * strips of sixteen. A tile's neighbour to the right must stay +1 and its neighbour below must stay +32, so
 * each Fusion row's left half goes to strips 0 and 1 and its right half to strips 2 and 3: strip
 * 2 * (column >> 4) + row. Packing it the other way round (strip = 2 * row + half) kept every sprite one tile
 * tall right and tore every taller one, which samus-weapons caught. */
#define PROJ_MAP(n)    (PROJ_TILE + ((((((n) >> 4) & 1u) * 2u + ((n) >> 5)) << 5) + ((n) & 15u)))
#else
#define PROJ_MAP(n)    ((PROJ_TILE + (n)) & 0x3FFu)
#endif
/* Row 15, not 7: Aria's HUD draws the HP digits (OAM 0-2) with OBJ row 7, so loading her beam palette there made
 * the HP number unreadable (verifier, 2026-11-11: row 7 read 0000 7FFF 1FFF 02FD 253F 0... with Samus in 03-23,
 * Soma's HUD row otherwise). Row 15 was empty and unused by OAM in 03-20, 03-21 and 03-23; ASSUMED free elsewhere
 * (the row map over all rooms is still to be measured, port-samus-gfx.md 3). */
#ifndef SAMUS_PROJ_PAL
#define SAMUS_PROJ_PAL 15u             /* SAMUS_PROJ_PAL=7: check mutation only (heroes, proj-pal-7) */
#endif
#define PROJ_PAL       SAMUS_PROJ_PAL
/* m4: her arsenal beyond the plain beam (weapons.c, docs/design/m4-samus-weapons.md) */
extern void sw_init(void);
extern void sw_beam_row_base(void);
extern void sw_projectile_update(void);
#ifdef AOF_FUSION_MARS
extern void sw_mars_damages(void);     /* m5: MARS's own beam and missile damage, read where her Fusion RAM is live */
#endif
extern u32 sw_alive(void);
extern u32 sw_proj_ran(void);
extern void sw_hit_pass(u8 *player);
extern u32 sw_oam(volatile u16 *src, u32 n, u16 *out);
extern u32 sw_oam_iw(volatile u16 *src, u32 n, u16 *out);
extern void sw_palettes(void);
extern void sw_blast_display(u32 drawn);
extern void sw_dying(void);
/* m5: the castle's speed while she plays (speed.c, docs/design/m5-samus-speed.md) */
extern void sp_start(void);
extern void sp_lap(u32 i);
extern void sp_update_begin(void);
extern void sp_update_end(void);
extern void sp_clip_count(void);
#define PROJ_SAVE      0x0203D400u      /* 2 KiB + 32: Aria VRAM/palette saved around Fusion's loaders; ASSUMED free */
#define PROJ_PALBUF    0x0203DC40u      /* her beam palette row (32 bytes) */

struct CollisionData {
    u32 type; int subPixelX; int subPixelY; u32 unk_C; u16 unk_10; u16 unk_12; int actor; u16 tileX; u16 tileY;
};

static void dma32(u32 src, u32 dst, u32 bytes);

/* ---- The bridge (tools/spikes/samus-collision/aria_clip.c, GPL-3.0-or-later, our own code), on the target ---- */
/* m5 (2026-11-13, the lead: "Breakable floor above spikes doesn't respond to Samus, she phases through" and
 * "Samus doesn't respond to spikes, she phases through"): Aria's collision byte carries a floor effect beside the
 * shape. On a flat cell, bit 2 set means the cell has one, and its type is bits 4-5 (cvaos
 * src/code/code_08014548.c, where Aria's own hero latches it at player +0x50D). Measured over every room of the
 * game (tools/spikes/samus-collision/aria_rooms.py) only four values carry one: 0x04, 0x14, 0x27 and 0x37, which
 * are types 0 to 3. Measured on Aria's own hero, standing 150 frames on each against a plain floor cell of the
 * same room: types 1, 2 and 3 are spikes and type 0 costs no HP (docs/design/m5-samus-castle.md 10). */
#define ARIA_TOP       0x01
#define ARIA_BOTTOM    0x02
#define ARIA_FLIP_EFF  0x04              /* on a flat cell: this cell has a floor effect, type in bits 4-5 */
#define ARIA_EFF_MASK  0xC4              /* (b & ARIA_EFF_MASK) == ARIA_FLIP_EFF: a flat cell with an effect */
#define ARIA_EFF_TYPE  0x30
#define ARIA_SLOPE_MASK 0xC0
#define ARIA_FULL16    0xFF
#define FCLIP_AIR 0
#define FCLIP_SOLID 1
#define FCLIP_LEFT_STEEP 2
#define FCLIP_RIGHT_STEEP 3
#define FCLIP_LEFT_UPPER_SLIGHT 4
#define FCLIP_LEFT_LOWER_SLIGHT 5
#define FCLIP_RIGHT_LOWER_SLIGHT 6
#define FCLIP_RIGHT_UPPER_SLIGHT 7
#define FCLIP_PASS_THROUGH_BOTTOM 12
#define FCLIP_SOLID_FLAG (1u << 24)
#define FSLOPE_NONE 0
#define FSLOPE_STEEP 1
#define FSLOPE_SLIGHT 2
#define FKEY_RIGHT (1 << 4)
#define FKEY_LEFT (1 << 5)

/* m5 (the castle's slow motion, 2026-11-12): a cache of Aria's cells for one update. Each call into Aria's lookup
 * (sub_08001A00 and sub_08001800, from ROM) costs about 0.6 scanline, and Fusion's collision and the stairs rules
 * (stair_snap) ask for the same few cells many times a frame (measured: 28 lookups a frame standing still in 00-03).
 * 16 words at EWRAM 0x0203F760 (free in the map of m3-heroes.md section 6): cell x | cell y << 12 | byte << 24, all
 * ones empty. Emptied at the start of every update (cell_cache_clear), so a new room or a changed cell (a broken wall)
 * is read afresh; within one update nothing of Aria's runs between two lookups. The index takes a 4 x 4 block of
 * cells without a clash, and her ceiling probe (4 cells above her feet) apart from her floor. CTL+0xEC u32 lookups
 * answered from the cache, +0xF0 u32 lookups made. */
#define CELL_CACHE     ((volatile u32 *)0x0203F760u)

/* m5 48 (the slowdown pass, the lead's "Go ahead with the slowdown pass", 2026-11-15; m5-samus-speed.md 10): Aria's
 * cell lookup read directly. Each miss of the cache above called Aria's own routine (cvaos sub_08001A00, which calls
 * sub_08001800), about 550 cycles from the cartridge (measured: 8,000 cycles a frame for her 15 misses while she fires
 * in 00-00, where no enemy calls it). It is a short computation on four things of Aria's (read: cvaos code_08001194.c
 * and its disassembly): BG1's metadata (gEwramData->bgInfo[1].pBgMetadata, EWRAM 0x0200A094: +0 width and +1 height in
 * screens, +2 flags, +8 the collision table, +0xC the 32 px metatile map), the room clamped to its cells (a one-screen
 * room is 30 by 26), the metatile's index and its two flips (bits 14 and 15), and the collision byte of the 8 px cell
 * in the table (bit 1 of the flags picks the table at EWRAM 0x0200E0D0 instead). A slope's byte has bit 2 toggled by
 * the horizontal flip; the vertical flip is never applied (Aria tests it against a mask it cannot match). Index 0 reads
 * the byte before the table, as Aria's does. The flips go to Aria's byte at IWRAM 0x03003CBC (gUnk_03002CB0.unk_100C),
 * as Aria's routine leaves them. While bits 6-7 of EWRAM 0x0200A074 are set (in many rooms: 00-03, 00-05, the save
 * and statue rooms, measured), an empty or water cell whose 16 px block is marked in the bitmap at EWRAM 0x0200F0C0
 * (128 words a column of 32 blocks) reads 3, solid both ways (Aria's doors and the like). One case is handed to Aria's
 * own routine: a room without a collision table, where it reads registers it never set; so is every lookup while test
 * switch AC_SWITCH bit 0 is set (as before this pass). Bit 1 sweeps the room: each update 64 cells of the room and a
 * 2-cell margin are looked up both ways and compared, byte and flips (the samus-cells check). */
#define AC             0x0203DC60u      /* 0x0203DC60-0x0203DC8F, free (m3-heroes.md section 6): below the weapons */
#define AC_SWITCH      (*(volatile u8 *)(AC + 0x00))   /* test: bit0 Aria's own lookup always, bit1 the sweep */
#define AC_FALLBACKS   (*(volatile u32 *)(AC + 0x04))  /* lookups handed to Aria's own routine */
#define AC_COMPARED    (*(volatile u32 *)(AC + 0x08))  /* sweep: cells compared */
#define AC_DIFFER      (*(volatile u32 *)(AC + 0x0C))  /* sweep: cells that differed (byte or flips) */
#define AC_SWEEP       (*(volatile u32 *)(AC + 0x10))  /* sweep: the next cell, an index into the room and its margin */
#define AC_SWEEP_META  (*(volatile u32 *)(AC + 0x14))  /* sweep: the metadata the sweep is in (a new room restarts it) */
#define AC_ROOMS       (*(volatile u32 *)(AC + 0x18))  /* sweep: whole rooms compared */
#define AC_LAST_DIFF   (*(volatile u32 *)(AC + 0x1C))  /* sweep: the last cell that differed, cell x | cell y << 16 */
#define AC_FLIPPED     (*(volatile u32 *)(AC + 0x20))  /* sweep: slope cells whose byte the horizontal flip changed */
#define AC_BLOCKED     (*(volatile u32 *)(AC + 0x24))  /* sweep: cells the 16 px block bitmap made solid */
#define AC_MODE_CELLS  (*(volatile u32 *)(AC + 0x28))  /* sweep: cells compared while the bitmap mode was on */
#define AC_LAST_KIND   (*(volatile u8 *)(AC + 0x2C))   /* the last direct read: bit0 flipped slope, bit1 bitmap block */
#define ARIA_BG1_META  (*(volatile u32 *)0x0200A094u)
#define ARIA_A074      (*(volatile u8 *)0x0200A074u)
#define ARIA_FLIPS     (*(volatile u8 *)0x03003CBCu)
#define ARIA_BLOCKS    ((const volatile u32 *)0x0200F0C0u)

static unsigned aria_cell_fast(int x, int y)
{
    const volatile u8 *m = (const volatile u8 *)ARIA_BG1_META;
    const u8 *coll = (*(volatile u16 *)(m + 2) & 2) ? (const u8 *)0x0200E0D0u : *(const u8 * const volatile *)(m + 8);
    const u16 *map = *(const u16 * const volatile *)(m + 0xC);
    u32 w8 = m[0], h8 = m[1], tile, flip;
    s32 cx = x >> 3, cy = y >> 3, wc = w8 != 1 ? (s32)(w8 << 5) : 30, hc = h8 != 1 ? (s32)(h8 << 5) : 26, off;
    unsigned b;
    if (cx < 0)
        cx = 0;
    else if (cx >= wc)
        cx = wc - 1;
    if (cy < 0)
        cy = 0;
    else if (cy >= hc)
        cy = hc - 1;
    tile = map[(u8)((u32)cx >> 2) + (((u32)(u8)((u32)cy >> 2) << 3) * w8)];
    flip = tile & 0xC000;
    ARIA_FLIPS = (u8)(flip >> 12);
    tile &= 0x3FFF;
    if (!tile)
        off = -1;
    else {
        u32 sx = (u32)cx & 3, sy = (u32)cy & 3;
        if (flip & 0x4000)
            sx = 3 - sx;
        if (flip & 0x8000)
            sy = 3 - sy;
        off = (s32)(((tile - 1) << 4) + sx + (sy << 2));
    }
    b = coll[off];
    if ((b & 0xC0) && (flip & 0x4000)) {
#ifndef SM_MUT_CELL_NO_FLIP      /* the samus-cells check's breakage: a slope's horizontal flip left out */
        b ^= 4;
#endif
        AC_LAST_KIND |= 1;
    }
    if ((ARIA_A074 & 0xC0) && (b == 0 || (b & 8))) {
        u32 bx = (u32)cx >> 1, by = (u32)cy >> 1;
#ifndef SM_MUT_CELL_NO_BLOCKS    /* the samus-cells check's second breakage: the block bitmap left out */
        if (ARIA_BLOCKS[by + ((bx >> 5) << 7)] & (1u << (bx & 31))) {
            b = 3;
            AC_LAST_KIND |= 2;
        }
#else
        (void)bx;
        (void)by;
#endif
    }
    return b;
}

static int aria_cell_own(void)
{
    const volatile u8 *m = (const volatile u8 *)ARIA_BG1_META;
    return !m || !*(volatile u32 *)(m + 8);
}

static unsigned aria_cell(int x, int y)
{
    if ((AC_SWITCH & 1) || aria_cell_own()) {
        AC_FALLBACKS++;
        return sm_aria_collision_at(x, y) & 0xFF;
    }
    return aria_cell_fast(x, y);
}

/* The sweep (test switch AC_SWITCH bit 1): 64 cells an update, row by row over the room and two cells around it. */
static void aria_cell_sweep(void)
{
    const volatile u8 *m = (const volatile u8 *)ARIA_BG1_META;
    u32 w8, h8, wc, hc, n, k;
    if (!(AC_SWITCH & 2) || aria_cell_own())
        return;
    if (AC_SWEEP_META != (u32)m) {
        AC_SWEEP_META = (u32)m;
        AC_SWEEP = 0;
    }
    w8 = m[0];
    h8 = m[1];
    wc = (w8 != 1 ? w8 << 5 : 30) + 4;
    hc = (h8 != 1 ? h8 << 5 : 26) + 4;
    n = wc * hc;
    for (k = 0; k < 64; k++) {
        u32 i = AC_SWEEP, a, af, b, bf;
        s32 x = (s32)(i % wc) * 8 - 16 + (s32)(k & 7), y = (s32)(i / wc) * 8 - 16 + (s32)((k >> 3) & 7);
        a = sm_aria_collision_at(x, y) & 0xFF;
        af = ARIA_FLIPS;
        AC_LAST_KIND = 0;
        b = aria_cell_fast(x, y);
        bf = ARIA_FLIPS;
        AC_COMPARED++;
        if (AC_LAST_KIND & 1)
            AC_FLIPPED++;
        if (AC_LAST_KIND & 2)
            AC_BLOCKED++;
        if (ARIA_A074 & 0xC0)
            AC_MODE_CELLS++;
        if (a != b || af != bf) {
            AC_DIFFER++;
            AC_LAST_DIFF = ((u32)(x >> 3) & 0xFFFF) | ((u32)(y >> 3) << 16);
        }
        if (++i >= n) {
            i = 0;
            AC_ROOMS++;
        }
        AC_SWEEP = i;
    }
}

/* R2 lane GA: the same 16 words of all ones as four stores of four registers. The loop of 16 one-word stores it
 * replaces paid a branch from the cartridge on every word, inside the lap of her update that samus-speed-mars-demo
 * judges (at most 84 scanlines running and firing); this pays for the ending's test at the top of sm_update (see
 * there for the figures). */
static void cell_cache_clear(void)
{
    u32 p = (u32)CELL_CACHE;
    register u32 a __asm__("r0") = 0xFFFFFFFFu;
    register u32 b __asm__("r1") = 0xFFFFFFFFu;
    register u32 c __asm__("r2") = 0xFFFFFFFFu;
    register u32 d __asm__("r3") = 0xFFFFFFFFu;
    __asm__ volatile("stmia %0!, {r0-r3}\n\t"
                     "stmia %0!, {r0-r3}\n\t"
                     "stmia %0!, {r0-r3}\n\t"
                     "stmia %0!, {r0-r3}"
                     : "+l"(p) : "r"(a), "r"(b), "r"(c), "r"(d) : "memory");
}

static unsigned cell(int x, int y)
{
    u32 cx, cy, k, w;
    volatile u32 *c;
    /* Her x is Aria's room x + X_OFF (samus-hero); left of the room's first column is air. */
    x -= X_OFF;
    if (x < 0)
        return 0;
    cx = (u32)x >> 3;
    cy = (u32)y >> 3;
    k = (cx & 0xFFF) | ((cy & 0xFFF) << 12);
    c = CELL_CACHE + ((cx & 3) | (((cy + (cy >> 2)) & 3) << 2));
    w = *c;
#ifndef SM_MUT_NO_CELL_CACHE
    if ((w & 0xFFFFFF) == k) {
#ifdef SM_CELL_HITS             /* lane PA (m15-playtest-castle.md 4): the hits' count (CTL+0xEC, read by no check, a
                                 * store in EWRAM for each of 15 to 50 hits an update) only in a speed probe's image */
        CTL32(0xEC)++;
#endif
        return w >> 24;
    }
#endif
    w = aria_cell(x, y);                               /* m5 48: read directly (above) */
    *c = k | (w << 24);
    CTL32(0xF0)++;
    return w;
}
static int is_slope(unsigned b) { return (b & ARIA_SLOPE_MASK) != 0; }

static int slope_off(unsigned b, int x)
{
    int base = (b & 0x30) >> 3, xx;
    if (!is_slope(b))
        return base;
    xx = (b & ARIA_FLIP_EFF) ? (7 - (x & 7)) : (x & 7);
    return base + (xx >> ((b >> 6) - 1));
}

/* m5 (water: the lead's rule of 2026-11-12, "Samus should float like Soma without gravity suit, with it she should
 * sink like Soma does with Skula"; docs/design/m5-samus-water.md). Measured in 00-05's pool (water rows 400-447):
 * Aria's own Soma without Skula floats with the point 26 px above his feet at the surface; he swims at his walking
 * speed and jumps out as from the ground; falling in, his speed falls by 0.65625 px a frame each frame, he sinks about
 * 9 px and rises back at 0.75 px a frame. With Skula he moves as on land (his fall in water is capped near 2.4 px a
 * frame). So without the Gravity Suit her floor in water is a line FLOAT_DEPTH px under the surface (the ball's
 * FLOAT_BALL px), one-way like Aria's thin floors: Fusion lands her on it and she stands, walks, runs and jumps from it
 * as from the ground. Landing on it from the air, the line sinks and rises back as Soma does (WAT_BOB); found below it
 * (the ball unmorphing, arriving under water) she rises at 0.75 px a frame. With the Gravity Suit (or SA-X's) nothing
 * changes: water is air to her, as it was. EWRAM 0x0203F7C0-0x0203F7D7 (free: m3-heroes.md section 6). */
#define WAT            0x0203F7C0u
#define WAT_SWITCH     (*(volatile u8 *)(WAT + 0))      /* test: bit0 no float (the samus-water check's mutation) */
#define WAT_STATE      (*(volatile u8 *)(WAT + 1))      /* 0 not on the line, 1 on it, 2 the line sinking or rising */
#define WAT_DEPTH      (*(volatile u8 *)(WAT + 2))      /* the line's depth this update, px; 0: no float */
#define WAT_GROUND     (*(volatile u8 *)(WAT + 3))      /* on the ground before Fusion's collision */
#define WAT_BOB        (*(volatile s16 *)(WAT + 4))     /* the line's extra depth, 1/256 px */
#define WAT_BOBV       (*(volatile s16 *)(WAT + 6))     /* its speed, 1/256 px a frame, down positive */
#define WAT_FALL       (*(volatile s16 *)(WAT + 8))     /* her yVelocity before Fusion's collision (1/32 px, up +) */
#define WAT_LINE       (*(volatile s16 *)(WAT + 0xA))   /* the line's row under her last update (-1 none) */
#define WAT_FRAMES     (*(volatile u32 *)(WAT + 0xC))   /* updates she stood on the line */
#define WAT_SINKS      (*(volatile u32 *)(WAT + 0x10))  /* landings that sank the line */
#define WAT_RISES      (*(volatile u32 *)(WAT + 0x14))  /* rises from below the line */
#define FLOAT_DEPTH    22               /* px: 9 px of her 31 above the surface (Soma: his head and shoulders) */
#define FLOAT_BALL     6                /* px: the ball's 15, 9 above */
#define BOB_SLOW       168              /* 0.65625 px a frame each frame, 1/256 px (Soma's, measured) */
#define BOB_RISE       192              /* 0.75 px a frame (Soma's, measured) */
#define BOB_CAP        770              /* 3.0078 px a frame: Aria's own first in-water fall speed, whatever the fall
                                           (Soma entered 00-05's pool at 3.66 and his next frame was 3.0078, so he
                                           sank 9.6 px however far he fell; measured, soma_water.py drop) */

static int water(int x, int y)
{
    return (cell(x, y) & 8) != 0;
}

/* The lead, 2026-11-18: "make it so Samus has the undine effect while she's running in a speed boost, so she can run
 * along the surface of the water, but only while in a speed boost". Undine (Aria's yellow soul 1) lets Soma walk on
 * the water's surface. For her, while Fusion has her speed-boosting (gSamusData.speedboostingCounter, +6, non-zero:
 * its test of a damaging Speed Booster run; also held through a shinespark), the water's top UNDINE_BAND px are a
 * one-way floor (undine_cell, asked before a cell's own shape), as an Aria thin floor's cell is: she lands and runs on the surface, her feet out of the water, so
 * Fusion does not slow her and her run goes on. With the suit or without. The band is only the top of the water, so
 * with the Gravity Suit on a pool's floor her run stays on the floor. When the run ends (Fusion clears the counter as
 * soon as her speed drops) the band is gone and she goes into the water as before (the float's line, or the floor).
 * EWRAM 0x0203D3F0 (the late block: m3-heroes.md 6): +0 the band this update, +2 u16 updates she stood on it.
 * SM_MUT_NO_UNDINE (the samus-undine check's breakage): never. m7-sixth-report.md 26. */
#define LATE           0x0203D3F0u
#define UNDINE_ON      (*(volatile u8 *)(LATE + 0))
#define UNDINE_FRAMES  (*(volatile u16 *)(LATE + 2))
#define UNDINE_BAND    8
#define HOLD_WAITS     (*(volatile u16 *)(LATE + 0x0E))   /* m7 33: frames her run waited under a hold */

/* The band at (x, y), whose cell b the caller has read: also over a water cell that is a slope (07-33's pool edge).
 * Inlined, and asked only where a cell would otherwise be air or a slope, with its water bit first, so that a query
 * pays nothing for it on solid ground: as a call on every query it cost 1.4 scanlines of her update (the samus-speed
 * check: 85.0 against 83.6). */
static inline __attribute__((always_inline)) int undine_cell(int x, int y, unsigned b)
{
    return (b & 8) && UNDINE_ON && !water(x, y - UNDINE_BAND);   /* the cell's bit first: no RAM read for most */
}

static int float_at(int x, int y)
{
    return WAT_DEPTH && water(x, y - WAT_DEPTH - (WAT_BOB >> 8));
}

/* m5 47 (the lead, 2026-11-15: "Fusion's underwater physics", in place of 2026-11-13's "Leave land speeds";
 * docs/design/m5-samus-water.md 5). Fusion slows her in water by itself. SamusUpdatePhysics (mf samus.c) asks
 * ClipdataCheckCurrentAffectingAtPosition (mf clipdata.c, Fusion 0x08068E70) what is at her feet; HAZARD_WATER
 * without the Gravity or SA-X suit sets gSamusPhysics.slowed and Fusion's underwater set (two thirds of the gravity,
 * three eighths of the fall cap, half the horizontal accelerations and caps, the Speed Booster's counter cleared), and
 * its pose code does the rest (animation timers doubled, its water sounds, a spin for the space jump and the screw
 * attack, no wall jump, no bomb jump). In the castle that question read the unit's zeroed copy of Fusion's clipdata,
 * so the answer was always "nothing". That one call is answered here now, inside her swap, from Aria's own cells
 * (hook.s sm_physwater_gate): water where a cell has its water bit, and never a movement block (Fusion's ladders and
 * elevators, which Aria has none of). The routine is not patched itself, so everything else that asks it keeps
 * Fusion's old answer in the castle: above all its environmental effects (SamusUpdateEnvironmentEffect), whose splash
 * and breathing bubbles would be drawn from Fusion's OBJ tiles, which are Aria's there (Aria's own splash is hers:
 * splash_check, m5 42). SM_MUT_NO_UNDERWATER (the samus-water check's mutation) answers "nothing" as before.
 * EWRAM 0x0203F690-0x0203F697 (free: m3-heroes.md section 6). */
#define UW_ANSWERS     (*(volatile u32 *)0x0203F690u)   /* questions answered "water" */
#define UW_SLOWED      (*(volatile u32 *)0x0203F694u)   /* updates Fusion's physics ran slowed */
#define F_PHYS_SLOWED  (*(volatile u8 *)0x03001330u)    /* mf gSamusPhysics.slowed, live inside the swap */

u32 sm_affecting(u16 ySub, u16 xSub)
{
#ifndef SM_MUT_NO_UNDERWATER
    if (water(xSub >> 2, ySub >> 2)) {
        UW_ANSWERS++;
        return 1;                       /* mf C_32_2_16(CLIPDATA_MOVEMENT_NONE, HAZARD_WATER) */
    }
#else
    (void)ySub;
    (void)xSub;
#endif
    return 0;
}

/* m5 (2026-11-14, docs/design/m5-samus-castle.md 14): Aria's standable list. An object the hero can stand on
 * registers itself every frame while he is within 32 px of him (cvaos sub_08021278, called by nineteen of the
 * special objects: 0x0A-0x0D, 0x12, 0x13, 0x19, 0x1B, 0x21, 0x22, 0x29, 0x2A and 0x2F-0x35), and his own pose
 * handlers read it: that, and not the collision map, is how Aria's hero stands on a platform. Her bridge answers
 * Fusion's terrain questions from the collision map alone, so no such object was ever under her and she fell
 * through every one of them (measured in room 251: its object 0x1B holds Aria's own hero at room y 143 and she
 * sank to 159). The list is also never emptied while she plays, because emptying it is the hero's own job, so it
 * stood full of one repeated entity.
 *
 * The unit takes a copy of the list at the start of her update -- what the objects registered last frame, which
 * is when they run -- turns each entry into a box in Aria room pixels, and empties Aria's list as its hero does.
 * The boxes are then part of the bridge's answers: a point inside one is floor, and Fusion is told the one-way
 * platform it would be in Fusion (PASS_THROUGH_BOTTOM: she lands on top and can jump up through it). */
#define PLAT_COUNT     (*(volatile u8 *)0x020131B4u)   /* cvaos: how many registered this frame */
#define PLAT_LIST      ((volatile u32 *)0x02013170u)   /* 7 entity pointers */
#define PLAT_KIND      ((volatile u8 *)0x020131ACu)    /* one byte an entry: bit1 a rise, bit2 8 px more below */
#define PLAT_STANDING  (*(volatile u32 *)0x02013190u)  /* cvaos: the standable entity the hero stands on */
#define PLAT_HITBOX    0x03001A58u                     /* Aria's hitbox table, 8 B an entry; its +4 is the box */
#define PLAT_MAX       4
#define PLAT_LIP       4                               /* px of a standable object's top that answers as floor */
#ifndef SM_MUT_ELEV_NARROW
#define ELEV_HALF      56                              /* the Arena elevator's floor about its middle */
#else
#define ELEV_HALF      24                              /* the check's breakage: the first build's width */
#endif
/* The lead's sixth play report (2026-11-16): "The bottom challenge room of arena doesn't function". 08-11's platform
 * (special object 0x22, cvaos sub_080568F4, read) starts its ride after the hero has stood on it (the word at
 * 0x02013190 naming it) for 60 frames in a row, and sinks 1 px while he does. Aria's own window (her feet from one
 * pixel above the top) lost her on every other frame as it sank under her, so the count never reached 60 (measured:
 * her feet 155 and 156 by turns, the word set on every other frame). One pixel more above the top is allowed, the sag.
 * SM_MUT_PLAT_NO_SAG is the check's breakage. */
#ifndef SM_MUT_PLAT_NO_SAG
#define PLAT_SAG       1
#else
#define PLAT_SAG       0
#endif
#define PLATS          ((volatile s16 *)0x0203F640u)   /* ours: left, top, right, bottom, in Aria room pixels */
#define PLATS_N        (*(volatile u8 *)0x0203F660u)
#define PLATS_FRAMES   (*(volatile u32 *)0x0203F664u)  /* frames a box was in the bridge's answers */
#define PLAT_ON        (*(volatile u32 *)0x0203F670u)  /* ours: the entity the unit says she stands on (m5 24) */
#define PLAT_ON_FRAMES (*(volatile u32 *)0x0203F674u)  /* frames it named one */

extern u32 sf_plats(volatile s16 *plats, u32 k, u32 max, int hx, int hy, u32 pose, u32 charge, u32 boost);
extern void sm_aria_object17_update(u8 *e);

/* m7 (the sixth play report's repairs): which of the special objects those repairs answer for this room holds, found by
 * one walk of the room's entity slots (0x1B-0x48) when the room changes and every 16 frames after (objects come in
 * as the camera reaches them), so that each repair asks the slots only in a room that has its object. Before this
 * each walked them itself every frame (measured: her update 86.3 -> 89.7 scanlines while firing in 00-00, the
 * samus-speed check). KINDS bits: 0 the zone object (0x0C: the waterfall's push), 1 the Study's head (0x37),
 * 2 the Arena's elevator (0x17), 3 the crate maker (0x01), 4 a wrecking ball (0x13), 5 a chest (0x18), 6 Chaos's
 * first phase (EnemyChaosUpdate, slot 0x1B), 7 a Dryad (EnemyDryadUpdate, enemy 0x46).
 * EWRAM 0x0203DC28 u8 the bits, +1 u8 frames to the next walk, +2 u16 the room they are for. */
#define KINDS          (*(volatile u8 *)0x0203DC28u)
#define KINDS_WAIT     (*(volatile u8 *)0x0203DC29u)
#define KINDS_ROOM     (*(volatile u16 *)0x0203DC2Au)
#define K_ZONE  1
#define K_HEAD  2
#define K_ELEV  4
#define K_CRATE 8
#define K_BALL  0x10
#define K_CHEST 0x20
#define K_CHAOS 0x40                                   /* Chaos's first phase (EnemyChaosUpdate): statue_lock */
#define K_DRYAD 0x80                                   /* a Dryad (EnemyDryadUpdate): seed_guard */
extern void sm_aria_object0c_update(void);
extern void sm_aria_chaos_update(void);
extern void sm_aria_dryad_update(void);
extern void sm_aria_dryad_seed_update(void);
extern void sm_aria_chaos_statue_update(void);
extern void sm_aria_chaos2_update(void);
extern void sm_aria_object37_update(u8 *e);
extern void sm_aria_object01_update(u8 *e);
extern void sm_aria_object13_update(u8 *e);
extern void sm_aria_chest_update(u8 *e);
extern void sm_chest_wrap(u8 *e);                      /* candles.c */
static void sm_obj37_wrap(u8 *e);

/* The lead's sixth play report (2026-11-16): "Can't save after using warp - suspend fixes it". Aria's objects put the
 * hero into states of their own through slot 0's state byte (+0x0A) -- the warp's arrival leaves 0x11 there
 * (measured: tools/spikes/samus-mode/warp.py, 00-01 to 01-12) -- and Soma's own update brings him back to 0 when it
 * has run its course. Hers rewrites slot 0's position, not that byte, so it stayed 0x11 for good, and every object
 * that waits for an idle hero (cvaos sub_08021304: state 0 among its tests) waited for ever: the save statue
 * (Object1CUpdate) and the Arena's elevator (Object17Update) among them, until a reboot (the suspend) cleared it.
 * She has no Aria states of her own, so while she is in play with nothing holding her (Aria's state 1, the hold byte
 * 0x0200001B clear: no scene, menu, ride or room change) the byte is put back to 0. SM_MUT_KEEP_STATE is the check's
 * breakage. */
static void idle_state(void)
{
#ifndef SM_MUT_KEEP_STATE
    volatile u8 *st = (volatile u8 *)(0x020004E4u + 0x0A);
    if (*st && *(volatile u8 *)0x02000064u == 1 && !*(volatile u8 *)0x0200001Bu)
        *st = 0;
#endif
#ifndef SM_MUT_NO_CROUCH_FLAG
    /* The lead, 2026-11-16: "Julius doesn't recognize when Samus is morphed or crouched. When Soma crouches, Julius
     * does a crouching whip attack to counter". Aria's hero marks a crouch in his flags word, slot 0 +0x10 bit 10
     * (+0x11 bit 2; measured on Soma: 0x20 standing, 0x24 crouched, nothing else of his state changing but his
     * animation). Her update never set it. Now it is set while she crouches (Fusion's poses 7-9) or is in the ball
     * (0x0C-0x10, 0x12 hurt in it), and cleared otherwise. SM_MUT_NO_CROUCH_FLAG is the check's breakage. */
    {
        u32 pose = F8(gSamusData + 1);
        volatile u8 *fl = (volatile u8 *)(0x020004E4u + 0x11);
        if ((pose >= 7 && pose <= 9) || (pose >= 0x0C && pose <= 0x10) || pose == 0x12)
            *fl |= 4;
        else
            *fl &= (u8)~4u;
    }
#endif
}

static void kinds_scan(void)
{
    u16 room = *(volatile u16 *)0x0200009Eu;
    u32 e, k = 0;
    if (room == KINDS_ROOM && KINDS_WAIT) {
        KINDS_WAIT--;
        return;
    }
    KINDS_ROOM = room;
    KINDS_WAIT = 15;
    for (e = 0x1B; e <= 0x48; e++) {
        u32 fn = *(volatile u32 *)(0x020004E4u + e * 0x84) | 1;
#ifndef SM_MUT_KINDS_EVERY_SLOT
        /* R2 lane F (m5-samus-speed.md 11): an empty slot matches none of the eight; the walk compared each of the
         * 46 against all of them, about 9 scanlines once every 16 frames (Graham's fight: her physics segment 7 -> 16
         * on those frames), enough to push a busy frame past its VBlank. SM_MUT_KINDS_EVERY_SLOT: as before. */
        if (fn == 1)
            continue;
#endif
        if (fn == ((u32)sm_aria_object0c_update | 1))
            k |= K_ZONE;
        else if (fn == ((u32)sm_aria_object37_update | 1) || fn == ((u32)sm_obj37_wrap | 1))
            k |= K_HEAD;
        else if (fn == ((u32)sm_aria_object17_update | 1))
            k |= K_ELEV;
        else if (fn == ((u32)sm_aria_object01_update | 1))
            k |= K_CRATE;
        else if (fn == ((u32)sm_aria_object13_update | 1))
            k |= K_BALL;
        else if (fn == ((u32)sm_aria_chest_update | 1) || fn == ((u32)sm_chest_wrap | 1))
            k |= K_CHEST;
        else if (fn == ((u32)sm_aria_chaos_update | 1))
            k |= K_CHAOS;
        else if (fn == ((u32)sm_aria_dryad_update | 1))
            k |= K_DRYAD;
    }
    KINDS = (u8)k;
}

static void plats_snapshot(void)
{
#ifdef SM_MUT_PLATS_FIXED
    /* Check mutation: leave the list as it is, so a check can put a box of its own in it and judge the bridge's
     * answers on their own, without walking a hero to one of Aria's own objects. */
    return;
#endif
    {
        u32 i, k = 0, n = PLAT_COUNT, on = 0;
        /* her room position as her last update left it, which is what Aria's own loop tests (its hero has
         * already moved when the objects run) */
        int hx = (int)(F16(gSamusData + 0x16) >> 2) - X_OFF;
        int hy = (int)(F16(gSamusData + 0x18) >> 2);
        PLATS_N = 0;
#ifndef SM_MUT_NO_PLATS
        if (n > 7)
            n = 7;
        for (i = 0; i < n; i++) {
            u32 e = PLAT_LIST[i], j, seen = 0;
            s32 ex, ey;
            int left, right, top, kind, rise, extra;
            volatile const unsigned char *box;
            if (!e)
                continue;
            /* An entity's +0x40/+0x44 are 16.16 and CAMERA-RELATIVE; the boxes are compared against her room
             * position, so the camera belongs on them. Without it every box was out by the camera, which is
             * why this was only ever right in a room whose camera sits at the origin (room 251, where it was
             * first measured) and wrong in every room the lead actually played: m5 section 19. */
            ex = (*(volatile s32 *)(e + 0x40) >> 16) + CAM_X;
            ey = (*(volatile s32 *)(e + 0x44) >> 16) + CAM_Y;
            /* The four bytes at +4 of the hitbox entry are an x offset and a y offset (both signed) and then a
             * WIDTH and a HEIGHT, not a right and a bottom: cvaos sub_08042030 hands its hero exactly these
             * four and its own loop (0x08014BE6-0x08014C4C) reads +2 as a width added to the left edge. Read
             * as offsets they made every box 16 px too wide -- 06-14's three breakable floors, 32 px wide at
             * x 80, 112 and 136, came out as 64-112, 96-144 and 128-152 where they are 64-96, 96-128 and
             * 128-144, so they overlapped and each held her a tile past its own right edge (m5 24). */
            box = (volatile const unsigned char *)(PLAT_HITBOX + 8u * F8(e + 0x73) + 4u);
            if (F8(e + 0x58) & 0x40) {                 /* as its own loop does: the box is mirrored */
                right = ex - (int)(signed char)box[0];
                left = right - (int)box[2];
            } else {
                left = ex + (int)(signed char)box[0];
                right = left + (int)box[2];
            }
            top = ey + (int)(signed char)box[1];
            /* Which one she stands on, by Aria's own window (0x08014C62-0x08014CDA): her x between the box's
             * edges, her feet from the top line (one pixel above the box) to eight pixels below it, widened by
             * the entry's own kind byte. Its hero writes that entity to 0x02013190, and a breakable floor's
             * state machine (sub_08059580 state 0, reached from Object32Update) advances only while that word
             * is itself -- which is why a breakable floor did nothing at all under her (m5 24). */
            kind = F8(PLAT_KIND + i);
            rise = (kind & 2) ? (int)F16(e + 0x4E) + 1 : 0;
            extra = (kind & 4) ? 8 : 0;
            if (!on && hx >= left && hx <= right && hy >= top - 1 - rise - PLAT_SAG && hy <= top + 7 + extra)
                on = e;
            if (k >= PLAT_MAX)
                continue;
            for (j = 0; j < k; j++)                    /* the list repeats while nobody empties it */
                if (PLATS[j * 4] == (s16)left && PLATS[j * 4 + 1] == (s16)top)
                    seen = 1;
            if (seen)
                continue;
            PLATS[k * 4] = (s16)left;
            PLATS[k * 4 + 1] = (s16)top;
            PLATS[k * 4 + 2] = (s16)right;
            PLATS[k * 4 + 3] = (s16)(top + (int)box[3]);
            k++;
        }
        PLATS_N = (u8)k;
        if (k)
            PLATS_FRAMES++;
#endif
#ifndef SM_MUT_FROZEN_NOT_SOLID
        /* m7 (freeze.c; docs/design/m7-samus-freeze.md): a frozen enemy is a surface she stands on, as a frozen
         * sprite is in Fusion; its box joins these, after Aria's own, unless she is in a pose Fusion passes through
         * a frozen sprite in. SM_MUT_FROZEN_NOT_SOLID is the samus-freeze check's breakage. */
        PLATS_N = (u8)sf_plats(PLATS, PLATS_N, PLAT_MAX, hx, hy, F8(gSamusData + 1), F8(gSamusData + 0x0C),
                               F8(gSamusData + 6));
#endif
#ifndef SM_MUT_ELEVATOR_AIR
        /* The lead's sixth play report (2026-11-16): "The Arena elevator is intangible, results in a softlock without
         * flight". 08-05's elevator (special object 0x17, cvaos Object17Update, read) is not one of the objects that
         * register in the standable list: Aria's own hero is held on its floor by his own code, 32 px below the
         * object's position (measured: the object at y 128, his feet at 159), and it moves a floor (256 px) when
         * the player's keys hold UP or DOWN for three frames while he is on it. Its floor joins her boxes (the shaft's
         * width, x 64-175 about the object's x 120, measured from the live cells; 48 px at first, which left the gaps
         * the lead fell through: "there are still gaps on the left and right sides"), its top at the object's y + 32,
         * so she stands on it and rides it; the keys are hers already (Aria's player keys). Aria's own rule for the
         * keys stays: the object answers them only while the hero is within 32 px of its middle (sub_08068AD4 about
         * the hero), and the hero is idle (sub_08021304: slot 0 state 0, not moving faster than half a pixel a
         * frame). SM_MUT_ELEVATOR_AIR is the check's breakage. */
        if ((KINDS & K_ELEV) && PLATS_N < PLAT_MAX) {
            u32 e2;
            for (e2 = 0x1B; e2 <= 0x48; e2++) {
                volatile u8 *el = (volatile u8 *)(0x020004E4u + e2 * 0x84);
                if ((*(volatile u32 *)el | 1) == ((u32)sm_aria_object17_update | 1)) {
                    int ex = (*(volatile s32 *)(el + 0x40) >> 16) + CAM_X;
                    int ey = (*(volatile s32 *)(el + 0x44) >> 16) + CAM_Y;
                    u32 n = PLATS_N;
                    PLATS[n * 4] = (s16)(ex - ELEV_HALF);
                    PLATS[n * 4 + 1] = (s16)(ey + 32);
                    PLATS[n * 4 + 2] = (s16)(ex + ELEV_HALF);
                    PLATS[n * 4 + 3] = (s16)(ey + 40);
                    PLATS_N = (u8)(n + 1);
                    if (!on && hx >= ex - ELEV_HALF && hx <= ex + ELEV_HALF && hy >= ey + 31 && hy <= ey + 39)
                        on = (u32)el;
                    break;
                }
            }
        }
#endif
#ifdef SM_MUT_NO_STANDING
        on = 0;                                        /* check breakage: nothing is ever named (m5 24) */
#endif
        PLAT_ON = on;
        if (on)
            PLAT_ON_FRAMES++;
        PLAT_STANDING = on;                            /* hers while she plays, as its hero writes it */
        PLAT_COUNT = 0;                                /* emptying it is the hero's own job, and he is not here */
    }
}

/* Her own pixels in, Aria room pixels compared: is this point inside one of the boxes? */
/* The top of the standable box this point is inside, or -1. */
/* m7 (freeze.c): the frozen enemies' boxes in the list, PLATS[FROZEN_FIRST] onwards, FROZEN_BOXES of them. Fusion
 * holds Samus on a frozen sprite when her body box overlaps its box (mf SpriteUtilSamusAndSpriteCollision, its
 * freezeTimer branch, through SpriteUtilCheckObjectsTouching), not when one point of hers is over it: so a probe
 * within her stance is answered for her whole body, her live box gSamusData +0x24/+0x28 (drawDistanceLeft and
 * Right, +-7.5 px standing). Fusion's landing asks at a foot edge only, and over an enemy narrower than her stance --
 * 00-06's skeleton is 12 px wide where she is 15 -- neither edge is over it while her middle is: measured, she
 * crossed its top and fell to the floor beside it. SM_MUT_FROZEN_POINT answers it at the probe's point instead. */
#define FROZEN_FIRST   (*(volatile u8 *)0x0203DC9Cu)
#define FROZEN_BOXES   (*(volatile u8 *)0x0203DC9Du)

/* Lane PA (m15-playtest-castle.md 4): the bridge asks this for nearly every probe (floor_solid_px, clip_at), so
 * nothing is read when there is no box; her body's extent is read once a call, and only when a frozen box is in the
 * list; a box's rows are tested before its columns (the probes are mostly at her feet and head). The answers are
 * the same. SM_MUT_PLAT_TOP_OLD is the loop of before (for the speed measurement). */
static int plat_top(int x, int y)
{
    u32 i, n = PLATS_N, f0, f1;
    int rx = x - X_OFF;
#ifdef SM_MUT_NO_PLATS                                 /* check breakage: the bridge knows nothing of them */
    (void)rx; (void)n; (void)f0; (void)f1; (void)i;
    return -1;
#endif
#ifndef SM_MUT_PLAT_TOP_OLD
    int b0 = rx, b1 = rx;
    volatile const s16 *p = PLATS;
    if (!n)
        return -1;
    f0 = FROZEN_FIRST;
    f1 = f0 + FROZEN_BOXES;
#ifndef SM_MUT_FROZEN_POINT
    if (f1 > f0) {
        int cx = (int)(F16(gSamusData + 0x16) >> 2) - X_OFF;
        int dl = (s16)F16(gSamusData + 0x24) >> 2, dr = (s16)F16(gSamusData + 0x28) >> 2;
        if (rx >= cx + dl && rx <= cx + dr) {
            b0 = cx + dl;
            b1 = cx + dr;
        }
    }
#endif
    for (i = 0; i < n; i++, p += 4) {
        int top = p[1], qx0 = rx, qx1 = rx;
        if (y < top || y > p[3])
            continue;
        if (i >= f0 && i < f1) {
            qx0 = b0;
            qx1 = b1;
        }
        if (qx1 >= p[0] && qx0 <= p[2])
            return top;
    }
    return -1;
#else
    f0 = FROZEN_FIRST;
    f1 = f0 + FROZEN_BOXES;
    for (i = 0; i < n; i++) {
        int qx0 = rx, qx1 = rx;
#ifndef SM_MUT_FROZEN_POINT
        if (i >= f0 && i < f1) {
            int cx = (int)(F16(gSamusData + 0x16) >> 2) - X_OFF;
            int dl = (s16)F16(gSamusData + 0x24) >> 2, dr = (s16)F16(gSamusData + 0x28) >> 2;
            if (rx >= cx + dl && rx <= cx + dr) {
                qx0 = cx + dl;
                qx1 = cx + dr;
            }
        }
#endif
        if (qx1 >= PLATS[i * 4] && qx0 <= PLATS[i * 4 + 2] && y >= PLATS[i * 4 + 1] && y <= PLATS[i * 4 + 3])
            return PLATS[i * 4 + 1];
    }
    return -1;
#endif
}

#define gPreviousYPosition 0x03001344u   /* mf linker.ld */

static u32 on_plat(int x, int y)
{
    return plat_top(x, y) >= 0;
}

/* m5 34 (the lead, 2026-11-15: "The most consistent way to reproduce the platform issue is to do a short hop on
 * the platform while the platform is travelling up"): Aria holds a hero whose feet are inside a standable
 * object's own window -- from one pixel above its top to seven below it (plats_snapshot above, from cvaos
 * 0x08014C62) -- however they got there. Fusion lands on a one-way surface only by **crossing** its top: mf
 * SamusCheckLandingCollision takes the landing when gPreviousYPosition is above the row it answers, and when it
 * is not, a one-way block (var_0 == 0x10) skips the branch that would push her out, so nothing happens at all.
 * A platform that rises into her gives no such crossing. Measured in 05-01 (tools/spikes/samus-castle/garden.py
 * hop): a one-frame tap of A on a platform on its way up left her feet on the very row its top reached the next
 * frame, and from there she sank through all twelve pixels of it and fell to the room's floor; four of six taps
 * ended that way.
 * So when her feet are inside that window and she is not rising, the unit says where she came from: her
 * previous y goes one pixel above the object's top, which is the crossing Aria sees, and Fusion's own landing
 * does the rest (its pose, its y, her speed). Her previous y is already the unit's to set -- stair_snap moves it
 * with her for the same reason. SM_MUT_NO_PLAT_CATCH is the samus-plats check's breakage. */
#define PLAT_WINDOW    7                 /* px below its top: Aria's own, before the kind byte's own widenings */
#define PLAT_CAUGHT    (*(volatile u32 *)0x0203F678u)   /* ours: crossings the unit supplied */

static void plat_catch(void)
{
#ifndef SM_MUT_NO_PLAT_CATCH
    int cx, f;
    u32 i;
    if (F8(gSamusData + 0x20) == 0)                    /* on the ground: stair_snap carries her */
        return;
    if ((s16)F16(gSamusData + 0x1C) > 0)               /* rising: she passes up through it, as Aria's hero does */
        return;
    cx = (int)(F16(gSamusData + 0x16) >> 2) - X_OFF;
    f = (int)(F16(gSamusData + 0x18) >> 2);
    for (i = 0; i < PLATS_N; i++) {
        int left = PLATS[i * 4], top = PLATS[i * 4 + 1], right = PLATS[i * 4 + 2];
        if (i >= FROZEN_FIRST && i < (u32)FROZEN_FIRST + FROZEN_BOXES) {
            left -= 7;                                 /* m7: a frozen box holds her whole body (plat_top) */
            right += 7;
        }
        if (cx < left || cx > right || f < top || f > top + PLAT_WINDOW)
            continue;
        if (F16(gPreviousYPosition) >= (u16)(top * 4)) {
            F16(gPreviousYPosition) = (u16)((top - 1) * 4);
            PLAT_CAUGHT++;
        }
        return;
    }
#endif
}

/* m5 section 22: the whole box is floor, not a lip at its top. A lip was tried (2026-11-14) on the reasoning
 * that a hero inside the box was "pushed out of it instead of standing on it" -- but being pushed up out of a
 * platform is exactly standing on it, and the lip is what the lead met as platforms that were "sort of weirdly
 * solid, if I dropped on from too short a height I'd phase through ... like half tangible": a fall that ends
 * inside the box below the lip found air. */
static int plat_floor(int x, int y)
{
    return plat_top(x, y) >= 0;
}

/* m5 sections 23 and 26: Aria's third way of holding a hero up, after the collision map and the standable list.
 * A room may register a *shape* at 0x0201316C; the Clock Tower's great gear is one. Its object carries a table
 * of five functions at +0x10 whose third (vanilla 0x0805A748) is its floor, and that function is **read** here
 * rather than called, because what it answers depends on Aria's own hero. Its whole arithmetic, from the ROM:
 *
 *   cx, cy  = its own +0x40/+0x44 (16.16, camera-relative) plus the 16.16 camera words at 0x0200A098/0x0200A09C,
 *             taken to whole pixels **towards zero**, not arithmetically shifted;
 *   r       = its +0x18, read as a signed halfword (64 for the great gear);
 *   nothing is answered when y > cy - 4, nor when |x - cx| > r - 6, nor when the distance from (cx, cy) is
 *             outside r - 8 .. r + 8, nor **while the hero is not falling** (the hero entity's +0x4C, its y
 *             velocity, must be >= 0: that is what makes the gear something a hero jumps up through);
 *   its answer is (cy - y) - sqrt(r * r - dx * dx), which is negative above the surface: so the surface is
 *             **the circle**, y = cy - sqrt(r * r - dx * dx).
 *
 * Section 23 had it as a flat line about 62 px above the centre, from measuring Aria's own hero at seven x on a
 * turning gear; that reading was wrong, and the lead met it as "their platform doesn't match the curve of their
 * visual geometry". The curve is answered here instead, with Aria's own square root (the BIOS Sqrt it calls),
 * solid for SHAPE_BAND px below it -- and only while she is falling, which is Aria's own test read from
 * Fusion's hero rather than Aria's, and is what stops her bumping her head on it from below.
 * SM_MUT_NO_SHAPE leaves the shape alone, which is what the unit did before section 23. */
#define SHAPE_SLOT     (*(volatile u32 *)0x0201316Cu)
extern s32 sm_aria_gear_push(u32 obj, u32 x, u32 y);  /* cvaos sub_0805A840: a gear shape's sideways push */
#define GEAR_NO_DROP   (*(volatile u8 *)0x0203DFF0u)   /* drops through a gear turned into jumps (the weapons block's +0x2F0) */
#define SHAPE_PUSHES   (*(volatile u16 *)0x0203DFF2u)  /* frames a shape pushed her sideways (+0x2F2) */
#define CAM_X16        (*(volatile s32 *)0x0200A098u)
#define CAM_Y16        (*(volatile s32 *)0x0200A09Cu)
#define SHAPE_EDGE     6                 /* its own |dx| <= radius - 6 */
#ifndef SHAPE_BAND
#define SHAPE_BAND     16                /* px of floor below the surface: at least one of Fusion's 16 px
                                          * blocks, so a landing cannot be snapped past it, and no more than
                                          * it needs, because everything the bridge calls floor is also a wall
                                          * to Fusion's side probes (m5 15, 26) */
#endif

/* Whole pixels from one of Aria's 16.16 positions, rounded towards zero, as the shape's own floor does. */
static int px16(s32 v)
{
    return v >= 0 ? (int)(v >> 16) : -(int)((-v) >> 16);
}

static int shape_surface(int rx, int y)
{
#ifdef SM_MUT_NO_SHAPE
    (void)rx; (void)y;
    return -1;
#else
    u32 obj = SHAPE_SLOT;
    int cx, cy, r, dx, top;
    if (!obj)
        return -1;
#ifndef SM_MUT_ANY_SHAPE_CIRCLE
    /* m7 (the lead, 2026-11-16: "When walking into the tall room in Eastern Reservoir with the boat pushing puzzle,
     * there's a weird clipdata in the doorway that partially blocks Samus"). Five objects register a shape (cvaos
     * sub_08022088 and its five callers, read): the gear, Julius's cross, the waterfall's zone (0x0C), the Arena's
     * elevator (0x17) and 07-25's boat (0x14). The circle below is the gear's own floor (its table 0x0811868C);
     * the others' floors are their own functions or none (the boat's answers 0), and their +0x18 is not a radius:
     * the boat keeps its room x there, 80, which made a circle of 80 px about it that reached the room's left
     * doorway. The circle is the gear's only, known by its table's push (entry 5). The mutation answers it for
     * every shape again. */
    if ((*(volatile u32 *)(*(volatile u32 *)(obj + 0x10u) + 0x14u) | 1) != ((u32)sm_aria_gear_push | 1))
        return -1;
#endif
#ifndef SM_MUT_SHAPE_RISING
    if ((s16)F16(gSamusData + 0x1C) > 0)               /* its own test, from Fusion's hero: not while she rises */
        return -1;
#endif
    r = (int)*(volatile s16 *)(obj + 0x18u);
    if (r < 16)
        return -1;
    /* m5 29: Aria asks this surface at its hero's own single x, and so must she. Fusion probes her foot edges
     * (+-7.5 px, mf sSamusCollisionOffsets) as well as her centre, and on an arc the edge behind her is below
     * the surface her feet are on -- 7 px of it out on the flank -- so Fusion's run-off-a-ledge test read air
     * there and took her off the ground the first frame she walked: the lead's "Samus still falls through when
     * she tries to walk on them" (2026-11-15). Within her half-width the answer is the surface under her centre,
     * which is where her feet are and the one point Aria's own hero asks about. */
#ifndef SM_MUT_SHAPE_EDGES
    {
        int hcx = (int)(F16(gSamusData + 0x16) >> 2) - X_OFF;
        if (rx >= hcx - 8 && rx <= hcx + 8)
            rx = hcx;
    }
#endif
    cx = px16(*(volatile s32 *)(obj + 0x40u) + CAM_X16);
    cy = px16(*(volatile s32 *)(obj + 0x44u) + CAM_Y16);
    if (y > cy - 4)                                    /* its own first test: nothing below the centre */
        return -1;
    dx = rx - cx;
    if (dx < 0)
        dx = -dx;
    if (dx > r - SHAPE_EDGE)                           /* its own |dx| <= radius - 6 */
        return -1;
#ifdef SM_MUT_SHAPE_FLAT
    top = cy - r + 10;                                 /* the breakage: section 23's flat line, not the circle */
#else
    top = cy - (int)sm_aria_sqrt((u32)(r * r - dx * dx));
#endif
    /* Floor from the surface all the way down to the centre, not a thin band at the rim. Aria's own answer is
     * how far the hero has sunk below the circle, and its hero is pushed back up by that much, so for Aria the
     * whole inside is solid while he falls. A band of 8 px is thinner than Fusion's 16 px blocks, and that is
     * what it cost: she would land on the rim and Fusion would snap her to the next block boundary down, which
     * is below the band, so the gear stopped answering and she fell through -- measured at four of seven
     * places across the gear (m5 26). */
    if (y < top || y > top + SHAPE_BAND)
        return -1;
    CTL32(0xDC)++;                                     /* asks the shape answered (m5 23) */
    return top;
#endif
}

/* The lead's sixth play report (2026-11-16): "The pushable box puzzle in study is intangible". 02-10's crate (made by
 * special object 0x01, update cvaos sub_08033370, read) moves itself half a pixel a frame away from a hero standing
 * against one of its sides (within 25 px of its middle, its own floor); what holds Aria's hero against it is his own
 * code, and her bridge never knew it was there, so she walked through and it never moved. Now a crate is a solid
 * 32 x 32 block in her bridge's answers (her sides stop at it, her feet stand on it). Its own update moves it by its
 * push bits (+0x18 bit 0 left, bit 1 right, cleared at the end of every update), which its own side test did not set
 * for her (measured: the same positions as Soma's, bits never set); so while she holds a direction against a crate's
 * side (her middle within 41 px of its middle -- its own 25, and see CRATE_REACH -- her feet within 30 px above its
 * floor, its own test),
 * the bit is set for it before it runs, and it moves itself, its sound and its stops (walls, steps, a crate on top)
 * as for Soma. The crates (at most two) are found once a frame among the slots the object makes them in (0x49 on);
 * CRATES holds their slots. SM_MUT_CRATE_AIR is the check's breakage. */
#define CRATES         ((volatile u8 *)0x0203F7EEu)    /* two slot numbers, 0 none */
#define CRATE_REACH    0x290000                        /* 41 px, 16.16: the crate's 25 and Fusion's 16. Her side stops
                                                        * on Fusion's 16 px grid (mf SamusCheckWalkingSidesCollision
                                                        * puts her against a block's edge), so as the crate moves half
                                                        * a pixel a frame she stands up to 16 px short of it until the
                                                        * next grid line clears (measured: 25 px apart, and stuck) */
extern void sm_aria_crate_update(u8 *e);

static void crate_snapshot(void)
{
    u32 e, k = 0;
    CRATES[0] = CRATES[1] = 0;
    if (!(KINDS & K_CRATE))
        return;
#ifndef SM_MUT_CRATE_AIR
    for (e = 0x49; e < 0x60 && k < 2; e++)
        if ((*(volatile u32 *)(0x020004E4u + e * 0x84) | 1) == ((u32)sm_aria_crate_update | 1)) {
            volatile u8 *c = (volatile u8 *)(0x020004E4u + e * 0x84);
            s32 dx = *(volatile s32 *)(c + 0x40) - *(volatile s32 *)(0x020004E4u + 0x40);
            u32 dy = (u32)(*(volatile s32 *)(c + 0x44) - *(volatile s32 *)(0x020004E4u + 0x44));
            u32 keys = CTL16(0x0C);
            CRATES[k++] = (u8)e;
            if (dy < 0x1E0000) {
                if ((keys & 0x10) && dx > 0 && dx < CRATE_REACH)
                    c[0x18] |= 2;                      /* she pushes it right */
                else if ((keys & 0x20) && dx < 0 && dx > -CRATE_REACH)
                    c[0x18] |= 1;                      /* left */
            }
        }
#endif
}

/* m7 (the lead, 2026-11-16: "That same boat in the above room can't be pushed"). 07-25's boat (special object 0x14,
 * variant 1: cvaos sub_08052340, read) registers itself as the room's shape (table 0x08118578) and in the standable
 * list. While it waits (its state 1) it moves itself a quarter pixel a frame to the right in every frame its +0x14
 * bit 0 is set, and clears +0x14 at the end of its update; the bit is set by its shape's entry 3
 * (sub_08052180), Aria's hero's right-side test: a probe 16-24 px left of its middle, a few px above its y. Aria's
 * hero is held by that test as a wall and pushes it 18 px (measured on Soma: x 80 -> 98 in 80 frames), when it
 * slides off down its slope (state 2) and lets the shape go. Her bridge never asked the shape's sides: she walked
 * through it and it never moved. Now, while the shape is the boat, it is a box 48 px wide and 20 px tall (its
 * middle +-24, its y -12 to +8: the hull Soma stands on and is held by) in her bridge's answers, and while she
 * holds RIGHT on the ground against its left side (its middle less than BOAT_REACH right of hers, her feet 0-16 px
 * below its y) the bit is set for it before it runs. BOAT_REACH is its 24 and Fusion's 16-px grid (see
 * CRATE_REACH) and her 8 px of half-width. SM_MUT_BOAT_AIR is the check's breakage: neither, as before. */
extern s32 sm_aria_boat_side(u32 obj, u32 x, u32 y);  /* cvaos sub_08052180: the boat shape's right-side test */
#define BOAT           (*(volatile u32 *)0x0203DFF8u)  /* the boat's entity while it is the room's shape (+0x2F8) */
#define BOAT_PUSHES    (*(volatile u16 *)0x0203DFFCu)  /* frames she set its push bit (+0x2FC) */
#define BOAT_REACH     0x300000                        /* 48 px, 16.16 */

static void boat_snapshot(void)
{
    BOAT = 0;
#ifndef SM_MUT_BOAT_AIR
    {
        u32 obj = SHAPE_SLOT, fn = obj ? *(volatile u32 *)(*(volatile u32 *)(obj + 0x10u) + 0x0Cu) : 0;
        if (fn && (fn | 1) == ((u32)sm_aria_boat_side | 1)) {
            s32 dx = *(volatile s32 *)(obj + 0x40u) - *(volatile s32 *)(0x020004E4u + 0x40);
            u32 dy = (u32)(*(volatile s32 *)(0x020004E4u + 0x44) - *(volatile s32 *)(obj + 0x44u));
            BOAT = obj;
            if ((CTL16(0x0C) & 0x10) && dx > 0 && dx < BOAT_REACH && dy < 0x100000) {
                *(volatile u16 *)(obj + 0x14u) |= 1;   /* she pushes it right */
                BOAT_PUSHES++;
            }
        }
    }
#endif
}

static int boat_at(int x, int y)
{
    u32 b = BOAT;
    int bx, by;
    x -= X_OFF;
    bx = (*(volatile s32 *)(b + 0x40u) >> 16) + CAM_X;
    by = (*(volatile s32 *)(b + 0x44u) >> 16) + CAM_Y;
    return x >= bx - 24 && x < bx + 24 && y >= by - 12 && y < by + 8;
}

static int crate_at(int x, int y)
{
    u32 k;
    x -= X_OFF;
    for (k = 0; k < 2 && CRATES[k]; k++) {
        volatile u8 *e = (volatile u8 *)(0x020004E4u + CRATES[k] * 0x84);
        int ex = (*(volatile s32 *)(e + 0x40) >> 16) + CAM_X, ey = (*(volatile s32 *)(e + 0x44) >> 16) + CAM_Y;
        if (x >= ex - 16 && x < ex + 16 && y >= ey - 32 && y < ey)
            return 1;
    }
    return 0;
}

static int floor_solid_px(int x, int y)
{
    unsigned b;
    /* lane PA (m15-playtest-castle.md 4): the calls below only when there is a box or a shape at all (each answers
     * nothing without one), as the crate and the boat already were; the bridge asks this for every pixel it probes */
    if (PLATS_N && plat_floor(x, y))                   /* a standable object's top surface is floor */
        return 1;
    if (CRATES[0] && crate_at(x, y))                   /* m7: the Study's crate is a block */
        return 1;
    if (BOAT && boat_at(x, y))                         /* m7: and 07-25's boat */
        return 1;
    if (SHAPE_SLOT && shape_surface(x - X_OFF, y) >= 0)   /* m5 23: the shape a room registered (the great gear) */
        return 1;
    b = cell(x, y);
    if (!(b & ARIA_TOP))                               /* (m7 26: her Speed Booster run on the water, undine_cell) */
        return float_at(x, y) || ((b & 8) && undine_cell(x, y, b));
    if (b == ARIA_FULL16 || !is_slope(b) || (b & ARIA_BOTTOM))
        return 1;
    if ((b & 8) && undine_cell(x, y, b))               /* a water slope under the band: 07-33's pool edge */
        return 1;
    return (y & 7) >= slope_off(b, x);
}

static u32 fusion_slope_type(unsigned b)
{
    int upper = ((b & 0x30) >> 3) < 4 || (b >> 6) == 1;
    if ((b >> 6) == 1)
        return (b & ARIA_FLIP_EFF) ? FCLIP_RIGHT_STEEP : FCLIP_LEFT_STEEP;
    if (b & ARIA_FLIP_EFF)
        return upper ? FCLIP_RIGHT_UPPER_SLIGHT : FCLIP_RIGHT_LOWER_SLIGHT;
    return upper ? FCLIP_LEFT_UPPER_SLIGHT : FCLIP_LEFT_LOWER_SLIGHT;
}

/* m5 27 and 29: a pixel of grace above a one-way surface -- the row her feet are on, since her feet come to
 * rest a quarter of a pixel above the floor row that caught her -- was answered here from 2026-11-14, so that
 * Fusion's foot-edge probes would not read air there. Fusion's own rule forbids it. Its walking check
 * (mf SamusCheckWalkingSidesCollision) takes a one-way block one sub-pixel below her feet and then asks for the
 * row one sub-pixel **above** them: when that is one-way too she is inside the platform rather than on it, and
 * it requests mid-air. The grace made every surface answer one-way one pixel above itself, so every frame she
 * walked on the gear took her off the ground, and on the arc Fusion's landing could not catch her again
 * (a one-way block is landed on only by crossing its top): the lead's "Samus still falls through when she
 * tries to walk on them" (2026-11-15). What the grace was for -- her foot edges finding air on a curve -- is
 * answered in shape_surface instead, at her centre, the one x Aria's own hero asks about.
 * SM_MUT_EDGE_GRACE puts the pixel back, and she walks off the gear's surface into its middle. */
#ifdef SM_MUT_EDGE_GRACE
#define PLAT_GRACE 1
#else
#define PLAT_GRACE 0
#endif

static u32 clip_at(int x, int y)
{
    unsigned b = cell(x, y);
    if ((CRATES[0] && crate_at(x, y)) || (BOAT && boat_at(x, y)))
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if (SHAPE_SLOT && (shape_surface(x - X_OFF, y) >= 0 || (PLAT_GRACE && shape_surface(x - X_OFF, y + 1) >= 0))
        && b != ARIA_FULL16 && !(b & ARIA_BOTTOM))
#ifdef SM_MUT_SHAPE_SOLID
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;         /* the breakage: solid from every side, as section 23 */
#else
        return FCLIP_PASS_THROUGH_BOTTOM;              /* m5 26: the shape is a one-way platform, as it is for
                                                        * Aria's own hero -- she lands on it and jumps up
                                                        * through it. Solid from every side is the lead's
                                                        * "I bump my head on the top from the bottom". */
#endif
    if (PLATS_N && (on_plat(x, y) || (PLAT_GRACE && on_plat(x, y + 1))) && b != ARIA_FULL16 && !(b & ARIA_BOTTOM))
        return FCLIP_PASS_THROUGH_BOTTOM;              /* a standable object: Fusion's one-way platform */
    if (b == ARIA_FULL16)
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if (is_slope(b)) {
        if (b & ARIA_BOTTOM)
            return FCLIP_SOLID | ((y & 7) <= slope_off(b, x) ? FCLIP_SOLID_FLAG : 0);
        if ((b & 8) && undine_cell(x, y, b))
            return FCLIP_PASS_THROUGH_BOTTOM;          /* m7 26: a water slope under her run's band */
        if (b & ARIA_TOP)
            return fusion_slope_type(b) | ((y & 7) >= slope_off(b, x) ? FCLIP_SOLID_FLAG : 0);
        return FCLIP_AIR;
    }
    if (b & ARIA_BOTTOM)
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if ((b & ARIA_TOP) || float_at(x, y) || ((b & 8) && undine_cell(x, y, b)))
        return FCLIP_PASS_THROUGH_BOTTOM;              /* (m7 26: or the water's surface while her run lasts) */
    return FCLIP_AIR;
}

/* Replaces ClipdataProcessForSamus (Fusion 0x08068B1C). No room bounds: Aria's lookup clamps to the layer. */
u32 sm_clip_for_samus(u16 ySub, u16 xSub)
{
    return clip_at(xSub >> 2, ySub >> 2);
}

/* m5 35 (the lead, 2026-11-15: "Yatsustsuna check in Corridor didn't allow a Samus ledge grab", and, when told
 * what the engines do, "Let her grab them"). Fusion grabs a ledge from mf SamusCheckCollisions, and every one of
 * its three side questions is asked of CLIPDATA_TYPE_SOLID_FLAG, which a one-way block never carries (mf
 * src/clipdata.c: PASS_THROUGH_BOTTOM returns its type and no flag) -- so Fusion cannot grab its own one-way
 * platforms, and she could not grab any of Aria's solid-topped cells, which is what the castle's thin walkways
 * and perches are made of. Measured (tools/spikes/samus-castle/ledge.py, room 00-05): 11 of 12 drops past the
 * full-block ledge at x 96 grabbed it, 0 of 9 past the solid-topped platform at x 448.
 *
 * The lead's decision is that she grabs those as well. Fusion's own four questions are asked again here, after
 * its collision, with Aria's one-way surfaces counted as solid, and the pose Fusion would have set is set:
 *
 *   the clip 8 px below her feet at her own x is exactly AIR; nothing solid 40 px above her feet at her own x;
 *   something solid 28 px above her feet at her x +- 8 px (SAMUS_LEDGE_GRAB_X_RANGE less one sub-pixel);
 *   nothing solid 32 px above her feet there; she is holding the direction she faces and not rising.
 *
 * Everything after the grab is Fusion's own code and needs no flag: its hanging handler (SamusHangingOnLedge)
 * pulls her up when nothing solid is above or beside her, which a one-way ledge answers already. SamusSetPose's
 * own case for the pose puts her y on Fusion's sixteen pixel grid, so on a ledge whose top is not on one she
 * hangs up to half a block off; that is Fusion's own arithmetic and is left alone.
 * 0x0203F67C u32 counts the grabs this added. SM_MUT_NO_ONEWAY_LEDGE is the samus-ledge check's breakage. */
extern void sm_SamusSetPose(u32 pose);
extern void sm_snd_request(u32 id);
#define SPOSE_HANGING_ON_LEDGE 24
#define LEDGE_GRABS    (*(volatile u32 *)0x0203F67Cu)

static int grab_solid(int xSub, int ySub)
{
    int x = xSub >> 2, y = ySub >> 2;
    u32 c = clip_at(x, y);
    if (c & FCLIP_SOLID_FLAG)
        return 1;
    if ((c & 0xFF) != FCLIP_PASS_THROUGH_BOTTOM)
        return 0;
    /* A one-way answer is terrain, a standable object, the registered shape or the water's line. Only the
     * terrain cell is a ledge: hanging from a moving platform or from the surface of a pool is not what the
     * lead asked for, and the water's line would catch her every time she fell into one holding a direction. */
    return (cell(x, y) & ARIA_TOP) != 0;
}

static void ledge_catch(void)
{
#ifndef SM_MUT_NO_ONEWAY_LEDGE
    u32 pose = F8(gSamusData + 1), dir = F16(gSamusData + 0x12);
    int x = (int)F16(gSamusData + 0x16), y = (int)F16(gSamusData + 0x18), xo;
    if (!(pose == 0x04 || pose == 0x05 || pose == 0x0B || pose == 0x15 || pose == 0x16 || pose == 0x1D
          || pose == 0x1E))                            /* mf: the poses its own grab is open to */
        return;
    if (!(F16(gButtonInput) & dir) || (s16)F16(gSamusData + 0x1C) > 0)
        return;
    xo = (dir & 0x10) ? 31 : -31;                      /* SAMUS_LEDGE_GRAB_X_RANGE - ONE_SUB_PIXEL */
    if (clip_at(x >> 2, (y + 0x20) >> 2) != FCLIP_AIR) /* its own first test: air 8 px below her feet */
        return;
    if (grab_solid(x, y - 0xA0))                       /* 40 px above her, at her own x */
        return;
    if (!grab_solid(x + xo, y - 0x70))                 /* 28 px above her, at the side */
        return;
    if (grab_solid(x + xo, y - 0x80))                  /* 32 px above her, at the side */
        return;
    LEDGE_GRABS++;
    sm_SamusSetPose(SPOSE_HANGING_ON_LEDGE);           /* its own case puts her y on the ledge */
    sm_snd_request(0x82);                              /* mf SOUND_82, as its own grab plays */
#endif
}

/* m5 44 (the lead, 2026-11-15: "yes" to her hang being on Fusion's grid): the hanging pose's own case in
 * SamusSetPose puts her y on Fusion's 16 px grid plus 2.75 px, which on Fusion's ledges -- every top on that grid --
 * is always 34.75 px below the ledge's top. Aria's cells are 8 px, and a ledge whose top is 8 px off that grid left
 * her 8 px off it (measured: 00-03's one-way ledge at x 384, top y 72: her feet at 98.75, 26.75 below it, where
 * 00-05's two ledges hold her at 34.75). On the first frame she hangs, the ledge's top is found at her side (the
 * same question as the grab's: solid, or Aria's one-way terrain) and she is put where Fusion's own arithmetic would
 * have put her on a ledge of its own. Both grabs, Fusion's and ledge_catch's, come through here.
 * 0x0203F7EB u8 she hung last frame; 0x0203F7EC u16 hangs it moved. SM_MUT_NO_HANG_ALIGN leaves Fusion's grid. */
#define HUNG_LAST      (*(volatile u8 *)0x0203F7EBu)
#define HANGS_ALIGNED  (*(volatile u16 *)0x0203F7ECu)
#define HANG_BELOW_SUB (34 * 4 + 3)                     /* 34.75 px: her feet below a ledge's top, as Fusion hangs */

static void hang_align(void)
{
    u32 hung = F8(gSamusData + 1) == SPOSE_HANGING_ON_LEDGE;
#ifndef SM_MUT_NO_HANG_ALIGN
    if (hung && !HUNG_LAST) {
        int x = (int)F16(gSamusData + 0x16), y = (int)F16(gSamusData + 0x18), k;
        int side = x + ((F16(gSamusData + 0x12) & 0x10) ? 31 : -31);
        for (k = 40 * 4; k >= 20 * 4; k -= 4)         /* down from 40 px above her feet: the first solid row */
            if (grab_solid(side, y - k)) {
                int top = ((y - k) >> 2) << 2, want = top + HANG_BELOW_SUB;
                if (want != y) {
                    F16(gSamusData + 0x18) = (u16)want;
                    HANGS_ALIGNED++;
                }
                break;
            }
    }
#endif
    HUNG_LAST = (u8)hung;
}

/* m7 (freeze.c; docs/design/m7-samus-freeze.md): the rest of a frozen sprite's solidity. Fusion's frozen sprite is a
 * block to Samus on every side (mf sprite_util.c SpriteUtilSamusAndSpriteCollision: for a sprite whose freezeTimer
 * runs, the freezeTimer branch replaces its contact rule; unless SpriteUtilCheckSamusPassThroughSprite lets her
 * through). Its top is answered by the bridge (plat_top), as Fusion lands her on it. The other two cases are
 * Fusion's own, run here after Fusion's collision for her, in its own terms (sub-pixels):
 *   - her head inside its lowest quarter block: she is put below it (y = its bottom - drawDistanceTop) and a rise
 *     is stopped, when that place is air;
 *   - her centre beside it: she is put against its side (x = its left - drawDistanceRight, or its right -
 *     drawDistanceLeft, by which side its centre is of her previous x) and a move towards it is stopped, when the
 *     place her edge goes to is air at her feet and a block above them (or she is in the ball);
 *   - neither when her feet are within six pixels of its top: that is standing on it.
 * SM_MUT_FROZEN_TOP_ONLY leaves it a one-way top, as the boxes of Aria's standable objects are. */
#define gPreviousXPosition 0x03001342u   /* mf linker.ld */

static void frozen_push(void)
{
#ifndef SM_MUT_FROZEN_TOP_ONLY
    u32 i, f0 = FROZEN_FIRST, f1 = f0 + FROZEN_BOXES, pose = F8(gSamusData + 1);
    int sx, sy, dl, dt, dr, db, prev;
    if (!FROZEN_BOXES)
        return;
    sx = F16(gSamusData + 0x16);
    sy = F16(gSamusData + 0x18);
    dl = (s16)F16(gSamusData + 0x24);
    dt = (s16)F16(gSamusData + 0x26);
    dr = (s16)F16(gSamusData + 0x28);
    db = (s16)F16(gSamusData + 0x2A);
    prev = F16(gPreviousXPosition);
    for (i = f0; i < f1 && i < PLATS_N; i++) {
        /* its box as Fusion's edges: the first sub-pixel of its left and top pixels, and the boundary after its
         * right and bottom pixels (the box is inclusive in pixels), so that she is put just outside it either way */
        int l = (PLATS[i * 4] + X_OFF) * 4, t = PLATS[i * 4 + 1] * 4;
        int r = (PLATS[i * 4 + 2] + X_OFF + 1) * 4, b = (PLATS[i * 4 + 3] + 1) * 4;
        if (!(b >= sy + dt && t < sy + db && r >= sx + dl && l < sx + dr))
            continue;                                  /* mf SpriteUtilCheckObjectsTouching */
        if (sy - 24 < t)
            continue;                                  /* QUARTER_BLOCK_SIZE * 1.5: on its top */
        if (sy + dt + 16 > b) {                        /* samusTop + QUARTER_BLOCK_SIZE > its bottom */
            int ny = b - dt;
            if (clip_at(sx >> 2, ny >> 2) == FCLIP_AIR) {
                F16(gSamusData + 0x18) = (u16)ny;
                if ((s16)F16(gSamusData + 0x1C) > 0)
                    F16(gSamusData + 0x1C) = 0;
            }
        } else if (sx < l || sx > r) {
            int on_left = l + (r - l) / 2 >= prev;     /* mf: collisionCenterX >= previousX */
            int edge = on_left ? l - dr + dl : r - dl + dr;
            int morph = pose == 0x0C || pose == 0x0D || pose == 0x0E || pose == 0x0F || pose == 0x10 || pose == 0x12;
            if (clip_at(edge >> 2, sy >> 2) == FCLIP_AIR
                && (clip_at(edge >> 2, (sy - 64) >> 2) == FCLIP_AIR || morph)) {
                F16(gSamusData + 0x16) = (u16)(on_left ? l - dr : r - dl);
                if (F16(gSamusData + 0x12) & (on_left ? 0x10u : 0x20u))
                    F16(gSamusData + 0x1A) = 0;
            }
        }
    }
#endif
}

#define ARIA_FOOT      8                 /* px either side: her own half-width, rounded out (m5 38) */
#define FOOT_FRAMES    (*(volatile u32 *)0x0203F684u)  /* ours: answers his foot gave that her centre did not */
#define SNAP_UP        8                 /* px: a 1:1 slope rises 7.5 px over her half-width */
#define SNAP_DOWN      8                 /* px: running down a 1:1 slope at 5 px a frame, with room */

/* The first floor-solid row below row y, within n px; -1 if none. */
static int floor_below(int x, int y, int n)
{
    int k;
    for (k = 1; k <= n; k++)
        if (floor_solid_px(x, y + k))
            return y + k;
    return -1;
}

/* Replaces SamusCheckCollisionAtPosition (Fusion 0x0800A4E0): same contract, exact on Aria's cells. */
u32 sm_check_collision_at(u16 xSub, u16 ySub, u16 *pNextX, u16 *pNextY, u16 *pKind)
{
    int x = xSub >> 2, y = ySub >> 2;
    unsigned b = cell(x, y);
    u32 clip = clip_at(x, y);
    u32 result = FSLOPE_NONE;

#ifndef SM_MUT_NO_SNAP
    /* m5 (stair_snap, below): a probe under her centre while she stands on the ground finds Aria's floor within a
     * step below it. Fusion probes her foot edges first; at each 32 px junction of 00-00's stairs her front edge is in
     * the solid block under the next run of stair cells, which Fusion takes for a step: it lifts her to that edge's
     * height with no slope, and its run-off-a-ledge test (mf unk_b3c8, and the end of SamusCheckWalkingSidesCollision)
     * then finds air under her centre and drops her for a frame (measured: a landing, her speed to 0). */
    if (xSub == F16(gSamusData + 0x16) && F8(gSamusData + 0x20) == 0 && !floor_solid_px(x, y)) {
        int f = floor_below(x, y, SNAP_DOWN);
#ifndef SM_MUT_NO_FOOT
        /* m5 38 (section 17.4's repair, 2026-11-15): Aria's own hero stands on a foot 12 px wide -- his own box
         * in Aria's hitbox table, x +- 6 -- and walks over the 16 px hole in 06-10's floor for 0.67 px of dip,
         * where she falls in and is stopped 24 px short of the door (m5 17.2). Fusion asks about her own foot
         * edges at x +- 7.5 px, which over a hole of exactly two of Aria's cells land half a pixel inside it,
         * and her centre decides the rest (the lead's rule of 2026-11-12). So when there is nothing under her
         * centre, Aria's surface is looked for at x +- 8 -- her own half-width rounded out to the pixel -- and
         * the higher of the two is taken. Only this one answer is widened: floor_solid_px is untouched, so her
         * shots, her ceiling probes and her walls gain no foot, and while anything is under her centre the
         * stairs rule is exactly as it was. SM_MUT_NO_FOOT is the samus-shape check's breakage. */
        if (f < 0) {
            int l = floor_below(x - ARIA_FOOT, y, SNAP_DOWN), r = floor_below(x + ARIA_FOOT, y, SNAP_DOWN);
            f = (l >= 0 && r >= 0) ? (l < r ? l : r) : (l >= 0 ? l : r);
            if (f >= 0)
                FOOT_FRAMES++;
        }
#endif
        if (f >= 0) {
            *pKind = FCLIP_SOLID;
            *pNextY = (u16)(f * 4);
            *pNextX = (u16)((x & ~7) * 4);
            CTL32(0xDC)++;
            return FSLOPE_NONE;
        }
    }
#endif
    *pKind = (clip & FCLIP_SOLID_FLAG) ? FCLIP_SOLID : FCLIP_AIR;
    if ((clip & 0xFF) == FCLIP_PASS_THROUGH_BOTTOM)
        *pKind = 16; /* COLLISION_PASS_THROUGH_BOTTOM */

    if (is_slope(b) && (b & ARIA_TOP) && !(b & ARIA_BOTTOM)) {
        int base = (b & 0x30) >> 3, shift = (b >> 6) - 1, xi;
        *pNextY = (u16)(((y & ~7) + slope_off(b, x)) * 4);
        xi = ((y & 7) - base) << shift;
        xi = xi < 0 ? 0 : (xi > 7 ? 7 : xi);
        if (b & ARIA_FLIP_EFF)
            xi = 7 - xi;
        *pNextX = (u16)(((x & ~7) + xi) * 4);
        result = ((b >> 6) == 1 ? FSLOPE_STEEP : FSLOPE_SLIGHT) | ((b & ARIA_FLIP_EFF) ? FKEY_RIGHT : FKEY_LEFT);
#ifndef SM_MUT_NO_JUMP_SLOPE
        /* m5 section 18 (the lead's video of 2026-11-14, "sometimes she doesn't really jump", "most reliably
         * when jumping while walking up them"): while she is rising, a floor slope must not be named as one.
         * Fusion's jumping check probes her leading edge at her feet and, when a slope answers there, turns the
         * jump into a landing on the spot (mf SamusCheckJumpingCollision returns SPOSE_LANDING_REQUEST and puts
         * her y on that slope's surface). Climbing any staircase her leading edge is inside the next step, so
         * every jump pressed while running up one was cancelled the frame it started: measured in 00-05, her
         * pose went STANDING and back to RUNNING with the jump velocity Fusion had just set thrown away.
         * It only bit while she was moving: standing on the same stairs her leading edge is over the step she is
         * on, and her jump worked. Aria's own hero is not stopped by the next step either.
         * Her falling probes are untouched (this is her rising only), so her landings and the slopes she walks
         * are as they were -- measured: her climb of 00-05's 45 degree staircase is pixel for pixel what it was,
         * and samus-stairs on 00-00's 1:4 slopes is unchanged. */
        if ((s16)F16(gSamusData + 0x1C) > 0)
            result = FSLOPE_NONE;
#endif
        if (CTL[0x41] & 1) {
            /* Option (CTL+0x2A bit0): Fusion probes slopes at a foot edge (x +-30 sub-px, mf sSamusCollisionOffsets),
             * so she stands at the edge's height, up to 7.5 px off the surface under her centre on a 1:1 slope.
             * Answer the surface under her centre instead when the probe is within her half-width of it. */
            int cx = F16(gSamusData + 0x16), d = (int)xSub - cx, k;
            if (d >= -32 && d <= 32) {
                cx >>= 2;
                for (k = -10; k <= 10; k++)
                    if (floor_solid_px(cx, y + k)) {
                        *pNextY = (u16)((y + k) * 4);
                        break;
                    }
            }
        }
    } else {
        /* exact top of the floor-solid run holding the point, but never above the top of Fusion's 16 px block
         * that holds it (Fusion's own answer is that block top; walking further lets her climb walls: measured,
         * 480 px up a wall in castle corridor 00-00 with a 64 px limit). Whole flat cells are skipped in one step. */
        int top = y, lim = y & ~15;
#ifndef SM_MUT_SHAPE_CLAMPED
        /* m5 29: the shape's arc is a surface of its own -- one row per x, read from the circle -- and neither
         * answer below fits it. The clamp (never above the top of Fusion's 16 px block holding the point) is
         * what a wall of terrain cells needs; on the arc it put her landing on the block boundary inside the
         * gear, up to 13 px below the surface, measured at three of the seven places across it. And the air
         * case never reached the shape at all: its loop only tests rows inside cells that have a top, and the
         * gear hangs in open air, so it fell back on the block top. A surface of one row per x cannot be
         * climbed, so it is answered exactly: its own row for a point on it, and (as the convention below)
         * that row less Fusion's block for a point in the air above it, which mf SamusCheckLandingCollision
         * adds back when it lands her from her previous y. */
        {
            int srow = shape_surface(x - X_OFF, y), sd;
            if (srow >= 0) {
                *pNextY = (u16)(srow * 4);
                *pNextX = (u16)((x & ~7) * 4);
                return result;
            }
            if (!floor_solid_px(x, y))
                for (sd = 1; sd <= 16; sd++)
                    if ((srow = shape_surface(x - X_OFF, y + sd)) >= 0) {
                        *pNextY = (u16)((srow - 16) * 4);
                        *pNextX = (u16)((x & ~7) * 4);
                        return result;
                    }
        }
#endif
        while (top > lim && floor_solid_px(x, top - 1)) {
            unsigned c = cell(x, top - 1);
            if ((c & ARIA_TOP) && (!is_slope(c) || (c & ARIA_BOTTOM)))   /* m5: the water's line is not a cell */
                top = (top - 1) & ~7;
            else
                top--;
        }
        if (!floor_solid_px(x, y)) {
            /* An air point. Fusion answers the top of its 16 px block, and callers that probed 16 px above a solid
             * point add 16 px back to get the solid block's top (mf samus.c: nextY + BLOCK_SIZE - ONE_SUB_PIXEL).
             * Answer (the exact floor top within 16 px below) - 16 px, so that sum is the exact step top (measured:
             * without this she walked into a 13 px step in bound-00-07 and stood inside it). */
            int d = 1, found = 0;
            unsigned topmask = ARIA_TOP | (UNDINE_ON ? 8u : 0u);   /* m7 26: a water cell may hold her run's band */
            while (d <= 16) {
                /* m5 34: the skip is an optimisation for terrain -- a cell with no top holds no floor -- and a
                 * standable object hangs in cells that have none, so it was skipped and never found here. That
                 * is what Fusion's landing asks for when it re-probes at her previous y (an air point above the
                 * surface it is landing her on), so a real fall onto a Garden platform answered the top of
                 * Fusion's own 16 px block instead of the platform's top: measured, she landed 15 px below it,
                 * which is below the box, and fell away the next frame. It showed only with the Gravity Suit,
                 * because without it the water's line keeps WAT_DEPTH non-zero and the skip is off. */
#ifdef SM_MUT_PLAT_SKIP
                if (!(cell(x, y + d) & topmask) && !WAT_DEPTH) {       /* the breakage: the box is skipped */
#else
                if (!(cell(x, y + d) & topmask) && !WAT_DEPTH && !on_plat(x, y + d)) {
#endif
                    d += 8 - ((y + d) & 7);            /* a cell with no top: skip to the next cell */
                    continue;
                }
                if (floor_solid_px(x, y + d)) {
                    top = y + d - 16;
                    found = 1;
                    break;
                }
                d++;
            }
            if (!found)
                top = y & ~15;
        }
        *pNextY = (u16)(top * 4);
        *pNextX = (u16)((x & ~7) * 4);
    }
    return result;
}

/* m5 (the lead's decision of 2026-11-12, docs/design/00-lead-directives.md "Samus on Aria's stairs"): on the ground in
 * the castle her feet follow Aria's floor under her centre. Fusion's walking code probes the floor at her foot edges
 * (7.5 px either side) and over 16 px blocks, so on Aria's 1:4 stairs (1 px up for 4 across, cells of 8 px) she rode
 * up to 1 px above where Soma stands, and at each 32 px junction of 00-00's stairs it found air under her for one
 * frame: one mid-air frame, a landing, and her run (and a shinespark turned into a run) dropped to speed 0 (measured,
 * tools/spikes/samus-castle/spark_c.py). So while she stands on the ground, Aria's surface under her centre (the top
 * floor-solid pixel within SNAP_UP above or SNAP_DOWN below her feet) is where her feet go: before Fusion's collision
 * (with her previous y moved too, so Fusion takes the frame as the sideways move it is and starts its probes from
 * Aria's surface) and again after it (Fusion's edge probes put her on the edge's height). Further than that is a wall
 * or a drop, and Fusion's own handling stays. CTL+0xD0 u16 the surface row found last (0xFFFF none), +0xD4 u32
 * snaps before Fusion's collision that moved her, +0xD8 after it, +0xDC centre probes answered (sm_check_collision_at),
 * +0xE0 her x and +0xE2 her speed before Fusion's collision, +0xE4 grounded then, +0xE8 backward moves undone. */
/* The lead's sixth play report (2026-11-16): "The room right before Legion has a floor issue where Samus clips into
 * it". 07-36's dip has its floor at y 168, 8 px off Fusion's 16 px grid; walking off the slope into it, Fusion's
 * step-down put her feet on its grid at 176, inside the floor, and SNAP_UP (8 px) did not reach out of it (measured:
 * she walked the dip at y 175 where Soma walks at 167; the surface found, CTL+0xD0, none). When the pixel of her
 * feet is itself inside the floor she is embedded, not on a step, and the surface is looked for up to 16 px, half a
 * block more (Aria's own push out of a floor goes as far). SM_MUT_SNAP_SHALLOW is the check's breakage. */
#define SNAP_OUT       16

static int aria_surface(int cx, int f)
{
    int k, up = SNAP_UP;
    if (floor_solid_px(cx, f)) {
#ifndef SM_MUT_SNAP_SHALLOW
        if (floor_solid_px(cx, f - 1))
            up = SNAP_OUT;                             /* her feet are in the floor */
#endif
        for (k = 1; k <= up; k++)
            if (!floor_solid_px(cx, f - k))
                return f - k + 1;
        return -1;
    }
    return floor_below(cx, f, SNAP_DOWN);
}

static void stair_snap(int before)
{
    int s, x;
    u16 y;
#ifdef SM_MUT_NO_SNAP                   /* the samus-stairs check's deliberate breakage: Fusion's probes alone */
    return;
#endif
    x = F16(gSamusData + 0x16);
    if (before) {
        CTL16(0xE0) = (u16)x;
        CTLS16(0xE2) = (s16)F16(gSamusData + 0x1A);
        CTL[0xE4] = F8(gSamusData + 0x20) == 0;
    }
    if (F8(gSamusData + 0x20) != 0)    /* standingStatus: STANDING_GROUND only */
        return;
    if (!before && CTL[0xE4] && CTLS16(0xE2) != 0 && (s16)F16(gSamusData + 0x1A) == CTLS16(0xE2)
        && (CTLS16(0xE2) > 0 ? x < CTL16(0xE0) : x > CTL16(0xE0))) {
        /* Running on the ground, her speed kept (a wall sets it to 0), yet moved backwards: Fusion's step-down
         * alignment (the end of SamusCheckWalkingSidesCollision) puts her back edge at the end of a 16 px block from
         * the start of the 8 px cell the bridge reports (measured: 5.5 px back at the foot of 00-00's stairs, and
         * at every junction going down without the snap). Her feet come from Aria's floor below; keep her x. */
        x = CTL16(0xE0);
        F16(gSamusData + 0x16) = (u16)x;
        CTL32(0xE8)++;
    }
    y = F16(gSamusData + 0x18);
    s = aria_surface(x >> 2, (y >> 2) + 1);
    CTL16(0xD0) = (u16)s;
    if (s < 0 || (u16)(s * 4 - 1) == y)
        return;
    y = (u16)(s * 4 - 1);
    F16(gSamusData + 0x18) = y;
    if (before) {
        F16(gPreviousYPosition) = y;
        CTL32(0xD4)++;
    } else
        CTL32(0xD8)++;
}

/* m5 (water, above): the line's depth for her pose, or 0 (the suit, the test switch). Before her physics and again
 * before Fusion's collision (a pose may change in between). */
static void float_depth(void)
{
    u8 pose = F8(gSamusData + 1);
#ifndef SM_MUT_NO_UNDINE
    UNDINE_ON = F8(gSamusData + 6) != 0;               /* the water's surface while her Speed Booster run lasts */
#endif
    if ((WAT_SWITCH & 1) || (F8(0x03001310u + 0x0C) & 0xA0)) {   /* gEquipment.suitMiscStatus: Gravity, SA-X */
        WAT_DEPTH = 0;
        return;
    }
    WAT_DEPTH = ((pose >= 0x0C && pose <= 0x10) || pose == 0x12 || pose == 0x14 || pose == 0x3A || pose == 0x3B)
                ? FLOAT_BALL : FLOAT_DEPTH;                            /* the ball's poses (mf SPOSE_MORPHING..) */
}

static void float_before(void)
{
    float_depth();
    WAT_FALL = (s16)F16(gSamusData + 0x1C);
    WAT_GROUND = F8(gSamusData + 0x20) == 0;
    if (WAT_STATE == 2) {                   /* the line sinks, slows, then rises (Soma's, measured) */
        s32 b = WAT_BOB + WAT_BOBV, v = WAT_BOBV - BOB_SLOW;
        WAT_BOBV = (s16)(v < -BOB_RISE ? -BOB_RISE : v);
        if (b <= 0) {
            b = 0;
            WAT_STATE = 1;
        }
        WAT_BOB = (s16)b;
    }
}

static void float_after(void)
{
    int x = F16(gSamusData + 0x16) >> 2, f = (F16(gSamusData + 0x18) >> 2) + 1, p, s;
    u32 grounded = F8(gSamusData + 0x20) == 0;
    WAT_LINE = -1;
    if (UNDINE_ON && grounded && undine_cell(x, f, cell(x, f)))
        UNDINE_FRAMES++;
    if (!WAT_DEPTH) {
        WAT_STATE = 0;
        WAT_BOB = 0;
        return;
    }
    if (!grounded && (s16)F16(gSamusData + 0x1C) > 0 && WAT_STATE) {   /* a jump: the water lets go */
        WAT_STATE = 0;
        WAT_BOB = 0;
    }
    if (grounded && !(cell(x, f) & ARIA_TOP) && float_at(x, f)) {
        WAT_LINE = (s16)f;
        WAT_FRAMES++;
        if (!WAT_GROUND && WAT_FALL < 0 && WAT_STATE != 2) {           /* she landed on the line: it sinks */
            s32 v = -WAT_FALL * 8;
            if (v > BOB_CAP)
                v = BOB_CAP;
            if (v > 0) {       /* the first frame is the whole step down, as Aria's is (Soma sank 9.6 px) */
                WAT_STATE = 2;
                WAT_BOB = 0;
                WAT_BOBV = (s16)v;
                WAT_SINKS++;
                return;
            }
        }
        if (WAT_STATE != 2)
            WAT_STATE = 1;
        return;
    }
    p = f - 1 - WAT_DEPTH - (WAT_BOB >> 8);                             /* her float point */
    if (!water(x, p) || !grounded)      /* in the air she falls as she would: the line waits where she left it */
        return;
    /* Deeper than the line (she arrived under water, or unmorphed down there): the line comes to her feet and rises
     * at Soma's rate, carrying her with it. It never leaves the water: its deepest is the pool's floor (the row below
     * the water column at her x), so it can never be stamped inside solid ground, where the morph ball rode 14 px
     * into 00-05's floor before this clamp (measured, tools/spikes/samus-water/samus_water.py ball). */
    {
        s32 d, top, bot;
        for (s = p & ~7; s >= 8 && water(x, s - 8); s -= 8)
            ;
        top = s;
        for (s = p & ~7; water(x, s + 8) && s < 0x3FF8; s += 8)
            ;
        bot = s + 8;                                                    /* the first row below the water column */
        d = (f - (top + WAT_DEPTH)) * 256;
        if (d > (bot - 1 - top - WAT_DEPTH) * 256)          /* a px above the pool's floor, never level with it */
            d = (bot - 1 - top - WAT_DEPTH) * 256;
        if (d <= 0)
            return;
        if (WAT_STATE != 2) {
            WAT_STATE = 2;
            WAT_BOBV = -BOB_RISE;
            WAT_RISES++;
        }
        if (d > WAT_BOB)
            WAT_BOB = (s16)d;
    }
}

#define PROJ_KIT_BEAMS (*(volatile u8 *)0x0203F7E0u)   /* m5 41: the beams her shot tiles were loaded for */
#define PROJ_KIT_WPNS  (*(volatile u8 *)0x0203F7E1u)   /* m5 41: and the weapons (missile kinds) */
#define PROJ_KIT_RELOADS (*(volatile u16 *)0x0203F7E2u) /* m5 41: loads a change of kit asked for */

/* Runs inside the swap. Fusion's loaders DMA to OBJ tiles 0x80-0xBF and OBJ palette row 2; those are Aria's, so they
 * are saved first, the loaded tiles and palette copied to PROJ_TILE and PROJ_PALBUF, and Aria's restored. */
static void load_proj_gfx(void)
{
    u32 k;
    dma32(0x06010000u + 0x80 * 32, PROJ_SAVE, 0x800);
    dma32(0x05000200u + 2 * 32, PROJ_SAVE + 0x800, 32);
    sw_beam_row_base();                                /* m4: Fusion's own colours 5-15 of the beam row */
    sm_ProjectileLoadBeamGraphics();
    sm_ProjectileLoadMissileGraphics();
#if PROJ_STRIPS
    for (k = 0; k < 64u; k += 16u)                     /* sixteen tiles at a time: each of Fusion's four halves
                                                        * of a row maps to one strip, in order */
        dma32(0x06010000u + (0x80 + k) * 32, 0x06010000u + PROJ_MAP(k) * 32, 0x200);
#else
    (void)k;
    dma32(0x06010000u + 0x80 * 32, 0x06010000u + PROJ_TILE * 32, 0x800);
#endif
    dma32(0x05000200u + 2 * 32, PROJ_PALBUF, 32);
    dma32(PROJ_SAVE, 0x06010000u + 0x80 * 32, 0x800);
    dma32(PROJ_SAVE + 0x800, 0x05000200u + 2 * 32, 32);
}

/* samus-moves step 3, CTL offsets moved (+0x1F -> +0x40 etc.); original comment: */
/* Fusion's damage per projectile type (mf include/constants/projectile.h, enum ProjectileType order). */
static const u8 shot_damage[19] = {2, 2, 3, 3, 3, 10, 10, 15, 9, 9, 10, 30, 40, 45, 45, 6, 8, 50, 10};

/* Step 3 (CTL+0x1F bit2): her live projectiles against Aria's room entities (slots 0x1B-0x48, 0x84 bytes each from
 * 0x020004E4; diamondsoul aos-kb.md section 2). An entity counts when its update pointer is set and HP (+0x34) > 0. Its
 * box is ASSUMED: 16 px wide around its x (+0x42) and 32 px up from its y (+0x46), screen pixels + camera = room
 * pixels. On overlap, and when its white-flash counter (+0x2D) is 0, Aria's own DamageEnemy (vanilla 0x0806E218,
 * cvaos sub_0806E218: GetPlayerDamage(hit[2]), weakness/resistance, flash 8, HP -= damage, returns 1 when HP <= 0)
 * is called with Soma's entity as the attacker and a hit record {elements 0, 0, attack type CTL+0x26} at CTL+0x28; the
 * projectile is then removed. CTL+0x20 u16 hits so far, CTL+0x22 s16 HP after the last hit, CTL+0x24 u8 last
 * return, CTL+0x25 u8 last entity slot. Death handling (the caller's follow-up in Aria's hit pass) is not done. */
static void hit_aria_enemies(void)
{
    u32 i, e, fn;
    volatile u16 *hit = (volatile u16 *)(0x0203B000u + 0x50);   /* CTL+0x28: the hit record */
    for (i = 0; i < 16; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        int px, py;
        if (!(pr[0] & 1))
            continue;
        px = *(volatile u16 *)(pr + 0xA) / 4 - X_OFF;   /* her x is Aria x + X_OFF */
        py = *(volatile u16 *)(pr + 0x8) / 4;
        for (e = 0x1B; e <= 0x48; e++) {
            u32 ent = 0x020004E4u + e * 0x84;
            int ex, ey;
            if (!*(volatile u32 *)ent || *(volatile s16 *)(ent + 0x34) <= 0)
                continue;
            ex = *(volatile s16 *)(ent + 0x42) + CAM_X;
            ey = *(volatile s16 *)(ent + 0x46) + CAM_Y;
            if (px < ex - 8 || px > ex + 8 || py < ey - 32 || py > ey)
                continue;
            if (*(volatile u8 *)(ent + 0x2D))
                continue;
            hit[0] = 0; hit[1] = 0; hit[2] = CTL16(0x48); hit[3] = 0;
            /* The enemy's own "hit by the player" handler (entity +0x80, installed by sub_0804277C with +0x7C, its
             * contact handler: cvaos asm). Zombie-type handlers (e.g. sub_080C140C) call DamageEnemy and, when it
             * returns 1, run the enemy's death (sub_080683BC, state +0x0A = 2). CTL+0x41 bit7 (test) calls
             * DamageEnemy alone, as before (hits, no death). */
            /* m3 (H4): her damage, scaled, before the enemy's own handler, which then takes its own >= 1 and runs
             * the death when HP reaches 0. HP is left at 1 at least so that the handler is the one that kills. */
            {
                u32 t = pr[0x0F];
                s32 pre = (s32)(t < sizeof shot_damage ? shot_damage[t] : 2) * SHOT_S - 1;
                s32 hp = *(volatile s16 *)(ent + 0x34) - pre;
                if (pre > 0) {
                    *(volatile s16 *)(ent + 0x34) = (s16)(hp < 1 ? 1 : hp);
                    VIS32(0x20)++;
                }
            }
            fn = *(volatile u32 *)(ent + 0x80);
            if (fn && !(CTL[0x41] & 0x80)) {
                ((void (*)(u32, u32, const u16 *))fn)(ent, 0x020004E4u, (const u16 *)hit);
                CTL[0x46] = *(volatile s16 *)(ent + 0x34) <= 0;
                CTL[0x4A]++;                           /* CTL+0x4A u8: hits through the enemy's handler */
            } else
                CTL[0x46] = (u8)sm_aria_damage_enemy(ent, 0x020004E4u, (const u16 *)hit);
            CTL16(0x42)++;
            CTL16(0x44) = *(volatile u16 *)(ent + 0x34);
            CTL[0x47] = (u8)e;
            pr[0] = 0;
            break;
        }
    }
}

static void create0(u8 *e);
static void create1(u8 *e);
static void hero_create(u8 *e);
void sm_update(u8 *e);

/* Decision H3: the hero byte 0x02013266 (Aria's JuliusMode / currentCharacter) stays 0, so every reader of it
 * takes Soma's branch (START opens the menu only when it is 0: cvaos GameModeInGameUpdate). Entry 0 of the create
 * table asks the selector which routine the player slot gets. The selector is CTL+0xBA here (0 = Samus, this unit's
 * default, so a cleared block means Samus; 1 = Soma); the kernel's active-hero byte (decision H1) replaces it. */
static unsigned rec_check(volatile const u8 *r);
unsigned sm_visitor_event(unsigned ev);

/* m3: who plays. The kernel is asked once per boot of Aria (every arrival, Continue and restore is a boot of Aria),
 * at the first player create, which mode 4 runs after the arrival's slot load; the answer and Samus's record are kept
 * in VIS for the rest of the boot. CTL+0xBA is no longer read. */
static unsigned ask_hero(void)
{
    if (!VIS8(0)) {
        VIS8(0) = 1;
        VIS8(1) = kernel_hero_active() == KERNEL_HERO_SOMA ? 1 : 0;
        VIS8(2) = 0;
        if (!VIS8(1))
            VIS8(2) = kernel_hero_read(KERNEL_HERO_SAMUS, (void *)VIS_RECORD) && rec_check((volatile u8 *)VIS_RECORD) == 0;
    }
    return VIS8(1);
}
#define SELECT_SOMA    (ask_hero() == 1)
entity_fn const sm_create_table[2] = {create0, create1};

static void dma32(u32 src, u32 dst, u32 bytes)
{
    REG_DMA3SAD = src;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x84000000u;
    (void)REG_DMA3CNT;
}

static void dma16(u32 src, u32 dst, u32 bytes)
{
    REG_DMA3SAD = src;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 1) | 0x80000000u;
    (void)REG_DMA3CNT;
}

static void dma32_fill0(u32 dst, u32 bytes)
{
    /* Source: a zero word in the control block (a static const here read as 0xFFFF words: measured). */
    CTL32(0x3C) = 0;
    REG_DMA3SAD = 0x0203B03Cu;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x85000000u;
    (void)REG_DMA3CNT;
}

/* Spikes (m5-samus-castle.md 10). Aria's own hero takes an attack of **23** from a cell whose floor effect is
 * type 1, 2 or 3, through Aria's own DamagePlayer: measured on him at three defences, 35 of his HP at 11, 15 at 31
 * and 1 at 60, which is Aria's own 2 * ATK - DEF with the attack 23. That routine is also what spaces the hits --
 * it returns while the player is still invulnerable -- so this may be called on every frame she stands on one.
 * She takes the same hit, so her own defence, her suits, the halving of sm_life_scale_hit and Aria's own damage
 * number all follow from it. SM_MUT_NO_SPIKES is the samus-castle check's breakage.
 *
 * What it costs her is **not** Aria's figure: the lead set it on 2026-11-13, "Just make the hazard do 60 damage
 * with Fusion suit and reduce damage by 20 for each suit", so it is 60 energy in the Fusion suit, 40 with one of
 * Varia and Gravity and 20 with both. The attack still goes through Aria's own DamagePlayer, for its knockback,
 * its damage number and its death test; life.c's hook takes the figure from LIFE+0x33 and hands Aria exactly that.
 *
 * The cadence is Aria's own: standing on one, its hero is hurt on the frames 8, 58, 108 and 158 of a measured
 * run -- **once every 50 frames** -- and his invulnerability counter stays 0 throughout, so the spacing belongs to
 * the spike and not to any hurt state. She is hurt on the frame she touches one and every 50 frames she stays.
 * LIFE+0x28 (life.c's block) counts the hits, LIFE+0x2C is the attack word handed over, LIFE+0x30 the timer. */
extern void sm_aria_damage_player(volatile u16 *hit);
#define SPIKE_ATTACK   23                /* what Aria hits its own hero with, kept for its knockback and number */
#define HAZARD_BASE    60                /* her energy, in the Fusion suit */
#define HAZARD_PER_SUIT 20               /* less this for each of Varia and Gravity */
#define HAZARD_LOSS    (*(volatile u8 *)0x0203F633u)   /* life.c L_HAZARD */
#define F_EQUIPMENT_C  0x0300131Cu       /* mf gEquipment.suitMiscStatus, live inside the swap */
#define SPIKE_EVERY    50                /* frames between hits, as Aria hurts its own hero (measured) */
#define SPIKE_HITS     (*(volatile u32 *)0x0203F628u)
#define SPIKE_WORD     ((volatile u16 *)0x0203F62Cu)
#define SPIKE_TIMER    (*(volatile u8 *)0x0203F630u)
#define SPIKE_SEEN     (*(volatile u8 *)0x0203F631u)   /* the cell her feet were in last frame (verifier) */
#define SPIKE_BELOW    (*(volatile u8 *)0x0203F632u)   /* and the one below them */
#define CEIL_SPIKES    (*(volatile u16 *)0x0203DC2Cu)  /* frames a ceiling spike above her head was taken (m7) */
#define CONTACT_HELD   (*(volatile u8 *)0x0203DD3Fu)   /* weapons.c W8(0x3F): the invulnerability counter of
                                                        * Aria's player is the unit's contact protection (m5 32) */

/* m5 (2026-11-14, docs/design/m5-samus-castle.md 13): Aria's four floor-effect types, read from its own hero's
 * code (cvaos 0x0801B1FC dispatches on (b & 0x30) >> 4 after (b & 0xC4) == 4):
 *   0 and 1  hurt: both branches end at the same DamagePlayer call (0x0801B266 and 0x0801B308 -> 0x0801B38C).
 *   2 and 3  carry: 0x0801B3A0 stores +[0x020004C4] in the player's +0x2C and 0x0801B3B4 stores -[0x020004C4];
 *            that word is Aria's gear speed, 16.16 pixels a frame, and the hero's own movement applies it.
 * The unit had it the other way about for two of them: it hurt her on every type but 0, so the Clock Tower's gear
 * floors (type 2, measured as the cell 0x27 under the hero where Aria carries him) hurt her instead of carrying
 * her, and the type 0 floors did nothing. */
#define ARIA_GEAR      (*(volatile s32 *)0x020004C4u)  /* cvaos: the gear floor's push, 16.16 px a frame */
#define GEAR_ACC       (*(volatile s32 *)0x0203F634u)  /* the 16.16 remainder her quarter pixels cannot hold */
#define GEAR_PUSH      (*(volatile s32 *)0x0203F638u)  /* what this frame's cell asks, in her quarter pixels */
#define GEAR_FRAMES    (*(volatile u32 *)0x0203F63Cu)  /* frames she was carried */

static u32 effect_type(u32 b)
{
    return (b & ARIA_EFF_MASK) == ARIA_FLIP_EFF ? ((b & ARIA_EFF_TYPE) >> 4) : 4;   /* 4: no floor effect */
}

static u32 spike_cell(u32 b)
{
    return effect_type(b) <= 1;
}

/* Aria's story scenes are special object 0x20, update cvaos sub_0805B510 (measured: the Clock Tower's Graham
 * scene is one, room 06-11's entity at room (174, 159), and thirteen rooms hold one).
 *
 * The lead's directive of 2026-11-14 ("The story cutscenes come out") had the unit delete a scene the frame it
 * saw one. That is **not** what the unit does any more. Aria's scenes take the HUD down, stop the room's music
 * and change the screen's palettes on purpose, and put all of it back themselves when they end; a scene deleted
 * under itself never puts anything back, and the lead met a garbled HUD and a silent room (m5-samus-castle.md
 * 20.1). Deleting it sooner cannot help either, because the damage is done by the scene's own creation, before
 * there is an entity in a slot to find (20.2).
 *
 * The lead's directive of the same day, later: "the Fuse rando simply immobilizes Soma during cutscenes, but
 * uses the New Game+ behavior where all cutscenes can be skipped by pressing start". So the scenes play, for
 * either hero. She is held while one runs because she reads Aria's **player** keys, which SetPlayerInput forces
 * to 0 for as long as anything holds the player (the input block at the top of this file), and Aria's own skip
 * ends a scene on START, which the Aria unit turns on at every arrival (src/aria/crossing.c).
 *
 * SM_MUT_DELETE_SCENES brings the deletion back for a measurement; SCENE+0x00 counts the scenes it removed and
 * +0x04 the holds it lifted. */
extern void sm_aria_scene_update(u8 *e);
extern void sm_aria_entity_delete(u8 *e);
extern volatile u8 sm_aria_lock;
#define ARIA_STATUS    (*(volatile u16 *)0x02013270u)  /* cvaos: the player's status bits; bit 2 is stone */
#define STONE_FRAMES   (*(volatile u32 *)0x0203F680u)  /* ours: frames she was held by it (m5 37) */
#define SCENES_GONE    (*(volatile u32 *)0x0203F668u)
#define HOLDS_LIFTED   (*(volatile u32 *)0x0203F66Cu)

static void scene_check(void)
{
#ifdef SM_MUT_DELETE_SCENES
    u32 e, gone = 0;
    for (e = 0x1B; e <= 0x48; e++) {
        u8 *ent = (u8 *)(0x020004E4u + e * 0x84);
        if (*(void (**)(u8 *))ent == sm_aria_scene_update) {
            sm_aria_entity_delete(ent);
            SCENES_GONE++;
            gone = 1;
        }
    }
    if (gone && sm_aria_lock) {                        /* it had already taken her: give her back */
        sm_aria_lock = 0;
        HOLDS_LIFTED++;
    }
#endif
}

/* m5 37: the end of a petrification is Aria's own rule, read from its status step (cvaos sub_08021994, called
 * from its hero's update at 0x0801CF9C): while the stone bit is set, the counter at 0x02013276 goes down by the
 * number of buttons newly pressed this frame among A, B and the four directions (its mask 0xF3 over the word at
 * gEwramData + 0x1E), and at zero the bit is cleared and its own song plays. That step is not called here,
 * because the rest of it is Aria's per-frame upkeep for its own hero -- it regenerates MP, which is her missile
 * count (measured: her missiles refilled as fast as she fired). The rule itself is kept, in her own terms.
 * Measured: Soma breaks out in 31 frames of mashing and she in 29, where neither does at all standing still.
 * CTL+0xB2 u16 counts the stones she has broken out of. */
#define ARIA_NEW_KEYS  (*(volatile u16 *)0x0200001Eu)  /* the word Aria's own step reads (gEwramData + 0x1E) */
extern void sm_aria_song_request(u32 id);              /* sound.c, m5 42: Aria's own songs and splash, played */
extern void sm_aria_splash_request(u32 type);          /* after the swap through her sound queue */
#define STONE_COUNT    (*(volatile u16 *)0x02013276u)  /* its counter, set by the hit from the table 0x080E1338 */
#define STONE_BROKEN   (*(volatile u32 *)0x0203F688u)

static void stone_check(void)
{
#ifndef SM_MUT_NO_STONE
    u32 k, n;
    if (!(ARIA_STATUS & 4))
        return;
    k = ARIA_NEW_KEYS & 0xF3u;
    n = (k & 1) + ((k >> 1) & 1) + ((k >> 4) & 1) + ((k >> 5) & 1) + ((k >> 6) & 1) + ((k >> 7) & 1);
    if (!n)
        return;
    if (STONE_COUNT > n) {
        STONE_COUNT = (u16)(STONE_COUNT - n);
        return;
    }
    STONE_COUNT = 0;
    ARIA_STATUS = (u16)(ARIA_STATUS & ~4u);
    STONE_BROKEN++;
    /* Aria's own, as its step plays it -- through the sound queue, after the swap (m5 42): three of Aria's music
     * players (0, 1 and 7) lie in the IWRAM window the swap exchanges, so a PlaySong inside it is safe only for a
     * song on another player. 0xAF is on player 4 and played either way (measured); the queue makes it so for any. */
    sm_aria_song_request(0xAF);
#endif
}

/* m5 42 (the lead, 2026-11-15: "Yes. Both suggestions are good" -- poison drains her energy, curse blocks her
 * missiles). Aria's poison and curse are bits 0 and 1 of its status word, each with a counter from the table at
 * 0x080E1338 (600 frames for both, read from the ROM). Its status step (sub_08021994, run by its hero's update and
 * so never for her) takes one off each counter a frame and clears the bit at zero, and while the bits stand it
 * quarters three of Soma's stats (poison) and drains his MP and stops its regeneration (curse). For her, the
 * countdown is Aria's, here; poison takes her energy, one every POISON_EVERY frames of its counter and never her
 * last one; curse refuses her missile button (samus.c's key feed, below). */
#define ARIA_AIL_TIMER(i) (*(volatile s16 *)(0x02013272u + 2u * (i)))
#define POISON_EVERY   15u                             /* a design value: 39 energy over a whole poisoning */
#define POISON_DRAINED (*(volatile u16 *)0x0203F7E4u)  /* energy poison has taken from her */
#define CURSE_REFUSED  (*(volatile u16 *)0x0203F7E6u)  /* frames the curse kept her missile button from her */
#define F_ENERGY       0x03001310u                     /* mf gEquipment.currentEnergy, inside the swap */

static void ailment_step(void)
{
    u32 i;
#ifndef SM_MUT_NO_AILMENT_CLOCK
    for (i = 0; i < 2; i++)
        if (ARIA_AIL_TIMER(i) > 0 && --ARIA_AIL_TIMER(i) <= 0) {
            ARIA_AIL_TIMER(i) = 0;
            ARIA_STATUS = (u16)(ARIA_STATUS & ~(1u << i));
        }
#else
    (void)i;
#endif
#ifndef SM_MUT_NO_POISON
    if ((ARIA_STATUS & 1) && (u32)ARIA_AIL_TIMER(0) % POISON_EVERY == 0 && F16(F_ENERGY) > 1) {
        F16(F_ENERGY) = (u16)(F16(F_ENERGY) - 1);
        POISON_DRAINED++;
    }
#endif
}

/* m5 42 (the lead, 2026-11-15: "Yes" to "there's no splash or sound" when she enters water): Aria's own rule,
 * read from its player code (cvaos src/code/code_08014548.c, around its calls of sub_0803319C): water at the
 * player's feet - 8, 5 px to either side, makes him "in water"; going in while falling faster than 1.5 px a frame
 * makes Aria's splash type 0 (with song 0xC0), coming out while rising faster than 1.5 px a frame makes type 2
 * (song 0xC1). The splash object places itself at the player object and finds the surface itself. Her state is
 * hers; the splash is asked for through the sound queue, after the swap. */
#define SPLASH_IN      (*(volatile u8 *)0x0203F7E8u)   /* she was in water at her last update */
#define SPLASHES_IN    (*(volatile u8 *)0x0203F7E9u)   /* splashes going in */
#define SPLASHES_OUT   (*(volatile u8 *)0x0203F7EAu)   /* splashes coming out */
#define SPLASH_SPEED   48                              /* 1.5 px a frame, in Fusion's 1/32 px (Aria: 0x18000) */
static void splash_check(void)
{
#ifndef SM_MUT_NO_SPLASH
    s32 x = (s32)(s16)F16(gSamusData + 0x16) >> 2;
    s32 y = ((s32)(s16)F16(gSamusData + 0x18) >> 2) - 8;
    s32 vy = (s16)F16(gSamusData + 0x1C);              /* up positive */
    u32 in = water(x - 5, y) || water(x + 5, y);
    if (in && !SPLASH_IN && vy < -SPLASH_SPEED) {
        sm_aria_splash_request(0);
        SPLASHES_IN++;
    } else if (!in && SPLASH_IN && vy > SPLASH_SPEED) {
        sm_aria_splash_request(2);
        SPLASHES_OUT++;
    }
    SPLASH_IN = (u8)in;
#endif
}

/* The lead's sixth play report (2026-11-16): "The waterfall leading to Forbidden should be inaccessible without
 * gravity suit". In 07-33 the falling water in front of the way to the Forbidden Area throws Aria's own hero back
 * (state 14 of his slot, about 26 frames at 3 then 2 px a frame away from it; measured, tools/spikes/samus-mode/
 * roomwalk.py) unless he rushes with Devil, Curly or Manticore. Aria does it with a zone object (special 0x0C,
 * cvaos Object0CUpdate, read): its +0x30 picks a list of zones (ROM table 0x085261FC; 16 bytes each, +0 kind, +8 x,
 * +0x0A y, +0x0C w, +0x0E h in room pixels, kind 3 ends it), and when the player's position is inside one it calls the
 * kind's handler. Kind 2 is the push (sub_08050510: a hit request of kind 3 from the zone's side), and it is only in
 * 07-33's list (x 344-392, y 1088-1232; read from the ROM). That handler acts only on a hero whose slot carries Soma's
 * own movement flags, which hers does not (measured: nothing happens to her), so the unit asks the same question:
 * without the Gravity Suit, her position (slot 0's, which follows her) inside a kind-2 zone gives her Fusion's own
 * knock-back (SPOSE_KNOCKBACK_REQUEST, mf SamusSetKnockbackPose: thrown away from where she faces, no energy taken,
 * no invincibility). With the suit she walks through.
 * The lead, 2026-11-18: "change the waterfall so the requirement is two-pronged: Must have gravity suit, and must be
 * speed-boosting or shinesparking to get through". So she passes only with the Gravity Suit AND while Fusion has her
 * speed-boosting (gSamusData.speedboostingCounter, +6, non-zero: the test of Fusion's own SpriteUtilCheckSamusDamaging-
 * Pose, mf sprite_util.c, read; Fusion also holds it at 1 through a shinespark) or in a shinespark's poses
 * (SPOSE_DELAY_BEFORE_SHINESPARKING..SPOSE_DELAY_AFTER_SHINESPARKING, 0x23-0x25); otherwise she is thrown back as
 * before. m7-sixth-report.md 25.
 * The lead, 2026-11-18: "the waterfall needs to be a one-way passage if you don't have the requirements. Currently I
 * can't get back through from the other side". The way into the Forbidden Area runs out of 07-33 on the right (its
 * bottom-right door, 07-27, 10-07), so she is thrown back only when she came into the zone from its left: on every
 * frame outside it the side of its centre she stands on is kept (WFALL+3 bit 0, the far side), and from the far side
 * she walks through, with the requirements or without.
 * WFALL+0 u16 throws, +2 test switch (bit 0: never), +3 u8 bit 0 she was last outside the zone on its far side, +4 u16
 * frames she was inside a push zone (+6 puzzle_check's). SM_MUT_NO_WATERFALL is the check's breakage;
 * SM_MUT_WATERFALL_GRAVITY_ONLY the second: the suit alone, as before; SM_MUT_WATERFALL_BOTH_WAYS the third: thrown
 * back from either side, as before the one-way rule. */
#define WFALL          0x0203F698u
#define WFALL_THROWS   (*(volatile u16 *)WFALL)
#define WFALL_SWITCH   (*(volatile u8 *)(WFALL + 2))
#define WFALL_INSIDE   (*(volatile u16 *)(WFALL + 4))
#define WFALL_FAR      (*(volatile u8 *)(WFALL + 3))
extern const u8 *const sm_aria_zone_lists[];
static void waterfall_check(void)
{
#ifndef SM_MUT_NO_WATERFALL
    u32 e, pose = F8(gSamusData + 1);
    const volatile u8 *ent = 0, *z;
    s32 x, y;
    if ((WFALL_SWITCH & 1) || !(KINDS & K_ZONE))
        return;
    for (e = 0x1B; e <= 0x48 && !ent; e++)
        if ((*(volatile u32 *)(0x020004E4u + e * 0x84) | 1) == ((u32)sm_aria_object0c_update | 1))
            ent = (const volatile u8 *)(0x020004E4u + e * 0x84);
    if (!ent)
        return;
    x = ((s32)(s16)F16(gSamusData + 0x16) >> 2) - X_OFF;
    y = (s32)(s16)F16(gSamusData + 0x18) >> 2;
    for (z = sm_aria_zone_lists[*(const volatile s16 *)(ent + 0x30)]; *(const u16 *)z != 3; z += 16) {
        s32 zx = *(const s16 *)(z + 8), zy = *(const s16 *)(z + 0x0A), zw = *(const u16 *)(z + 0x0C);
        if (*(const u16 *)z != 2)
            continue;
        if (x < zx || x > zx + zw || y < zy || y > zy + *(const u16 *)(z + 0x0E)) {
            WFALL_FAR = (u8)(x > zx + zw / 2);         /* outside: the side she stands on */
            continue;
        }
        WFALL_INSIDE++;
#ifndef SM_MUT_WATERFALL_BOTH_WAYS
        if (WFALL_FAR & 1)
            return;                                    /* from the Forbidden Area's side: one way */
#endif
#ifdef SM_MUT_WATERFALL_GRAVITY_ONLY
        if (F8(F_EQUIPMENT_C) & 0x20)
            return;
#else
        if ((F8(F_EQUIPMENT_C) & 0x20) && (F8(gSamusData + 6) || (pose >= 0x23 && pose <= 0x25)))
            return;                                    /* the suit, and a Speed Booster run or a shinespark */
#endif
        if (pose < 0x11 || pose > 0x14) {              /* not already hurt or thrown (SPOSE_GETTING_HURT..
                                                        * SPOSE_GETTING_KNOCKED_BACK_IN_MORPH_BALL) */
            sm_SamusSetPose(0xF9);                     /* SPOSE_KNOCKBACK_REQUEST */
            WFALL_THROWS++;
        }
        return;
    }
#endif
}

/* The lead, 2026-11-18: "The statues in Chaos Phase 1 need a function for Samus. For Soma they lock up his souls.
 * For Samus let's lock her abilities. Red statue: Samus can't charge her beam. Blue statue: Samus can't use Screw
 * Attack or Space Jump. Yellow Statue: Samus can't use missiles". Chaos's first phase (11-20; EnemyChaosUpdate in slot
 * 0x1B) has three statues (cvaos sub_080A2B90, each with +0x10 Chaos and +0x22 its index), which take turns casting:
 * a statue's state (+0x0B) is 10, 30 or 20 for index 0, 1 or 2 from the spell's start to its end (sub_080A32B0's
 * three shots, 100 frames; sub_080A39DC's; sub_080A35A0's, which takes Soma's MP a point a frame while it lasts, so
 * that his souls, which cost MP, go dead), and 0 between (measured, tools/spikes/samus-mode/bossfight.py; read). Each
 * holds an orb of its colour (a child entity, cvaos sub_080A4184, its own OBJ palette row): index 0 red, 1 blue,
 * 2 yellow (measured: the rows' colours and the screen). Nothing of Soma's own block is written by them (a store watch
 * on 0x02013100-0x020133FF through the fight: his HP and MP only), so his lock is the spell's: while a statue casts,
 * hers is too. While a statue of that colour casts, its abilities are switched off in Fusion's own equipment words,
 * as her pause page's toggles do (m4-samus-life.md 5): red the Charge Beam (gEquipment.beamStatus bit 0, and the
 * charge she holds), blue the Space Jump and the Screw Attack (suitMiscStatus bits 2 and 3), yellow every missile
 * (weaponsStatus bits 0-3, mf MBF_ANY_MISSILE: Fusion arms none without them). What the lock took is kept and given
 * back as soon as no statue of that colour casts, or she is out of the room; nothing she has switched off herself is
 * switched on. LATE+4..+6 the bits taken from the three words, +7 the colours casting this frame (bit per index), +8
 * u16 frames anything was locked. SM_MUT_NO_STATUE_LOCK is the check's breakage. m7-sixth-report.md 27.
 * Lane GA, batch 14 (the lead, 2026-11-26: "The Chaos phase 1 statues didn't properly take Samus's abilities like we
 * discussed"; "Remove the missile drain effect of the yellow statue. Just disable missile use while the statue lives.
 * Samus can't regain missiles during the fight to it's unfair to take them all in phase 1"; m14-goal-castle.md 5.5):
 * a colour's lock now lasts while its statue lives (in its slot with HP above 0), not only while it casts: measured,
 * the casts left her every ability on most frames of the fight (tools/spikes/goal-castle/chaos_statues.py). The
 * lead's words are the yellow statue's; the red and the blue follow the same rule (Reading). And the yellow spell's
 * drain of the MP word, which is her missile count while she plays (life.c), is not taken from her: life.c asks
 * sm_statue_locks(). SM_MUT_LOCK_WHILE_CASTING (the samus-chaos-statues check's breakage): the casts only, as
 * before. */
#define LOCK_TAKEN     ((volatile u8 *)(LATE + 4))
#define LOCK_ACTING    (*(volatile u8 *)(LATE + 7))
#define LOCK_FRAMES    (*(volatile u16 *)(LATE + 8))
#define LIFTS          (*(volatile u16 *)(LATE + 0x0A))  /* m7 28: arrivals lifted out of solid ground */

/* The lead, 2026-11-18: "Dryad was able to hit me with seeds and stun me and then hit me with more seeds while I was
 * stunned, effectively stunlocking me. Should probably be invulnerable to seeds while actively being hit by them". A
 * Dryad's seed (cvaos sub_080AE7E4, read) that reaches the hero goes to its state 3: for 120 frames it rides on him
 * (his x, his head's y) and every 16 frames asks Aria's sub_08021654 for a hit of kind 2 with its own attack. On Soma
 * that is damage without a throw: he stands and may walk off (measured, 07-20: 320 -> 0 HP in eight ticks of 57, his
 * state never left 0). Her unit answers every hit with Fusion's own hurt pose (knock-back, and its invincibility
 * timer), so each tick threw her again before she could act: seven throws in 110 frames (measured, 99 -> 43). Now,
 * while a seed rides on her and Fusion's invincibility from her last hit runs (gSamusData +5: held at 48 through the
 * hurt pose, then counting down), Aria's invulnerability counter of the player (slot 0 +0x1E) is held, and
 * sub_08021654 does nothing while it is set (read: its first test): the seed's ticks do not land until the hit's hold
 * is over. LATE+0x0C u16 frames held. SM_MUT_SEED_STUNLOCK is the check's breakage. m7-sixth-report.md 29. */
#define SEED_HELD      (*(volatile u16 *)(LATE + 0x0C))
static void seed_guard(volatile u8 *e)
{
#ifndef SM_MUT_SEED_STUNLOCK
    u32 k;
    if (!(KINDS & K_DRYAD) || !F8(gSamusData + 5))   /* mf gSamusData.invincibilityTimer */
        return;
    for (k = 0x1B; k <= 0x7F; k++) {
        const volatile u8 *s = (const volatile u8 *)(0x020004E4u + k * 0x84);
        if ((*(const volatile u32 *)s | 1) == ((u32)sm_aria_dryad_seed_update | 1) && s[0x0A] == 3) {
            if (e[0x1E] < 2)
                e[0x1E] = 2;
            SEED_HELD++;
            return;
        }
    }
#else
    (void)e;
#endif
}
static const u8 lock_bits[3][3] = {                    /* [colour][beams, weapons, suits] */
    {0x01, 0x00, 0x00},                                /* red: BF_CHARGE_BEAM */
    {0x00, 0x00, 0x0C},                                /* blue: SMF_SPACE_JUMP, SMF_SCREW_ATTACK */
    {0x00, 0x0F, 0x00},                                /* yellow: MBF_ANY_MISSILE */
};

static void statue_lock(void)
{
    volatile u8 *eq = (volatile u8 *)(0x03001310u + 0x0A);   /* gEquipment's three words, live inside the swap */
    u32 e, w, k, acting = 0;
    if (!(KINDS & K_CHAOS) && !(*(volatile u32 *)(LATE + 4) & 0xFFFFFFu)) {
        LOCK_ACTING = 0;                               /* (the cost: nothing to do outside his room, nothing taken) */
        return;
    }
#ifndef SM_MUT_NO_STATUE_LOCK
    if (KINDS & K_CHAOS)
        for (e = 0x49; e <= 0x7F; e++) {
            const volatile u8 *s = (const volatile u8 *)(0x020004E4u + e * 0x84);
            u32 st;
            if ((*(const volatile u32 *)s | 1) != ((u32)sm_aria_chaos_statue_update | 1))
                continue;
#ifdef SM_MUT_LOCK_WHILE_CASTING
            st = s[0x0B];
            if ((st == 10 || st == 20 || st == 30) && s[0x22] < 3)
                acting |= 1u << s[0x22];
#else
            (void)st;
            if (*(const volatile s16 *)(s + 0x34) > 0 && s[0x22] < 3)
                acting |= 1u << s[0x22];
#endif
        }
#endif
    LOCK_ACTING = (u8)acting;
    for (w = 0; w < 3; w++) {
        u32 want = 0, take, give;
        for (k = 0; k < 3; k++)
            if ((acting >> k) & 1)
                want |= lock_bits[k][w];
        take = eq[w] & want;
        give = LOCK_TAKEN[w] & ~want;
        if (take) {
            eq[w] = (u8)(eq[w] & ~take);
            LOCK_TAKEN[w] |= (u8)take;
        }
        if (give) {
            eq[w] = (u8)(eq[w] | give);
            LOCK_TAKEN[w] &= (u8)~give;
        }
    }
    if (acting & 1)
        F8(gSamusData + 0x0C) = 0;                     /* mf chargeBeamCounter: a charge held is gone too */
    if (acting)
        LOCK_FRAMES++;
}

/* The colours locked on her last frame (bit per statue index: 1 red, 2 blue, 4 yellow), for life.c. */
u32 sm_statue_locks(void)
{
    return LOCK_ACTING;
}

/* The lead's sixth play report (2026-11-16): "The backdash puzzle in study is impossible with Samus", and the answer,
 * "Simply open the puzzle for her". The puzzle is 02-18's head (special object 0x37, cvaos Object37Update and
 * sub_0805AA94, read): its cells are solid while it is shut; it opens (state +0x0B 0 -> 1, sound 0x113, the cells
 * cleared once its +0x18 has risen past 0x2FFF) when the hero is more than 48 px away **facing away from the screen's
 * right** (slot 0's +0x58 bit 6, set while the hero faces left), and shuts again when the hero is more than 48 px away
 * facing right. So it is passed by backing towards it, which Soma's back-dash does and she cannot. While she plays,
 * the head's update is wrapped: for the length of its own update slot 0 is shown facing left, so it opens as she comes
 * and never shuts on her. Nothing of hers or of Soma's slot changes otherwise. WFALL+6 u16 heads wrapped.
 * SM_MUT_PUZZLE_SHUT is the check's breakage. */
#define PUZZLE_WRAPS   (*(volatile u16 *)(WFALL + 6))
static void sm_obj37_wrap(u8 *e)
{
    volatile u8 *f = (volatile u8 *)(0x020004E4u + 0x58);
    u8 keep = *f;
    *f = keep | 0x40;
    sm_aria_object37_update(e);
    *f = (u8)((*f & ~0x40) | (keep & 0x40));
}

static void puzzle_check(void)
{
#ifndef SM_MUT_PUZZLE_SHUT
    u32 e;
    if (!(KINDS & K_HEAD))
        return;
    for (e = 0x1B; e <= 0x48; e++) {
        volatile u32 *fn = (volatile u32 *)(0x020004E4u + e * 0x84);
        if ((*fn | 1) == ((u32)sm_aria_object37_update | 1)) {
            *fn = (u32)sm_obj37_wrap;
            PUZZLE_WRAPS++;
        }
    }
#endif
}

/* The lead's sixth play report (2026-11-16): "Samus is too big in ball form to dodge Death or Balore. Can we shrink the
 * hittable size of Samus's hurtbox to the same as Soma's", confirmed the same day: in every pose her box is no larger
 * than Soma's, and in the ball no larger than his crouching box. What Aria's enemies hit is the player hurtbox Aria's
 * own routine (cvaos sub_08042584) lays out from slot 0's entry of the hitbox table (0x03001A58 + 8 * +0x73, its +4:
 * x and y offsets from the feet, width, height). Soma's animation writes that entry for his frame; it does not run
 * while she plays, so her box was whatever Soma's last frame left: measured in 00-03, his standing box (x -6, y -32,
 * 12 x 28) in every pose of hers, the ball included. Now the entry is set for her pose before the routine runs:
 * crouched or in the ball (mf poses CROUCHING..SHOOTING_AND_CROUCHING, MORPHING..MORPH_BALL_MID_AIR, the ball's hurt,
 * knock-back, pull-in and frozen poses) Soma's crouching box as measured on him (x -5, y -16, 12 x 14), every other
 * pose his standing box. SM_MUT_HURTBOX_STAND (the check's breakage) leaves the entry as Soma left it. */
static void her_hurtbox(void)
{
#ifndef SM_MUT_HURTBOX_STAND
    volatile signed char *b = (volatile signed char *)(0x03001A58u + 8u * F8(0x020004E4u + 0x73) + 4u);
    u32 pose = F8(SB(gSamusData + 1));
    if ((pose >= 0x07 && pose <= 0x09) || (pose >= 0x0C && pose <= 0x10) || pose == 0x12 || pose == 0x14
        || pose == 0x1B || pose == 0x32 || pose == 0x33) {
        b[0] = -5; b[1] = -16; b[2] = 12; b[3] = 14;   /* Soma crouching */
    } else {
        b[0] = -6; b[1] = -32; b[2] = 12; b[3] = 28;   /* Soma standing */
    }
#endif
    sm_player_hurtbox();
}

static void spike_check(void)
{
#ifndef SM_MUT_NO_SPIKES
    s32 x = (s32)(s16)F16(gSamusData + 0x16) >> 2;     /* her own pixels: room x + X_OFF, and her feet */
    s32 y = (s32)(s16)F16(gSamusData + 0x18) >> 2;
    u32 ours = CONTACT_HELD;                           /* m5 32: her hit pass raised Aria's counter last frame */
    u32 ceiling;                                       /* m7: a spike above her head this frame */
    CONTACT_HELD = 0;                                  /* read once, whatever this frame does below */
    SPIKE_SEEN = (u8)cell(x, y - 1);
    SPIKE_BELOW = (u8)cell(x, y + 1);
    /* The lead (2026-11-16, of the Arena's challenge room 08-11): "there are some spikes on the ceilling that don't
     * seem to have a hitbox". Its ceiling (row y 72) is spike cells facing down (type 1, measured: eight of them, air
     * below); only the cells at and under her feet were asked (and the check returned at once when they held no
     * effect). The cell just above her head (her y plus Fusion's
     * drawDistanceTop, gSamusData +0x26) is asked too, and a spike there hurts her as one under her feet does.
     * SM_MUT_NO_CEILING_SPIKES is the check's breakage. */
    ceiling = 0;
#ifndef SM_MUT_NO_CEILING_SPIKES
    {
        s32 top = y + ((s32)(s16)F16(gSamusData + 0x26) >> 2);
        u32 head = (u8)cell(x, top - 1);
        u32 pose = F8(gSamusData + 1);
        u32 any = spike_cell(head);
#ifndef SM_MUT_CEILING_HEAD_ONLY
        /* Lane PA, batch 14 (the lead, 2026-11-26: "In the lower clock tower, post Skula check, the downward facing
         * spikes on the ceiling do no damage to Samus"; m15-playtest-castle.md 10). The Clock Tower's shafts (06-21,
         * 06-23, 06-24 and others) hang two rows of spike cells (0x04: no solid side, a hurting effect) under a solid
         * ceiling (tools/spikes/pa-castle/ceiling_scan.py). A jump that reaches the solid row stops her head on it,
         * inside the spikes, where the cell above her head is the solid one: nothing was taken. Aria's own hero is
         * hurt by such a cell anywhere in a column at his x from his feet up (cvaos 0x0801B158-0x0801B1FC: the cells
         * from his y - 4 upward), so her column is asked too, from her head down to her waist, a cell at a time.
         * SM_MUT_CEILING_HEAD_ONLY (the samus-ceiling check's second breakage) asks the cell above her head alone. */
        if (F8(gSamusData + 0x20) != 0) {              /* (only in the air, as the rule below asks: no cost on foot) */
            s32 yy;
            for (yy = top; !any && yy < y - 16; yy += 8)
                any = spike_cell((u8)cell(x, yy));
        }
#endif
        if (any && !spike_cell(SPIKE_SEEN) && !spike_cell(SPIKE_BELOW)
            && F8(gSamusData + 0x20) != 0 && !(pose >= 0x11 && pose <= 0x14)) {
            /* in the air, not being hurt or thrown already: a jump into it, as Aria's hero meets a ceiling */
            ceiling = 1;                               /* (SPIKE_SEEN stays the cell at her feet: checks read it) */
            CEIL_SPIKES++;
        }
    }
#endif
    /* The timer runs whether or not she is on one this frame: Aria's own hit knocks the hero off the spikes for a
     * few frames, and a timer that reset there would hurt her again the moment she landed (measured: hits every
     * 20 frames instead of 50). */
    if (SPIKE_TIMER)
        SPIKE_TIMER--;
    /* The carry first: a gear floor is not a hazard, and the hazard test below must not take it for one. Aria
     * applies it to the hero it stands on, so it is applied while she is on the ground; what Aria put in its own
     * word is taken as it is, and only the remainder her quarter pixels cannot hold is kept here. */
    GEAR_PUSH = 0;
#ifndef SM_MUT_NO_SHAPE_PUSH
    /* The lead, 2026-11-16: "Julius's Grand Cross doesn't pull Samus". Aria's hero asks the room's registered shape
     * (0x0201316C, the Clock Tower's gears and Julius's cross register there) for a sideways push every frame and adds
     * it to his x (cvaos sub_08014A04: entry 5 of the shape's function table at +0x10, called with the shape and the
     * hero's room x and y + 1, its answer 16.16). The cross's (sub_080D23B8) is 1 px a frame towards it, more when the
     * hero runs (from slot 0's +0x48, which her unit keeps); measured on Soma in 05-06: x 65 -> 156, Julius's, in 120
     * frames, where she stood still. Her update never asked. It asks now, in the air or not as Aria's does, through
     * the carry's accumulator -- except a Clock Tower gear's (sub_0805A840, its turning): measured in 06-04 it carried
     * her as it carries Soma for 80 frames (x 87 -> 50, his 89 -> 51) and then off its rim where he stays on, so it
     * is left out, as it was before. SM_MUT_NO_SHAPE_PUSH is the check's breakage. */
    {
        u32 obj = SHAPE_SLOT, fn = obj ? *(volatile u32 *)(*(volatile u32 *)(obj + 0x10u) + 0x14u) : 0;
        if (fn && (fn | 1) != ((u32)sm_aria_gear_push | 1)) {
            volatile u8 *p0 = (volatile u8 *)0x020004E4u;
            u32 rx = (u32)((s32)*(volatile s16 *)(p0 + 0x42) + CAM_X) & 0xFFFF;
            u32 ry = (u32)((s32)*(volatile s16 *)(p0 + 0x46) + CAM_Y + 1) & 0xFFFF;
            s32 v = ((s32 (*)(u32, u32, u32))fn)(obj, rx, ry), k;
            if (v) {
                GEAR_ACC += v;
                k = GEAR_ACC / 16384;
                GEAR_ACC -= k * 16384;
                GEAR_PUSH += k;
                SHAPE_PUSHES++;
            }
        }
    }
#endif
#ifndef SM_MUT_NO_PLAT_CARRY
    /* m7 (the sixth play report, the Arena's ride, PLAT_SAG above): a standable object she stands on carries her by
     * its own x speed (+0x48, 16.16), as it carries Aria's hero; through the gear's accumulator (she cannot be on both
     * at once). Measured before: 08-11's platform rode off at 1 px a frame and left her standing in the air. */
    if (PLAT_ON && F8(gSamusData + 0x20) == 0) {
        s32 v = *(volatile s32 *)(PLAT_ON + 0x48);
        if (v) {
            s32 k;
            GEAR_ACC += v;
            k = GEAR_ACC / 16384;
            GEAR_ACC -= k * 16384;
            GEAR_PUSH += k;
        }
    }
#endif
    {
        u32 t = effect_type(SPIKE_BELOW);
        if (t > 3)
            t = effect_type(SPIKE_SEEN);
#ifndef SM_MUT_NO_GEAR
        if ((t == 2 || t == 3) && F8(gSamusData + 0x20) == 0) {
            s32 v = ARIA_GEAR;
            if (t == 3)
                v = -v;
            s32 k;
            GEAR_ACC += v;
            k = GEAR_ACC / 16384;                      /* 16.16 pixels -> her quarter pixels */
            GEAR_ACC -= k * 16384;
            GEAR_PUSH += k;
            if (k)
                GEAR_FRAMES++;
        }
#endif
        if (t > 1 && !ceiling)
            return;
    }
    if (!spike_cell(SPIKE_SEEN) && !spike_cell(SPIKE_BELOW) && !ceiling)
        return;
    if (SPIKE_TIMER)
        return;
    SPIKE_TIMER = SPIKE_EVERY;
    {
        u32 suit = F8(F_EQUIPMENT_C), loss = HAZARD_BASE;
        if (suit & 0x10u)
            loss -= HAZARD_PER_SUIT;
        if (suit & 0x20u)
            loss -= HAZARD_PER_SUIT;
        HAZARD_LOSS = (u8)(loss < 1 ? 1 : loss);
    }
    SPIKE_WORD[0] = SPIKE_ATTACK;
    SPIKE_WORD[1] = 0;                                 /* no element: Aria's plain path */
    /* m5 32 (the lead, 2026-11-15: "sometimes they don't damage if entering while spinning it seems?"): her hit
     * pass holds Aria's invulnerability counter of the player (slot 0 +0x1E) up while she is Screw Attacking,
     * shinesparking or boosting, so that Aria's DamagePlayer does not take her contact with an enemy
     * (weapons.c). The spike's hit is handed to that same DamagePlayer, so a hit that fell due in one of those
     * poses was swallowed: measured, twelve hits over the Clock Tower's spike floor and ten of them refused,
     * her energy untouched while the unit's own 50-frame timer ran on. Neither game makes the Screw Attack
     * armour against the floor, so the counter is put back to what was under it for the hazard's own call and
     * restored afterwards -- unless Aria set its own there, which is a real hit and outranks it. The byte
     * weapons.c left is cleared here, so a frame without a hit pass cannot leave it standing.
     * SM_MUT_SCREW_PROOF is the samus-spikes check's breakage: the protection stops the spikes again. */
    {
        volatile u8 *pl = (volatile u8 *)0x020004E4u;  /* Aria's player, slot 0 */
        u8 held = 0;
#ifndef SM_MUT_SCREW_PROOF
        if (ours && pl[0x1E] && pl[0x1E] <= 2) {
            held = pl[0x1E];
            pl[0x1E] = 0;
        }
#else
        (void)ours;
#endif
        sm_aria_damage_player(SPIKE_WORD);
        if (held && !pl[0x1E])
            pl[0x1E] = held;
    }
    SPIKE_HITS++;
#endif
}

/* As samus-proto rung 3b: Fusion's clipdata queries answered from Aria's collision map (low bits 0-1 = solid). */
u32 sm_clip_for_samus(u16 ySub, u16 xSub);
u32 sm_clip(struct CollisionData *c)
{
    sp_clip_count();                                   /* m5: queries counted (speed.c) */
    int x = c->tileX * 16 + (c->subPixelX >> 2), y = c->tileY * 16 + (c->subPixelY >> 2);
    unsigned b;
    /* Left of the room's first column is air (Aria's lookup clamps to the room, which kept her 7 px from the left
     * door of 03-21: measured). Fusion's tile x of a negative position wraps to a large unsigned value. */
    (void)b;
    return sm_clip_for_samus((u16)(y * 4), (u16)(x * 4));   /* bridge (samus-slopes); X_OFF applied in cell() */
}

/* The narrowed IWRAM window of samus-proto (CTL+0x1E = 1 there), about 5.4 KiB. m5 (the castle's slow motion): the
 * first window is cut at 0x58 and the second at 0x1458, so that ranges 1 and 2 are exactly Aria's sprite list
 * (0x03000058, 256 entries of 12 bytes; this window holds 0x58-0xBFF) and its shadow OAM (0x03000C58, 256 entries;
 * this window holds entries 50-255). Aria clears both at the start of every frame (cvaos sub_0803DB6C: DMA fills
 * of 0, then +8 of each list entry 0xFFFF and +0xA its index, attr1 of each shadow entry 0x1E0) and builds them after
 * the entity updates, so while her update runs they hold that pattern (measured: 671 swaps of 671, through the
 * arrival, the wooden door of 00-05, fighting, jumping, the pause and a room change). Then they are not saved on the
 * way in and the pattern is written back on the way out, instead of two 4.6 KiB copies (about 11 of the swap's 35
 * scanlines). A few sentinel entries are checked first; if any differs, both ranges are copied as before (CTL+0xF8
 * u32 counts those frames). CTL+0xF4 u8: this swap's choice. Test switch CTL+0xBB bit 7: always copy; CTL+0xF5
 * bit 0: compare the refilled ranges with the whole pattern (below). */
/* m5, second cut (section 8 of m5-samus-speed.md): two of Fusion's tables inside these ranges are not copied:
 * gSpriteData (0x03000140-0x0300067F, mf linker.ld) is read only by ProjectileCheckHittingSprite and the hit routines
 * it calls, which the sprite-test gate (hook.s) keeps from running inside her swap, and Fusion has no sprites in the
 * castle: it is neither loaded nor saved while the gate is on (test switch CTL+0xBB bit 5 off). gOamData
 * (0x03000DE8-0x030011E7) is written from slot 0 every frame (gNextOamSlot is set to 0 before her draw): it is not
 * loaded, and only the entries she wrote this frame are saved (the draw hook reads those). Ranges 1 to 4 below are
 * those pieces; 1, 3 and 5 hold Aria's sprite buffers (the pattern). */
/* R2 lane F (m5-samus-speed.md 11, the lead's "Samus still has a decent amount of lag in the castle"): the windows
 * split where her update leaves whole pieces of them alone. The tracer's access map (tools/sram_trace.c "access",
 * gated on CTL+0xBC holding SALL_MAGIC, i.e. from just after the swap in to just before the swap out; the spike
 * tools/spikes/f-castle-speed/access.py) found no byte read or written there by any code, in play (walking, jumps,
 * the beam, missiles, a charge, the ball and its bombs, a power bomb, the Speed Booster and a shinespark, zombies'
 * hits), in 00-05's water, in Graham's three phases and through her death, and again over every samus-* check of the
 * suite: 0x03000680-0x030007F7 (Fusion's sprite system: spriteset, gCurrentSprite, debris, sub-sprites, draw order,
 * gBossWork), 0x030008D8-0x03000953 (the escape timer's and the ammo digits' graphics: Fusion's HUD, which does not
 * run here), 0x03000BE8-0x03000BFF, all of 0x03001458-0x030014FF (gSaXData, gNonGameplayRam), 0x03004D00-0x03004D1B,
 * 0x03004D90-0x03004DDB (gSaXPalette, the window and blend registers' copies, the elevator's direction) and
 * 0x03004DE8-0x03004DFF (the music track, gHatchData: the hatch test is gated), and all of 0x03005300-0x030053FF
 * (gClipdataCodePointer, which the clipdata gate makes unread, the animated graphics, the tanks' animations, the
 * scroll data, the haze). Those pieces (N_FULL) are exchanged only on a swap of her first update of a boot, which runs
 * SamusInit and so may touch anything (CTL[1] bit 0 at the swap in; CTL+0xF4 bit 1 remembers it for the swap out),
 * under the test switches that bring back older swaps (CTL+0xBB bits 5 and 7), and always under SM_MUT_SWAP_FULL (the
 * samus-lag check's breakage); otherwise Aria's bytes stay where they are and her
 * copies in her buffer keep the values her first update left. About 1.1 KiB fewer bytes moved each way a frame. */
#define N_PAT          0x01              /* Aria's sprite buffers there: the pattern (above) */
#define N_SPR          0x02              /* Fusion's gSpriteData: not exchanged while the sprite-test gate is on */
#define N_OAM          0x04              /* gOamData: not loaded; only the entries she drew saved */
#define N_WAIT         0x08              /* 0x03004810, the CTL+0x41 bit1 test */
#define N_FULL         0x10              /* exchanged only on a full-window swap (R2 lane F, above) */
static const u16 narrow[][3] = {
    {0x0000, 0x0058, 0}, {0x0058, 0x0140, N_PAT}, {0x0140, 0x0680, N_PAT | N_SPR},
    {0x0680, 0x07F8, N_PAT | N_FULL}, {0x07F8, 0x08D8, N_PAT}, {0x08D8, 0x0954, N_PAT | N_FULL},
    {0x0954, 0x0BE8, N_PAT}, {0x0BE8, 0x0C00, N_PAT | N_FULL},
#ifdef SM_MUT_SWAP_DROP_SAMUSDATA
    /* the samus-swap-same check's breakage: a piece her update needs from one update to the next (gSamusData,
     * 0x03001244-0x0300126F: her pose, place and speeds) left to the first update only, as a wrong narrowing would
     * leave it. (gSamusPhysics, tried first, is written whole before it is read in every update: dropping it changed
     * nothing, measured.) */
    {0x0DE8, 0x11E8, N_PAT | N_OAM}, {0x11E8, 0x1244, N_PAT}, {0x1244, 0x1270, N_PAT | N_FULL},
    {0x1270, 0x1458, N_PAT}, {0x1458, 0x1500, N_FULL}, {0x4810, 0x4814, N_WAIT},
#else
    {0x0DE8, 0x11E8, N_PAT | N_OAM}, {0x11E8, 0x1458, N_PAT}, {0x1458, 0x1500, N_FULL}, {0x4810, 0x4814, N_WAIT},
#endif
    {0x4D00, 0x4D1C, N_FULL}, {0x4D1C, 0x4D90, 0}, {0x4D90, 0x4DDC, N_FULL}, {0x4DDC, 0x4DE8, 0},
    {0x4DE8, 0x4E00, N_FULL}, {0x5300, 0x5400, N_FULL},
};
#define SPRITE_LIST    ((volatile u32 *)0x03000058u)
#define SHADOW_OAM     ((volatile u32 *)0x03000C58u)

static int sprites_cleared(void)
{
    static const u16 list_k[] = {0, 1, 120, 247}, oam_k[] = {50, 51, 160, 255};
    u32 i, k;
    for (i = 0; i < 4; i++) {
        k = list_k[i];
        if (SPRITE_LIST[k * 3] || SPRITE_LIST[k * 3 + 1] || SPRITE_LIST[k * 3 + 2] != (0xFFFFu | (k << 16)))
            return 0;
        k = oam_k[i];
        if (SHADOW_OAM[k * 2] != 0x01E00000u || SHADOW_OAM[k * 2 + 1])
            return 0;
    }
    return 1;
}

static void sprites_clear(void)
{
    volatile u32 zero = 0;                             /* volatile: stored before the DMA reads it */
    u32 k, v, *p;
    u16 *q;
    /* Zeros by DMA from a word on the stack (IWRAM: a fixed source read costs one cycle), then the words that are not
     * zero: +8 of list entries 0-247 (0xFFFF and the index) and attr1 of shadow entries 50-255 (0x1E0). Unrolled:
     * this runs from the ROM, where a loop's own instructions cost more than its stores (measured: 11 scanlines as a
     * plain loop). */
    REG_DMA3SAD = (u32)&zero;
    REG_DMA3DAD = 0x03000058u;
    REG_DMA3CNT = 0x85000000u | ((0xC00 - 0x58) / 4);
    REG_DMA3SAD = (u32)&zero;
    REG_DMA3DAD = 0x03000DE8u;
    REG_DMA3CNT = 0x85000000u | ((0x1458 - 0xDE8) / 4);
    v = 0xFFFFu;
    for (p = (u32 *)0x03000060u, k = 0; k < 248; k += 8, p += 24) {
        p[0] = v;
        v += 0x10000u;
        p[3] = v;
        v += 0x10000u;
        p[6] = v;
        v += 0x10000u;
        p[9] = v;
        v += 0x10000u;
        p[12] = v;
        v += 0x10000u;
        p[15] = v;
        v += 0x10000u;
        p[18] = v;
        v += 0x10000u;
        p[21] = v;
        v += 0x10000u;
    }
    for (q = (u16 *)(0x03000C58u + 50 * 8 + 2), k = 0; k < 25; k++, q += 32) {
        q[0] = 0x01E0;
        q[4] = 0x01E0;
        q[8] = 0x01E0;
        q[12] = 0x01E0;
        q[16] = 0x01E0;
        q[20] = 0x01E0;
        q[24] = 0x01E0;
        q[28] = 0x01E0;
    }
    for (k = 0; k < 6; k++, q += 4)                    /* entries 250-255 */
        q[0] = 0x01E0;
}

/* m5 48 (the slowdown pass, m5-samus-speed.md 10): the same refill run from IWRAM as ARM code when the image is in
 * place (iwram.h): the loops plainly (from IWRAM a loop costs less than its stores), and in her OAM range only the m
 * entries she drew this update. That range is not loaded at the swap in and nothing but her draws writes it (Fusion's
 * gNextOamSlot counts them: the swap saves exactly those), so the rest of it still holds the pattern. The samus-speed
 * check's pattern compare (CTL+0xF5 bit 0) checks every swap against the whole pattern. */
IW_BODY void pattern_body(u32 m)
{
    volatile u32 zero = 0;
    u32 k, v, *p;
    u16 *q;
    iw_fill0((u32)&zero, 0x03000058u, 0xC00 - 0x58);
    if (m)
        iw_fill0((u32)&zero, 0x03000DE8u, m * 8);
    iw_fill0((u32)&zero, 0x030011E8u, 0x1458 - 0x11E8);
    for (p = (u32 *)0x03000060u, v = 0xFFFFu, k = 0; k < 248; k++, p += 3, v += 0x10000u)
        *p = v;
    for (q = (u16 *)(0x03000C58u + 50 * 8 + 2), k = 0; k < m; k++, q += 4)
        *q = 0x01E0;
    for (q = (u16 *)(0x03000C58u + 178 * 8 + 2), k = 178; k < 256; k++, q += 4)
        *q = 0x01E0;
}
IW_FN void pattern_iw(u32 m) { pattern_body(m); }

static void swap(int in)
{
    u32 i, a, n, f, fast, full, m = 128, skip_sprites = !(CTL[0xBB] & 0x20) && !(CTL[0xBB] & 0x80);
    if (in) {
        /* her first update of a boot: SamusInit (R2 lane F, above); or test switch CTL+0xBB bit 5 (Fusion's sprite
         * code let run, which reads its sprite pieces) or bit 7 (always copy, as before m5) */
        full = (CTL[1] & 1) || (CTL[0xBB] & 0xA0);
#ifdef SM_MUT_SWAP_FULL
        full = 1;
#endif
        CTL[0xF4] = (u8)((!(CTL[0xBB] & 0x80) && sprites_cleared()) | (full << 1));
    }
    fast = CTL[0xF4] & 1;
    full = CTL[0xF4] & 2;
    if (in && !fast && !(CTL[0xBB] & 0x80))
        CTL32(0xF8)++;
    for (i = 0; i < sizeof narrow / sizeof narrow[0]; i++) {
        f = narrow[i][2];
        if ((f & N_FULL) && !full)
            continue;
        if ((f & N_WAIT) && (CTL[0x41] & 2))
            continue;                                  /* test switch: leave 0x03004810 out (the old defect) */
        a = narrow[i][0];
        n = narrow[i][1] - a;
        if (in) {
            if (!(fast && (f & N_PAT)))
                dma32(IWRAM_WIN + a, ARIA_SAVE + a, n);
            if (!((f & N_SPR) && skip_sprites) && !((f & N_OAM) && !(CTL[0xBB] & 0x80)))
                dma32(SAMUS_BUF + a, IWRAM_WIN + a, n);
        } else {
            if ((f & N_OAM) && !(CTL[0xBB] & 0x80)) {
                m = F8(gNextOamSlot);
                if (m > 128)
                    m = 128;
                n = m * 8;
            }
            if (!((f & N_SPR) && skip_sprites) && n)
                dma32(IWRAM_WIN + a, SAMUS_BUF + a, n);
            if (!(fast && (f & N_PAT)))
                dma32(ARIA_SAVE + a, IWRAM_WIN + a, narrow[i][1] - a);
        }
    }
    if (!in && fast) {
        if (sm_iw_ok() && !(CTL[0x6C] & 2)) {          /* CTL+0x6C bit1 (test): the cartridge's whole refill */
#ifdef SM_MUT_PATTERN_NO_OAM                           /* the samus-speed check's breakage: her entries left behind */
            m = 0;
#endif
            ((void (*)(u32))IW_PICK(1, pattern_iw, pattern_iw))(m);
        }
        else
            sprites_clear();
        if (CTL[0xF5] & 1) {
            /* Test switch CTL+0xF5 bit 0 (the samus-speed check): compare both ranges with the whole pattern as
             * sub_0803DB6C leaves it; CTL+0xF6 u16 counts the halfwords that differ, +0xFC u32 the swaps compared. */
            volatile u16 *sl = (volatile u16 *)0x03000058u, *so = (volatile u16 *)0x03000C58u;
            u32 k, j, bad = 0;
            for (k = 0; k < 256; k++) {
                for (j = 0; j < 6; j++)
                    if (0x58 + k * 12 + j * 2 < 0xC00 && sl[k * 6 + j] != (j == 4 ? 0xFFFF : j == 5 ? k : 0))
                        bad++;
                for (j = 0; k >= 50 && j < 4; j++)
                    if (so[k * 4 + j] != (j == 1 ? 0x1E0 : 0))
                        bad++;
            }
            CTL16(0xF6) += (u16)bad;
            CTL32(0xFC)++;
        }
    }
}

static void create0(u8 *e)
{
    if (SELECT_SOMA) {
        sm_create_orig[0](e);
        return;
    }
    *(entity_fn *)e = (entity_fn)sm_update;   /* EntityCreateInRange gave slot 0 Soma's update; hers replaces it */
    hero_create(e);
    /* m3: the Aria unit's exit and statue paths call her through this word (src/aria/crossing.c). */
    sm_visitor_hook[1] = (u32)sm_visitor_event;
    sm_visitor_hook[0] = VISITOR_MAGIC;
}

static void create1(u8 *e)
{
    sm_create_orig[1](e);
}

static void hero_create(u8 *e)
{
    entity_fn upd = *(entity_fn *)e;
    sm_create_orig[0](e);   /* Soma's defaults (entry 0 may be the Aria unit's arrival wrapper) */
    *(entity_fn *)e = upd;
    E32(e, 0x48) = 0;
    E32(e, 0x4C) = 0;
    CTL32(0x28)++;
    CTL[0] = 1;
    CTL[1] |= 1;
    CTL[0x40] = 1 | 2 | 4;                             /* projectiles on; load their graphics once; m3: hits on */
    CTL[0x4C] = 0;                                     /* Aria's OBJ slots: hand Soma's back again (obj_slots) */
    CTL[0x4D] = 0;
    CTL[0xB4] = 2;                                     /* her priority until Soma's entries are seen */
}

/* ---- m3: her record (port-hero-records.md: 0x10-byte header, hero id 1, version 1, payload 0x20 with CRC-16 CCITT;
 * payload = gEquipment 0x10, the three bytes at 0x0300003B, weaponHighlighted, the ability count, zeros). Her Fusion
 * RAM is either in IWRAM (inside the swap: in = 1) or in her swap buffer (outside it: in = 0). ---- */
#define HER(a, in)     ((volatile u8 *)((in) ? (u32)(a) : SB(a)))
#define F_EQUIPMENT    0x03001310u
#define F_PERMANENT    0x0300003Bu
#define F_WEAPON_HL    0x0300124Cu
#define F_ABILITY      0x0300001Bu

static unsigned crc16(volatile const u8 *p, unsigned n)
{
    unsigned c = 0xFFFF, i, b;
    for (i = 0; i < n; i++) {
        c ^= (unsigned)p[i] << 8;
        for (b = 0; b < 8; b++)
            c = (c & 0x8000) ? ((c << 1) ^ 0x1021) & 0xFFFF : (c << 1) & 0xFFFF;
    }
    return c;
}

static unsigned rec_check(volatile const u8 *r)
{
    if (r[0] != REC_HERO_SAMUS || r[1] != 1 || (r[2] | (unsigned)r[3] << 8) != REC_PAYLOAD)
        return 1;
    return (r[4] | (unsigned)r[5] << 8) != crc16(r + REC_HDR, REC_PAYLOAD);
}

static void her_to_record(volatile u8 *r, int in)
{
    volatile u8 *p = r + REC_HDR;
    unsigned i, c;
    for (i = 0; i < 0x10; i++)
        p[i] = HER(F_EQUIPMENT, in)[i];
    for (i = 0; i < 3; i++)
        p[0x10 + i] = HER(F_PERMANENT, in)[i];
    p[0x13] = *HER(F_WEAPON_HL, in);
    p[0x14] = *HER(F_ABILITY, in);
    for (i = 0x15; i < REC_PAYLOAD; i++)
        p[i] = 0;
    c = crc16(p, REC_PAYLOAD);
    r[0] = REC_HERO_SAMUS; r[1] = 1; r[2] = REC_PAYLOAD; r[3] = 0;
    r[4] = (u8)c; r[5] = (u8)(c >> 8); r[6] = REC_WRITER_ARIA;
    for (i = 7; i < REC_HDR; i++)
        r[i] = 0;
}

/* Inside the swap, after SamusInit. Security level (+0x0D) and downloaded maps (+0x0E) belong to Fusion's world and
 * are left as SamusInit made them, as fusion_samus_from_record does. */
static void her_from_record(volatile const u8 *r)
{
    volatile const u8 *p = r + REC_HDR;
    unsigned i;
    for (i = 0; i < 0x0D; i++)
        HER(F_EQUIPMENT, 1)[i] = p[i];
    HER(F_EQUIPMENT, 1)[0x0F] = (u8)((p[0] | (unsigned)p[1] << 8) < 30);
#ifndef SM_MUT_NO_OWNED          /* the heroes checks' breakage: what she owns (MARS) not taken from the record */
    for (i = 0; i < 3; i++)
        HER(F_PERMANENT, 1)[i] = p[0x10 + i];
#endif
    *HER(F_WEAPON_HL, 1) = p[0x13];
    *HER(F_ABILITY, 1) = p[0x14];
}

/* A first visit: Fusion's new game as this unit defines it: 99 of 99 energy and nothing else (no missiles, power
 * bombs, beams, weapons or suits). SamusInit's own empty equipment holds 10 of 10 missiles (measured), which is not
 * what a Fusion new game starts with (ASSUMED from the game: missiles come from the first download). */
static void her_fresh(void)
{
    unsigned i;
    for (i = 0; i < 0x0D; i++)
        *(volatile u8 *)(F_EQUIPMENT + i) = 0;
    *(volatile u16 *)(F_EQUIPMENT + 0) = FRESH_ENERGY;
    *(volatile u16 *)(F_EQUIPMENT + 2) = FRESH_ENERGY;
    *(volatile u8 *)(F_EQUIPMENT + 0x0F) = 0;
}

static void host_save(void)
{
    if (!VIS8(3)) {
        dma32(ARIA_PLAYER_BLOCK, VIS_HOST_BLOCK, ARIA_PLAYER_SIZE);
        VIS8(3) = 1;
    }
}

/* Called by the Aria unit (src/aria/crossing.c) through aria_visitor_hook while she is the hero:
 *   VEV_HOST (1): an Aria slot write follows (an exit's live copy, a statue's commit): Soma's player block goes back
 *     to what it was when she arrived, so the slot holds him exactly as he was left (H2). The next update does not
 *     count the HP word's change as a hit.
 *   VEV_RECORD (2): her record to the kernel (kernel_hero_write), at an exit after the live slot write and at a
 *     statue before kernel_save_commit_begin. Returns kernel_hero_write's result (1), or 2 when she is not in play. */
#define VEV_HOST       1u
#define VEV_RECORD     2u
#define VEV_STATUE     3u                /* m4: a statue save is about to be made (before VEV_RECORD): she is healed */
unsigned sm_visitor_event(unsigned ev)
{
    if (VIS8(1) != 0 || !VIS8(4))
        return 2;
    if (ev == VEV_HOST) {
        if (VIS8(3)) {
            /* m4: only what stands for HER goes back to Soma's own values (his HP, MP and their maxima, his
             * ailments); what she collected stays in his block (life.c). m3 put the whole block back. */
            sm_life_host();
            VIS32(0xC)++;
            VIS8(5) = 1;
        }
        return 1;
    }
    if (ev == VEV_STATUE) {                            /* m4: a statue heals whoever saves */
        sm_life_statue();
        return 1;
    }
    if (ev == VEV_RECORD) {
        unsigned r;
        sm_life_settle();                              /* m4: the words' last changes are hers */
        her_to_record((volatile u8 *)VIS_RECORD, 0);
        r = kernel_hero_write(KERNEL_ENGINE_ARIA, KERNEL_HERO_SAMUS, (const void *)VIS_RECORD);
        VIS32(8)++;
        VIS32(0x24) = r | 0x100;
        return r;
    }
    return 0;
}

/* Per-segment cost (CTL+0x60.. u8 last scanlines, CTL+0x98.. u8 max), segments: 0 swap in, 1 physics, 2 collision,
 * 3 SamusCallUpdateGraphics, 7 ProjectileUpdate + draw-false, 8 SamusDraw + draw-true, 4 swap out,
 * 5 Aria's camera, streaming, animation, hurtbox, 6 hit pass. */
#define seg_v CTL16(0x5C)
static void seg(int i)
{
    u16 v = REG_VCOUNT, p = seg_v, d = (u16)(v >= p ? v - p : v + 228 - p);
    CTL[0x60 + i] = (u8)d;
    if (d > CTL[0x98 + i])
        CTL[0x98 + i] = (u8)d;
    seg_v = v;
}


void sm_update(u8 *e)
{
    u16 ime, v0, v1, cost, keys, newk;
    s32 rx, ry, nx, ny, sx, sy, ox, oy;
    unsigned life_hit, life_dying;                     /* m4 */
    u8 spark;                                          /* m7: the shinespark store before Fusion's step */

    if (CTL[0] != 1)
        return;
    /* Only in play (Aria's menu/state byte 0x02000064 == 1): not during the arrival's room load. */
    if (*(volatile u8 *)0x02000064u != 1) {
        CTL32(0x2C)++;
#ifndef SM_MUT_STALE_HURTBOX    /* the samus-door-hit check's deliberate breakage: the box left where it was */
        /* m5 (the lead's play report of 2026-11-12: hurt and knocked back on entering a room, "even though there's no
         * enemy there"). Aria's enemies run on through a room change (state 3) and test the player's hurtbox; Soma's
         * own update keeps it on his slot then (measured at 00-06 into 00-09: his box moves with his slot on the
         * first frame in the new room), but this update returned here and left hers on the screen place she had in
         * the old room, where something of the new room could stand (00-09: 9 HP off her on that frame, Fusion's
         * knockback the next, back through the door). Aria's own routine puts the box on slot 0 as it is now; it
         * reads slot 0 and writes only the box. Not before her first frame in play of this boot. */
        if (!(CTL[1] & 1))
            her_hurtbox();
#endif
        return;
    }
#ifndef SM_MUT_ENDING_FALLS
    /* R2 lane GA (docs/design/m14-goal-castle.md; the lead, 2026-11-16: "Game crashes after beating Chaos"; Chaos is
     * now the seed's end). After Chaos, Aria's ending takes the hero to 11-40 (the castle falling, then the white sky)
     * and floats him there: slot 0's state 0x11, which Soma's own update answers by floating him (measured: his slot's
     * y swinging 75-85 while the scene holds him, then the scene's room change to 11-23, Mina's shrine and the staff
     * roll). Her update has no such state: Fusion's gravity took her down through the sky's bottom edge, Aria began a
     * door transition there into no room and the screen stayed black for good (measured: tools/spikes/goal-castle/
     * chaos.py). So while slot 0 is in that state in 11-40 her frame is not run: she hangs where the scene put her,
     * her last figure drawn (as under HOLD_WAITS above), until the scene moves the hero on. SM_MUT_ENDING_FALLS is the
     * goal-ending check's breakage. No RAM. Its cost: samus-speed-mars-demo's running-and-firing update went from 84.04
     * scanlines to 84.06 (unrounded; at most 84 wanted, judged at one decimal), the same with the test after the keys;
     * cell_cache_clear's four stores pay for it (83.985 with both; measured 2026-11-22). The test cannot wait for the
     * keys: the scene does not hold them (gated on no keys she fell in the goal-ending check). */
    if (*(volatile u8 *)(0x020004E4u + 0x0A) == 0x11 && *(volatile u16 *)0x0200009Eu == (11u | 40u << 8))
        return;
#endif
    v0 = REG_VCOUNT;
    seg_v = v0;
    cell_cache_clear();                                /* m5: a fresh cache of Aria's cells for this update */
    aria_cell_sweep();                                 /* m5 48: test only (AC_SWITCH bit 1) */
    sp_update_begin();                                 /* m5 (speed.c) */
    keys = ARIA_HELD;
    newk = ARIA_NEW;
    if (CTL[1] & 0x10) {
        keys = CTL16(0x18);
        newk = keys & ~CTL16(0x1A);
        CTL16(0x1A) = keys;
    }
#ifndef SM_MUT_BOOST_ENDS_IN_HOLD
    /* The lead, 2026-11-18: "Can you make it so Shinespark charge and speed booster persist when going through area
     * transition doors?". The wooden door beside each of the castle's transition rooms holds the hero while it opens
     * and closes, and Aria gives the hero no keys while it holds him (SetPlayerInput, above). Measured at 00-05's
     * door (tools/spikes/samus-mode, a scratch walker; MARS demo): going in, the 188 frames of its opening run no
     * update of hers, so her run waited there, but the 40 frames of its closing do, with no keys: Fusion skidded her
     * (SPOSE_SKIDDING) and the Speed Booster run was gone; going out, the hold begins as she reaches the door, and her
     * run was gone in a frame. A stored shinespark already waits under any hold (SPARK_HELD, above). So while Aria
     * holds her with no keys and Fusion has her speed-boosting (gSamusData.speedboostingCounter, +6, held at 1
     * through a shinespark too) or in a shinespark's poses (0x23-0x25), her frame is not run, as on the door's own
     * opening frames: her run, its speed and its counters wait as they are and go on when Aria gives her keys again
     * (its walk through the door, or the player's); her last figure is drawn meanwhile (sm_aria_draw). Any hold, not
     * only a door's: a cutscene that stops her mid-run lets her run on after it. LATE+0x0E u16 frames waited.
     * SM_MUT_BOOST_ENDS_IN_HOLD (the samus-door-boost check's breakage): her frame runs with no keys, as before. */
    if (!keys && SPARK_HELD && !(CTL[1] & 1)) {
        u8 hp = *(volatile u8 *)SB(gSamusData + 1);
        if (*(volatile u8 *)SB(gSamusData + 6) || (hp >= 0x23 && hp <= 0x25)) {
            HOLD_WAITS++;
            return;
        }
    }
#endif
    /* CTL+0xBB bit2 (test, off by default): at HP 0 slot 0 is handed to Soma's own update (vanilla 0x0801B0D8, the
     * update a plain image has in slot 0), which runs Aria's death (state 0x10), game over and the kernel's restore.
     * Measured (verifier, 2026-11-11): without it she stands at HP 0 and play goes on; with it Aria's game over
     * follows and the restore brings her back with full HP, but the death drawn is Soma's (his death frames, blood).
     * CTL+0xC0 u32 counts the hand-overs. */
    /* m3: her death. Her energy reached 0 (an enemy hit, below): Soma's HP word goes to 0 and slot 0 to Soma's own
     * update, which runs Aria's death, game over and the kernel's restore (src/aria aria_mode_guard). */
    /* m4 (life.c, docs/design/m4-samus-life.md): her figures are Aria's HP and MP words one for one; what Aria did to
     * them since the last frame is taken here (a hit, a potion, a heart). At 0 energy, however it got there, her own
     * death runs: Fusion's dying pose inside her update, then Aria's own death state and the kernel's restore. Slot 0
     * is never handed to Soma's update (m3 did that, and drew his death). */
    life_hit = sm_life_sync();
    life_dying = sm_life_dying(e);
    if (life_dying == 2)
        return;
    if (life_dying) {
        keys = 0;
        newk = 0;
    }
    /* m5 37 (the lead, 2026-11-15: "I also want to get petrification working as well"): Aria keeps the player's
     * status ailments in a word of its own (0x02013270; bit 2 is stone, set by a hit whose attack word carries
     * it -- the Medusa Head's gaze -- in DamagePlayer at vanilla 0x080218FE, with the counter at 0x02013276
     * from the table at 0x080E1338). Its own hero reads that bit at the top of his update and goes into his
     * stone state (0x0801B414, state 0x0F, handler sub_08019BB0), where nothing he presses moves him; the
     * status step (sub_08021994, called at the end of his update) takes the buttons she presses off that
     * counter and ends it. Both of those are his update, which does not run for her, and life.c put the
     * ailments back to Soma's on every hit, so a gaze did nothing at all to her.
     * Now the ailments stand (life.c), the step is called below as his update calls it, and while the bit is
     * set she can act no more than he can: she is given no keys. Aria's own double damage while stone
     * (DamagePlayer, 0x0802172A) comes with it. SM_MUT_NO_STONE leaves her as she was. */
#ifndef SM_MUT_NO_STONE
    if (ARIA_STATUS & 4) {
        keys = 0;
        newk = 0;
        STONE_FRAMES++;
    }
#endif
    if ((CTL[0xBB] & 4) && ARIA_HP == 0) {
        *(entity_fn *)e = sm_soma_update;
        CTL32(0xC0)++;
        return;
    }
    rx = sm_room_x(e);
    ry = sm_room_y(e);

    if (CTL[1] & 1) {
        /* m3: Soma's block as she found it (once per boot: the arrival's slot load and mode 4's room load are done
         * by now), and her state carried over a second create of the same boot (her buffer is cleared below). */
        host_save();
        if (VIS8(4)) {
            her_to_record((volatile u8 *)VIS_RECORD, 0);
            VIS8(2) = 1;
        }
        /* Her buffers are cleared here, in play, not at create: the arrival's room load uses this EWRAM as scratch
         * (measured: her buffer held 0xFFFF words after the create of a cold-boot arrival). */
        dma32_fill0(SAMUS_BUF, 0x5630);
        dma32_fill0(ZERO_CLIP, 0x2200);
    }
#if defined(SM_PICKUPS) && AOF_ONE_POOL
    {
        extern void sm_pk_drain(void);   /* m14 (pickups.c): what Soma took of hers, hers now (once a boot, once
                                          * she is built: the frame after her create's) */
        sm_pk_drain();
    }
#endif
    ime = REG_IME;
    REG_IME = 0;
    swap(1);
    /* m3 (verifier): the Soma unit's hooks in Fusion's Samus code (sSamusUpdateFunctionPointer etc., src/soma) run
     * Soma whenever IWRAM 0x03006000 is non-zero. That byte is outside her swap window, and in Aria it is inside m4a's
     * PCM mixing buffer (gSoundInfo 0x030054F0 + 0x350, right channel, sample 400): any non-zero sample there handed
     * her update to Soma's movement code (measured: byte forced to 0x40, she moved by Soma's physics, garbled, and
     * Soma's state was written over Aria's sound buffer). The byte is held at 0 inside the swap and given back after
     * it (interrupts are off in between, so the mixer cannot write it meanwhile). CTL+0xBB bit4 (test) leaves it. */
    if (!(CTL[0xBB] & 0x10)) {
        VIS8(6) = F8(SOMA_FLAG);
        F8(SOMA_FLAG) = 0;
    }
    if (!(CTL[0x41] & 0x40))                           /* CTL+0x41 bit6 (test): leave the gates open */
        CTL32(0xBC) = SALL_MAGIC;                      /* Fusion's sound gates return at once (hook.s) */
    seg(0);
    if (CTL[1] & 1) {
        CTL[1] &= ~1;
        F32(gBackgroundsData_pClip) = ZERO_CLIP;
        F16(gBackgroundsData_clipW) = 64;
        F16(gBackgroundsData_clipH) = 64;
        F32(gTilemapAndClipPointers + 0) = ZERO_CLIP;
        F32(gTilemapAndClipPointers + 4) = ZERO_TABLE;
        F32(gTilemapAndClipPointers + 8) = ZERO_TABLE;
        F32(gClipdataCodePointer) = (u32)sm_clip;
        F16(gSubGameMode1) = 2;
        F16(gPreventMovementTimer) = 0;
        sm_SamusInit();
        F8(gSamusData + 1) = 0;
        F16(gSamusData + 0x12) = (PLAYER[0x58] & 0x40) ? 0x20 : 0x10;
        /* m3: her state: the record read at the arrival, else Fusion's new game. */
        if (VIS8(2))
            her_from_record((volatile const u8 *)VIS_RECORD);
        else
            her_fresh();
        sw_init();                                     /* m4: the keys that arm her weapons */
        VIS8(4) = 1;
        VIS8(5) = 1;
        CTLS16(0x20) = (s16)(rx + 100);   /* force the resync below */
    }
    if (rx != CTLS16(0x20) || ry != CTLS16(0x22)) {
        /* The engine moved slot 0 (door, room load, or the first frame): Samus goes where slot 0 is. */
        F16(gSamusData + 0x16) = (u16)((rx + X_OFF) * 4);
        /* y: the last sub-pixel of slot 0's pixel row, which is where Fusion keeps a standing Samus (a floor's top
         * - 1 sub-pixel), so that a slot the engine put on a floor is a Samus standing on it. */
        F16(gSamusData + 0x18) = (u16)((ry + Y_OFF) * 4 + 3);
        CTL32(0x10)++;
#ifndef SM_MUT_ARRIVE_IN_FLOOR
        /* The lead, 2026-11-18: "Samus spawns in to the Chaos Phase 2 too low into the floor". Chaos's death
         * (cvaos EnemyChaosUpdate state 3) takes the hero into 11-22 and puts slot 0 at (80, 208), 16 px inside the
         * floor (its top is y 192); Soma's own collision lifts him out at once, to 191, on the floor's top (measured,
         * tools/spikes/samus-mode/bossfight.py), and Fusion's never lifts her out of solid ground, so she stood at 207.
         * So when the engine has put her feet inside solid ground (Fusion's solid flag at her centre) in Chaos's
         * second phase (a slot 0x1B-0x48 holding EnemyChaos2Update: 0x1C in 11-22, measured), they go up to the
         * first pixel row above it within 32 px, where Soma's are. Only there: the emulator checks' room requests
         * also sink her 16 px into a floor, and samus-damage, samus-pickups and samus-speed were measured with her
         * so (a first build that lifted her at every arrival moved all three). LATE+0x0A u16 lifts.
         * m7-sixth-report.md 28. SM_MUT_ARRIVE_IN_FLOOR is the check's breakage. */
        {
            int fx = rx + X_OFF, fy = ry + Y_OFF, k, chaos2 = 0;
            for (k = 0x1B; k <= 0x48 && !chaos2; k++)
                chaos2 = (*(volatile u32 *)(0x020004E4u + k * 0x84) | 1) == ((u32)sm_aria_chaos2_update | 1);
            if (chaos2 && (clip_at(fx, fy) & FCLIP_SOLID_FLAG)) {
                for (k = 1; k <= 32 && (clip_at(fx, fy - k) & FCLIP_SOLID_FLAG); k++)
                    ;
                if (k <= 32) {
                    F16(gSamusData + 0x18) = (u16)((fy - k) * 4 + 3);
                    LIFTS++;
                }
            }
        }
#endif
#ifndef SM_MUT_NO_PROJ_RELOAD
        /* m5 section 22: nothing of Aria's is handed her projectile window now, but Aria does stream the
         * player's own graphics into Soma's slots when a room loads. Nothing touches them within a room, so
         * loading hers again whenever the engine has moved her -- a door, a room load, the first frame -- is
         * both enough and all that is needed: once a room. */
        CTL[0x40] |= 2;
#endif
    }
    ox = (F16(gSamusData + 0x16) >> 2) - X_OFF;
    oy = F16(gSamusData + 0x18) >> 2;
#ifndef SM_MUT_NO_CURSE
    if (ARIA_STATUS & 2) {                             /* m5 42: cursed, no missiles (her arm-missile button, mf */
        u32 arm = F16(0x03001450u);                    /* gButtonAssignments.armMissiles: missiles, their charge and */
        if (keys & arm)                                /* in the ball the power bombs) */
            CURSE_REFUSED++;
        keys &= ~arm;
        newk &= ~arm;
    }
#endif
#ifndef SM_MUT_GEAR_DROP
    /* The lead, 2026-11-16: "Vertical Gears in clock tower can be dropped down through - shouldn't be able to". Her
     * bridge answers a gear's surface (shape_surface) as Fusion's one-way platform, and Fusion drops through one on A
     * with DOWN held (mf SamusSetForcedMovementForJumpingOrDropping: FORCED_MOVEMENT_MID_AIR_DROP when
     * SamusCheckStandingOnDropThroughClipdata); measured on 06-04's gear, she fell through it (y 223 -> 388) where A
     * alone is a jump back onto it. Aria's hero does not drop through a gear. So on a frame A is pressed with DOWN
     * held while a gear's surface is under her feet, Fusion is not told of DOWN: she jumps. SM_MUT_GEAR_DROP is the
     * check's breakage. */
    if ((newk & 1u) && (keys & 0x80u)) {
        int fx = (int)(F16(gSamusData + 0x16) >> 2) - X_OFF, fy = (int)(F16(gSamusData + 0x18) >> 2);
        if (shape_surface(fx, fy + 1) >= 0) {
            keys &= ~0x80u;
            GEAR_NO_DROP++;
        }
    }
#endif
    F16(gButtonInput) = keys;
    F16(gChangedInput) = newk;
    CTL16(0x0C) = keys;
    /* Rung 3, HP-word proxy: her energy is Aria's HP word (0x0201327A), which Aria's enemy hit code lowers against the
     * hurtbox we publish. A drop since the last update gives her Fusion's own hurt pose (knockback, and the
     * invincibility timer Fusion's hurt pose sets). */
    /* m3 (H2, H4): while she plays, Soma's HP word stands for her energy in Soma's units: energy * HIT_K_DEN /
     * HIT_K_NUM, at most his max HP (and at least 1 while she has energy). Aria's DamagePlayer lowers it against the
     * hurtbox we publish; the drop, scaled back (loss = drop * k), comes off her energy, with Fusion's own hurt pose.
     * A hit that takes the word to 0 is a lethal hit in Aria's own terms: DamagePlayer has then entered Aria's death
     * itself, and her energy is 0 (her death, above, next frame). VIS8(5) set: the word was just put back to Soma's
     * own value (statue, arrival), not a hit. Soma's real HP is in VIS_HOST_BLOCK and goes back before every slot
     * write. */
    /* m4: superseded. The words now hold her figures one for one, the hit is scaled inside Aria's DamagePlayer
     * (life.s) and read back by sm_life_sync above, before her swap. Left here: Fusion's own answer to the hit, the
     * hurt pose, which with 0 energy is Fusion's own entry into its death (pose DYING; mf SamusSetHurtPose). */
    if (life_hit || life_dying == 3) {
        sm_SamusSetPose(SPOSE_HURT_REQUEST);
        CTL32(0x38)++;
    }
    scene_check();                                     /* the lead's directive: no story scenes while she plays */
    idle_state();                                      /* m7: a state Aria forced on the hero, ended */
    kinds_scan();                                      /* m7: which repaired objects this room has */
    plats_snapshot();                                  /* m5: what Aria's objects registered as standable */
    crate_snapshot();                                  /* m7: the Study's pushable crate */
    boat_snapshot();                                   /* m7: and 07-25's boat */
    stone_check();                                     /* m5 37: her way out of a petrification, Aria's own rule */
    ailment_step();                                    /* m5 42: poison and curse, Aria's clock, her terms */
    splash_check();                                    /* m5 42: Aria's splash when she goes in or out of water */
    spike_check();                                     /* m5: Aria's spikes under her feet */
    waterfall_check();                                 /* m7: falling water throws her back (Gravity + boost) */
    statue_lock();                                     /* m7 27: Chaos's statues lock her abilities while they cast */
    puzzle_check();                                    /* m7: the Study's back-dash head opens for her */
#ifdef AOF_FUSION_MARS
    sw_mars_damages();                                 /* m5: inside the swap, so MARS's own routines read her own
                                                        * equipment; the hit pass runs after it and needs the figures */
#endif
    if (life_dying) {
        /* Fusion's dying mode runs no projectile code (mf in_game.c SUB_GAME_MODE_DYING): none stays alive. */
        u32 k;
        for (k = 0; k < 16; k++)
            F8(0x03000960u + k * 0x20) = 0;
        F8(gSamusData + 0x09) = 0;
        F8(gSamusData + 0x0C) = 0;
        sw_dying();                                    /* integration: nor a blast, an effect or a charge (weapons.c) */
    } else
        sm_life_hud();                                 /* the HUD's draw shows her missile and power-bomb counts */
    CTL16(0x34) = ARIA_HP;
    /* Aria's invulnerability counter of the player (slot 0 +0x1E, u8), as Soma's update keeps it (cvaos sub_0801B0D8
     * at 0x0801CCC0-0x0801CD00): down by one a frame; when it reaches 0 the six hit-record bytes +0x74..+0x76 and
     * +0x78..+0x7A are cleared; while bit0 of the EWRAM word 0x0200042C is set it is held at 2. Nothing counted it
     * down under her update, so the 1 left by the room's arrival made her untouchable for good (verifier, 2026-11-11:
     * no enemy hit her in 1500 frames among zombies; with this, a zombie hit). CTL+0xBB bit1 (test) leaves it out. */
    if (!(CTL[0xBB] & 2)) {
        u8 inv = e[0x1E];
        if (inv) {
            e[0x1E] = --inv;
            if (!inv) {
                e[0x74] = 0; e[0x75] = 0; e[0x76] = 0;
                e[0x78] = 0; e[0x79] = 0; e[0x7A] = 0;
            }
        }
        if (F32(0x0200042Cu) & 1)
            e[0x1E] = 2;
    }
    seed_guard(e);                                     /* m7 29: a Dryad's seed waits out the hit's hold */
    CTL[0x16] = 1;
    float_depth();                                     /* m5: the water's line for her probes (float_after) */
    spark = SPARK_TIMER;
    sm_SamusUpdatePhysics();
#ifndef SM_MUT_SPARK_RUNS
    /* m7 (the lead, 2026-11-16: "Can we pause the shinespark timer when warping and saving?"). Fusion counts her
     * stored shinespark down in SamusUpdate (mf samus.c: gSamusAnimationInfo.shinesparkTimer, 180 frames from the
     * crouch, one a frame; SOUND_98 when it reads 4 modulo 16). Her update runs on while Aria holds the player
     * (SetPlayerInput: the statue's save, the warp's start, a scene, a ride), so the store ran out there; Fusion
     * stops its own counting in its own scenes. While Aria holds her (SPARK_HELD, at the top of this file), the frame's step is taken
     * back, except from a value 4 modulo 16, which is let go one further so that the sound is not asked again every
     * frame. Aria's other states (the warp map, a room change) run no update of hers, so the store waits there by
     * itself. */
    if (spark && (spark & 15) != 4 && SPARK_HELD && SPARK_TIMER == (u8)(spark - 1))
        SPARK_TIMER = spark;
#endif
    if (F_PHYS_SLOWED == 1)
        UW_SLOWED++;                                   /* m5 47: Fusion's underwater physics ran */
    seg(1);
    CTL[0x16] = 2;
    if (!life_dying) {                                 /* m4: Fusion's dying mode runs no collision (mf in_game.c) */
        float_before();
        /* m5: the gear floor's carry, before Fusion's collision so that its own walls stop her (spike_check) */
        if (GEAR_PUSH)
            F16(gSamusData + 0x16) = (u16)(F16(gSamusData + 0x16) + GEAR_PUSH);
        stair_snap(1);                                 /* m5: her feet on Aria's floor (above) */
        plat_catch();                                  /* m5 34: a platform that rose into her is a crossing */
        sm_SamusUpdateCollisionData();
        stair_snap(0);
        ledge_catch();                                 /* m5 35: Aria's one-way ledges are grabbable too */
        hang_align();                                  /* m5 44: and she hangs where Fusion would hang her */
        float_after();
        frozen_push();                                 /* m7: a frozen enemy's sides and underside, as Fusion's */
    }
    seg(2);
    nx = (F16(gSamusData + 0x16) >> 2) - X_OFF;
    ny = (F16(gSamusData + 0x18) >> 2) - Y_OFF;

    /* Her OAM, built in the same swap against the camera as it is now (before this frame's scroll); sm_aria_draw
     * moves the entries by the scroll that follows (CTL+0x58/+0x5A hold the camera drawn against). One swap a frame
     * instead of two (the second swap cost as much as the first: measured, docs/design/port-samus-all.md). */
    CTL[0x16] = 3;
    F8(gNextOamSlot) = 0;
    CTL16(0x58) = CAM_X;
    CTL16(0x5A) = CAM_Y;
    F16(0x03001228u) = (u16)((CAM_X + X_OFF) * 4);
    F16(0x0300122Au) = (u16)(CAM_Y * 4);
#ifndef SM_MUT_NO_KIT_RELOAD
    /* m5 41 (the lead, 2026-11-15: "Yes" to her shot graphics following a beam picked up in play): Fusion's
     * loaders draw the shot for the beams and missiles she has when they run, and they ran at her arrival, at a
     * room load and at a switch on the pause page -- not when a pickup changes her kit in the middle of a room. So
     * whenever her beam or weapon byte differs from what the tiles were loaded for, they are loaded again. */
    if (F8(0x0300131Au) != PROJ_KIT_BEAMS || F8(0x0300131Bu) != PROJ_KIT_WPNS) {
        if (!(CTL[0x40] & 2))
            PROJ_KIT_RELOADS++;
        CTL[0x40] |= 2;
    }
#endif
    if (CTL[0x40] & 2) {
        CTL[0x40] &= ~2;
        load_proj_gfx();
        PROJ_KIT_BEAMS = F8(0x0300131Au);               /* gEquipment.beamStatus, weaponsStatus */
        PROJ_KIT_WPNS = F8(0x0300131Bu);
    }
    if (life_dying)
        sm_life_gfx_before();                          /* m4: Aria's tiles under Fusion's dying-pose VRAM copies */
    sm_SamusCallUpdateGraphics();
    if (life_dying) {
        sm_life_gfx_after();
        /* m4: the dying pose uses two palette rows (mf SamusUpdateGraphics: gSamusPaletteLength 2 rows). Integration:
         * samus-life showed the second through PROJ_PALBUF (her entries of Fusion row 1 were drawn with PROJ_PAL
         * then); since samus-weapons, Fusion row 1 is Aria row 5, loaded every drawn frame from her own palette's
         * second row (weapons.c sw_palettes, sw_oam), which is that row while she dies. Nothing to do here. */
    }
    seg(3);
    /* Fusion's order (mf src/in_game.c): graphics, ProjectileUpdate, draw-false, SamusDraw, draw-true.
     * Skipped while nothing is asked of it: no projectile alive, none requested (gSamusData.newProjectile, +0x09) and
     * no charge (+0x0C). Measured: ProjectileUpdate + draw-false cost 20 scanlines a frame with no projectile alive.
     * CTL+0x41 bit3 (test) runs them every frame as before. Not covered: the charged-missile particle and power bombs
     * (neither is reachable in this unit: no charge or power bomb equipment is given). */
    if ((CTL[0x40] & 1) && !(CTL[0x41] & 8)) {
        u32 k, alive = F8(gSamusData + 0x09) | F8(gSamusData + 0x0C) | sw_alive();   /* m4: effects, the blast */
        for (k = 0; k < 16 && !alive; k++)
            alive = F8(0x03000960u + k * 0x20) & 1;
        if (!alive)
            CTL[0x40] |= 0x80;
        else
            CTL[0x40] &= ~0x80;
    } else
        CTL[0x40] &= ~0x80;
    if ((CTL[0x40] & 0x81) == 1) {
        CTL[0x16] = 5;
        sw_projectile_update();                        /* m4: Fusion's ProjectileUpdate and particle step */
        if (sw_proj_ran())                             /* verifier: not while only an effect or the blast is left */
            sm_ProjectileDrawAll_False();
        sp_lap(4);                                     /* m5: cost laps (speed.c) */
    }
    seg(7);
    CTL[0x16] = 4;
    sp_start();
    sm_SamusDraw();
    sp_lap(5);
    if ((CTL[0x40] & 0x81) == 1 && sw_proj_ran())
        sm_ProjectileDrawAll_True();
    sp_lap(6);
    seg(8);
    CTL[0x16] = 0;
    CTL32(0xBC) = 0;
    if (!(CTL[0xBB] & 0x10))
        F8(SOMA_FLAG) = VIS8(6);                       /* Aria's sample back (see swap(1) above) */
    swap(0);
    REG_IME = ime;
    { extern void sm_snd_frame(void); sm_snd_frame(); }       /* m4 sound (sound.c): the sounds her code asked for */
    seg(4);

    /* Slot 0 follows her; the camera follows slot 0 as Soma's update would scroll it (samus-dummy). */
    sx = nx - CAM_X;
    sy = ny - CAM_Y;
    E32(e, 0x40) = sx << 16;
    E32(e, 0x44) = sy << 16;
    E32(e, 0x48) = (nx - ox) << 16;
    E32(e, 0x4C) = (ny - oy + Y_OFF) << 16;
    if (S_DIR & 0x20)
        e[0x58] |= 0x40;
    else
        e[0x58] &= ~0x40;
    if (!life_dying) {                                 /* m4: no scrolling while she dies (Fusion: gDisableScrolling) */
#ifdef SM_MUT_CAMERA_DIRECT                            /* the samus-legion check's breakage: the scroll of before */
    sm_bg_scroll(1, (sx - 120) << 16, (sy - 112) << 16);
    sm_entities_scroll(1);
    sm_room_stream();
#else
    /* The lead's sixth play report (2026-11-16): "Legion ... still refuses to spawn". Aria's hero scrolls the room
     * through cvaos sub_0800ED24(0, dx, dy) (read: the hero's own follow, code_0800F1FC.c), which scrolls, moves the
     * entities and streams the room only while the camera lock byte (gEwramData + 0x427) is not above its priority 0;
     * the offsets are the hero's own (gEwramData + 0x13214, + 0x13216). Legion's intro takes the camera with a higher
     * lock and pans up the room before Legion moves; she scrolled it straight back every frame (measured: Soma's camera
     * y 304 -> 203 in the intro, hers stayed at 303, and Legion never began). Her scroll now asks the same gate. */
    sm_aria_camera_follow(0, (sx - *(volatile s16 *)0x02013214u) << 16, (sy - *(volatile s16 *)0x02013216u) << 16);
#endif
    }
    /* Soma's animation step uploads his frame's tiles into slot F (tiles 0x390..), which is half of her tile window:
     * measured, her strips 0-1 differed from their source on frames where his animation advanced. It runs only with
     * CTL+0x41 bit4 (test). */
    if (CTL[0x41] & 0x10)
        sm_animate(e);
    her_hurtbox();
    /* Soma's entries are emitted by Aria's sprite pass and replaced by hers in sm_aria_draw (his place in OAM and
     * his priority); CTL+0x41 bit5 (test) hides them as before. */
    if (CTL[0x41] & 0x20)
        e[0x58] |= 0x20;
    else
        e[0x58] &= ~0x20;
    CTLS16(0x20) = (s16)sm_room_x(e);
    CTLS16(0x22) = (s16)sm_room_y(e);
    seg(5);

    if ((CTL[0x40] & 4) && !life_dying) {              /* integration: the dead hurt nothing */
        if (CTL[0x40] & 0x40)
            hit_aria_enemies();                        /* CTL+0x40 bit6 (test): the hit step as before m4 */
        else
            sw_hit_pass(e);                            /* m4: per weapon (weapons.c) */
        {
            extern void sm_breakables(void);
#ifndef SM_PROBE_NO_BREAKABLES                         /* speed probe only (tools/spikes/samus-speed/probe.py) */
            sm_breakables();                           /* m5: her weapons break Aria's candles and its breakable
                                                        * walls (candles.c; m5-samus-castle.md 4, m5-samus-walls.md) */
#endif
        }
    }
    seg(6);
    CTL[0x15]++;
    CTL32(0xC4) = F32(0x02000088u);                    /* the room this frame's list was built in (sm_aria_draw) */

    v1 = REG_VCOUNT;
    cost = (u16)(v1 >= v0 ? v1 - v0 : v1 + 228 - v0);
    CTL16(0x08) = cost;
    sp_update_end();                                   /* m5 (speed.c) */
    if (cost > CTL16(0x0A))
        CTL16(0x0A) = cost;
    CTL32(0x04)++;
}

/* As samus-proto draw_into_aria: her tiles to her own window, palette to OBJ row 6, OAM in the last entries. */
/* m5 28: her body window. Like the projectile window (m5 25) it is laid out the way Aria lays a slot out --
 * Fusion's four rows of thirty-two go into two slots, the left half of each row into one and the right half
 * into the other, so a tile's neighbour to the right stays +1 and its neighbour below stays +32. The two slots
 * are **claimed** from Aria's allocator, so nothing of Aria's is ever handed them.
 *
 * It used to be 0x380-0x3FF, which is slots 11 and 15. Slot 15 is Soma's own frame slot and safe; slot 11 is
 * Aria's, and every run of eight a boss can take passes through it, so a boss shared sixteen tiles with a body
 * that is copied into its window every frame -- the boss lost. That is the lead's "Death isn't quite right
 * either, some of his graphics are broken" (2026-11-14). */
#ifdef SM_MUT_BODY_IN_POOL
#define DRAW_TILE      0x380u           /* the breakage: back across Aria's slot 11, where a boss takes it */
#define DRAW_MAP(n)    (DRAW_TILE + (n))
#define BODY_SLOT_L    11u
#define BODY_SLOT_R    15u
#else
#define DRAW_TILE      0x210u           /* slot 12 (0x210): Fusion's left-hand sixteen columns */
#define DRAW_TILE_R    0x290u           /* slot 13 (0x290): its right-hand sixteen */
#define DRAW_MAP(n)    ((((n) & 16u) ? DRAW_TILE_R : DRAW_TILE) + (((((n) >> 5) & 3u) << 5) + ((n) & 15u)))
#define BODY_SLOT_L    12u
#define BODY_SLOT_R    13u
#endif
/* m5 (docs/design/m5-samus-castle.md 1): her body's OBJ palette row. It was 6, which Aria draws its common effects
 * with (splashes, LEVEL UP, hit sparks): with her in play they took her suit's colours. Row 1 is Soma's weapon row,
 * which nothing of Aria's draws with while she plays (measured). Row 0 stays his (it marks his entries here and in
 * the checks). SAMUS_BODY_PAL=6: check mutation only (samus-castle, body-row-6). weapons.c PAL_BODY follows it. */
#ifndef SAMUS_BODY_PAL
#define SAMUS_BODY_PAL 1u
#endif
#define DRAW_PAL       SAMUS_BODY_PAL
#define DRAW_PAL_ROW1  5u                /* weapons.c PAL_ROW1: Fusion's OBJ row 1, the rest of her body (m5 37) */
#define GFX            SB(0x0300129Cu)

/* Her tiles are copied every frame (in VBlank, after Aria's own transfers). With CTL+0x41 bit2 (test) they are
 * copied only when the source changes or at a resync; measured: something of Aria's then rewrites her strips 0-1
 * (tiles 0x380-0x3BF, slot F's half included) between copies, so that mode garbles her (port-samus-all.md). CTL+0x78.. holds the last source of each of the six parts;
 * CTL+0xA8.. u16 its length; CTL+0x1C u32 counts parts copied. */
static void gfx_part(int k, u32 ptr_off, u32 len_off, u32 fusion_tile)
{
    u32 src = *(volatile u32 *)(GFX + ptr_off);
    u32 len = *(volatile u16 *)(GFX + len_off);
    if (!src || !len || len > 0x400)
        return;
    if (!CTL[0x17] && CTL32(0x78 + 4 * k) == src)
        return;
    CTL32(0x78 + 4 * k) = src;
    CTL16(0xA8 + 2 * k) = (u16)len;
    CTL32(0x1C)++;
    /* 16-bit DMA, as Fusion's own VBlank copy (mf src/in_game.c DMA3_COPY_16): her graphics in ROM are only halfword
     * aligned (measured: body parts at 0x082B75B6 / 0x082B7636 standing), and a 32-bit DMA rounds the source down to
     * a word, which shifted her upper body by 2 bytes (garbled head and arm; verifier, 2026-11-11). CTL+0x41 bit2 is
     * taken; the old 32-bit copy comes back with CTL+0xBB bit0 (test). */
    {
        /* m5 28: the window is runs of sixteen tiles, so a part that crosses one is copied in pieces. Fusion's
         * six parts start at tiles 0, 32, 20, 52, 64 and 96 -- two of them inside a run -- and none is longer
         * than 0x400 bytes. */
        u32 n = len, t = fusion_tile, off = 0;
        while (n) {
            u32 room = (16u - (t & 15u)) * 32u;
            u32 m = n < room ? n : room;
            if (CTL[0xBB] & 1)
                dma32(src + off, 0x06010000u + DRAW_MAP(t) * 32, m);
            else
                dma16(src + off, 0x06010000u + DRAW_MAP(t) * 32, m);
            off += m;
            n -= m;
            t += m >> 5;
        }
    }
}

/* Aria's OBJ VRAM allocator: a slot table of 17 entries of 8 bytes at 0x02012FF0, bit 0 of each entry's first byte
 * marking the slot in use. cvaos sub_0803D580 takes a run of *consecutive* slot indices, and sub_0803D8B4 gives a
 * slot its tile base from a fixed table, so a slot cannot be renumbered. Bases, measured: 0x000, 0x080, 0x100,
 * 0x180 for slots 0-3, then 0x010, 0x090, 0x110, 0x190, 0x200, 0x280, 0x300, 0x380, 0x210, 0x290, 0x310, 0x390 for
 * 4-15, each slot sixteen tiles wide and four rows tall. Her windows -- the body at 0x380-0x3FF (the weapon cells
 * inside it) and the projectiles at 0x340-0x37F -- are therefore slots 10, 11, 14 and 15.
 *
 * A boss asks for eight consecutive slots and deletes itself when the run is not there (Death: EnemyDeathCreate
 * 0x080BF2E8 -> 0x0806E0D0 -> 0x0803B800 -> 0x0803A1E8 -> 0x0803DAB4 -> 0x0803D580, measured). With Soma's four
 * slots held and slot 11 claimed here, the longest free run was seven, one short, so Death was created and deleted
 * in the same frame and the Clock Tower stayed empty for her (the lead's play, 2026-11-13).
 *
 * While she is the hero Soma's body graphics are loaded but never drawn (his entries are replaced below), so the
 * unit hands Aria those four slots back, once per arrival, and claims her own three instead (15 is Aria's own, for
 * the frame Soma's animation step uploads). The longest free run becomes ten: Death takes slots 0-7, whose tiles
 * are 0x000-0x1FF and hold nothing of hers. Soma's graphics are not loaded again by a later room (measured), and
 * the next hero in Aria arrives through a room load, which allocates his afresh.
 *
 * CTL+0x4C bit0 latches the hand-back (cleared at her create), CTL+0x50 u32 counts it, CTL+0x4D bit k a claim of
 * her slot k. SM_MUT_KEEP_SOMA_GFX (check mutation): keep his four, as before. */
#define OBJ_TAB        0x02012FF0u
#define OBJ_USED(i)    (*(volatile u8 *)(OBJ_TAB + (i) * 8))

static void obj_slots(void)
{
    /* 2026-11-14, after the lead played: handing Soma's four slots back broke Aria's own bookkeeping. Aria keeps a
     * record of what is loaded where, and freeing the slots under that record let the next loads land on top of
     * graphics the record still claimed: the lead met a garbled HUD, damage numbers, candles and enemies. The
     * slots are left to Aria again (SM_MUT_FREE_SOMA_GFX brings the hand-back back for a measurement), and with
     * them held a boss's run of eight does not fit, so Death does not spawn again until her windows move out of
     * Aria's way (m5-samus-castle.md 11.1).
     *
     * Claimed here as before: only slot B, her body's. Claiming 10 and 14 as well took two more slots out of
     * Aria's pool, which is how a boss goes missing, and the lead's report came with "many enemies" broken. */
    /* 2026-11-14, the third reading of this. Slot 11 is her body's left-hand half, and the unit used to claim it
     * so that nothing of Aria's would stream tiles over it. The claim is what keeps a boss out: Soma's four
     * slots and Aria's own frame slot leave 4 to 14 free, and every run of eight in that range passes through
     * 11, so a claimed 11 means no boss anywhere, for ever. Dropped, because the trade is not close:
     *   - her own sprite is not at risk either way: her six parts are copied into the window every frame, so
     *     anything written over them is gone again within a frame;
     *   - what is at risk is the other sprite showing her pixels in the sixteen tiles it shares, and Death,
     *     measured in room 157 with the claim gone, draws his cloak, skull and scythe as Aria draws them;
     *   - the lead's "graphics overwritten while speedboosting" turned out to be the block at every room change
     *     (section 12.4), which happens to Aria's own hero too, so it is not evidence for this claim.
     * SM_MUT_CLAIM_SLOT brings it back, and samus-bosses-mars-demo uses that as its breakage. */
    /* m5 25 and 28: her projectile slot and her body's two are claimed, and her windows live in them. Aria
     * holds 0-3 for the player, 4 to 6 or so for the room and 15 for Soma's frame, so the slots the unit can
     * actually take are the high ones: 12, 13 and 14, which leaves 6 to 11 free. Death takes six consecutive
     * (measured: Aria's own hero's room 157 goes from slots 0-5 held to 0-11). */
#ifdef SM_MUT_CLAIM_SLOT
    static const u8 hers[4] = {11, (u8)PROJ_SLOT, (u8)BODY_SLOT_L, (u8)BODY_SLOT_R};
#else
    static const u8 hers[4] = {16, (u8)PROJ_SLOT,    /* 16 is Aria's spare: claiming it takes nothing away */
                               (u8)BODY_SLOT_L, (u8)BODY_SLOT_R};
#endif
    u32 i, s;

#ifdef SM_MUT_FREE_SOMA_GFX
    if (!(CTL[0x4C] & 1) && (OBJ_USED(0) & OBJ_USED(1) & OBJ_USED(2) & OBJ_USED(3) & 1)) {
        for (i = 0; i < 4; i++)
            OBJ_USED(i) = (u8)(OBJ_USED(i) & ~1u);
        CTL[0x4C] |= 1;
        CTL32(0x50)++;
    }
#endif
    for (i = 0; i < sizeof hers; i++) {
        s = hers[i];
        if (OBJ_USED(s) == 0) {
            OBJ_USED(s) = 1;
            *(volatile u8 *)(OBJ_TAB + s * 8 + 1) = 1;
            *(volatile u8 *)(OBJ_TAB + s * 8 + 2) = 1;
            CTL[0x4D] |= (u8)(1u << i);
            if (s == PROJ_SLOT)
                CTL[0x40] |= 2;                        /* m5 25: her tiles put back into the slot just taken */
        }
    }
}

/* One of her OAM entries in Aria's terms: moved by the scroll since it was built, tiles mapped (body 0-0x7F ->
 * 0x380+, projectiles 0x80-0xBF -> PROJ_TILE+), her palette rows, the given priority. */

/* Soma's own entries, as Aria's sprite pass emitted them for slot 0 this frame: tiles in slot F (0x390-0x39F and the
 * rows below, i.e. tile >= 0x380 with bit 4 set; slot table 0x02012FF0 entry 15, base 0x390: measured) and not
 * hidden. Their place in OAM and their priority are where Aria puts the player in this room (measured: priority 1 in
 * castle corridor 00-00, 2 in dance hall 03-20, OAM indices 3-4 in both). She takes that place and that priority;
 * Soma's entries are dropped; every other Aria entry keeps its order (attr0-2 move, attr3 = the affine parameters stay
 * put). When no Soma entry is found (off screen) she goes first, at the last priority seen. CTL+0xB4 u8 priority
 * used, +0xB5 u8 index, +0xB6 u8 Soma entries found, +0xB7 u8 Aria entries dropped off the end, +0xB8 u8 cost
 * of this placement in scanlines, +0xB9 its maximum. */
static int soma_entry(u16 a0, u16 a2)
{
    u16 t = a2 & 0x3FF;
    return (a0 & 0x300) != 0x200 && t >= 0x380 && (t & 0x10);
}

/* Aria's unused OAM entries are attr0 0, attr1 0x1E0 (x 480), from the end of its list to 127: measured in castle
 * corridor 00-00. In place: Aria's entries after Soma's move by (n - Soma's count), attr0-1 as one word and attr2;
 * then the shadow goes to OAM by one DMA (attr3 is the shadow's own). Measured: a first version that copied all 128
 * entries through a buffer with volatile accesses cost 44 scanlines in VBlank and halved Aria's frame rate. */
IW_BODY void place_body(const u16 *src, u32 n, s32 dx, s32 dy)
{
    u16 *sh = (u16 *)ARIA_OAM;
    u32 *w = (u32 *)ARIA_OAM, i, end, i0 = 128, ns = 0, prio = CTL[0xB4], drop = 0;
    s32 shift, k;
    /* m5 (m5-samus-speed.md 8): the same walk as before, in three plain loops over words (the first entry of
     * Soma's, how many of his follow, the end of the list): it cost 3 to 4 scanlines over Aria's 45 to 56 entries. */
#define SOMA_W(w0, w1) (((w0) & 0x300) != 0x200 && ((w1) & 0x3FF) >= 0x380 && ((w1) & 0x10))
    for (i = 0; i < 128 && w[i * 2] != 0x01E00000u; i++)
        if (SOMA_W(w[i * 2], w[i * 2 + 1])) {
            i0 = i;
            prio = (w[i * 2 + 1] >> 10) & 3;
            break;
        }
    for (; i < 128 && w[i * 2] != 0x01E00000u && SOMA_W(w[i * 2], w[i * 2 + 1]); i++)
        ns++;
    for (; i < 128 && w[i * 2] != 0x01E00000u; i++)
        ;
#undef SOMA_W
    end = i;
    if (i0 == 128)
        i0 = CTL[0xB5] < end ? CTL[0xB5] : end;
    shift = (s32)n - (s32)ns;
    if (shift > 0) {
        u32 *from = w + (end - 1) * 2, *stop = w + (i0 + ns) * 2;
        k = (s32)end - 1;
        for (; k + shift >= 128 && from >= stop; k--, from -= 2)
            drop++;
        for (; from >= stop; from -= 2) {
            from[shift * 2] = from[0];
            ((u16 *)(from + shift * 2))[2] = ((u16 *)from)[2];   /* attr2; attr3 stays the shadow's own */
        }
    } else if (shift < 0) {
        u32 *from = w + (i0 + ns) * 2, *stop = w + end * 2;
        for (; from < stop; from += 2) {
            from[shift * 2] = from[0];
            ((u16 *)(from + shift * 2))[2] = ((u16 *)from)[2];
        }
        for (k = (s32)end + shift; k < (s32)end; k++)
            w[k * 2] = 0x01E00000u;
    }
    for (i = 0; i < n && i0 + i < 128; i++, src += 3) {   /* m5: sw_oam's entries, in Aria's terms but the place */
        u16 *d = sh + (i0 + i) * 4;
        d[0] = (u16)((src[0] & 0xFF00) | ((src[0] + dy) & 0xFF));
        d[1] = (u16)((src[1] & 0xFE00) | ((src[1] + dx) & 0x1FF));
        d[2] = (u16)((src[2] & 0xF3FF) | (prio << 10));
    }
    iw_dma32(ARIA_OAM, 0x07000000u, 0x400);
    CTL[0xB4] = (u8)prio;
    CTL[0xB5] = (u8)i0;
    CTL[0xB6] = (u8)ns;
    CTL[0xB7] = (u8)drop;
    CTL[0x14] = (u8)n;
}

/* The same, Thumb in the cartridge (the fallback) and ARM in IWRAM (m5-samus-speed.md 9). */
static void place_in_soma_order(const u16 *src, u32 n, s32 dx, s32 dy)
{
    place_body(src, n, dx, dy);
}

IW_FN void place_in_soma_order_iw(const u16 *src, u32 n, s32 dx, s32 dy)
{
    place_body(src, n, dx, dy);
}

/* m5 (docs/design/m5-samus-speed.md 9): her hot drawing loops (sw_oam, the placement) run from IWRAM when the unit's
 * range there (unit.json "iwram") holds them. Aria's start-up clears IWRAM, so after every boot and crossing the range
 * reads all zero: then the image is copied in (from the cartridge, one DMA). Every frame both sentinel words at its
 * ends must read right before anything there is called (the stack grows down onto the tail, a heap would grow up onto
 * the head); a range that is neither right nor all zero is someone else's: it is left alone and the cartridge copies
 * run. CTL+0x6C bit0 (test, the samus-speed check's mutation): the cartridge copies always. CTL+0x6D u8 this frame's
 * choice (1 IWRAM), CTL16(0x6E) frames that found the range neither right nor zero, CTL32(0x70) copies made,
 * CTL32(0x74) frames run from IWRAM. */
__attribute__((section(".iwram_head"), used)) const u32 sm_iw_head = IW_MAGIC;
__attribute__((section(".iwram_tail"), used)) const u32 sm_iw_tail = ~IW_MAGIC;
extern u32 __iwram_start[], __iwram_end[], __iwram_load[];

static u32 iw_right(void)
{
    return *(volatile const u32 *)&sm_iw_head == IW_MAGIC && *(volatile const u32 *)&sm_iw_tail == ~IW_MAGIC;
}

/* m5 48: for her update's passes (weapons.c sw_hit_pass, candles.c sm_breakables): the IWRAM copies may be called
 * when the image is in place, without copying it in or counting anything (the draw hook's sm_iw_ready does that, once
 * a frame, and the samus-speed check counts its choices). */
u32 sm_iw_ok(void)
{
    return !(CTL[0x6C] & 1) && iw_right();
}

u32 sm_iw_ready(void)
{
    volatile u32 *p = (volatile u32 *)__iwram_start, *e = (volatile u32 *)__iwram_end;
    if (CTL[0x6C] & 1)
        return 0;
    if (iw_right())
        return 1;
    if (!*(volatile const u32 *)&sm_iw_head && !*(volatile const u32 *)&sm_iw_tail)
        for (; p < e && !*p; p++)
            ;
    if (p == e) {
        iw_dma32((u32)__iwram_load, (u32)__iwram_start, (u32)__iwram_end - (u32)__iwram_start);
        CTL32(0x70)++;
        return iw_right();
    }
    if (CTL16(0x6E) != 0xFFFF)
        CTL16(0x6E)++;
    return 0;
}

void sm_aria_draw(void)
{
    u32 n, i, len, fast;
    s32 dx, dy;
    u16 buf[48 * 3];                                   /* m5: her entries for this frame (sw_oam), on the stack */
    volatile u16 *shadow, *oam;
    if (CTL[0] != 1)
        return;
    SPARK_HELD = *(volatile u8 *)0x0200001Bu & 0xFC;  /* m7: Aria's hold of the frame that ended (SPARK_HELD) */
    /* m4 (weapons.c): the power bomb's blast gives Aria's blend registers back when her update stops under it.
     * Integration: before life.c's frame, so that her death, which darkens the screen through the same registers,
     * has the last word on them (her death also ends the blast: sw_dying, called from her update). */
    sw_blast_display(*(entity_fn *)PLAYER == (entity_fn)sm_update && CTL[0x15] != 0);
    if (*(entity_fn *)PLAYER == (entity_fn)sm_update)
        sm_life_frame();                               /* m4: her death's screen, the pause screen (life.c) */
    if (*(entity_fn *)PLAYER != (entity_fn)sm_update)
        return;
    {
        extern void sm_hud_counts(void);
        sm_hud_counts();                               /* m5: her missile and power-bomb counts (life.c) */
    }
    if (CTL[0x15] == 0) {
        /* Verifier, stage 4: her update did not run this frame, but Aria's sprite pass may still have emitted Soma's
         * own entries for slot 0, and nothing replaced them: they were drawn from HER tiles in his colours, a garbled
         * figure. Measured on the demo's own route: Aria holds the player during its own events (its flags word
         * 0x0200042C, bits 0x181; slot 0's update is not called) while the wooden door of 00-05 opens, 188 frames
         * right after the crossing, and the figure stood at the door for those three seconds; one more such frame
         * is the first lit frame after every door. Now: while Aria is in play in the room her list was built in, her
         * last list takes their place again, as on a frame of hers (the vanilla game draws its hero standing through
         * the hold); otherwise his entries are not shown. Not while she dies (life.c has the screen then).
         * CTL+0xC4 u32: the room her list was built in. CTL+0xC8 u32: frames drawn this way. CTL+0xBB bit3 (test,
         * the samus-events check's old-hold mutation): his entries are left as they were before this. */
        u16 *sh = (u16 *)ARIA_OAM;
        u32 found = 0, redraw;
        if (*(volatile u8 *)0x0203F600u || !VIS8(4) || (CTL[0xBB] & 8))
            return;
        redraw = *(volatile u8 *)0x02000064u == 1 && CTL32(0x04) && CTL32(0xC4) == F32(0x02000088u);
        for (i = 0; i < 128; i++) {
            if (sh[i * 4] == 0 && sh[i * 4 + 1] == 0x1E0)
                break;
            if (soma_entry(sh[i * 4], sh[i * 4 + 2]) && (sh[i * 4 + 2] >> 12) == 0) {   /* his row, never hers */
                found = 1;
                if (!redraw)
                    *(volatile u16 *)(0x07000000u + i * 8) = 0x0200;
            }
        }
        if (!found || !redraw)
            return;
        CTL32(0xC8)++;
    }
    CTL[0x15] = 0;
    CTL16(0xCE) = REG_VCOUNT;                          /* CTL+0xCC u8: this hook's cost in scanlines, +0xCD its max */
    if (CTL[0x41] & 0x20)
        PLAYER[0x58] |= 0x20;                          /* test (old placement): Soma's entries not emitted */
    obj_slots();
    if (CTL32(0x10) != CTL32(0x90)) {
        CTL32(0x90) = CTL32(0x10);
        CTL[0x17] = 1;                                 /* resync since the last draw: copy every part */
    }
    if (!(CTL[0x41] & 4))
        CTL[0x17] = 1;                                 /* copy every frame unless CTL+0x41 bit2 (test) */
    gfx_part(0, 0x04, 0x08, 0);
    gfx_part(1, 0x0C, 0x10, 32);
    gfx_part(2, 0x14, 0x18, 20);
    gfx_part(3, 0x1C, 0x20, 52);
    /* m4: the arm cannon strips are gSamusGraphicsInfo +0x2C/+0x30 and +0x34/+0x38 (mf struct SamusGraphicsInfo;
     * +0x30/+0x34 and +0x38/+0x3C, as read before, are a length and the next pointer, so the strips were never
     * copied: tiles 64.. and 96.. of her window stayed empty while their sources held graphics, so her arm cannon,
     * the Screw Attack's effect and the pieces of her death were never drawn. Both stage 4 builders found and
     * corrected this (m4-samus-weapons.md 2, m4-samus-life.md); the offsets are the same in both. CTL+0x40 bit5
     * (test, the samus-weapons check's old-cannon mutation): the old fields. */
    if (CTL[0x40] & 0x20) {
        gfx_part(4, 0x30, 0x34, 64);
        gfx_part(5, 0x38, 0x3C, 96);
    } else {
        gfx_part(4, 0x2C, 0x30, 64);
        gfx_part(5, 0x34, 0x38, 96);
    }
    CTL[0x17] = 0;
    len = *(volatile u16 *)SB(0x03004D88u);
    if (len > 32)
        len = 32;
    if (len) {
        dma32(SB(0x03004D28u), 0x020121DCu + DRAW_PAL * 32, len & ~3u);
        dma32(SB(0x03004D28u), 0x05000200u + DRAW_PAL * 32, len & ~3u);
    }
    dma32(PROJ_PALBUF, 0x020121DCu + PROJ_PAL * 32, 32);
    dma32(PROJ_PALBUF, 0x05000200u + PROJ_PAL * 32, 32);
    sw_palettes();                                     /* m4: Fusion rows 1, 3 and 4 */
#ifndef SM_MUT_NO_STONE
    /* m5 37: stone, as the castle draws it. Aria's own hero turns grey while the status word's bit 2 is set;
     * hers are the two rows her body is drawn with (her palette's row 0 in DRAW_PAL and row 1 in weapons.c's PAL_ROW1,
     * m5 25 and 28), greyed in place after they are written, so nothing of her own data is touched and the
     * frame the bit clears she is herself again. Her projectile rows are left alone: she cannot fire while
     * she is stone. */
    if (ARIA_STATUS & 4) {
        u32 row, i;
        for (row = 0; row < 2; row++) {
            u32 r0 = row ? DRAW_PAL_ROW1 : DRAW_PAL;
            for (i = 1; i < 16; i++) {
                u32 c = *(volatile u16 *)(0x020121DCu + r0 * 32 + i * 2);
                u32 g = ((c & 31) + ((c >> 5) & 31) + ((c >> 10) & 31)) / 3;
                u32 v = g | (g << 5) | (g << 10);
                *(volatile u16 *)(0x020121DCu + r0 * 32 + i * 2) = (u16)v;
                *(volatile u16 *)(0x05000200u + r0 * 32 + i * 2) = (u16)v;
            }
        }
    }
#endif
    n = *(volatile u8 *)SB(gNextOamSlot);
    if (n > 64)
        n = 64;
    fast = sm_iw_ready();                              /* m5: the loops below from IWRAM (sm_iw_ready) */
    CTL[0x6D] = (u8)fast;
    if (fast)
        CTL32(0x74)++;
    n = IW_PICK(fast, sw_oam_iw, sw_oam)((volatile u16 *)SB(gOamData), n, buf);   /* m4: the common sheet's cells */
    dx = (s32)CTL16(0x58) - (s32)CAM_X;               /* the scroll since her OAM was built */
    dy = (s32)CTL16(0x5A) - (s32)CAM_Y;
    if (CTL[0x41] & 0x20) {
        /* Test (the old placement): the last n entries, Fusion's own priority bits. */
        (void)0;
        shadow = (volatile u16 *)(ARIA_OAM + (128 - n) * 8);
        oam = (volatile u16 *)(0x07000000u + (128 - n) * 8);
        for (i = 0; i < n; i++) {
            u16 *e = buf + i * 3;
            shadow[i * 4] = oam[i * 4] = (u16)((e[0] & 0xFF00) | ((e[0] + dy) & 0xFF));
            shadow[i * 4 + 1] = oam[i * 4 + 1] = (u16)((e[1] & 0xFE00) | ((e[1] + dx) & 0x1FF));
            shadow[i * 4 + 2] = oam[i * 4 + 2] = e[2];
        }
        CTL[0x14] = (u8)n;
        return;
    }
    {
        u16 v0 = REG_VCOUNT, v1;
        IW_PICK(fast, place_in_soma_order_iw, place_in_soma_order)(buf, n, dx, dy);
        v1 = REG_VCOUNT;
        CTL[0xB8] = (u8)(v1 >= v0 ? v1 - v0 : v1 + 228 - v0);   /* its cost in scanlines (CTL+0xB9 max) */
        if (CTL[0xB8] > CTL[0xB9])
            CTL[0xB9] = CTL[0xB8];
        CTL[0xCC] = (u8)(v1 >= CTL16(0xCE) ? v1 - CTL16(0xCE) : v1 + 228 - CTL16(0xCE));
        if (CTL[0xCC] > CTL[0xCD])
            CTL[0xCD] = CTL[0xCC];
    }
    CTL[0x14] = (u8)n;
}
