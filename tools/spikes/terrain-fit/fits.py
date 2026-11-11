#!/usr/bin/env python3
"""SP-15 terrain-fit: offline fits() of each hero at every boundary end, over both games' collision read from the ROMs.

Grid model (deliberately simple, documented in docs/design/port-terrain-fit.md):
  * a hero is a column of `h` cells (width one cell for Fusion's 16 px blocks, two 8 px cells in Aria);
  * forms: "stand" (can jump `J` cells up onto a ledge one column over, or step one slope cell) and "low"
    (crawl/slide/ball: walks and falls only); the hero may switch stand->low anywhere and low->stand where it fits;
  * falls are free; horizontal gap jumps of up to `G` columns at the same or a lower floor (stand form only);
  * one-way platforms are floors and are passable from below; slopes are floors that can be walked up.
  * Hatches, breakable blocks, hazards, enemies and elevators' movement are NOT modelled (elevator platforms
    count as floors). Breakable blocks count as solid (conservative).
Reads only the user's ROMs; prints/writes derived verdicts and measurements, never ROM bytes.

Usage: python3 -I fits.py  (writes build/terrain-fit/fits.json, prints a table)
"""
import json
import os
import struct
from collections import deque

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "terrain-fit")
MF = open(os.path.join(ROOT, "roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba"), "rb").read()
AOS = open(os.path.join(ROOT, "roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba"), "rb").read()
B = 0x08000000

# ---------------- Fusion ----------------
F_DOOR_PTRS, F_ROOM_PTRS = 0x0879B894, 0x0879B8BC          # as tools/spikes/world-interleave-review/fusion_clip.py
F_CLIP_COLL = 0x083F0834                                    # sClipdataCollisionTypes[176] (literal in RoomLoadTileset 0x080646E8)
F_SAMUS_COLL = 0x0828FCCC                                   # sSamusCollisionOffsets[7][3] (s16, sub-pixels, 4/px)
F_SAMUS_POSE = 0x0828D794                                   # sSamusCollisionData[pose][5]
AIR, SOLID, PLAT, SLOPE = 0, 1, 2, 3


def f_rle(off, size):
    out = bytearray(size)
    for p in range(2):
        nb = MF[off]; off += 1
        i = p
        while True:
            if nb == 1:
                n = MF[off]; off += 1; rep = n & 0x80; n &= 0x7F
            else:
                n = (MF[off] << 8) | MF[off + 1]; off += 2; rep = n & 0x8000; n &= 0x7FFF
            if n == 0:
                break
            if rep:
                v = MF[off]; off += 1
                for _ in range(n):
                    if i < size:
                        out[i] = v
                    i += 2
            else:
                for _ in range(n):
                    if i < size:
                        out[i] = MF[off]
                    off += 1; i += 2
    return out


# shot, missile, bomb, power-bomb, speed-booster, screw-attack and crumble blocks, bomb chains (CLIPDATA_* values, ref/mf include/constants/clipdata.h)
F_BREAKABLE = set(range(0x50, 0x5F)) | {0x60, 0x61, 0x6B, 0x6C, 0x6D} | set(range(0x70, 0x78))  # incl. screw 0x59, crumble 0x5A, bomb chains


def f_room(a, r, breakable_open=False):
    rp = struct.unpack_from("<I", MF, F_ROOM_PTRS - B + 4 * a)[0]
    e = rp + 0x3C * r - B
    f = struct.unpack_from("<BBBBBxxxIIIIIBBxxIBBxxIBBxxIBBBBBxH", MF, e)
    clip = f[8] - B
    w, h = MF[clip], MF[clip + 1]
    raw = f_rle(clip + 2, w * h * 2)
    coll = MF[F_CLIP_COLL - B:F_CLIP_COLL - B + 176]
    g = []
    for y in range(h):
        row = []
        for x in range(w):
            v = struct.unpack_from("<H", raw, 2 * (y * w + x))[0]
            t = coll[v] if v < 176 else 1
            if breakable_open and v in F_BREAKABLE:
                t = 0
            row.append(SOLID if t == 1 else PLAT if t == 12 else SLOPE if 2 <= t <= 7 else AIR)
        g.append(row)
    return w, h, g


