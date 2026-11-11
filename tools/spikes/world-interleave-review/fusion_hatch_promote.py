#!/usr/bin/env python3 -I
"""Review R2: does a *lockable hatch* door (HATCH_CAN_LOCK, clipdata hatch column 0x30) work when retyped to
AREA_CONNECTION as pure data?  The study's E3 retyped an OPEN_HATCH door whose room has no 0x30 hatch column.

Edits (test ROM in build/world-interleave-review/):
  * Main Deck door 1 (Docking Bay left, OPEN_HATCH) keeps its type but its dstDoor becomes 5 (room 2, left edge,
    HATCH_CAN_LOCK) so Samus is delivered next to that hatch, facing left, from a fresh room load.
  * Main Deck door 5 is retyped 0x14 -> 0x11 (low nibble AREA_CONNECTION, high nibble kept as MARS does) with
    dstDoor 107, and sAreaConnections gets (0, 5, 1) in the spare slot.
Then hold LEFT, fire four shots at the hatch, hold LEFT again and record whether Samus reaches S1 room 49 (area connection fired) or stays in MD room 2.
Usage: python3 -I fusion_hatch_promote.py
"""
import json, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "soma-in-fusion"))
from emu import Emu, MF_ROM, ROOT  # noqa: E402

OUT = ROOT + "/build/world-interleave-review"
STATE = ROOT + "/build/soma-in-fusion/fusion-try.state"
DOOR_PTRS, AREA_CONN = 0x79B894, 0x3C8B90


def build(retype=True):
    rom = bytearray(open(MF_ROM, "rb").read())
    md = struct.unpack_from("<I", rom, DOOR_PTRS)[0] - 0x08000000
    d1, d5 = md + 12, md + 60
    assert rom[d1] == 0x13 and rom[d5] == 0x14
    rom[d1 + 6] = 5
    if retype:
        rom[d5] = (rom[d5] & 0xF0) | 1
        rom[d5 + 6] = 107
        assert rom[AREA_CONN + 3 * 34] == 0xFF
        rom[AREA_CONN + 3 * 34: AREA_CONN + 3 * 35] = bytes([0, 5, 1])
        rom[AREA_CONN + 3 * 35: AREA_CONN + 3 * 36] = b"\xff\xff\xff"
    path = OUT + ("/fusion-hatch-promote.gba" if retype else "/fusion-hatch-control.gba")
    open(path, "wb").write(rom)
    return path


def main():
    retype = "--control" not in sys.argv
    os.makedirs(OUT, exist_ok=True)
    e = Emu(build(retype), aos=False)
    e.cmd('loadstate "%s"' % STATE)
    e.run(2)

    def st(tag):
        return {"tag": tag, "frame": e.cmd("status")["frame"], "area": e.rd(0x0300002C, 8),
                "room": e.rd(0x0300002D, 8), "last_door": e.rd(0x0300002E, 8),
                "xy_qpx": [e.rd(0x0300125A, 16), e.rd(0x0300125C, 16)], "pose": e.rd(0x03001245, 8),
                "main_mode": e.rd(0x03000BDE, 16)}
    log = {"retype": retype, "samples": []}
    e.keys("LEFT")
    for i in range(110):
        e.run(10)
        s = st("t")
        log["samples"].append([s["frame"], s["area"], s["room"], s["last_door"], s["xy_qpx"][0], s["xy_qpx"][1], s["pose"]])
        if s["area"] == 1 and s["room"] == 49:
            break
        if s["room"] == 2 and "room2_shot" not in log:
            e.run(40); e.cmd("screenshot %s/%s force" % (OUT, "r2-room2-%s.png" % ("retype" if retype else "control")))
            log["room2_shot"] = st("room2")
            e.keys("none"); e.run(10)
            for _ in range(4):
                e.press("LEFT", 2, 2); e.press("B", 8, 30)   # face left, then fire at the hatch
            e.run(60)
            log["after_shots"] = st("after 4 shots")
            e.run(0) if False else None; e.cmd("screenshot %s/%s force" % (OUT, "r2-shot-%s.png" % ("retype" if retype else "control")))
            e.keys("LEFT")
    e.keys("none"); e.run(30)
    log["end"] = st("end")
    e.cmd("screenshot %s/%s force" % (OUT, "r2-end-%s.png" % ("retype" if retype else "control")))
    e.close()
    log["samples"] = log["samples"][:3] + log["samples"][-8:]
    json.dump(log, open(OUT + "/r2-hatch-promote-%s.json" % ("retype" if retype else "control"), "w"), indent=1)
    print(json.dumps(log))


main()
