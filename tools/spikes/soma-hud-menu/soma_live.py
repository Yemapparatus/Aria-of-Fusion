#!/usr/bin/env python3
"""Soma HUD/menu spike: read Soma's live stat block in Aria from the soma-in-fusion control savestate.

Loads build/soma-in-fusion/aria-control.state (made by tools/spikes/soma-in-fusion/boot_aria.py: new game, first
room, in control) in the plain Aria ROM, runs 30 frames and reads the player stat block (addresses from the lead's
diamondsoul knowledge base, DSVEdit names). One emulator session of a few seconds.

Writes build/soma-hud-menu/soma_live.json. Usage: python3 tools/spikes/soma-hud-menu/soma_live.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import emu  # noqa: E402

OUT = os.path.join(ROOT, "build", "soma-hud-menu")
STATE = os.path.join(ROOT, "build", "soma-in-fusion", "aria-control.state")
ARIA = os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "Castlevania - Aria of Sorrow (USA).gba")

FIELDS = [
    ("weapon", 0x02013268, 8), ("red", 0x02013269, 8), ("blue", 0x0201326A, 8), ("yellow", 0x0201326B, 8),
    ("armor", 0x0201326C, 8), ("accessory", 0x0201326D, 8), ("level", 0x02013279, 8),
    ("hp", 0x0201327A, 16), ("mp", 0x0201327C, 16), ("max_hp", 0x0201327E, 16), ("max_mp", 0x02013280, 16),
    ("base_str", 0x02013282, 16), ("base_con", 0x02013284, 16), ("base_int", 0x02013286, 16),
    ("base_lck", 0x02013288, 16), ("xp", 0x0201328C, 32), ("gold", 0x02013290, 32),
    ("calc_atk", 0x020131EE, 16), ("calc_def", 0x020131F0, 16), ("calc_str", 0x020131F2, 16),
    ("calc_con", 0x020131F4, 16), ("calc_int", 0x020131F6, 16), ("calc_lck", 0x020131F8, 16),
]


def main():
    r = emu.Runner(ARIA, aos=True, timeout=60)
    try:
        print(r.cmd('loadstate "%s"' % STATE))
        r.run(30)
        res = {n: r.read(a, b) for n, a, b in FIELDS}
    finally:
        final = r.close()
    res["runner_fail"] = r.fail
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "soma_live.json"), "w"), indent=1)
    print(json.dumps(res))
    print("final", final)


if __name__ == "__main__":
    main()