def samus_boxes():
    out = {}
    # sSamusCollisionOffsets rows are indexed by the pose's collision type (sSamusCollisionData field 1, mf enum
    # SamusCollisionType); field 0 indexes the draw-distance table instead (verify-terrain-fit, 2026-11-11).
    names = ["standing", "mid_air", "crouched", "sct_3", "spinning", "morph_ball", "morph_ball_mid_air"]
    for i, n in enumerate(names):
        l, r, t = struct.unpack_from("<3h", MF, F_SAMUS_COLL - B + 6 * i)
        out[n] = {"left_px": l / 4, "right_px": r / 4, "top_px": t / 4, "width_px": (r - l) / 4, "height_px": -t / 4}
    poses = {"standing": 0, "crouching": 7, "spinning": 11, "morph_ball": 13, "morph_ball_mid_air": 16, "mid_air": 4,
             "hanging_on_ledge": 24, "space_jumping": 29}       # SPOSE_* indices (ref/mf constants/samus.h)
    by_pose = {p: names[MF[F_SAMUS_POSE - B + 5 * i + 1]] for p, i in poses.items()}
    return out, by_pose


# ---------------- Aria (8 px cells) ----------------
def a_u32(a):
    return struct.unpack_from("<I", AOS, a - B)[0]


def a_lz77(a):
    hdr = a_u32(a)
    size = hdr >> 8
    out = bytearray()
    p = a - B + 4
    while len(out) < size:
        flags = AOS[p]; p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                b0, b1 = AOS[p], AOS[p + 1]; p += 2
                n = (b0 >> 4) + 3
                disp = ((b0 & 0xF) << 8 | b1) + 1
                for _ in range(n):
                    out.append(out[-disp])
            else:
                out.append(AOS[p]); p += 1
    return bytes(out)


def a_room(ptr):
    """Cell grid for an Aria room header pointer (collision_census.py's reading of FUN_08001800/1A00)."""
    meta = a_u32(a_u32(ptr + 8) + 8)
    W, H, flags = AOS[meta - B], AOS[meta + 1 - B], struct.unpack_from("<H", AOS, meta + 2 - B)[0]
    cptr, tptr = a_u32(meta + 8), a_u32(meta + 12)
    coll = a_lz77(cptr) if flags & 2 else AOS[cptr - B:cptr - B + 0x4000]
    bw, bh = W * 8, H * 8
    tiles = struct.unpack_from("<%dH" % (bw * bh), AOS, tptr - B)
    cw = 30 if W == 1 else W * 32
    ch = 26 if H == 1 else H * 32
    g = []
    for cy in range(ch):
        row = []
        for cx in range(cw):
            t = tiles[(cx >> 2) + (cy >> 2) * bw]
            idx = t & 0x3FFF
            b = 0
            if idx:
                sx, sy = cx & 3, cy & 3
                if t & 0x4000:
                    sx = 3 - sx
                if t & 0x8000:
                    sy = 3 - sy
                o = (idx - 1) * 16 + sx + 4 * sy
                b = coll[o] if o < len(coll) else 0
            shape = b >> 4
            if shape >= 4:
                row.append(SLOPE)
            elif b & 2:
                row.append(SOLID)
            elif b & 1:
                row.append(PLAT)
            else:
                row.append(AIR)
        g.append(row)
    return cw, ch, g


# ---------------- generic reachability ----------------
class Hero:
    def __init__(self, name, h, hl, J, G, w=1, low=True):
        self.name, self.h, self.hl, self.J, self.G, self.w, self.low = name, h, hl, J, G, w, low


def make_space(W, H, g):
    def blocked(x, y):  # for occupying a cell
        if x < 0 or x >= W:
            return False if 0 <= y < H else True  # door openings at the edges are open
        if y < 0 or y >= H:
            return True
        return g[y][x] in (SOLID, SLOPE)

    def floor(x, y):  # can stand with feet in row y on top of row y+1
        if y + 1 >= H:
            return True
        if x < 0 or x >= W:
            return False
        return g[y + 1][x] != AIR
    return blocked, floor


