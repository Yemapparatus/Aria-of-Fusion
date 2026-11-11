/* test_aria_clip.c - samus-collision spike: host tests of the Fusion-query bridge against every Aria room layer.
 * Input: build/samus-collision/rooms.bin from aria_rooms.py (resolved cells read from the user's ROM).
 * Prints counts only. GPL-3.0-or-later.
 *
 * T1 AriaFloorPush (port of sub_08001D94) == brute-force pixel walk, every pixel of every layer
 * T2 AriaCeilingPush (port of sub_08001C1C) == brute-force pixel walk, every pixel
 * T3 landing: Samus falling onto every floor column at 1..27 sub-px/frame (her terminal velocity is 27.5), (a) feet
 *    point probe through AriaSamusCheckCollisionAtPosition, (b) swept probe through AriaFloorY; landed y must equal
 *    the true surface (b is required to pass; a reports slivers it skips). Also counts how often Fusion's own
 *    16 px snap (feet & ~63 sub-px) would give a different y (the error if Samus's code were left unchanged).
 * T4 walls: walking into every wall face from both sides at 1..6 px/frame with AriaWallX; also the 16 px snap error.
 * T5 ceilings: jumping into every ceiling column at 1..12 px/frame with AriaCeilingY; also the 16 px snap error.
 * T6 16 px block census: how many 16x16 px blocks of floor geometry equal a Fusion clip type (air, solid, steep or
 *    slight slope, pass-through) within 1 px per column, and what the rest are.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "aria_clip.h"

static long fails, checks;
#define CHECK(c, ...) do { checks++; if (!(c)) { if (fails++ < 10) { printf("FAIL " __VA_ARGS__); printf("\n"); } } } while (0)

static int brute_floor_push(int x, int y)
{
    /* count floor-solid pixels upward; like sub_08001D94, stop at the top of a floor-slope cell */
    int n = 0;
    while (n < 40 && y - n >= 0 && AriaFloorSolidPx(x, y - n)) {
        uint8_t b = AriaCellAt(x, y - n);
        n++;
        if ((b & ARIA_SLOPE_MASK) && !(b & ARIA_BOTTOM) && ((y - n + 1) & 7) == 0)
            break;
    }
    return -n;
}

static int brute_ceil_push(int x, int y)
{
    /* count ceiling-solid pixels downward; like sub_08001C1C, stop at the bottom of a slope cell */
    int n = 0;
    while (n < 40 && AriaCeilSolidPx(x, y + n)) {
        uint8_t b = AriaCellAt(x, y + n);
        n++;
        if ((b & ARIA_SLOPE_MASK) && ((y + n) & 7) == 0)
            break;
    }
    return n;
}

/* Fusion clip geometry at sub-pixel (sx, sy) inside a 64x64 sub-px block, from ref/mf src/clipdata.c */
static int fusion_solid(int type, int sx, int sy)
{
    switch (type) {
    case FCLIP_AIR: return 0;
    case FCLIP_SOLID: return 1;
    case FCLIP_LEFT_STEEP: return sy >= sx;
    case FCLIP_RIGHT_STEEP: return sy >= 63 - sx;
    case FCLIP_LEFT_UPPER_SLIGHT: return sy >= sx / 2;
    case FCLIP_LEFT_LOWER_SLIGHT: return sy >= (sx + 63) / 2;
    case FCLIP_RIGHT_LOWER_SLIGHT: return sy >= 63 - sx / 2;
    case FCLIP_RIGHT_UPPER_SLIGHT: return sy >= (63 - sx) / 2;
    }
    return 0;
}

