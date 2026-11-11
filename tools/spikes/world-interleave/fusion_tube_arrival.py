#!/usr/bin/env python3 -I
"""E3: the Fusion half of the lead's example, as a data-only redirect inside vanilla Fusion.

Builds build/world-interleave/fusion-e3.gba from the lead's Fusion ROM with two data edits (no code):
  * Main Deck door 1 (Docking Bay, room 0, left OPEN_HATCH) becomes an AREA_CONNECTION door (type 0x51, the
    type byte every vanilla area-connection door has) whose dstDoor is Sector 1 door 107 (the west tube end in
    tube room 49);
  * sAreaConnections gets one entry {Main Deck, door 1, Sector 1} in its spare slot (the array is [36]; 34 used + 0xFF).
Then loads the Docking Bay savestate made by tools/spikes/soma-in-fusion/boot_fusion.py, walks Samus left into
door 1 and records where she arrives: this is exactly the arrival a cross-game crossing into "S1 west tube" must
produce (gCurrentArea=1, gLastDoorUsed=107). About 10 s.
Usage: python3 -I fusion_tube_arrival.py
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "soma-in-fusion"))
from emu import Emu, MF_ROM, ROOT  # noqa: E402

OUT = ROOT + "/build/world-interleave"
STATE = ROOT + "/build/soma-in-fusion/fusion-try.state"
DOOR_PTRS, AREA_CONN = 0x79B894, 0x3C8B90


def build():
    rom = bytearray(open(MF_ROM, "rb").read())
    md_doors = struct.unpack_from("<I", rom, DOOR_PTRS)[0] - 0x08000000
    d1 = md_doors + 12 * 1
    before = rom[d1:d1 + 9].hex()
    assert rom[d1] & 0xF == 3 and rom[d1 + 1] == 0, "unexpected vanilla door 1"
    rom[d1] = 0x51
    rom[d1 + 6] = 107
    n = 0
    while rom[AREA_CONN + 3 * n] != 0xFF:
        n += 1
    assert n == 34
    rom[AREA_CONN + 3 * 34: AREA_CONN + 3 * 35] = bytes([0, 1, 1])
    rom[AREA_CONN + 3 * 35: AREA_CONN + 3 * 36] = b"\xff\xff\xff"
    path = OUT + "/fusion-e3.gba"
    open(path, "wb").write(rom)
    return path, {"door1_before_type": hex(int(before[:2], 16)), "door1_after_type": "0x51", "dst_door": 107}


def main():
    os.makedirs(OUT, exist_ok=True)
    path, edits = build()
    e = Emu(path, aos=False)
    e.cmd('loadstate "%s"' % STATE)
    e.run(2)

    def st(tag):
        return {"tag": tag, "frame": e.cmd("status")["frame"], "area": e.rd(0x0300002C, 8),
                "room": e.rd(0x0300002D, 8), "last_door": e.rd(0x0300002E, 8),
                "samus_xy_qpx": [e.rd(0x0300125A, 16), e.rd(0x0300125C, 16)], "pose": e.rd(0x03001245, 8),
                "main_mode": e.rd(0x03000BDE, 16), "event": e.rd(0x03000B87, 8)}

    log = {"edits": edits, "start": st("docking bay")}
    e.keys("LEFT")
    seen = []
    for i in range(60):            # up to 600 frames, sampled every 10
        e.run(10)
        s = st("walk")
        seen.append([s["frame"], s["area"], s["room"], s["samus_xy_qpx"][0]])
        if s["area"] == 1:
            break
    log["walk_samples_tail"] = seen[-6:]
    e.keys("none")
    for i in range(40):
        e.run(5)
        if e.rd(0x03000BDE, 16) == 1 and e.rd(0x0300002D, 8) == 49:
            break
    log["arrived"] = st("after area change")
    e.run(90)
    log["settled"] = st("settled +90 frames")
    e.shot("../world-interleave/e3-s1-tube-arrival.png")
    e.close()
    with open(OUT + "/e3-fusion-tube-arrival.json", "w") as f:
        json.dump(log, f, indent=1)
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