def reach(W, H, g, hero, starts):
    """Set of (x, y, form) reachable from starts. Positions are the hero's left column and feet row."""
    blocked, floor = make_space(W, H, g)

    def fits(x, y, hh):
        return all(not blocked(x + i, y - k) for i in range(hero.w) for k in range(hh))

    def supported(x, y):
        return any(floor(x + i, y) for i in range(hero.w))

    def fall(x, y, hh):
        while y + 1 < H and not supported(x, y) and fits(x, y + 1, hh):
            y += 1
        return y

    seen = set()
    q = deque()
    for (x, y) in starts:
        for form, hh in (("stand", hero.h), ("low", hero.hl)):
            if form == "low" and not hero.low:
                continue
            if fits(x, y, hh):
                s = (x, fall(x, y, hh), form)
                if s not in seen:
                    seen.add(s); q.append(s)
    while q:
        x, y, form = q.popleft()
        hh = hero.h if form == "stand" else hero.hl
        nxt = []
        if hero.low and form == "stand":
            nxt.append((x, y, "low"))
        if form == "low" and fits(x, y, hero.h):
            nxt.append((x, y, "stand"))
        for d in (-1, 1):
            nx = x + d
            if nx < -hero.w or nx > W:
                continue
            if fits(nx, y, hh):
                nxt.append((nx, fall(nx, y, hh), form))
            elif form == "stand":
                # step up a slope / jump up onto a ledge up to J cells
                for k in range(1, hero.J + 1):
                    if not fits(x, y - k, hh):
                        break
                    if fits(nx, y - k, hh):
                        if supported(nx, y - k) or k == hero.J:
                            nxt.append((nx, fall(nx, y - k, hh), form))
                        break
            if form == "stand":
                # gap jump: needs one cell of headroom along the way
                for dd in range(2, hero.G + 1):
                    path_ok = all(fits(x + d * i, y - 1, hh) and fits(x + d * i, y, hh) for i in range(1, dd + 1))
                    if not path_ok:
                        break
                    tx = x + d * dd
                    nxt.append((tx, fall(tx, y, hh), form))
        # straight-up jump through one-way platforms
        if form == "stand":
            for k in range(1, hero.J + 1):
                if not all(not blocked(x + i, y - hh + 1 - k) for i in range(hero.w)):
                    break
                if supported(x, y - k) and fits(x, y - k, hh):
                    nxt.append((x, y - k, form))
        for s in nxt:
            if s not in seen and -hero.w <= s[0] <= W and 0 <= s[1] < H:
                seen.add(s); q.append(s)
    return seen


def touches(states, hero, rect):
    x0, x1, y0, y1 = rect
    found = set()
    for (x, y, form) in states:
        hh = hero.h if form == "stand" else hero.hl
        if x + hero.w - 1 >= x0 - 1 and x <= x1 + 1 and y >= y0 - 1 and y - hh + 1 <= y1 + 1:
            found.add(form)
    return "stand" if "stand" in found else "low" if found else None


def door_starts(rect, edge, W, H):
    x0, x1, y0, y1 = rect
    pts = []
    if edge == "left":
        pts = [(x1 + 1, y) for y in range(y0, y1 + 1)]
    elif edge == "right":
        pts = [(x0 - 1, y) for y in range(y0, y1 + 1)]
    elif edge in ("top", "bottom"):
        # elevator ends: the hero arrives riding the platform; start from every row of the trigger columns
        # (reach() keeps only spots where the hero fits and drops them to a floor)
        pts = [(x, y) for x in range(x0, x1 + 1) for y in range(H) if not y0 <= y <= y1]
    else:
        pts = [(x, y1) for x in range(x0, x1 + 1)]
    return [(min(max(x, 0), W - 1), min(max(y, 0), H - 1)) for x, y in pts]


def fusion_ends(heroes):
    conn = json.load(open(os.path.join(ROOT, "build/world-interleave/fusion_connectors.json")))
    doors = conn["doors"]
    res = []
    for c in conn["area_connections"]:
        s = c["src"]
        a, r = s["area_id"], s["room"]
        rect = (s["trigger_blocks"]["x"][0], s["trigger_blocks"]["x"][1], s["trigger_blocks"]["y"][0], s["trigger_blocks"]["y"][1])
        W, H, g = f_room(a, r)
        others = [d for d in doors if d["area_id"] == a and d["room"] == r and d["door"] != s["door"]]
        row = {"end": "%s room %d door %d (%s)" % (s["area"], r, s["door"], s["edge"]), "area": a, "room": r,
               "door": s["door"], "edge": s["edge"], "room_blocks": [W, H], "to": "%s room %d" % (c["dst"]["area"], c["dst"]["room"]),
               "heroes": {}}
        for hero, bo in [(h_, b_) for h_ in heroes for b_ in (False, True)]:
            W, H, g = f_room(a, r, bo)
            starts = door_starts(rect, s["edge"], W, H)
            fw = reach(W, H, g, hero, starts)
            outs = []
            for d in others:
                drect = (d["trigger_blocks"]["x"][0], d["trigger_blocks"]["x"][1], d["trigger_blocks"]["y"][0], d["trigger_blocks"]["y"][1])
                f1 = touches(fw, hero, drect)
                if not f1:
                    continue
                bk = reach(W, H, g, hero, door_starts(drect, d["edge"], W, H))
                back_rect = (rect[0], rect[1], 0, H - 1) if s["edge"] in ("top", "bottom") else rect
                f2 = touches(bk, hero, back_rect)
                outs.append({"door": d["door"], "edge": d["edge"], "type": d["type"], "out_form": f1, "back": f2})
            both = [o for o in outs if o["back"]]
            verdict = "fits" if any(o["out_form"] == "stand" and o["back"] == "stand" for o in both) else \
                "fits only in low form" if both else ("one way only" if outs else "does not fit")
            row["heroes"][hero.name + ("/break" if bo else "")] = {"verdict": verdict, "doors_reached": outs,
                                                                   "n_other_doors": len(others)}
        res.append(row)
    return res


