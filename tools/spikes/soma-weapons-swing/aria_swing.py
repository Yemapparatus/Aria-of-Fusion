#!/usr/bin/env python3
"""Lane W, piece W2 (docs/design/m8-soma-weapons.md): Aria's swings measured in the castle, weapon by weapon.

For each weapon id: New as Soma, a hand-over to 03-23, the weapon put in his hands (Aria's equipped-weapon byte), a
warm-up swing, then one swing in the stance asked for (ground, crouched or in the air, facing left or right); for 64
frames from the press: his state, animation (index in Aria's animation list), entry and tick, his whole-pixel place
and flip; every live entity with its update function, place, flip (+0x58), sprite slot and frame (+0x64, +0x65),
collision bytes (+0x70..+0x73) and its two boxes in the IWRAM box table (0x03001A58 + 8 * (+0x73): attack box x, y,
w, h, then the hurt box), as Aria's overlap test (cvaos sub_08041688) reads them.

    python3 tools/spikes/soma-weapons-swing/aria_swing.py ID [ID ...] [--tag T] [--stance ground|crouch|air] [--right]
Writes build/soma-weapons-swing/<tag>/aria.json. One tracer session (under 60 s for about 8 weapons).
"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
sys.path.insert(0, os.path.join(HERE, "..", "soma-weapons-draw"))
import lab as L  # noqa: E402
import model as M  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "..", "build", "soma-weapons-swing")
BOXES = 0x03001A58


def ents(t):
    boxes = t.mem(BOXES, 8 * 64)
    out = []
    for i in range(0, 64):
        b = t.mem(L.ENT + i * 0x84, 0x84)
        upd = int.from_bytes(b[0:4], "little")
        if not upd:
            continue
        bi = b[0x73]
        out.append({"slot": i, "upd": "%08X" % upd, "x": struct.unpack_from("<h", b, 0x42)[0],
                    "y": struct.unpack_from("<h", b, 0x46)[0], "fx": struct.unpack_from("<H", b, 0x40)[0],
                    "flip": b[0x58], "spr": b[0x64], "frame": b[0x65], "c70": b[0x70:0x74].hex(),
                    "hit": list(struct.unpack_from("<bbBB", boxes, 8 * bi)) if bi < 64 else None,
                    "hurt": list(struct.unpack_from("<bbBB", boxes, 8 * bi + 4)) if bi < 64 else None,
                    "hp": struct.unpack_from("<h", b, 0x2A)[0]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", type=int, nargs="+")
    ap.add_argument("--tag", default="aria")
    ap.add_argument("--stance", default="ground", choices=("ground", "crouch", "air"))
    ap.add_argument("--right", action="store_true")
    ap.add_argument("--frames", type=int, default=64)
    ap.add_argument("--air-delay", type=int, default=6, help="frames after A before B")
    a = ap.parse_args()
    rom = open(L.C.rom("aria"), "rb").read()
    lab = L.Lab("w2-" + a.tag, None, variant="lab-w1")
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
        # two warm-up swings, not kept: the Knife while the arrival settles, then the first weapon asked for (the first
        # weapon written after the hand-over is often not taken by the next swing: measured, it swings the Knife)
        for k, wid in enumerate([-1, a.ids[0]] + a.ids):
            warm = k < 2
            wid = max(wid, 0)
            for _ in range(10):
                lab.equip(wid)
                if t.read(L.A_WEAPON, 8) == wid:
                    break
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
            t.keys("DOWN" if a.stance == "crouch" else "none")
            t.run(60)
            if a.stance == "air":
                t.keys("A")
                t.run(a.air_delay)
            rows = []
            hold = {"ground": "none", "crouch": "DOWN", "air": "A"}[a.stance]
            for f in range(a.frames):
                k = ("DOWN+B" if a.stance == "crouch" else "A+B" if a.stance == "air" else "B") if f < 2 else hold
                t.keys(k)
                t.run(1)
                r = lab.aria_row()
                e = t.mem(L.ENT, 0x84)
                del r["e"]
                r.update(f=f, px=struct.unpack_from("<h", e, 0x42)[0], py=struct.unpack_from("<h", e, 0x46)[0],
                         ents=ents(t))
                rows.append(r)
                if f in (4, 10, 16):
                    t.shot(os.path.join(out, "w%02d-%02d.png" % (wid, f)))
            if not warm:
                res[wid] = rows
            t.keys("none")
            t.run(40)
    finally:
        lab.close()
    with open(os.path.join(out, "aria.json"), "w") as fh:
        json.dump(res, fh, indent=0)
    for wid, rows in res.items():
        print("weapon", wid, M.name(rom, wid))
        last = None
        for r in rows:
            ws = [(e["slot"], e["upd"][-6:], e["x"] - r["px"], e["y"] - r["py"], e["flip"], e["frame"], e["hit"])
                  for e in r["ents"] if e["slot"] > 0 and e["hit"] and (e["hit"][2] > 1 or e["hit"][3] > 1)
                  and not int(e["c70"][4:6], 16) & 2]
            k = (r["state"], r["anim"], str(ws))
            if k != last:
                print("  f%2d st%d anim%s e%d y%d" % (r["f"], r["state"], r["anim"], r["entry"], r["py"]),
                      "player hit", [e["hit"] for e in r["ents"] if e["slot"] == 0], ws)
                last = k


if __name__ == "__main__":
    main()
