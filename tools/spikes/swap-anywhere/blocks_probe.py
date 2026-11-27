#!/usr/bin/env python3
"""swap-anywhere spike (research only; the lead, 2026-11-26: "If the player stands where a breakable block was and then
swaps characters, that character will swap and clip inside the new blocks"). Lists the breakable block tiles of the
rooms the station demo's start reaches by warp (Fusion's live clipdata, MARS's ClipdataTile values), for choosing the
check's block. Outputs under build/swap-anywhere/blocks/.

    python3 tools/spikes/swap-anywhere/blocks_probe.py AREA ROOM [AREA ROOM ...]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
import sram_trace as T  # noqa: E402

BREAKABLE = set(range(0x50, 0x62)) - {0x5F} | {0x6B, 0x6C, 0x6D} | set(range(0x70, 0x78))


def clip(t):
    p, w, h = t.read(0x0300009C, 32), t.read(0x030000A0, 16), t.read(0x030000A2, 16)
    d = t.mem(p, w * h * 2)
    return w, h, [d[i] | d[i + 1] << 8 for i in range(0, len(d), 2)]


def main():
    rooms = [(int(sys.argv[i]), int(sys.argv[i + 1])) for i in range(1, len(sys.argv), 2)]
    out = os.path.join(ROOT, "build", "swap-anywhere", "blocks")
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "UP")
    launch(p, "fusion", "New as Samus", P)
    W.ride_in(p, P, "ride")
    res = {}
    for area, room in rooms:
        door = M.door_into(t, area, room)
        got = M.warp(p, area, door) if door is not None else None
        p.run(30)
        w, h, c = clip(t)
        blocks = [(i % w, i // w, hex(v)) for i, v in enumerate(c) if v in BREAKABLE]
        res["%d/%d" % (area, room)] = {"door": door, "got": got, "size": [w, h], "samus": [t.read(W.F_X, 16) // 64,
                                       t.read(W.F_Y, 16) // 64], "blocks": blocks[:40], "n": len(blocks)}
        t.shot(os.path.join(out, "%d-%d.png" % (area, room)))
    print(json.dumps(res))
    t.close()


if __name__ == "__main__":
    main()