def aria_ends(heroes):
    conn = json.load(open(os.path.join(ROOT, "build/world-interleave/aria_connectors.json")))
    idx = conn["room_index"]
    res = []
    for t in conn["transition_rooms"]:
        W, H, g = a_room(int(t["ptr"], 16))
        L = [(-1, y) for y in range(H)]
        R_ = [(W, y) for y in range(H)]
        rectL, rectR = (-1, -1, 0, H - 1), (W, W, 0, H - 1)
        row = {"room": t["room"], "sector": t["sector"], "cells": [W, H],
               "doors": [(d["side"], d["to"], d["to_sector"]) for d in t["doors"]], "heroes": {}}
        for hero in heroes:
            lr = reach(W, H, g, hero, [(0, y) for y in range(H)])
            rl = reach(W, H, g, hero, [(W - hero.w, y) for y in range(H)])
            # entering from a side: start at the floor the door leads to. Use every row the hero can stand in at col 0.
            f_lr = touches(lr, hero, rectR)
            f_rl = touches(rl, hero, rectL)
            # clearance: smallest vertical opening along the room's floor path (min over columns of free run above floor)
            row["heroes"][hero.name] = {"left_to_right": f_lr, "right_to_left": f_rl,
                                        "verdict": ("fits" if f_lr == "stand" and f_rl == "stand" else
                                                    "fits only in low form" if f_lr and f_rl else
                                                    "one way only" if f_lr or f_rl else "does not fit")}
        # minimum vertical gap over the room width, along the lowest walkable floor (8 px cells)
        gaps = []
        for x in range(W):
            best = 0
            run = 0
            for y in range(H):
                if g[y][x] in (AIR, PLAT):
                    run += 1
                else:
                    best = max(best, run); run = 0
            best = max(best, run)
            gaps.append(best)
        row["min_column_opening_px"] = 8 * min(gaps)
        res.append(row)
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    boxes, by_pose = samus_boxes()
    # Soma (measured, soma_gaps.py): width 17 px, standing needs a 32 px gap (blocked at 24), slide chain passes 16 px,
    # single jump 51.8 px, double 86.9 px, running jump 82.5 px.  Samus: boxes from the ROM; jump 70.75 px plain.
    fh = [Hero("Soma", 2, 1, 3, 5), Hero("Soma+double", 2, 1, 5, 5), Hero("Samus", 2, 1, 4, 5)]
    ah = [Hero("Samus", 4, 2, 8, 12, w=2), Hero("Samus-no-ball", 4, 4, 8, 12, w=2, low=False), Hero("Soma", 4, 2, 6, 10, w=3)]
    out = {"samus_boxes": boxes, "samus_box_by_pose": by_pose, "fusion": fusion_ends(fh), "aria": aria_ends(ah)}
    json.dump(out, open(os.path.join(OUT, "fits.json"), "w"), indent=1)
    print("Samus boxes:", json.dumps(boxes))
    print("by pose:", by_pose)
    for r in out["fusion"]:
        print("F %-40s -> %-22s %s" % (r["end"], r["to"], "  ".join("%s: %s" % (k, v["verdict"]) for k, v in r["heroes"].items())))
    for r in out["aria"]:
        print("A %-6s %-22s open %3d px  %s" % (r["room"], r["sector"], r["min_column_opening_px"],
                                                 "  ".join("%s: %s" % (k, v["verdict"]) for k, v in r["heroes"].items())))


if __name__ == "__main__":
    main()
