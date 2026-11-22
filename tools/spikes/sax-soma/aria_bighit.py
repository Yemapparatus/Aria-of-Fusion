#!/usr/bin/env python3
"""Lane S, round 6's third batch (docs/design/m12-sax-soma.md 16.1): what Aria does to Soma when a hit takes more than
a quarter of his maximum HP, on the ground. The yardstick for the mirror's sword knockback (the lead, 2026-11-21:
"Mimic Soma's sword attacks don't seem to knock back correctly").

    python3 tools/spikes/sax-soma/aria_bighit.py OUTDIR [MAXHP]

Read first (cvaos sub_08021654, code_080211F0.c; the hurt state's handler, code_08014548.s 0x0801B4A0-0x0801B9C8): a
hit stores its kind (+6 of the hit record, 0 for an enemy's touch) and the hitting entity's x (+8: the entity's +0x40);
a kind 0 hit whose cost is more than maxHP >> 2 becomes kind 1. Kind 0 on the ground is the flinch (state 12); kind
1, or any hit in the air, is the knockback (state 13: vx -1.5 px/f if the hitting entity's x is greater than his,
else +1.5, ax 1/128 against it, vy -2, ay -1/16; animation 17 or 16 by his facing; song 0x195).

This measures it, as tools/spikes/station/aria_hits.py measured the ground flinch (m5-station.md): a cold-boot image
into the castle corridor 00-00, Soma native; he walks RIGHT along the demo's route into the zombies of 00-03 with his
maximum HP and HP set to MAXHP (default 20: a zombie's 7 HP is then more than a quarter); his HP is put back after each
hit. Each hit: his place relative to the hit frame for 70 frames, speeds, Aria's animation, the state byte (+0xA),
and the zombie's x against his (the entity nearest him). Output OUTDIR/bighits.json. Emulator only.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
import sram_trace as T  # noqa: E402
import projconfig  # noqa: E402

ENT = 0x020004E4                        # Aria's player entity (as aria_hits.py)
HP, MAXHP, ROOM, GS = 0x0201327A, 0x0201327E, 0x0200009E, 0x02000010
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
WATCH = [(HP, 16), (ROOM, 16), (ENT + 0x40, 32), (ENT + 0x44, 32), (ENT + 0x48, 32), (ENT + 0x4C, 32),
         (ENT + 0x68, 32), (GS, 8), (CAM_X, 16), (CAM_Y, 16), (ENT + 0x0A, 8), (ENT + 0x58, 8)]


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def main():
    out = sys.argv[1]
    mhp = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(projconfig.BUILD, "station", "images-root"))
    img, info = C.build_variant("aria-corridor", units="all", cold_boot_arrival="aria:castle-corridor-00-00")
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows, hits = [], []
    try:
        t.until(3000, GS, 8, "==", 4)
        t.run(60)
        import subprocess
        import re
        o = subprocess.check_output([sys.executable, os.path.join(HERE, "..", "..", "layout.py"), "aria",
                                     "0x08639660"], text=True)
        lst_a = int(re.findall(r"0x[0-9A-Fa-f]{8}", o)[-1], 16)
        lst = t.mem(lst_a, 4 * 128)
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        t.write(MAXHP, 16, mhp)
        t.write(HP, 16, mhp)

        def step(keys, n):
            t.keys(keys)
            got, _ = t.frames(n, WATCH)
            for g in got:
                v = g["v"]
                rows.append({"f": g["frame"], "hp": v[0], "room": "%02d-%02d" % (v[1] & 0xFF, v[1] >> 8),
                             "x": s32(v[2]) / 65536.0 + v[8], "y": s32(v[3]) / 65536.0 + v[9],
                             "vx": s32(v[4]) / 65536.0, "vy": s32(v[5]) / 65536.0,
                             "anim": ptrs.index(v[6]) if v[6] in ptrs else None, "gs": v[7], "state": v[10],
                             "flags58": v[11], "keys": keys})
            for i in range(len(rows) - len(got), len(rows)):
                if i and rows[i]["hp"] < rows[i - 1]["hp"] and rows[i]["gs"] == 4:
                    return i
            return None

        def window(i):
            t.shot(os.path.join(out, "bighit-%02d-a.png" % len(hits)))
            t.keys("none")
            got_from = len(rows)
            step("none", 8)
            t.shot(os.path.join(out, "bighit-%02d-b.png" % len(hits)))
            step("none", 62)
            h = rows[i]
            pre = rows[i - 2:i]
            ground = all(abs(r["vy"]) < 1e-6 for r in pre) and len({r["y"] for r in pre}) == 1
            win = rows[i - 3:got_from + 70]
            hits.append({"frame": h["f"], "room": h["room"], "hp": [rows[i - 1]["hp"], h["hp"]], "maxhp": mhp,
                         "cost": rows[i - 1]["hp"] - h["hp"], "big": rows[i - 1]["hp"] - h["hp"] > (mhp >> 2),
                         "ground_before": ground, "x0": rows[i - 1]["x"], "facing58": rows[i - 1]["flags58"],
                         "track": [[r["f"] - h["f"], round(r["x"] - rows[i - 1]["x"], 3),
                                    round(r["y"] - rows[i - 1]["y"], 3), round(r["vx"], 4), round(r["vy"], 4),
                                    r["anim"], r["state"]] for r in win]})
            t.write(HP, 16, mhp)
            tr = hits[-1]["track"]
            print("hit", len(hits) - 1, h["room"], "ground" if ground else "AIR", "cost", hits[-1]["cost"],
                  "big", hits[-1]["big"], "dx at +30/+60:", tr[min(33, len(tr) - 1)][1], tr[-1][1], flush=True)

        k = 0
        while k < 2400 and len(hits) < 4:
            i = step("RIGHT", 6)
            k += 6
            if i is not None:
                window(i)
                k += 70
    finally:
        t.close()
    with open(os.path.join(out, "bighits.json"), "w") as f:
        json.dump(hits, f, indent=1)


if __name__ == "__main__":
    main()
