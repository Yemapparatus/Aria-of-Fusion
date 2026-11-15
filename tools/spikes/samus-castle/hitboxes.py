#!/usr/bin/env python3
"""samus-castle spike: every enemy's own hitbox against the 16 x 32 box her weapons assume (m5 section 36).

The lead, 2026-11-15: "Yes, I've noticed that and it does seem important". src/samus/weapons.c `enemy_box` gives
every Aria entity the same box -- her x +- 8 px, from 32 px above its position to its position -- where Aria
reads each entity's own, the four bytes at 0x03001A58 + 8 * ent[0x73] + 4 (an x offset, a y offset, a width and
a height, the first two signed), mirrored by the entity's +0x58 bits 6 and 7. That is what Aria's own box test
uses for the player's attack reaching an entity (cvaos sub_08041BDC, which calls sub_080417A0 with
0x03001A5C + 8 * ent[0x73]); the entry's **first** four bytes are the entity's attack box instead
(sub_08041864 compares one entity's +0 with another's +4).

    python3 tools/spikes/samus-castle/hitboxes.py [sector-room ...]

For each live entity in each room it prints Aria's own box and the assumed one, in Aria room pixels.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

OUT = os.path.join(L.OUT, "hitboxes")
TABLE = 0x03001A58
ROOMS = ((0, 0), (0, 2), (0, 5), (0, 9), (0, 10), (1, 3), (6, 10))


def s8(v):
    return v - 0x100 if v & 0x80 else v


def aria_box(t, ent):
    """The entity's own hurt box in Aria room pixels, as cvaos sub_080417A0 builds it."""
    idx = t.read(ent + 0x73, 8)
    b = t.mem(TABLE + 8 * idx + 4, 4)
    if b[2] == 1 or b[3] == 1:
        return None
    ex = L.sx(t.read(ent + 0x42, 16)) + t.read(L.CAM_X, 16)
    ey = L.sx(t.read(ent + 0x46, 16)) + t.read(L.CAM_Y, 16)
    f = t.read(ent + 0x58, 8)
    if f & 0x40:
        x1 = ex - s8(b[0]); x0 = x1 - b[2] + 1
    else:
        x0 = ex + s8(b[0]); x1 = x0 + b[2] - 1
    if f & 0x80:
        y1 = ey - s8(b[1]); y0 = y1 - b[3] + 1
    else:
        y0 = ey + s8(b[1]); y1 = y0 + b[3] - 1
    return {"idx": idx, "entry": list(b), "box": [x0, y0, x1, y1], "pos": [ex, ey], "flip": f & 0xC0}


PROJ = 0x02035800 + 0x960                   # her Fusion projectile array in the swap buffer, 16 x 0x20


