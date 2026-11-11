/* aria_clip.c - samus-collision spike. See aria_clip.h. GPL-3.0-or-later. */
#include "aria_clip.h"

const AriaLayer *gAriaLayer;

static int clampi(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }

uint8_t AriaCellAt(int x, int y)
{
    /* sub_08001A00: cell = pixel >> 3 (arithmetic), clamped into the layer. The 16 px box bitmap (breakable walls)
     * is a runtime overlay and is not modelled on the host. */
    int cx = clampi(x >> 3, 0, gAriaLayer->cw - 1);
    int cy = clampi(y >> 3, 0, gAriaLayer->ch - 1);
    return gAriaLayer->cells[cx + cy * gAriaLayer->cw];
}

static int is_slope(uint8_t b) { return (b & ARIA_SLOPE_MASK) != 0; }

int AriaSlopeOffset(uint8_t b, int x)
{
    /* sub_08001B40 */
    int base = (b & 0x30) >> 3;
    if (!is_slope(b))
        return base;
    int xx = (b & ARIA_FLIP_EFF) ? (7 - x) : x;
    return base + ((xx & 7) >> ((b >> 6) - 1));
}

int AriaFloorSolidPx(int x, int y)
{
    uint8_t b = AriaCellAt(x, y);
    if (!(b & ARIA_TOP))
        return 0;
    if (b == ARIA_FULL16 || !is_slope(b) || (b & ARIA_BOTTOM))
        return 1; /* flat with a top, or a ceiling slope (sub_08001D94 treats it as a full cell from above) */
    return (y & 7) >= AriaSlopeOffset(b, x);
}

int AriaCeilSolidPx(int x, int y)
{
    uint8_t b = AriaCellAt(x, y);
    if (!(b & ARIA_BOTTOM))
        return 0;
    if (b == ARIA_FULL16 || !is_slope(b))
        return 1;
    return (y & 7) <= AriaSlopeOffset(b, x);
}

int AriaWallSolidPx(int x, int y)
{
    uint8_t b = AriaCellAt(x, y);
    /* sub_080022A8 / sub_080022E8: only bit-1 flat cells (or 0xFF) push sideways; slopes never do */
    return (b & ARIA_BOTTOM) && (b == ARIA_FULL16 || !is_slope(b));
}

int AriaFloorPush(int x, int y)
{
    /* sub_08001D94 */
    int r = 0;
    while (r >= -8) {
        uint8_t b = AriaCellAt(x, y);
        int d;
        if (!(b & ARIA_TOP))
            break;
        if (b == ARIA_FULL16) {
            d = -(y & 15) - 1;
            r += d;
            y += d;
            continue;
        }
        if (is_slope(b) && !(b & ARIA_BOTTOM)) {
            r += -(y & 7) - 1 + AriaSlopeOffset(b, x);
            if (r > 0)
                r = 0;
            break;
        }
        d = -(y & 7) - 1;
        r += d;
        y += d;
    }
    return r;
}

int AriaCeilingPush(int x, int y)
{
    /* sub_08001C1C */
    int r = 0;
    while (r <= 8) {
        uint8_t b = AriaCellAt(x, y);
        int d;
        if (!(b & ARIA_BOTTOM))
            break;
        if (b == ARIA_FULL16) {
            d = 16 - (y & 15);
            r += d;
            y += d;
            continue;
        }
        if (is_slope(b)) {
            r += AriaSlopeOffset(b, x) + 1 - (y & 7);
            if (r < 0)
                r = 0;
            break;
        }
        d = 8 - (y & 7);
        r += d;
        y += d;
    }
    return r;
}

int AriaInWater(int x, int y)
{
    /* sub_08001F3C */
    uint8_t b = AriaCellAt(x, y);
    int k3 = is_slope(b) ? ((b & ARIA_BOTTOM) ? 2 : 1) : 0;
    int k4 = (b & ARIA_WATER) ? ((b & ARIA_TOP) ? 2 : 1) : 0;
    if (k3 && k4) {
        int h = AriaSlopeOffset(b, x), t = y & 7;
        int d = (k3 == 1) ? h - t : t - h;
        return k4 == 1 ? d <= 0 : d >= 0;
    }
    return k4 != 0;
}

/* ---- Fusion side ---- */

static uint32_t fusion_slope_type(uint8_t b)
{
    int upper = ((b & 0x30) >> 3) < 4 || (b >> 6) == 1;
    if ((b >> 6) == 1)
        return (b & ARIA_FLIP_EFF) ? FCLIP_RIGHT_STEEP : FCLIP_LEFT_STEEP;
    if (b & ARIA_FLIP_EFF)
        return upper ? FCLIP_RIGHT_UPPER_SLIGHT : FCLIP_RIGHT_LOWER_SLIGHT;
    return upper ? FCLIP_LEFT_UPPER_SLIGHT : FCLIP_LEFT_LOWER_SLIGHT;
}