int main(int argc, char **argv)
{
    const char *path = argc > 1 ? argv[1] : "build/samus-collision/rooms.bin";
    FILE *f = fopen(path, "rb");
    if (!f) { perror(path); return 2; }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *buf = malloc(sz);
    if (fread(buf, 1, sz, f) != (size_t)sz) return 2;
    fclose(f);
    if (memcmp(buf, "ARCL", 4)) { printf("bad file\n"); return 2; }
    uint32_t n = buf[4] | buf[5] << 8 | buf[6] << 16 | (uint32_t)buf[7] << 24;
    long p = 8;

    long land_sweep_bad = 0, layers_bad = 0;
    long land_cols = 0, land_bad = 0, land_snap16_bad = 0, land_cols_slope = 0, land_snap16_bad_flat = 0;
    long wall_faces = 0, wall_bad = 0, wall_snap16_bad = 0;
    long ceil_cols = 0, ceil_bad = 0, ceil_snap16_bad = 0;
    long blk_total = 0, blk_uniform = 0, blk_match[13] = {0}, blk_other = 0, blk_other_ceil = 0, blk_other_wall = 0;
    long blk_other_halfstep = 0, blk_other_slope = 0;

    for (uint32_t li = 0; li < n; li++) {
        AriaLayer L;
        L.cw = buf[p + 4] | buf[p + 5] << 8;
        L.ch = buf[p + 6] | buf[p + 7] << 8;
        L.cells = buf + p + 8;
        p += 8 + (long)L.cw * L.ch;
        gAriaLayer = &L;
        int W = L.cw * 8, H = L.ch * 8;

        /* T1, T2 */
        for (int y = 16; y < H - 16; y++) /* rows near the edges clamp to infinite solid; skip them */
            for (int x = 0; x < W; x++) {
                int a = AriaFloorPush(x, y), b = brute_floor_push(x, y);
                if (b >= -8) CHECK(a == b, "T1 layer %u x %d y %d push %d brute %d", li, x, y, a, b);
                else CHECK(a < -8, "T1 deep layer %u x %d y %d push %d brute %d", li, x, y, a, b);
                int c = AriaCeilingPush(x, y), d = brute_ceil_push(x, y);
                if (d <= 8) CHECK(c == d, "T2 layer %u x %d y %d push %d brute %d", li, x, y, c, d);
                else CHECK(c > 8, "T2 deep layer %u x %d y %d push %d brute %d", li, x, y, c, d);
            }

        /* T3 landing: every floor surface pixel with >= 32 px air above */
        for (int x = 0; x < W; x++)
            for (int y = 32; y < H; y++) {
                if (!AriaFloorSolidPx(x, y) || AriaFloorSolidPx(x, y - 1)) continue;
                int clear = 1;
                for (int k = 1; k <= 32; k++)
                    if (AriaFloorSolidPx(x, y - k) || AriaCeilSolidPx(x, y - k)) { clear = 0; break; }
                if (!clear) continue;
                uint8_t cb = AriaCellAt(x, y);
                int slope = (cb & ARIA_SLOPE_MASK) != 0;
                land_cols++;
                land_cols_slope += slope;
                /* fall speeds 1..27 sub-px per frame: Fusion's terminal velocity is 27.5 sub-px (6.9 px) per frame */
                for (int v = 1; v <= 27; v += 2) {
                    /* (a) point probe at the feet, as Samus's code probes today */
                    int feet4 = (y - 31) * 4; /* start well above, in sub-pixels */
                    for (int fr = 0; fr < 200; fr++) {
                        int nf4 = feet4 + v, nf = nf4 / 4;
                        uint16_t nx, ny, kind;
                        AriaSamusCheckCollisionAtPosition(x * 4, nf4, &nx, &ny, &kind);
                        if (kind != FCLIP_AIR) {
                            int landed = ny / 4; /* top of floor; Samus's y = top - 1 sub-px */
                            if (landed != y && land_bad++ < 3)
                                printf("T3 point probe: layer %u x %d surface %d v %d probe %d landed %d cell %02X\n",
                                       li, x, y, v, nf, landed, AriaCellAt(x, y));
                            if (v == 27) {
                                int snap = (nf4 & ~63) / 4; /* what Fusion's flat-block rule would give */
                                if (snap != y) { land_snap16_bad++; land_snap16_bad_flat += !slope; }
                            }
                            break;
                        }
                        feet4 = nf4;
                    }
                    /* (b) swept probe: every pixel the feet pass this frame (AriaFloorY) */
                    feet4 = (y - 31) * 4;
                    for (int fr = 0; fr < 200; fr++) {
                        int nf4 = feet4 + v;
                        int32_t fy = AriaFloorY((uint16_t)(x * 4), (uint16_t)(feet4 + 4), nf4 / 4 - feet4 / 4 - 1);
                        if (fy >= 0) {
                            if (fy / 4 != y) land_sweep_bad++;
                            break;
                        }
                        feet4 = nf4;
                    }
                }
            }

        /* T4 walls: wall faces with open air (not floor-, ceiling- or wall-solid) on the near side */
        for (int y = 0; y < H; y++)
            for (int x = 8; x < W - 8; x++) {
                if (AriaWallSolidPx(x, y) && !AriaWallSolidPx(x - 1, y) && !AriaFloorSolidPx(x - 1, y) && !AriaCeilSolidPx(x - 1, y)) {
                    wall_faces++;
                    for (int v = 1; v <= 6; v++) {
                        int px = x - 8;
                        int32_t wx = AriaWallX((uint16_t)(px * 4), (uint16_t)(y * 4), +1, v + 8);
                        if (wx / 4 != x) wall_bad++;
                    }
                    if (x % 16) wall_snap16_bad++;
                }
                if (AriaWallSolidPx(x, y) && !AriaWallSolidPx(x + 1, y) && !AriaFloorSolidPx(x + 1, y) && !AriaCeilSolidPx(x + 1, y)) {
                    wall_faces++;
                    int32_t wx = AriaWallX((uint16_t)((x + 8) * 4), (uint16_t)(y * 4), -1, 12);
                    if (wx / 4 != x + 1) wall_bad++;
                    if ((x + 1) % 16) wall_snap16_bad++;
                }
            }

        /* T5 ceilings */
        for (int x = 0; x < W; x++)
            for (int y = 1; y < H - 32; y++) {
                if (!AriaCeilSolidPx(x, y - 1) || AriaCeilSolidPx(x, y) || AriaFloorSolidPx(x, y)) continue;
                ceil_cols++;
                int open = 0;
                while (open < 10 && !AriaCeilSolidPx(x, y + open + 1)) open++;
                int32_t cy = AriaCeilingY((uint16_t)(x * 4), (uint16_t)((y + open) * 4), 16);
                if (cy / 4 != y && ceil_bad++ < 5)
                    printf("T5 layer %u x %d ceil %d got %d cell %02X\n", li, x, y, cy / 4, AriaCellAt(x, y - 1));
                if (y % 16) ceil_snap16_bad++;
            }

        /* T6 16 px blocks */
        int layer_bad = 0;
        for (int by = 0; by + 16 <= H; by += 16)
            for (int bx = 0; bx + 16 <= W; bx += 16) {
                int surf[16], floorcount = 0, ceilcount = 0, wallcount = 0, oneway = 0;
                for (int c = 0; c < 16; c++) {
                    surf[c] = 16;
                    for (int r = 0; r < 16; r++) {
                        int fs = AriaFloorSolidPx(bx + c, by + r);
                        floorcount += fs;
                        ceilcount += AriaCeilSolidPx(bx + c, by + r);
                        wallcount += AriaWallSolidPx(bx + c, by + r);
                        if (fs && surf[c] == 16) surf[c] = r;
                    }
                }
                for (int cy = 0; cy < 2; cy++)
                    for (int cx = 0; cx < 2; cx++) {
                        uint8_t b = AriaCellAt(bx + cx * 8, by + cy * 8);
                        if (!(b & ARIA_SLOPE_MASK) && (b & 3) == ARIA_TOP) oneway++;
                    }
                blk_total++;
                if (floorcount == 0 && ceilcount == 0) { blk_uniform++; blk_match[FCLIP_AIR]++; continue; }
                if (floorcount == 256 && ceilcount == 256 && wallcount == 256) { blk_uniform++; blk_match[FCLIP_SOLID]++; continue; }
                if (oneway && ceilcount == 0) {
                    int ok = 1;
                    for (int c = 0; c < 16; c++) ok &= surf[c] == 0;
                    if (ok) { blk_match[FCLIP_PASS_THROUGH_BOTTOM]++; continue; }
                }
                int matched = -1;
                for (int t = FCLIP_LEFT_STEEP; t <= FCLIP_RIGHT_UPPER_SLIGHT && matched < 0; t++) {
                    int ok = 1;
                    for (int c = 0; c < 16 && ok; c++) {
                        int fs = 16;
                        for (int r = 0; r < 16; r++)
                            if (fusion_solid(t, c * 4 + 2, r * 4 + 2)) { fs = r; break; }
                        ok = abs(fs - surf[c]) <= 1;
                    }
                    if (ok) matched = t;
                }
                if (matched >= 0) { blk_match[matched]++; continue; }
                blk_other++;
                int halfstep = 1, anyslope = 0;
                for (int c = 0; c < 16; c++) halfstep &= surf[c] == 0 || surf[c] == 8 || surf[c] == 16;
                for (int cy = 0; cy < 2; cy++)
                    for (int cx = 0; cx < 2; cx++)
                        anyslope |= (AriaCellAt(bx + cx * 8, by + cy * 8) & ARIA_SLOPE_MASK) != 0;
                if (anyslope && ceilcount && ceilcount != floorcount) blk_other_ceil++;
                else if (anyslope) { blk_other_slope++; layer_bad = 1; }
                else if (halfstep) { blk_other_halfstep++; layer_bad = 1; }
                else blk_other_wall++;
            }
        layers_bad += layer_bad;
    }

    printf("layers %u\n", n);
    printf("T6 layers with at least one floor block that has no Fusion type (8 px step or 1:4/off-phase slope): %ld\n",
           layers_bad);
    printf("T1/T2 floor and ceiling push ports vs brute force: %ld checks, %ld failures\n", checks, fails);
    printf("T3 landing columns %ld (on slopes %ld): point-probe landings wrong %ld of %ld, swept landings wrong %ld; "
           "Fusion 16 px snap wrong on %ld columns (%.1f%%), of them flat %ld\n",
           land_cols, land_cols_slope, land_bad, land_cols * 14, land_sweep_bad, land_snap16_bad,
           100.0 * land_snap16_bad / (land_cols ? land_cols : 1), land_snap16_bad_flat);
    printf("T4 wall faces %ld: bridge wrong %ld; face not on the 16 px grid %ld (%.1f%%)\n", wall_faces, wall_bad,
           wall_snap16_bad, 100.0 * wall_snap16_bad / (wall_faces ? wall_faces : 1));
    printf("T5 ceiling columns %ld: bridge wrong %ld; ceiling face not on the 16 px grid %ld (%.1f%%)\n", ceil_cols,
           ceil_bad, ceil_snap16_bad, 100.0 * ceil_snap16_bad / (ceil_cols ? ceil_cols : 1));
    printf("T6 16 px blocks %ld: uniform air/solid %ld; pass-through %ld; steep L/R %ld/%ld; slight LU/LL/RL/RU "
           "%ld/%ld/%ld/%ld; no Fusion type %ld (ceiling-slope %ld, other slope %ld, 8 px step/ledge %ld, other %ld)\n",
           blk_total, blk_uniform, blk_match[FCLIP_PASS_THROUGH_BOTTOM], blk_match[2], blk_match[3], blk_match[4],
           blk_match[5], blk_match[6], blk_match[7], blk_other, blk_other_ceil, blk_other_slope, blk_other_halfstep,
           blk_other_wall);
    return fails || land_sweep_bad || wall_bad || ceil_bad ? 1 : 0;
}
