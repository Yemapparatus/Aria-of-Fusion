#!/usr/bin/env python3
"""What Aria does to Soma when he is hit (docs/design/m5-station.md 2): the yardstick for the station.

    python3 tools/spikes/station/aria_hits.py PLAN OUTDIR

A cold-boot image into the castle corridor 00-00 (Soma native, as tools/spikes/soma-life/aria_measure.py). Soma walks
the demo's castle route (00-00, 00-03, 00-05, 00-36, on into 00-06) with a key plan; his HP is put back to 320 after
each hit so that he lives. Logged every frame: room, his entity's x, y (16.16 px), velocities, animation index (Aria's
list, vanilla 0x08639660) and HP. Each hit (HP falls) opens a window of 70 frames: positions relative to the hit
frame, whether he was on the ground the frame before (vertical speed 0 and the same y two frames running), and
screenshots at the hit and 8 frames later. Output: OUTDIR/hits.json and PNGs.

Plans: ground   RIGHT only (contact on the ground)
       air      RIGHT with A pressed 18 frames in every 24 (jumps into what comes)
       wait     the route to 00-05's pool with A taps, then stand at x where mermen fire, then 00-36 and 00-06
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
import sram_trace as T  # noqa: E402
import projconfig  # noqa: E402

ENT = 0x020004E4
HP, ROOM, GS = 0x0201327A, 0x0200009E, 0x02000010
WATCH = [(HP, 16), (ROOM, 16), (ENT + 0x40, 32), (ENT + 0x44, 32), (ENT + 0x48, 32), (ENT + 0x4C, 32),
         (ENT + 0x68, 32), (GS, 8), (0x0200A09A, 16), (0x0200A09E, 16)]
# x and y are the entity's screen position; the camera's (0x0200A09A, 0x0200A09E, as tools/emu_checks/demo_world.py
# a_x) is added, so the figures below are room pixels.


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def main():
    plan, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(projconfig.BUILD, "station", "images-root"))
    img, info = C.build_variant("aria-corridor", units="all", cold_boot_arrival="aria:castle-corridor-00-00")
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows, hits = [], []
    lst_a = int(info["aria_delta"], 16) + 0x08639660 if "aria_delta" in info else None
    try:
        t.until(3000, GS, 8, "==", 4)
        t.run(60)
        if lst_a is None:
            import subprocess
            o = subprocess.check_output([sys.executable, os.path.join(HERE, "..", "..", "layout.py"), "aria",
                                         "0x08639660"], text=True)
            import re
            lst_a = int(re.findall(r"0x[0-9A-Fa-f]{8}", o)[-1], 16)
        lst = t.mem(lst_a, 4 * 128)
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]

        def step(keys, n):
            t.keys(keys)
            got, _ = t.frames(n, WATCH)
            for g in got:
                v = g["v"]
                rows.append({"f": g["frame"], "hp": v[0], "room": "%02d-%02d" % (v[1] & 0xFF, v[1] >> 8),
                             "x": s32(v[2]) / 65536.0 + v[8], "y": s32(v[3]) / 65536.0 + v[9], "vx": s32(v[4]) / 65536.0,
                             "vy": s32(v[5]) / 65536.0, "anim": ptrs.index(v[6]) if v[6] in ptrs else None,
                             "gs": v[7], "keys": keys})
            # a hit in this chunk: the first frame whose HP is below the frame before
            for i in range(len(rows) - len(got), len(rows)):
                if i and rows[i]["hp"] < rows[i - 1]["hp"] and rows[i]["gs"] == 4:
                    return i
            return None

        def window(i, tag):
            t.shot(os.path.join(out, "hit-%02d-%s-a.png" % (len(hits), tag)))
            t.keys("none")
            got_from = len(rows)
            step("none", 8)
            t.shot(os.path.join(out, "hit-%02d-%s-b.png" % (len(hits), tag)))
            step("none", 62)
            h = rows[i]
            pre = rows[i - 2:i]
            ground = all(abs(r["vy"]) < 1e-6 for r in pre) and len({r["y"] for r in pre}) == 1
            win = rows[i - 3:got_from + 70]
            hits.append({"tag": tag, "frame": h["f"], "room": h["room"], "hp": [rows[i - 1]["hp"], h["hp"]],
                         "ground_before": ground, "x0": rows[i - 1]["x"], "y0": rows[i - 1]["y"],
                         "keys": rows[i - 1]["keys"],
                         "track": [[r["f"] - h["f"], round(r["x"] - rows[i - 1]["x"], 3),
                                    round(r["y"] - rows[i - 1]["y"], 3), round(r["vx"], 4), round(r["vy"], 4),
                                    r["anim"]] for r in win]})
            t.write(HP, 16, 320)
            print("hit", len(hits) - 1, tag, h["room"], "ground" if ground else "AIR", "dx/dy at +30:",
                  hits[-1]["track"][min(33, len(hits[-1]["track"]) - 1)][1:3], flush=True)

        def walk(keys, n, tap=None, th=18, tr=6, tag="", limit=20):
            k = 0
            while k < n and len(hits) < limit:
                kk = keys
                if tap and k % (th + tr) < th:
                    kk = keys + "+" + tap
                m = 1 if tap else 6
                i = step(kk, m)
                k += m
                if i is not None:
                    window(i, tag)
                    k += 70

        if plan == "ground":
            walk("RIGHT", 2400, tag="ground", limit=6)
        elif plan == "air":
            walk("RIGHT", 2400, tap="A", th=18, tr=6, tag="air", limit=8)
        elif plan == "wait":
            walk("RIGHT", 300, tag="r")
            walk("RIGHT", 1500, tap="A", tag="r")
            for _ in range(6):
                walk("none", 120, tag="stand")
            walk("RIGHT", 900, tap="A", tag="r2")
            walk("RIGHT", 900, tag="r3")
    finally:
        t.close()
    with open(os.path.join(out, "hits.json"), "w") as f:
        json.dump(hits, f)
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    print("rooms", sorted({r["room"] for r in rows}))


if __name__ == "__main__":
    main()
