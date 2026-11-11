#!/usr/bin/env python3
"""Independent check of port-soma-combat.md section 2.2: measure weapon reach by damage, not by reading boxes.

    DIAMONDSOUL_DIR=<diamondsoul> python3 -I tools/spikes/soma-combat/verify_aria_reach.py probe
    DIAMONDSOUL_DIR=<diamondsoul> python3 -I tools/spikes/soma-combat/verify_aria_reach.py reach SLOT

probe: lists live entities in the soma-in-fusion control savestate (slot, update pointer, HP +0x34, x +0x42,
y +0x46). reach: for three weapons (Knife 0, Broadsword 18, Spear 43) and a list of forward distances, loads the
state, moves entity SLOT to Soma's x + d at his y every frame of the swing, presses B and records whether the
entity's HP fell. Reach = the largest d that hit. Writes build/verify-soma-combat/reach.json. One runner session.
"""
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "soma-in-fusion"))
from emu import Emu  # noqa: E402

OUT = os.path.join(ROOT, "build", "verify-soma-combat")
AOS = os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "Castlevania - Aria of Sorrow (USA).gba")
STATE = "build/soma-in-fusion/aria-control.state"
ENT = 0x020004E4
PL = ENT


def ent(slot):
    return ENT + slot * 0x84


def probe(e):
    e.cmd("loadstate " + STATE)
    e.cmd("step none 1")
    for s in range(0x49):
        upd = e.rd(ent(s), 32)
        if upd:
            print(hex(s), hex(upd), "hp", e.rds(ent(s) + 0x34, 16), "x", e.rds(ent(s) + 0x42, 16),
                  "y", e.rds(ent(s) + 0x46, 16))


def reach(e, slot):
    res = {}
    for wid, name in [(0, "Knife"), (18, "Broadsword"), (43, "Spear")]:
        res[name] = {}
        for d in [10, 20, 26, 30, 34, 38, 42, 46, 50, 56, 64]:
            e.cmd("loadstate " + STATE)
            e.wr(0x02013268, 8, wid)
            e.wr(0x020132B4 + wid, 8, 1)
            e.cmd("step none 3")
            hp0 = [e.rd(ent(slot), 32), e.rds(ent(slot) + 0x34, 16)]
            for f in range(40):
                px, py = e.rds(PL + 0x42, 16), e.rds(PL + 0x46, 16)
                e.wr(ent(slot) + 0x42, 16, (px + d) & 0xFFFF)
                e.wr(ent(slot) + 0x46, 16, py & 0xFFFF)
                e.cmd("step %s 1" % ("B" if f < 2 else "none"))
            hp1 = [e.rd(ent(slot), 32), e.rds(ent(slot) + 0x34, 16)]
            res[name][d] = [hp0, hp1]
            print(name, d, [hex(hp0[0]), hp0[1]], "->", [hex(hp1[0]), hp1[1]], flush=True)
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    os.chdir(ROOT)
    e = Emu(AOS)
    try:
        if sys.argv[1] == "probe":
            probe(e)
        else:
            r = reach(e, int(sys.argv[2], 0))
            with open(os.path.join(OUT, "reach.json"), "w") as f:
                json.dump(r, f, indent=1)
    finally:
        e.close()


if __name__ == "__main__":
    main()
