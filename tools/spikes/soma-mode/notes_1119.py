#!/usr/bin/env python3
"""soma-mode spike (research only): the lead's third playtest notes of 2026-11-19 (docs/design/m8-soma-mode.md 56).
Each probe is one tracer session on the image the soma-fixes-1118 check builds (MARS base, the playtest options):
New as SOMA, the journey to the station, then a door load by Fusion (soma_walker.warp). Outputs under build/probe-*/.

    python3 tools/spikes/soma-mode/notes_1119.py ledge     # Sector 4's save room (4/22): its hidden beam block (15, 8)
                                                           # against a standing, a jump and a crouched swing
                                                           # (TAG, MUT=a unit define, e.g. SOMA_MUT_SWING_TOP_ONLY)
    python3 tools/spikes/soma-mode/notes_1119.py pillar    # Sector 2 room 11's pillar and Buer's wheels; Sector 2
                                                           # room 30's Zoro cocoon, dropped onto (MUT as above)
    python3 tools/spikes/soma-mode/notes_1119.py panther   # Main Deck room 8's lower floor: Black Panther's dash at
                                                           # speed booster blocks (clip SB, default 0x58) in six layouts
"""
import os
import struct  # noqa: F401
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
from emu_checks import adventure_play as AP  # noqa: E402,F401
from emu_checks import soma_walker as SW  # noqa: E402,F401
from emu_checks.soma_quarantine_bay import build_image  # noqa: E402,F401
import fusion_base  # noqa: E402,F401
import fusion_doors  # noqa: E402,F401
import sram_trace as T  # noqa: E402,F401

