#!/usr/bin/env python3
"""Spike (lane X2, the lead's answer 3 of 2026-11-22): which version of the Main Deck - Sector 2 passage the Main
Deck's own doors lead into, at the start and after Nettori. Rooms 0/55 (through Central Reactor Core 0/49) and 0/68
(through 0/59) are two versions of one place. Doors 111, 114, 119 and 133 (rooms 48, 50, 52, 58) carry Fusion's
event-based flag (type bit 0x20) and have rows in the event-based connection table to 0/59 at event 78; MARS replaces
the table's test with its CheckEvent, whose case 0x4E (Nettori absorbed) reads bit MajorLocation_Nettori (15) of
MiscProgress +8 (ref/mars-fusion-asm src/nonlinear/room-states.s; inc/structs.inc).

Cold boot as Samus into md-s2-passage-md (0/55), no links. Samus is put on a door's trigger box by writing her
position (the door's own box from the ROM's door table): 0/55's door 126 into 0/49, then 0/49's door 113 into 0/50,
then 0/50's door 114, which is the event-based one: the room it loads is the answer. Then the Nettori bit is set
(MARS) or the event counter set to 78 (vanilla), and the same two doors again.

    python3 tools/spikes/x2-neighbour-ends/passage_version_event.py [BASE]     # BASE vanilla or mars-demo (default)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
import fusion_doors as FD  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import x_crossings as X  # noqa: E402
import sram_trace as T  # noqa: E402

MARS_MAJOR = 0x030006AC + 8         # MARS MiscProgress +8 (MajorLocations), RAM
NETTORI_BIT = 1 << 15               # MARS MajorLocation_Nettori
EVENT_COUNTER = 0x03000B87          # vanilla gEventCounter (ref/mf linker.ld: IWRAM +0xB87)


def through(t, door, rom_doors):
    """Put Samus on `door`'s trigger box until the room changes; returns (area, room, door) after the load."""
    d = rom_doors[door]
    x = d["x"][0] * 64 + 32
    y = (d["y"][1] + 1) * 64 - 1
    r0 = (t.read(X.F_AREA, 8), t.read(X.F_ROOM, 8))
    for _ in range(60):
        t.write(X.F_X, 16, x)
        t.write(X.F_Y, 16, y)
        t.run(1)
        if (t.read(X.F_AREA, 8), t.read(X.F_ROOM, 8)) != r0 or t.read(X.F_SUB1, 16) != X.F_PLAYING:
            break
    t.until(300, X.F_SUB1, 16, "==", X.F_PLAYING)
    t.run(10)
    return t.read(X.F_AREA, 8), t.read(X.F_ROOM, 8), t.read(X.F_DOOR, 8)


def main(argv):
    base = argv[0] if argv else "mars-demo"
    base = None if base == "vanilla" else base
    out = os.path.join(projconfig.BUILD, "x2-probe")
    C.set_out(out)
    links = X.write_links(os.path.join(out, "links-none.json"), [])
    rom = X.fusion_rom(base)
    doors = FD.doors(rom, 0)
    img, _ = C.build_variant("x2-version-event%s" % C.base_suffix(base), units="all", hero_units=True,
                             cold_boot_arrival="fusion:md-s2-passage-md", cold_boot_hero="samus", links=links,
                             **C.base_opts(base))
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
    res = {}
    try:
        t.until(400, X.F_SUB1, 16, "==", X.F_PLAYING)
        t.run(10)
        res["start"] = (t.read(X.F_AREA, 8), t.read(X.F_ROOM, 8))
        res["126"] = through(t, 126, doors)
        res["113"] = through(t, 113, doors)
        res["114 (event door), fresh"] = through(t, 114, doors)
        if base:
            res["major_before"] = "0x%08X" % t.read(MARS_MAJOR, 32)
            t.write(MARS_MAJOR, 32, t.read(MARS_MAJOR, 32) | NETTORI_BIT)
        else:
            res["event_before"] = t.read(EVENT_COUNTER, 8)
            t.write(EVENT_COUNTER, 8, 78)
        res["113 again"] = through(t, 113, doors) if res["114 (event door), fresh"][1] == 49 else \
            through(t, 136, doors)
        res["114 (event door), Nettori"] = through(t, 114, doors)
        t.shot(os.path.join(out, "version-event%s.png" % C.base_suffix(base)))
    finally:
        t.close()
    for k, v in res.items():
        print(k, v)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