def heights(aria, assumed):
    """A height her beam can pass at that is inside one box and outside the other: the two boxes differ most in
    where they sit, so a horizontal shot is the probe. Returns (inside its own box only, inside the assumed
    box only)."""
    own = [y for y in range(aria[1], aria[3] + 1) if not (assumed[1] <= y <= assumed[3])]
    ass = [y for y in range(assumed[1], assumed[3] + 1) if not (aria[1] <= y <= aria[3])]
    mid = lambda v: v[len(v) // 2] if v else None
    return mid(own), mid(ass)


GUN = 21                                    # px: her beam leaves her this far above her feet (measured)


def fire_through(t, ent, y, frames=48):
    """Her beam at one height, fired from her left towards a frozen enemy: does it lose HP?"""
    hp0 = t.read(ent + 0x34, 16)
    px, py = t.read(ent + 0x42, 16), t.read(ent + 0x46, 16)
    ex = L.sx(px) + t.read(L.CAM_X, 16)
    left = ex > 110                                    # stand on whichever side has room, and face it
    hx, face = (ex - 70, 0x10) if left else (ex + 70, 0x20)
    drops, seen, xs = 0, [], []
    for f in range(frames):
        t.write(ent + 0x42, 16, px)                    # frozen where it stands for the probe
        t.write(ent + 0x46, 16, py)
        t.write(ent + 0x2D, 8, 0)                      # its flash: Aria's own few frames of grace
        for k in (0x74, 0x75, 0x76, 0x78, 0x79, 0x7A):
            t.write(ent + k, 8, 0)                     # Aria's "this attack has already hit me" record
        t.write(L.SD + 0x16, 16, (hx + 64) * 4)        # hovering at the height whose beam passes through y
        t.write(L.SD + 0x18, 16, (y + GUN) * 4)
        t.write(L.SD + 0x1A, 16, 0)
        t.write(L.SD + 0x1C, 16, 0)
        t.write(L.SD + 0x12, 16, face)                 # mf gSamusData.direction
        t.write(L.EQ, 16, 900)
        t.cmd("keys B" if f % 6 == 0 else "keys none")
        t.run(1)
        for i in range(16):
            pr = PROJ + i * 0x20
            if t.read(pr, 8) & 1 and t.read(pr + 0x0F, 8) not in (15, 16, 17):
                seen.append(t.read(pr + 0x08, 16) / 4.0)
                xs.append(t.read(pr + 0x0A, 16) / 4.0 - 64)
        hp = t.read(ent + 0x34, 16)
        if hp < hp0:
            drops += 1
        t.write(ent + 0x34, 16, hp0)                   # keep it alive for the whole probe
    t.cmd("keys none")
    return {"height": y, "frames it lost HP": drops, "shot heights": sorted(set(seen))[:4],
            "shots reached x": [min(xs), max(xs)] if xs else None}


def reach(rooms):
    """Her reach against each box: a point Aria's box holds and the assumed one does not, and the other way."""
    img, _ = L.build("hitboxes-reach", "samus")
    s = L.Sess(img, OUT, "reach", timeout=90)
    res = {}
    try:
        if not L.wait_play(s.t, True):
            raise SystemExit("never reached play")
        for sec, rm in rooms:
            if not L.goto(s, True, sec, rm, 120, 120):
                continue
            s.t.write(0x0201327A, 16, 900)
            s.t.write(L.SD + 5, 8, 0xFF)
            L.give_kit(s.t)
            s.t.run(40)
            rows = []
            for e in range(0x1B, 0x49):
                ent = L.P0 + e * 0x84
                if not s.t.read(ent, 32) or s.t.read(ent + 0x34, 16) <= 0:
                    continue
                a = aria_box(s.t, ent)
                if not a:
                    continue
                ex = L.sx(s.t.read(ent + 0x42, 16)) + s.t.read(L.CAM_X, 16)
                ey = L.sx(s.t.read(ent + 0x46, 16)) + s.t.read(L.CAM_Y, 16)
                assumed = [ex - 8, ey - 32, ex + 8, ey]
                only_aria, only_assumed = heights(a["box"], assumed)
                row = {"slot": e, "aria": a["box"], "assumed": assumed,
                       "hp": s.t.read(ent + 0x34, 16), "f72": s.t.read(ent + 0x72, 8)}
                if only_aria is not None:
                    row["through its own box only"] = fire_through(s.t, ent, only_aria)
                if only_assumed is not None:
                    row["through the assumed box only"] = fire_through(s.t, ent, only_assumed)
                rows.append(row)
                print("  %02d-%02d slot %02X aria %s assumed %s\n      own only %s\n      assumed only %s"
                      % (sec, rm, e, a["box"], assumed, row.get("through its own box only"),
                         row.get("through the assumed box only")))
                if len(rows) >= 3:
                    break
            res["%02d-%02d" % (sec, rm)] = rows
    finally:
        s.close()
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    args = [a for a in sys.argv[1:] if a != "reach"]
    rooms = [tuple(int(v) for v in a.split("-")) for a in args] or list(ROOMS)
    if "reach" in sys.argv[1:]:
        res = reach(rooms)
        with open(os.path.join(OUT, "reach.json"), "w") as f:
            json.dump(res, f, indent=1, default=str)
        print("->", os.path.join(OUT, "reach.json"))
        return
    img, _ = L.build("hitboxes-samus", "samus")
    s = L.Sess(img, OUT, "boxes", timeout=90)
    res = {}
    try:
        if not L.wait_play(s.t, True):
            raise SystemExit("never reached play")
        for sec, rm in rooms:
            if not L.goto(s, True, sec, rm, 120, 120):
                res["%02d-%02d" % (sec, rm)] = {"error": "unreachable"}
                print("%02d-%02d unreachable" % (sec, rm))
                continue
            s.t.write(0x0201327A, 16, 900)
            s.t.write(L.SD + 5, 8, 0xFF)
            s.t.run(60)
            rows = []
            for e in range(0x1B, 0x49):
                ent = L.P0 + e * 0x84
                if not s.t.read(ent, 32) or s.t.read(ent + 0x34, 16) <= 0:
                    continue
                a = aria_box(s.t, ent)
                ex = L.sx(s.t.read(ent + 0x42, 16)) + s.t.read(L.CAM_X, 16)
                ey = L.sx(s.t.read(ent + 0x46, 16)) + s.t.read(L.CAM_Y, 16)
                rows.append({"slot": e, "hp": s.t.read(ent + 0x34, 16), "dna": s.t.read(ent + 0x36, 16),
                             "f72": s.t.read(ent + 0x72, 8), "assumed": [ex - 8, ey - 32, ex + 8, ey],
                             "aria": a})
                print("  %02d-%02d slot %02X hp %-5d dna %3d +72 %02X  assumed %-22s aria %-24s %s"
                      % (sec, rm, e, rows[-1]["hp"], rows[-1]["dna"], rows[-1]["f72"],
                         rows[-1]["assumed"], a and a["box"], a and ("entry %s" % a["entry"])))
            res["%02d-%02d" % (sec, rm)] = rows
    finally:
        s.close()
    with open(os.path.join(OUT, "boxes.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print("->", os.path.join(OUT, "boxes.json"))


if __name__ == "__main__":
    main()
