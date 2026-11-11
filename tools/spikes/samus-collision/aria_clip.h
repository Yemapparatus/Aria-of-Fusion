/* aria_clip.h - samus-collision spike (architecture AD-14, preparation of SP-12).
 *
 * Answers Metroid Fusion's clipdata queries for Samus from Aria of Sorrow's room collision map.
 * Aria stores one collision byte per 8x8 px cell (vanilla sub_08001A00 / sub_08001800, names from ref/cvaos).
 * Fusion asks in sub-pixels (1/4 px) on a 16 px block grid (ref/mf src/clipdata.c, src/samus.c).
 *
 * This file is our own code (GPL-3.0-or-later). It re-states the behaviour of Aria's collision probes as read in the
 * cvaos decompilation (MIT); it copies no ROM bytes. Constant values for Fusion's interface are from ref/mf (MIT).
 *
 * On the GBA, AriaCellAt() would be a call to Aria's own sub_08001A00 (which also ORs in the 16 px box bitmap that
 * breakable walls stamp). On the host it reads a resolved layer produced by aria_rooms.py.
 */
#ifndef ARIA_CLIP_H
#define ARIA_CLIP_H

#include <stdint.h>

/* ---- Aria side ---- */
typedef struct {
    const uint8_t *cells; /* one resolved byte per 8x8 cell, row-major */
    uint16_t cw, ch;      /* clamp size in cells, as sub_08001A00 clamps (30/26 for one-screen dimensions) */
} AriaLayer;

extern const AriaLayer *gAriaLayer;

/* Collision byte bits (behaviour of sub_08001A00 and the probes that use it) */
#define ARIA_TOP        0x01 /* solid from above: floors; a flat cell with only this bit is a one-way platform */
#define ARIA_BOTTOM     0x02 /* solid from below and from the sides: walls, ceilings; on a slope: ceiling slope */
#define ARIA_FLIP_EFF   0x04 /* slope: mirrored left-right; flat: floor effect, type = bits 4-5 */
#define ARIA_WATER      0x08
#define ARIA_SLOPE_MASK 0xC0 /* 0x40 = 1:1, 0x80 = 1:2, 0xC0 = 1:4; bits 4-5 = segment base (0,2,4,6 px) */
#define ARIA_FULL16     0xFF /* special full 16 px value handled by the probes; does not occur in vanilla rooms */

uint8_t AriaCellAt(int x, int y);               /* room pixels; clamped like sub_08001A00 */
int AriaSlopeOffset(uint8_t b, int x);          /* sub_08001B40: surface offset (px from cell top) at column x */
int AriaFloorSolidPx(int x, int y);             /* pixel is floor-solid (what sub_08001D94 pushes out of) */
int AriaCeilSolidPx(int x, int y);              /* pixel is ceiling-solid (what sub_08001C1C pushes out of) */
int AriaWallSolidPx(int x, int y);              /* pixel blocks sideways movement (sub_080022A8 / sub_080022E8) */
int AriaFloorPush(int x, int y);                /* = sub_08001D94: <= 0, px to move up to leave the floor */
int AriaCeilingPush(int x, int y);              /* = sub_08001C1C: >= 0, px to move down to leave the ceiling */
int AriaInWater(int x, int y);                  /* = sub_08001F3C */

/* ---- Fusion side (sub-pixel coordinates, 4 per px, as Samus's code uses) ---- */
#define FCLIP_AIR                     0
#define FCLIP_SOLID                   1
#define FCLIP_LEFT_STEEP              2
#define FCLIP_RIGHT_STEEP             3
#define FCLIP_LEFT_UPPER_SLIGHT       4
#define FCLIP_LEFT_LOWER_SLIGHT       5
#define FCLIP_RIGHT_LOWER_SLIGHT      6
#define FCLIP_RIGHT_UPPER_SLIGHT      7
#define FCLIP_PASS_THROUGH_BOTTOM     12
#define FCLIP_SOLID_FLAG              (1u << 24)
#define FHAZARD_NONE                  0
#define FHAZARD_WATER                 1
#define FGROUND_NONE                  0
#define FGROUND_WET                   1
#define FSLOPE_NONE                   0
#define FSLOPE_STEEP                  1
#define FSLOPE_SLIGHT                 2
#define FKEY_RIGHT                    (1 << 4)
#define FKEY_LEFT                     (1 << 5)

/* Drop-in for ClipdataProcessForSamus (Fusion 0x08068B1C): type in the low byte, FCLIP_SOLID_FLAG when the point is
 * inside solid geometry. One-way cells answer PASS_THROUGH_BOTTOM (no flag), ceiling slopes answer SOLID. */
uint32_t AriaClipdataProcessForSamus(uint16_t ySub, uint16_t xSub);
/* Drop-in for ClipdataCheckCurrentAffectingAtPosition: movement (high short) always none, hazard water or none. */
uint32_t AriaClipdataCheckCurrentAffectingAtPosition(uint16_t ySub, uint16_t xSub);
/* Drop-in for ClipdataGetGroundEffect: wet when the probe point is in water, else none. */
uint32_t AriaClipdataGetGroundEffect(uint16_t ySub, uint16_t xSub);

/* Exact surface queries for the re-written Samus collision functions. All return sub-pixels, or -1 when nothing is
 * found within maxPx. */
int32_t AriaFloorY(uint16_t xSub, uint16_t ySub, int maxPx);   /* first floor-solid y at or below the point */
int32_t AriaCeilingY(uint16_t xSub, uint16_t ySub, int maxPx); /* last open y below a ceiling at or above the point,
                                                                   i.e. the ceiling's bottom face + 1 px */
int32_t AriaWallX(uint16_t xSub, uint16_t ySub, int dir, int maxPx); /* dir +1: first wall x to the right; -1: x of
                                                                        the first open px right of a wall on the left */

/* Replacement for SamusCheckCollisionAtPosition (Fusion samus.c): same contract, but *pNextY is the exact top of the
 * floor surface under the point (walking up out of the solid run) and *pNextX is the exact slope x for slopes or the
 * left face of the 8 px cell. Returns FSLOPE_* | FKEY_* as Fusion does. */
uint32_t AriaSamusCheckCollisionAtPosition(uint16_t xSub, uint16_t ySub, uint16_t *pNextX, uint16_t *pNextY,
                                           uint16_t *pKind);

#endif
