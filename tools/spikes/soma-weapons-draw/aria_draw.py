#!/usr/bin/env python3
"""Lane W, piece W1 (docs/design/m8-soma-weapons.md): how Aria draws a weapon's swing, measured, and set beside what
Aria's own data says it should draw.

For each weapon id given: New as Soma, a hand-over to 03-23, the weapon put in his hands (Aria's equipped-weapon byte),
facing left, B pressed once; for 48 frames from the press: every OAM entry that is not his body (tile 0x390) with its
place relative to his body's first part, its tile relative to the weapon sheet's first VRAM tile, palette row,
priority, flips, its index against his body's; the weapon entity (the slot whose draw function is Aria's sprite draw)
with its animation number and entry; OBJ palette row 1's 15 colours; and whether each entry's pixels equal the sheet in
the ROM at the part's place (an address comparison only: no ROM bytes are written anywhere).
The prediction from the data (weapons.py's model): the weapon record +0x13 sprite, +0x14 animation, +0x15 palette;
the sprite's animation entries {frame, duration}; each frame's parts {x, y, tile x, tile y, w, h, shape|size<<4}.

    python3 tools/spikes/soma-weapons-draw/aria_draw.py ID [ID ...] [--tag T] [--crouch] [--right]
Writes build/soma-weapons-draw/<tag>/aria.json. One tracer session (under 60 s for about 8 weapons).
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
sys.path.insert(0, HERE)
import lab as L  # noqa: E402
from aria_dump import oam_entries  # noqa: E402
import model as M  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "..", "build", "soma-weapons-draw")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", type=int, nargs="+")
    ap.add_argument("--tag", default="aria")
    ap.add_argument("--crouch", action="store_true")
    ap.add_argument("--right", action="store_true")
    a = ap.parse_args()
    rom = open(L.C.rom("aria"), "rb").read()
    lab = L.Lab("w1-" + a.tag, None, variant="lab-w1")
    t, res = lab.t, {}
    out = os.path.join(OUT, a.tag)
    os.makedirs(out, exist_ok=True)
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        for _ in range(900):
            if t.read(L.F.A_GS, 8) == 4 and t.mem(L.ENT, 0x84)[0x0A] in (0, 1):
                break
            t.run(1)
        t.run(30)
        for wid in [-1] + a.ids:     # -1: a warm-up swing with the Knife, while the arrival settles (not kept)
            warm = wid < 0
            wid = max(wid, 0)
            for _ in range(10):         # the first write after the hand-over can be undone by the arrival: write again
                lab.equip(wid)
                if t.read(L.A_WEAPON, 8) == wid:
                    break
            # facing left: a short step right, then 30 frames left. Facing right: 40 frames left, then a 3-frame turn
            # to the right (walking right from 03-23's arrival reaches the crossing to the station)
            if a.right:
                t.keys("LEFT")
                t.run(40)
                t.keys("RIGHT")
                t.run(3)
            else:
                t.keys("RIGHT")
                t.run(4)
                t.keys("LEFT")
                t.run(30)
            t.keys("DOWN" if a.crouch else "none")
            t.run(60)
            rows = []
            print("weapon byte", t.read(L.A_WEAPON, 8), "state", t.mem(L.ENT, 0x84)[0x0A], "gs", t.read(L.F.A_GS, 8))
            key = ("DOWN+B" if a.crouch else "B")
            for f in range(48):
                t.keys(key if f < 2 else ("DOWN" if a.crouch else "none"))
                t.run(1)
                oam = oam_entries(t.mem(0x07000000, 1024))
                body = [e for e in oam if e["tile"] == 0x390]
                b = body[0] if body else None
                wents = []
                for i in range(1, 32):
                    blk = t.mem(L.ENT + i * 0x84, 0x84)
                    if int.from_bytes(blk[0:4], "little") and blk[0x64] != 0xFF:
                        wents.append({"slot": i, "upd": "%08X" % int.from_bytes(blk[0:4], "little"),
                                      "sprite_idx": blk[0x64], "frame": blk[0x65], "flip": blk[0x58],
                                      "x": int.from_bytes(blk[0x42:0x44], "little", signed=True),
                                      "y": int.from_bytes(blk[0x46:0x48], "little", signed=True),
                                      "pal5a": blk[0x5A], "prio5c": blk[0x5C], "b5b": blk[0x5B], "b59": blk[0x59],
                                      "angle": int.from_bytes(blk[0x1C:0x20], "little", signed=True),
                                      "t": blk[0x0D], "fx": int.from_bytes(blk[0x40:0x42], "little"), "fy": int.from_bytes(blk[0x44:0x46], "little"), "sx": int.from_bytes(blk[0x42:0x44], "little", signed=True),
                                      "sy": int.from_bytes(blk[0x46:0x48], "little", signed=True)})
                other = []
                for e in oam:
                    if 0x390 <= e["tile"] < 0x410 or e["y"] >= 160 or not b:
                        continue
                    if not (0x200 <= e["tile"] < 0x390):
                        continue
                    w, h = M.dims(e["shape"], e["size"])
                    aff = None
                    if e["a0"] & 0x100:
                        m = (e["a1"] >> 9) & 31
                        raw = t.mem(0x07000000, 1024)
                        v = [raw[(m * 4 + j) * 8 + 6] | raw[(m * 4 + j) * 8 + 7] << 8 for j in range(4)]
                        aff = {"m": m, "double": bool(e["a0"] & 0x200), "abcd": [q - 65536 if q >= 32768 else q for q in v]}
                    px = b"".join(bytes(t.mem(0x06010000 + (e["tile"] + 32 * r) * 32, w * 4)) for r in range(h // 8))
                    other.append({"i": e["i"], "tile": e["tile"], "pal": e["pal"], "prio": e["prio"],
                                  "shape": e["shape"], "size": e["size"], "hflip": e["hflip"],
                                  "vflip": (e["a1"] >> 13) & 1, "mode": (e["a0"] >> 10) & 3,
                                  "dx": (e["x"] if e["x"] < 256 else e["x"] - 512) - (b["x"] if b["x"] < 256 else b["x"] - 512),
                                  "dy": (e["y"] if e["y"] < 192 else e["y"] - 256) - (b["y"] if b["y"] < 192 else b["y"] - 256),
                                  "px": hashlib.sha1(px).hexdigest()[:12], "aff": aff,
                                  "sx": e["x"], "sy": e["y"], "found": M.find_in_sheet(rom, wid, px, w, h)})
                ent = t.mem(L.ENT, 0x84)
                rows.append({"f": f, "body_i": b["i"] if b else None, "body_hflip": b["hflip"] if b else None,
                             "state": ent[0x0A], "anim": ent[0x6D], "pfx": int.from_bytes(ent[0x40:0x42], "little"),
                             "pfy": int.from_bytes(ent[0x44:0x46], "little"), "other": other, "wents": wents,
                             "pal1": t.mem(0x05000220, 32).hex()})
                if f in (3, 8, 14, 22):
                    t.shot(os.path.join(out, "w%02d-%02d.png" % (wid, f)))
            if not warm:
                res[wid] = rows
            t.keys("none")
            t.run(30)
    finally:
        lab.close()
    with open(os.path.join(out, "aria.json"), "w") as fh:
        json.dump(res, fh, indent=0)
    for wid, rows in res.items():
        print("weapon", wid, M.name(rom, wid), "pal1 ok" if rows[5]["pal1"] == M.palette(rom, wid).hex() else "pal1 DIFF")
        last = None
        for r in rows:
            k = str([(o["shape"], o["size"], o["dx"], o["dy"], o["hflip"], o["vflip"], o["pal"], o["prio"],
                      o["i"] > (r["body_i"] or 0), o["found"]) for o in r["other"]])
            if k != last:
                print("  f%2d st%d anim%d" % (r["f"], r["state"], r["anim"]), k,
                      [(w["slot"], w["frame"], w["flip"]) for w in r["wents"]][:3])
                last = k


if __name__ == "__main__":
    main()
