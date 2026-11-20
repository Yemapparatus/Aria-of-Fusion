#!/usr/bin/env python3
"""soma-souls spike (lane O2d of round 5, docs/design/m8-soma-souls.md 32-34): the familiars' model
(tools/emu_checks/_familiar.py, which the station's checks use) against Aria's measured runs of blue_soul.py.
Aria's chance is not the station's: where Aria's next state shows its draw (a seek begun, a point's height), the model
takes it from the run; everything else (every place, move, angle, count, frame and box) the model computes and the run
must equal.

    python3 tools/spikes/soma-souls/familiar_model.py imp build/soma-combat/blue-22Z/blue.json [more runs]
    python3 tools/spikes/soma-souls/familiar_model.py al  build/soma-combat/blue-23Z/blue.json
    python3 tools/spikes/soma-souls/familiar_model.py de  build/soma-combat/blue-24Z/blue.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import _familiar as M  # noqa: E402

ENT0, ENT_SIZE = 0x020004E4, 0x84
UPD = {"imp": "8310AD", "al": "8314AD", "de": "830239"}


def ents_of(row):
    """The dumped entities of a row (--mem ADDR:84), by address: (x16, y16, hp)."""
    out = {}
    for k, v in row.get("mem", {}).items():
        b = bytes.fromhex(v)
        if len(b) >= 0x48:
            out[int(k, 16)] = (int.from_bytes(b[0x40:0x44], "little", signed=True),
                               int.from_bytes(b[0x44:0x48], "little", signed=True),
                               int.from_bytes(b[0x34:0x36], "little", signed=True))
    return out


def player16(r):
    return round(r["x"] * 65536), round(r["y"] * 65536)


def imp(ar, d):
    tr = d["track"]
    rows = [(r, [e for e in r["full"] if e["upd"].endswith(UPD["imp"])]) for r in tr]
    bad, n = [], 0
    for i in range(1, len(rows)):
        (r0, e0), (r1, e1) = rows[i - 1], rows[i]
        if not e0 or not e1 or e0[0]["st"] == 6 or e1[0]["st"] == 6:
            continue
        a, b = e0[0], e1[0]
        s = {"state": a["st"], "d": a["d"], "x": a["x16"], "y": a["y16"],
             "vx": round(a["vx"] * 65536), "vy": round(a["vy"] * 65536), "right": 1 if a["flip"] & 0x40 else 0,
             "t": 0, "tgt": a["e30"], "off": b["e34"] >> 16}
        px, py = player16(r1)
        ents = ents_of(r0)

        def rnd(salt, nxt=b["st"], cur=a["st"], off=b["e34"] >> 16):
            if salt == 23:
                return -off - 16
            return 0 if nxt == 4 and cur in (2, 3) else 0xFF

        def target(t, s_):
            if t == "choose":
                return b["e30"]
            if t not in ents:
                return 0, 0, False
            x, y, hp = ents[t]
            return x, y, hp > 0
        s2 = M.imp_step(ar, s, (px, py - (40 << 16)), rnd, target)
        got = (b["st"], b["d"], b["x16"], b["y16"], 1 if b["flip"] & 0x40 else 0)
        exp = (s2["state"], s2["d"], s2["x"], s2["y"], s2["right"])
        n += 1
        if got != exp:
            bad.append((r1["f"], got, exp))
    return n, bad


def main():
    kind = sys.argv[1]
    rom = open(C.rom("aria"), "rb").read()
    ar = M.Arith(rom, M.SINE_ARIA)
    for p in sys.argv[2:]:
        d = json.load(open(p))
        n, bad = {"imp": imp}[kind](ar, d)
        print("%s: %d steps compared, %d differ" % (p, n, len(bad)))
        for b in bad[:12]:
            print("  frame %d: Aria %r, model %r" % b)


if __name__ == "__main__":
    main()