uint32_t AriaClipdataProcessForSamus(uint16_t ySub, uint16_t xSub)
{
    int x = xSub >> 2, y = ySub >> 2;
    uint8_t b = AriaCellAt(x, y);
    if (b == ARIA_FULL16)
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if (is_slope(b)) {
        if (b & ARIA_BOTTOM) /* ceiling slope: Fusion has none; answer SOLID with exact geometry */
            return FCLIP_SOLID | ((y & 7) <= AriaSlopeOffset(b, x) ? FCLIP_SOLID_FLAG : 0);
        if (b & ARIA_TOP)
            return fusion_slope_type(b) | ((y & 7) >= AriaSlopeOffset(b, x) ? FCLIP_SOLID_FLAG : 0);
        return FCLIP_AIR; /* slope shape without solidity: water surface shapes only */
    }
    if (b & ARIA_BOTTOM)
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if (b & ARIA_TOP)
        return FCLIP_PASS_THROUGH_BOTTOM;
    return FCLIP_AIR;
}

uint32_t AriaClipdataCheckCurrentAffectingAtPosition(uint16_t ySub, uint16_t xSub)
{
    /* Fusion packs movement in the high short and hazard in the low byte. Aria has no ladders or elevators. */
    return AriaInWater(xSub >> 2, ySub >> 2) ? FHAZARD_WATER : FHAZARD_NONE;
}

uint32_t AriaClipdataGetGroundEffect(uint16_t ySub, uint16_t xSub)
{
    return AriaInWater(xSub >> 2, ySub >> 2) ? FGROUND_WET : FGROUND_NONE;
}

int32_t AriaFloorY(uint16_t xSub, uint16_t ySub, int maxPx)
{
    int x = xSub >> 2, y = ySub >> 2;
    for (int d = 0; d <= maxPx; d++)
        if (AriaFloorSolidPx(x, y + d))
            return (y + d) * 4;
    return -1;
}

int32_t AriaCeilingY(uint16_t xSub, uint16_t ySub, int maxPx)
{
    int x = xSub >> 2, y = ySub >> 2;
    for (int d = 0; d <= maxPx; d++)
        if (AriaCeilSolidPx(x, y - d))
            return (y - d + 1) * 4;
    return -1;
}

int32_t AriaWallX(uint16_t xSub, uint16_t ySub, int dir, int maxPx)
{
    int x = xSub >> 2, y = ySub >> 2;
    for (int d = 0; d <= maxPx; d++) {
        if (dir > 0 && AriaWallSolidPx(x + d, y))
            return (x + d) * 4;
        if (dir < 0 && AriaWallSolidPx(x - d, y))
            return (x - d + 1) * 4;
    }
    return -1;
}

uint32_t AriaSamusCheckCollisionAtPosition(uint16_t xSub, uint16_t ySub, uint16_t *pNextX, uint16_t *pNextY,
                                           uint16_t *pKind)
{
    int x = xSub >> 2, y = ySub >> 2;
    uint8_t b = AriaCellAt(x, y);
    uint32_t clip = AriaClipdataProcessForSamus(ySub, xSub);
    uint32_t result = FSLOPE_NONE;

    *pKind = (clip & FCLIP_SOLID_FLAG) ? FCLIP_SOLID : FCLIP_AIR;
    if ((clip & 0xFF) == FCLIP_PASS_THROUGH_BOTTOM)
        *pKind = 16; /* COLLISION_PASS_THROUGH_BOTTOM */

    if (is_slope(b) && (b & ARIA_TOP) && !(b & ARIA_BOTTOM)) {
        int base = (b & 0x30) >> 3, shift = (b >> 6) - 1;
        int t = y & 7, xi;
        /* surface y under this column, and the column where the surface is at this row */
        *pNextY = (uint16_t)(((y & ~7) + AriaSlopeOffset(b, x)) * 4);
        xi = (t - base) << shift;
        xi = clampi(xi, 0, 7);
        if (b & ARIA_FLIP_EFF)
            xi = 7 - xi;
        *pNextX = (uint16_t)(((x & ~7) + xi) * 4);
        result = ((b >> 6) == 1 ? FSLOPE_STEEP : FSLOPE_SLIGHT) | ((b & ARIA_FLIP_EFF) ? FKEY_RIGHT : FKEY_LEFT);
    } else {
        /* exact top of the floor-solid run containing the point (Fusion: the 16 px block top) */
        int top = y;
        while (top > y - 64 && AriaFloorSolidPx(x, top - 1))
            top--;
        *pNextY = (uint16_t)(top * 4);
        *pNextX = (uint16_t)((x & ~7) * 4);
    }
    return result;
}
