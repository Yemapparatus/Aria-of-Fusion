#!/usr/bin/env python3
"""Hero gates in the castle (docs/design/port-hero-gates.md): what Aria's rooms ask of a hero, read by script.

    python3 tools/spikes/hero-gates/aria_gates.py [OUT.json]     (default build/hero-gates/aria_gates.json)

Reads the user's vanilla Aria ROM (verify_roms). Prints and writes counts, coordinates and names only.

1. Per area: rooms, special objects by subtype (breakable walls are subtypes 0x08/0x09, feasibility-samus-in-aria
   3.7; the boss door is 0x02, aos-kb.md 6.1), candles, water cells.
2. Per boundary end (tools/aria_bounds.py, 32 ends): the room behind the end (the transition room's neighbour on
   that side), entered through its door back into the transition room, then a cell-grid walk to its other doors for
   several kits of Samus and of Soma. Collision is read the way collision_census.py (samus-in-aria spike) reads it:
   layer 0 metadata, 32 px tiles, 8x8 collision bytes (bit 1 full solid, bit 0 one-way top, bit 3 water, high
   nibble >= 4 slopes).

MODEL (coarse on purpose, cells of 8 px): a slope or full cell is solid; a one-way top is a floor that can be
jumped through from below. Upright Samus needs 4 free cells (32 px), morph 2; Soma stands in 4 (28 px box) and
slides in 2. Jump budget in cells: Samus 8 (70.75 px), Hi-Jump 13 (104 px), Space Jump unlimited; Soma 8 (plain
jump, ASSUMED like Samus's), Malphas 10 (87 px), Hippogryph 28 (about 225 px), Giant Bat unlimited. Breakable walls
and objects are NOT in the collision layer and are not modelled: the walk ignores them (reported separately).
"""
import json
import os
import struct
import sys
from collections import Counter, deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import aria_bounds  # noqa: E402
import aria_doors  # noqa: E402

B = 0x08000000
SECTORS = aria_bounds.SECTORS
SPECIAL = {0x00: "wooden door", 0x02: "boss door", 0x08: "breakable wall", 0x09: "breakable wall",
           0x1C: "save point", 0x1F: "warp point"}

KITS = {
    "samus-none": dict(J=8, h=4, ball=False),
    "samus-morph": dict(J=8, h=4, ball=True),
    "samus-hijump": dict(J=13, h=4, ball=True),
    "samus-space": dict(J=999, h=4, ball=True),
    "soma-none": dict(J=8, h=4, ball=False),
    "soma-slide": dict(J=8, h=4, ball=True),
    "soma-malphas": dict(J=10, h=4, ball=True),
    "soma-hippogryph": dict(J=28, h=4, ball=True),
    "soma-bat": dict(J=999, h=4, ball=True),
}


def lz77(rom, a):
    hdr = struct.unpack_from("<I", rom, a - B)[0]
    size, out, p = hdr >> 8, bytearray(), a - B + 4
    while len(out) < size:
        flags = rom[p]; p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                b0, b1 = rom[p], rom[p + 1]; p += 2
                n, disp = (b0 >> 4) + 3, ((b0 & 0xF) << 8 | b1) + 1
                for _ in range(n):
                    out.append(out[-disp])
            else:
                out.append(rom[p]); p += 1
    return bytes(out)


def grid(rom, hdr):
    u32 = lambda a: struct.unpack_from("<I", rom, a - B)[0]
    ll = u32(hdr + 8)
    meta = u32(ll + 8)
    W, H, flags = rom[meta - B], rom[meta + 1 - B], struct.unpack_from("<H", rom, meta + 2 - B)[0]
    cptr, tptr = u32(meta + 8), u32(meta + 12)
    coll = lz77(rom, cptr) if flags & 2 else rom[cptr - B:cptr - B + 0x4000]
    bw, bh = W * 8, H * 8
    tiles = struct.unpack_from("<%dH" % (bw * bh), rom, tptr - B)
    cw, ch = bw * 4, bh * 4
    g = []
    for cy in range(ch):
        row = []
        for cx in range(cw):
            t = tiles[(cx >> 2) + (cy >> 2) * bw]
            idx = t & 0x3FFF
            if not idx:
                row.append(0)
                continue
            sx, sy = cx & 3, cy & 3
            if t & 0x4000:
                sx = 3 - sx
            if t & 0x8000:
                sy = 3 - sy
            o = (idx - 1) * 16 + sx + 4 * sy
            row.append(coll[o] if o < len(coll) else 0)
        g.append(row)
    return W, H, g