def ledge():
    tag = os.environ.get("TAG", "soma-fixes-1118"); mut = os.environ.get("MUT", "")
    img, _ = build_image(tag, mut, {mut: mut} if mut else {}, "mars")
    rom = fusion_base.rom("mars")
    out = "build/probe-s4ledge"; os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P = []; p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        d = next(d for d in fusion_doors.doors(rom, 4) if d["room"] == 22)
        SW.warp(t, 4, d["index"]); t.run(30)
        ca, w = t.read(0x0300009C, 32), t.read(0x030000A0, 16)
        cell = ca + 2 * (8 * w + 15); orig = t.read(cell, 16)
        print("ledge under block:", hex(t.read(ca + 2 * (9 * w + 15), 16)), "cells 12-15 row 9:", [hex(t.read(ca + 2 * (9 * w + c), 16)) for c in range(10, 16)])
        t.keys("RIGHT"); last = -1
        for _ in range(300):
            t.run(4); x = t.read(SW.F_X, 16)
            if x == last: break
            last = x
        t.keys("none"); t.run(10)
        x, y = t.read(SW.F_X, 16), t.read(SW.F_Y, 16); print("stopped px", x // 4, y // 4, "block", x // 64, (y - 4) // 64)
        t.shot(os.path.join(out, "at.png"))
        for stance in ("stand", "air", "crouch"):
            t.write(cell, 16, orig); t.run(2)
            if stance == "stand":
                t.keys("B"); t.run(1); t.keys("none"); t.run(45)
            elif stance == "air":
                t.keys("A"); t.run(1); t.keys("A+B"); t.run(1); t.keys("A"); t.run(45); t.keys("none"); t.run(30)
            else:
                t.keys("DOWN"); t.run(10); t.keys("DOWN+B"); t.run(1); t.keys("DOWN"); t.run(45); t.keys("none"); t.run(10)
            print(stance, "broken" if t.read(cell, 16) != orig else "stands", "px", t.read(SW.F_X, 16) // 4, t.read(SW.F_Y, 16) // 4)
    finally:
        t.close()


def pillar():
    mut = os.environ.get("MUT", "")
    img, _ = build_image("pillar" + ("-" + mut if mut else ""), mut, {mut: mut} if mut else {}, "mars")
    out = "build/probe-pillar"; os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp" + mut), timeout=110)
    P = []; p = AP.Play(t, P)
    REC = 0x0203E800
    def spr(sid):
        r = []
        for i in range(24):
            a = 0x03000140 + 0x38 * i; s = bytes(t.mem(a, 0x38))
            if s[0] & 1 and s[0x1D] == sid:
                hb = [int.from_bytes(s[k:k+2], "little", signed=True) for k in (0xA, 0xC, 0xE, 0x10)]
                r.append({"slot": i, "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "pose": s[0x24], "ssc": s[0x25], "hb": hb, "sot": s[0x33]})
        return r
    def put(x, y):
        t.write(0x0300125A, 16, x); t.write(0x0300125C, 16, y)
        t.write(0x03006004, 32, x << 8); t.write(0x03006008, 32, y << 8); t.write(0x03006010, 32, 0)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 2, 24); t.run(20)
        pl = spr(0xA7); print("pillars", pl)
        q = pl[0]
        put(q["x"], q["y"] - 8); t.run(30)
        print("he is at", t.read(0x0300125A, 16), t.read(0x0300125C, 16))
        t.write(REC + 0x10 + 0xF8 + 2, 8, t.read(REC + 0x10 + 0xF8 + 2, 8) | 1)
        t.write(REC + 0x10 + 0x0E, 8, 4); t.write(0x030061C5, 8, 4); t.write(0x03006022 + 0x10 if False else 0x0203E800 + 0x10 + 0x20, 16, 80)
        t.run(3); t.keys("R"); t.run(1); t.keys("none"); t.run(60)
        print("wheels", t.read(0x030061C4, 8), "after:", spr(0xA7))
        t.shot(os.path.join(out, "pillar%s.png" % mut))
        SW.warp(t, 2, 68); t.run(20)
        co = spr(0x89); print("cocoons", co)
        c = co[0]
        put(c["x"], c["y"] + c["hb"][0] - 160); 
        ys = []
        for f in range(60):
            t.run(1); ys.append(t.read(0x0300125C, 16))
        print("drop onto cocoon top", c["y"] + c["hb"][0], "his y:", ys[::6], "standing", t.read(0x03001250, 8) if False else "", "cocoon", spr(0x89)[0])
        t.shot(os.path.join(out, "cocoon.png"))
    finally:
        t.close()


def panther():
    img, _ = build_image("soma-fixes-1118", "", {}, "mars")
    out = "build/probe-panther"; os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []; p = AP.Play(t, P)
    REC = 0x0203E800; SB = int(os.environ.get("SB", "0x58"), 0)
    def ca(bx, by):
        return t.read(0x0300009C, 32) + 2 * (by * t.read(0x030000A0, 16) + bx)
    def put(x, y):
        t.write(0x0300125A, 16, x); t.write(0x0300125C, 16, y)
        t.write(0x03006004, 32, x << 8); t.write(0x03006008, 32, y << 8); t.write(0x03006010, 32, 0); t.write(0x0300600C, 32, 0)
    try:
        SW.to_station(t, p, P)
        rom = fusion_base.rom("mars")
        d = next(d for d in fusion_doors.doors(rom, 0) if d["room"] == 8)
        SW.warp(t, 0, d["index"]); t.run(30)
        t.keys("LEFT"); t.run(60); t.keys("none"); t.run(10)
        x0, y0 = 9 * 64 + 32, 703
        bx0, row = x0 // 64, (y0 - 4) // 64
        print("start block", bx0, row, "x0 y0 px", x0 // 4, y0 // 4)
        for r_ in range(row - 2, row + 3): print(r_, " ".join("%02x" % (t.read(ca(c_, r_), 16) & 0xff) for c_ in range(bx0 - 7, bx0 + 2)))
        t.write(REC + 0x10 + 0xF8 + 1, 8, t.read(REC + 0x10 + 0xF8 + 1, 8) | 0x10)
        t.write(REC + 0x10 + 0x0E, 8, 3); t.write(0x030061C5, 8, 3)
        cases = {"col2": [(-3, 0), (-3, -1)], "waist": [(-3, -1)], "floorlvl": [(-3, 0)], "under": [(-3, 1)], "near_col": [(-1, 0), (-1, -1)], "jump_col": [(-3, 0), (-3, -1)]}
        for name, cells in cases.items():
            put(x0, y0); t.keys("LEFT"); t.run(1); t.keys("none"); t.run(20)
            saved = {c: t.read(ca(bx0 + c[0], row + c[1]), 16) for c in cells}
            for c in cells: t.write(ca(bx0 + c[0], row + c[1]), 16, SB)
            t.write(0x0203E800 + 0x10 + 0x20, 16, 80); t.run(2)
            t.keys("R+LEFT"); xs = []
            for f in range(45):
                if name == "jump_col" and f == 3: t.keys("R+LEFT+A")
                t.run(1); xs.append((t.read(0x0300125A, 16) // 4, t.read(0x0300125C, 16) // 4, t.read(0x03006023, 8)))
            t.keys("none"); t.run(10)
            res = {c: hex(t.read(ca(bx0 + c[0], row + c[1]), 16)) for c in cells}
            print(name, "cells", res, "path", xs[::4], "guard", t.read(0x030061C4, 8))
            for c, v in saved.items(): t.write(ca(bx0 + c[0], row + c[1]), 16, v)
    finally:
        t.close()


if __name__ == "__main__":
    {"ledge": ledge, "pillar": pillar, "panther": panther}[sys.argv[1]]()
