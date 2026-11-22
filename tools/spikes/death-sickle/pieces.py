#!/usr/bin/env python3
"""How Death's Sickle's turned parts could share lane W's 32 OBJ tiles (docs/design/m8-soma-weapons.md 19).

    python3 tools/spikes/death-sickle/pieces.py [WEAPON ...]

Each part of a heavy weapon is a 32 x 32 affine entry in Aria; the station shows its turned picture as plain pieces.
For every turn step, facing, stance: per part, which of its four 16 x 16 quarters, its two 32 x 16 bands, its 8 x 8
tiles hold a pixel of the part's own box (each part drawn alone, as the GBA draws each entry), and the totals a frame.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "soma-weapons-draw"))
import model as M  # noqa: E402
import turns as T  # noqa: E402


def part_px(sheet, ent):
    shape, size, X, Y, _, _, (tx, ty), m = ent
    pa, pb, pc, pd = m
    out = set()
    for j in range(32):
        for i in range(32):
            u, v = ((pa * (i - 16) + pb * (j - 16)) >> 8) + 16, ((pc * (i - 16) + pd * (j - 16)) >> 8) + 16
            if 0 <= u < 32 and 0 <= v < 32 and T.texel(sheet, tx, ty, u, v):
                out.add((i, j))
    return out


def runs(mask):
    """The one-row pieces of a part's tile row (bits 0-3 its four tiles): runs of tiles holding a pixel, a run of three
    as two and one."""
    out, k = [], 0
    while k < 4:
        if mask >> k & 1:
            n = 0
            while k + n < 4 and mask >> (k + n) & 1:
                n += 1
            while n:
                w = 2 if n == 3 else n
                out.append((k, w))
                k, n = k + w, n - w
        else:
            k += 1
    return out


def entries_by_rows(rom, wid):
    """The worst frame's tiles and one-row pieces when every tile row of every part is shown as its runs."""
    rec = M.record(rom, wid)
    sheet = M.sheet(rom, wid)
    life = rom[M.LIFE - M.B + rec[0x16]]
    worst = (0, 0)
    for left in (True, False):
        for crouch in (False, True):
            for s in range(1, life):
                tiles = ents_n = 0
                for e in M.predict(rom, wid, s, left, crouch, 99):
                    p = part_px(sheet, e)
                    for r in range(4):
                        mask = sum(1 << c for c in range(4) if any((i >> 3, j >> 3) == (c, r) for i, j in p))
                        rr = runs(mask)
                        tiles += sum(w for _, w in rr)
                        ents_n += len(rr)
                worst = (max(worst[0], tiles), max(worst[1], ents_n))
    return worst


def plain_fits(parts):
    """weapons.c's plain path (classes 0, 2, 3, 4) for one frame: its pieces (a part cut into pieces of at most 32 x 16,
    a 24-wide one as 16), placed in lane W's 16 x 2 tiles by take() (two-row pieces first) and SW_PIECES 8. Returns
    (pieces, pieces left out)."""
    ps = []
    for p in parts:
        w8, h8 = p["w"] >> 3, p["h"] >> 3
        for b in range(0, h8, 2):
            bh = 2 if h8 - b >= 2 else 1
            for c in range(0, w8, 4):
                bw = min(4, w8 - c)
                ps.append((2 if bw == 3 else bw, bh))
    ps, lost = ps[:8], max(0, len(ps) - 8)
    free = [0, 0]
    for two in (True, False):
        for bw, bh in ps:
            if (bh == 2) != two:
                continue
            if bh == 2:
                c = max(free)
                if c + bw > 16:
                    lost += 1
                else:
                    free = [c + bw, c + bw]
            else:
                r = 0 if free[0] <= free[1] else 1
                if free[r] + bw > 16:
                    r ^= 1
                if free[r] + bw > 16:
                    lost += 1
                else:
                    free[r] += bw
    return len(ps), lost


def main():
    rom = open(T.ROM, "rb").read()
    if sys.argv[1:2] == ["--plain"]:     # every weapon not heavy: does the plain path leave a piece out?
        for wid in range(59):
            rec = M.record(rom, wid)
            if rec[8] in (1, 5):
                continue
            fs = sorted({f for f, _ in M.anim(rom, wid)})
            worst = max(plain_fits(M.frame_parts(rom, wid, f)) for f in fs)
            print("%2d %-16s class %d  pieces at most %d, left out at most %d" % (wid, M.name(rom, wid), rec[8],
                                                                                 worst[0], worst[1]))
        return
    if sys.argv[1:2] == ["--runs"]:
        for wid in [int(a) for a in sys.argv[2:]]:
            print(wid, M.name(rom, wid), "worst frame: tiles %d, one-row pieces %d" % entries_by_rows(rom, wid))
        return
    ask = [int(a) for a in sys.argv[1:]] or [39]
    for wid in ask:
        rec = M.record(rom, wid)
        sheet = M.sheet(rom, wid)
        life = rom[M.LIFE - M.B + rec[0x16]]
        worst = {"quads": 0, "bands": 0, "tiles": 0, "strips": 0}
        rows = []
        for left in (True, False):
            for crouch in (False, True):
                for s in range(1, life):
                    ents = M.predict(rom, wid, s, left, crouch, 99)
                    q = b = tl = st = 0
                    per = []
                    for e in ents:
                        p = part_px(sheet, e)
                        qq = len({(i >> 4, j >> 4) for i, j in p})
                        bb = len({j >> 4 for i, j in p})
                        tt = len({(i >> 3, j >> 3) for i, j in p})
                        ss = len({j >> 3 for i, j in p})
                        per.append((qq, bb, tt, ss))
                        q, b, tl, st = q + qq, b + bb, tl + tt, st + ss
                    worst = {k: max(worst[k], v) for k, v in (("quads", q), ("bands", b), ("tiles", tl),
                                                                ("strips", st))}
                    if not crouch:
                        rows.append((("L" if left else "R") + str(s), per, q, b, tl))
        print(wid, M.name(rom, wid), "worst a frame: 16x16 quarters %d (lane W: 8), 32x16 bands %d (4), 32x8 strips %d "
              "(8), 8x8 tiles %d (32)" % (worst["quads"], worst["bands"], worst["strips"], worst["tiles"]))
        for r in rows:
            print("  ", r)


if __name__ == "__main__":
    main()