def walk(W, H, g, kit, starts):
    cw, ch = W * 32, H * 32

    def solid(x, y):
        if x < 0 or x >= cw or y >= ch:
            return True
        if y < 0:
            return True
        b = g[y][x]
        return bool(b & 2) or (b >> 4) >= 4

    def floor(x, y):                      # something to stand on in cell (x, y)
        if y >= ch:
            return True
        if x < 0 or x >= cw or y < 0:
            return False
        b = g[y][x]
        return solid(x, y) or bool(b & 1)

    def fits(x, y, h):
        return 0 <= x < cw and y < ch and all(not solid(x, y - k) for k in range(h))

    J = kit["J"]
    seen, q, cells = set(), deque(), set()
    for (x, y) in starts:
        for h in ((kit["h"], 2) if kit["ball"] else (kit["h"],)):
            if fits(x, y, h):
                s = (x, y, h, J)
                seen.add(s); q.append(s)
    while q:
        x, y, h, bud = q.popleft()
        cells.add((x, y))
        ground = floor(x, y + 1)
        if ground:
            bud = J if h == kit["h"] else 0
        nxt = [(x - 1, y, h, bud), (x + 1, y, h, bud), (x, y + 1, h, 0 if not ground else bud)]
        if ground and h == kit["h"]:
            nxt += [(x - 1, y - 1, h, bud), (x + 1, y - 1, h, bud)]     # slopes and steps
        if bud > 0:
            nxt.append((x, y - 1, h, bud - 1))
        if kit["ball"]:
            nxt.append((x, y, 2 if h == kit["h"] else kit["h"], bud))
        for s in nxt:
            if s not in seen and fits(s[0], s[1], s[2]) and (s[2] != 2 or kit["ball"]):
                seen.add(s); q.append(s)
    return cells


def door_cells(d, W, H):
    sx, sy = d["cell"]
    cw, ch = W * 32, H * 32
    if sx < 0 or sx >= W:
        xs = range(0, 3) if sx < 0 else range(cw - 3, cw)
        ys = range(max(0, sy) * 32, min(ch, max(0, sy) * 32 + 32))
    elif sy < 0 or sy >= H:
        xs = range(sx * 32, sx * 32 + 32)
        ys = range(0, 3) if sy < 0 else range(ch - 3, ch)
    else:
        xs, ys = range(sx * 32, sx * 32 + 32), range(sy * 32, sy * 32 + 32)
    return {(x, y) for x in xs for y in ys}


def entities(A, hdr):
    ep, out = A.w(hdr + 0x14), []
    if not (B <= ep < B + len(A.b)):
        return out
    for e in range(80):
        p = ep + 12 * e
        x = struct.unpack_from("<h", A.b, p - B)[0]
        if x == 0x7FFF:
            break
        out.append({"type": A.b[p + 5 - B], "sub": A.b[p + 6 - B]})
    return out


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(ROOT, "build", "hero-gates", "aria_gates.json")
    A = aria_doors.Aria()
    rooms = A.rooms()
    per = {}
    seen_hdr = set()
    for (s, r), hdr in sorted(rooms.items()):
        c = per.setdefault(SECTORS[s], Counter())
        if hdr in seen_hdr:
            continue
        seen_hdr.add(hdr)
        c["rooms"] += 1
        for e in entities(A, hdr):
            if e["type"] == 2:
                c["special:%02X %s" % (e["sub"], SPECIAL.get(e["sub"], "?"))] += 1
            elif e["type"] == 3:
                c["candles"] += 1
            elif e["type"] in (4, 5, 6):
                c["pickups"] += 1
        try:
            W, H, g = grid(A.b, hdr)
            wc = sum(1 for row in g for b in row if b & 8)
            if wc:
                c["rooms with water"] += 1
                c["water cells"] += wc
        except Exception:  # noqa: BLE001 - census
            c["collision unread"] += 1
    ends = []
    for e in aria_bounds.ends(A):
        nkey = e["neighbour"]
        nh = rooms[nkey]
        W, H, g = grid(A.b, nh)
        nd = A.doors(nh)
        back = e["back"]
        st = door_cells(back, W, H)
        others = [d for d in nd if d["index"] != back["index"]]
        res = {}
        for k, kit in KITS.items():
            cells = walk(W, H, g, kit, st)
            res[k] = [d["index"] for d in others if door_cells(d, W, H) & cells]
        ents = Counter(SPECIAL.get(x["sub"], "special %02X" % x["sub"]) for x in entities(A, nh) if x["type"] == 2)
        wc = sum(1 for row in g for b in row if b & 8)
        first = lambda who: next((k for k in KITS if k.startswith(who) and res[k]), None)
        ends.append({"end": "%s-%s" % (aria_doors.name(e["room_key"]), e["side"]),
                     "area_room": SECTORS[e["room_key"][0]], "behind": aria_doors.name(nkey),
                     "behind_area": SECTORS[nkey[0]], "behind_size": [W, H], "behind_doors": len(nd),
                     "water_cells": wc, "objects": dict(ents), "reach": res,
                     "samus_first": first("samus"), "soma_first": first("soma")})
    rep = {"rom": "A2CE", "per_area": {k: dict(sorted(v.items())) for k, v in per.items()}, "ends": ends}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(rep, f, indent=1)
    for k, v in per.items():
        print("%-22s %s" % (k, dict(sorted(v.items()))))
    for e in ends:
        print("%-14s behind %s %-22s %dx%d doors %d water %4d samus:%-13s soma:%-16s %s" % (
            e["end"], e["behind"], e["behind_area"][:22], e["behind_size"][0], e["behind_size"][1], e["behind_doors"],
            e["water_cells"], e["samus_first"], e["soma_first"], e["objects"]))
    print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main(sys.argv)
