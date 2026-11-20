#!/usr/bin/env python3
"""soma-mode spike (research only): what Aria shows and plays when the Hippogryph's rise meets a ceiling (the lead,
2026-11-20: "Hippogryph is missing the head bonk animation and sound"; m8-soma-engine-r5.md 11; m8-soma-mode.md 42
built the stop itself, state 6 and animation 37).

The soma-combat lab's image: New as Soma, every ability soul owned and on (as hippo.py), a hand-over to the castle
room of ARRIVAL (default 0x8001, whose ceiling the rise meets), a step LEFT; then SCRIPT (default UP:2,UP+L:2,none:70).
Per frame: his state (+0x0A), animation, place, the song headers of Aria's players 2-6 (as sound_probe.py) as song ids,
and every entity slot not in use before the script (update pointer, place relative to him, its animation pointer).
Writes build/soma-combat/hippo-bonk/bonk.json (ids, pointers, places and counts only).

    python3 tools/spikes/soma-mode/hippo_bonk.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from sound_probe import INFO, SONGS  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402

SLOT, NSLOT = 0x84, 0xE0


def main():
    arrival = int(os.environ.get("ARRIVAL", "0x8001"), 0)
    script = os.environ.get("SCRIPT", "UP:2,UP+L:2,none:70")
    steps = [(k, int(n)) for k, n in (s.split(":") for s in script.split(","))]
    lab = L.Lab(os.environ.get("TAG", "hippo-bonk"), None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    tab = SONGS + lab.delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    t = lab.t
    rows = []
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        for o, v in ((0x02013392, 0x11), (0x02013393, 0x11), (0x02013394, 0x11), (0x02013396, 0x3F)):
            t.write(o, 8, v)
        t.keys(os.environ.get("STEP", "LEFT"))
        t.run(int(os.environ.get("STEP_N", "40")))
        t.keys("none")
        t.run(30)
        m = bytes(t.mem(L.ENT, NSLOT * SLOT))
        before = {i for i in range(1, NSLOT) if int.from_bytes(m[i * SLOT:i * SLOT + 4], "little")}
        f = 0
        for k, n in steps:
            t.keys(k)
            for _ in range(n):
                t.run(1)
                r = lab.aria_row()
                hdr = [ids.get(t.read(INFO[p], 32), None) for p in range(2, 7)]
                st = [t.read(INFO[p] + 4, 32) for p in range(2, 7)]
                m = bytes(t.mem(L.ENT, NSLOT * SLOT))
                new = []
                for i in range(1, NSLOT):
                    b = m[i * SLOT:(i + 1) * SLOT]
                    u = int.from_bytes(b[0:4], "little")
                    if u and i not in before:
                        new.append((i, "%08X" % u, round(int.from_bytes(b[0x40:0x44], "little", signed=True) / 65536
                                                         - r["x"], 1),
                                    round(int.from_bytes(b[0x44:0x48], "little", signed=True) / 65536 - r["y"], 1),
                                    "%08X" % int.from_bytes(b[0x68:0x6C], "little"),
                                    int.from_bytes(b[0x42:0x44], "little", signed=True),
                                    int.from_bytes(b[0x46:0x48], "little", signed=True), b[0x58], b[0x6E], b[0x6F],
                                    b[0x49]))
                oam = [o for o in oam_entries(bytes(t.mem(0x07000000, 0x400)))] if 6 <= f <= 40 else []
                if f == 9:
                    tile_c1 = bytes(t.mem(0x06010000 + 0xC1 * 32, 32)).hex()
                    row6 = bytes(t.mem(0x05000200 + 6 * 32, 32)).hex()
                rows.append({"oam": oam, "f": f, "k": k, "state": r["state"], "anim": r["anim"], "x": r["x"], "y": r["y"],
                             "vy": r["vy"], "songs": hdr, "busy": [bool(s & 0xFFFF) and not s & 0x80000000 for s in st],
                             "new": new})
                f += 1
        t.keys("none")
        t.shot(os.path.join(lab.out, "end.png"))
    finally:
        lab.close()
    sheet = img[0x081C15F8 + lab.delta - 0x08000000:][:0x200 * 16]
    tb = bytes.fromhex(tile_c1)
    hits = [(o // 0x200, (o % 0x200) // 32) for o in range(0, len(sheet) - 32, 32) if sheet[o:o + 32] == tb]
    print("tile 0xC1 in the common sheet at (row, col):", hits, "nonzero", sum(1 for b in tb if b))
    lab.save("bonk.json", {"script": script, "rows": rows, "sheet_hits": hits, "row6_live": row6})
    for r in rows:
        if r["oam"]:
            print("F", r["f"], "debris", [(e[0], e[5], e[6], "f58=%02X" % e[7], e[8], e[9], e[10]) for e in r["new"]
                                          if e[1].endswith("330F5")])
            for o in r["oam"]:
                print("   oam", o["i"], "tile", hex(o["tile"]), "pal", o["pal"], "shape", o["shape"], "size", o["size"],
                      "hf", o["hflip"], "vf", (o["a1"] >> 13) & 1, "x", o["x"], "y", o["y"], "prio", o["prio"])
    prev = None
    for r in rows:
        key = (r["state"], r["anim"], tuple(r["songs"]), tuple(r["busy"]), tuple((e[0], e[1]) for e in r["new"]))
        if key != prev:
            print(r["f"], r["k"], "st", r["state"], "anim", r["anim"], "y %.1f vy %.3f" % (r["y"], r["vy"]), "songs",
                  r["songs"], r["busy"], "new", r["new"])
            prev = key


if __name__ == "__main__":
    main()
