#!/usr/bin/env python3
"""Two numbers the repair rests on (docs/design/m8-soma-weapons.md 19), from the matrix rule alone (no ROM):

1. The texels a turned 32 x 32 box samples, over every angle (0x10000 a turn) and both facings, with Aria's matrix
   (sub_0803E058: pa = pd = cos, pb = sin, pc = -sin, each 16.16 cut to 8.8 toward zero; facing left pa, pb negated):
   u = ((pa (i - 16) + pb (j - 16)) >> 8) + 16, v likewise, i, j in 0..31. The unpacked parts' transparent border must
   cover them.
2. With the ROM (python3 ranges.py --skip [WEAPON]): how many of a part's 16 screen tiles the tile test samples (a tile
   whose texels' box misses the part's opaque box is left empty), per frame of the swing, against 16 per part.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-weapons-draw"))
import model as M  # noqa: E402

SINE = None


def matrix(rom, ang, left):
    sn, cs = M.sine16(rom, ang), M.sine16(rom, ang + 0x4000)
    m = [M.q8(cs), M.q8(sn), M.q8(-sn), M.q8(cs)]
    if left:
        m[0], m[1] = -m[0], -m[1]
    return m


def sampled(m):
    pa, pb, pc, pd = m
    us = [((pa * (i - 16) + pb * (j - 16)) >> 8) + 16 for i in (0, 31) for j in (0, 31)]
    vs = [((pc * (i - 16) + pd * (j - 16)) >> 8) + 16 for i in (0, 31) for j in (0, 31)]
    return min(us), max(us), min(vs), max(vs)


def tile_range(m, tr, tc):
    """The texels' box of screen tile (tr, tc) of the turned box (linear in i, j: its corners bound it)."""
    pa, pb, pc, pd = m
    cs = [(i, j) for i in (8 * tc, 8 * tc + 7) for j in (8 * tr, 8 * tr + 7)]
    us = [((pa * (i - 16) + pb * (j - 16)) >> 8) + 16 for i, j in cs]
    vs = [((pc * (i - 16) + pd * (j - 16)) >> 8) + 16 for i, j in cs]
    return min(us), max(us), min(vs), max(vs)


def main():
    import turns as T
    rom = open(T.ROM, "rb").read()
    if sys.argv[1:2] == ["--skip"]:
        sys.path.insert(0, HERE)
        import pieces as P
        for wid in [int(a) for a in sys.argv[2:]] or [39]:
            rec = M.record(rom, wid)
            sheet = M.sheet(rom, wid)
            life = rom[M.LIFE - M.B + rec[0x16]]
            worst = [0, 0]
            missed = [0, 0]
            for left in (True, False):
                for s in range(1, life):
                    n = [0, 0]
                    for e in M.predict(rom, wid, s, left, False, 99):
                        tx, ty, m = e[6][0], e[6][1], e[7]
                        op = [(u, v) for u in range(32) for v in range(32) if T.texel(sheet, tx, ty, u, v)]
                        u0, u1 = min(a for a, _ in op), max(a for a, _ in op)
                        v0, v1 = min(b for _, b in op), max(b for _, b in op)
                        occ = {(u >> 3, v >> 3) for u, v in op}         # the part's own tiles holding a pixel
                        px = P.part_px(sheet, e)
                        for tr in range(4):
                            for tc in range(4):
                                a0, a1, b0, b1 = tile_range(m, tr, tc)
                                takes = [not (a1 < u0 or a0 > u1 or b1 < v0 or b0 > v1),
                                         any((c, r) in occ for c in range(max(a0, 0) >> 3, (min(a1, 31) >> 3) + 1)
                                             for r in range(max(b0, 0) >> 3, (min(b1, 31) >> 3) + 1))
                                         if a1 >= 0 and b1 >= 0 and a0 <= 31 and b0 <= 31 else False]
                                full = any((i >> 3, j >> 3) == (tc, tr) for i, j in px)
                                for q in (0, 1):
                                    n[q] += takes[q]
                                    missed[q] += full and not takes[q]
                    worst = [max(worst[q], n[q]) for q in (0, 1)]
            print(wid, M.name(rom, wid), "tiles sampled, worst frame (all: 16 a part): opaque box %d, opaque tiles %d; "
                  "tiles with a pixel a test would skip: %r" % (worst[0], worst[1], missed))
        return
    lo_u = lo_v = 99
    hi_u = hi_v = -99
    for left in (False, True):
        for ang in range(0x10000):
            a, b, c, d = sampled(matrix(rom, ang, left))
            lo_u, hi_u, lo_v, hi_v = min(lo_u, a), max(hi_u, b), min(lo_v, c), max(hi_v, d)
    print("every angle, both facings: u %d..%d, v %d..%d" % (lo_u, hi_u, lo_v, hi_v))


if __name__ == "__main__":
    main()
