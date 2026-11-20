#!/usr/bin/env python3
"""doppelganger spike (research only, docs/design/m10-doppelganger.md): what Aria does when Soma's equipment bytes
change in play, and what its SOULSET page leaves free. The soma-combat lab's image (New as Soma, a castle room).

    python3 tools/spikes/doppelganger/castle_probe.py [what ...]     what: stats map blue page select

Outputs under build/doppelganger/castle-probe/ (git-ignored): result.json and screenshots. One tracer session (under
60 s). Vanilla addresses throughout; nothing here writes ROM bytes anywhere.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

PB = L.ARIA_PLAYER
ATK, DEF, STATS = 0x020131EE, 0x020131F0, 0x020131F2
MAPPTR = 0x02000088          # gEwramData->unk_60 +0x28 (the in-game update's SELECT test reads [r7, #0x28])
BLUE_ENTS = 0x02013144       # activeBlueSoulEntities[8]


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def figures(t):
    return {"atk": s16(t.read(ATK, 16)), "def": s16(t.read(DEF, 16)),
            "stats": [s16(t.read(STATS + 2 * i, 16)) for i in range(4)],
            "eq": t.mem(PB + 0x0C, 6).hex()}


def main():
    what = sys.argv[1:] or ["stats", "map", "blue", "page"]
    lab = L.Lab("castle-probe", None, variant="lab-spear")
    lab.out = os.path.join(L.OUT, "..", "doppelganger", "castle-probe")
    os.makedirs(lab.out, exist_ok=True)
    t, res = lab.t, {}
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        t.run(20)
        res["start"] = figures(t)
        if "stats" in what:
            for w in (1, 5, 10):
                t.write(PB + 0x58 + w, 8, 1)
            t.write(PB + 0x93 + 3, 8, 1)
            t.write(PB + 0x0C, 8, 10)
            seq = []
            for f in range(3):
                t.run(1)
                seq.append(figures(t))
            res["weapon10"] = seq
            t.write(PB + 0x10, 8, 3)
            t.run(2)
            res["armour3"] = figures(t)
            # a stat yellow soul: try yellow bytes 1..4, each owned (nibble byte - 1)
            ys = []
            for y in range(1, 6):
                t.write(PB + 0x112 + (y - 1) // 2, 8, 0x11)
                t.write(PB + 0x0F, 8, y)
                t.run(2)
                ys.append([y, figures(t)])
            res["yellow"] = ys
            t.write(PB + 0x0F, 8, 0)
            t.run(2)
            res["yellow0"] = figures(t)
        if "map" in what:
            res["mapptr"] = "%08X" % t.read(MAPPTR, 32)
        if "blue" in what:
            # Giant Bat (blue 2): owned (nibble 1), equipped, R
            t.write(PB + 0xF8, 8, 0x11)
            t.write(PB + 0x0E, 8, 2)
            t.write(PB + 0x20, 16, 300)     # MP
            t.run(5)
            t.keys("R")
            t.run(3)
            t.keys("none")
            t.run(40)
            res["bat_on"] = {"ents": t.mem(BLUE_ENTS, 32).hex(), "pl": t.mem(L.ENT, 0x20).hex()}
            t.shot(os.path.join(lab.out, "bat-on.png"))
            t.write(PB + 0x0E, 8, 3)        # Black Panther in its place
            rows = []
            for f in range(30):
                t.run(1)
                rows.append(t.mem(BLUE_ENTS, 32).hex())
            res["bat_swapped"] = rows
            t.shot(os.path.join(lab.out, "bat-swapped.png"))
        if "page" in what:
            t.keys("START")
            t.run(2)
            t.keys("none")
            t.run(60)
            t.keys("A")
            t.run(2)
            t.keys("none")
            t.run(60)
            t.shot(os.path.join(lab.out, "soulset.png"))
            m0 = t.mem(0x0600E000, 0x800)
            m1 = t.mem(0x0600E800, 0x800)
            e0 = [int.from_bytes(m0[i:i + 2], "little") for i in range(0, 0x800, 2)]
            e1 = [int.from_bytes(m1[i:i + 2], "little") for i in range(0, 0x800, 2)]
            res["bg0_tiles"] = sorted(set(e & 0x3FF for e in e0))
            res["bg1_tiles_max"] = max(e & 0x3FF for e in e1)
            res["bg0_rows01"] = ["%04X" % e for e in e0[:64]]
            res["bg0cnt"] = "%04X" % t.read(0x04000008, 16)
            res["bg1cnt"] = "%04X" % t.read(0x0400000A, 16)
            v = t.mem(0x06004000, 0x4000)
            res["vram_4000_nonzero_tiles"] = [i for i in range(0x200) if any(v[32 * i:32 * i + 32])]
            res["page"] = t.mem(0x02000F34, 0x40).hex()
        if "select" in what:
            t.keys("B")
            t.run(2)
            t.keys("none")
            t.run(30)
            t.keys("B")
            t.run(2)
            t.keys("none")
            t.run(60)
            t.keys("SELECT")
            t.run(2)
            t.keys("none")
            t.run(40)
            t.shot(os.path.join(lab.out, "select.png"))
            res["after_select_gs"] = t.read(0x02000010, 8)
    finally:
        lab.close()
    with open(os.path.join(lab.out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1)[:6000])


if __name__ == "__main__":
    main()
