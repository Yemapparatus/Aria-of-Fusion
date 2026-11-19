#!/usr/bin/env python3
"""soma-mode spike (research only): the lead's fourth playtest notes of 2026-11-19 (docs/design/m8-soma-mode.md 57).
Each probe is one tracer session on the image the soma-fixes-1118 check builds (MARS base, the playtest options):
New as SOMA, the journey to the station, then a door load by Fusion (soma_walker.warp). Outputs under build/probe-*/.

    python3 tools/spikes/soma-mode/notes_1119b.py cocoonjump   # Sector 2 room 46's Zoro cocoons (DOOR=68: room 30's): each dropped onto, then A;
                                                              # his y, vy, standingStatus and pose frame by frame
                                                              # (MUT=a unit define, e.g. SOMA_MUT_COCOON_JUMP)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_walker as SW  # noqa: E402
from emu_checks.soma_quarantine_bay import build_image  # noqa: E402
import sram_trace as T  # noqa: E402

SD = 0x03001250                 # gSamusData: +1 pose, +5 invincibility, +0xA x, +0xC y, +0x12 standingStatus
SOMA_VY = 0x03006010


def spr(t, sid):
    r = []
    for i in range(24):
        a = 0x03000140 + 0x38 * i; s = bytes(t.mem(a, 0x38))
        if s[0] & 1 and s[0x1D] == sid:
            hb = [int.from_bytes(s[k:k + 2], "little", signed=True) for k in (0xA, 0xC, 0xE, 0x10)]
            r.append({"slot": i, "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "pose": s[0x24], "ssc": s[0x25],
                      "hb": hb, "st": s[0] | s[1] << 8, "sos": s[0x33]})
    return r


def put(t, x, y):
    t.write(SD + 0xA, 16, x); t.write(SD + 0xC, 16, y)
    t.write(0x03006004, 32, x << 8); t.write(0x03006008, 32, y << 8); t.write(SOMA_VY, 32, 0)


def row(t):
    vy = t.read(SOMA_VY, 32); vy = vy - (1 << 32) if vy & 0x80000000 else vy
    return (t.read(SD + 0xC, 16), vy, t.read(SD + 0x12, 8), hex(t.read(SD + 1, 8)), "Sy", t.read(0x03006008, 32) >> 8,
            "g", t.read(0x03006002, 8), "os", t.read(0x03006021, 8), "ceil", t.read(0x03006028, 8))


def cocoonjump():
    mut = os.environ.get("MUT", ""); door = int(os.environ.get("DOOR", "105"))
    img, _ = build_image("cocoonjump" + ("-" + mut if mut else ""), mut, {mut: mut} if mut else {}, "mars")
    out = "build/probe-cocoonjump"; os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp" + mut), timeout=110)
    P = []; p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 2, door); t.run(20)
        cs = spr(t, 0x89); print("cocoons", len(cs))
        for k, c in enumerate(cs):
            top = c["y"] + c["hb"][0]
            put(t, c["x"] + (c["hb"][2] + c["hb"][3]) // 2, top - 40); t.run(40)
            r0 = row(t)
            t.keys("A"); rows = []
            for f in range(30):
                t.run(1); rows.append(row(t))
            t.keys("none"); t.run(5)
            print(k, "cocoon x y hb", c["x"], c["y"], c["hb"], "on it", r0, "min y", min(r[0] for r in rows),
                  "rows", rows[:4])
            ca, w = t.read(0x0300009C, 32), t.read(0x030000A0, 16)
            bx, by = c["x"] // 64, top // 64
            for rr in range(by - 4, by + 2):
                print("   row", rr, " ".join("%02x" % (t.read(ca + 2 * (rr * w + cc), 16) & 0xff)
                                         for cc in range(max(0, bx - 3), bx + 4)))
            if k in (1, 4):
                put(t, c["x"] + (c["hb"][2] + c["hb"][3]) // 2, top - 40); t.run(40)
                t.shot(os.path.join(out, "cocoon%d.png" % k))
    finally:
        t.close()

if __name__ == "__main__":
    {"cocoonjump": cocoonjump}[sys.argv[1]]()
