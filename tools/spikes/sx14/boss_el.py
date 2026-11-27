#!/usr/bin/env python3
"""Lane SX, batch 14 (the lead, 2026-11-26: "Make Yakuza weak to fire ... All bosses should have the same weakness as
the rest of their sector enemies"; docs/design/m14-sox.md 13.2): what the real Yakuza fight does with his element.

    python3 tools/spikes/sx14/boss_el.py WEAPON [TAG]

soma_boss.py's own soma-boss-yakuza session (the playtest image with his pickups, Main Deck room 86, his charged
swings into its open mouth), with Aria's weapon WEAPON in his record from the castle (13 Laevatain, Flame; 18 the
Broadsword, none): at every fall of Yakuza's health, the frame after, src/soma/elements.c struct El (the hit's owner
id and area, the row's weak and resist bits, the hit's kind, multiplier and effect index, the song asked) and
elemfx.c's count of effects made and dropped. Written to build/test/sx14-yakuza-TAG/el.json.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import soma_boss as B  # noqa: E402

EL, FXC = 0x03006D40, 0x030066E0


def el(t):
    b = bytes(t.mem(EL, 0x18))
    return {"n": b[0], "kind": b[1], "weak": "0x%X" % struct.unpack_from("<H", b, 2)[0],
            "res": "0x%X" % struct.unpack_from("<H", b, 4)[0], "owner": "0x%X" % b[6], "area": b[7],
            "weakHits": b[8], "resHits": b[9], "mul": b[0xE], "atk": "0x%X" % struct.unpack_from("<H", b, 0x10)[0],
            "asked": "0x%X" % struct.unpack_from("<H", b, 0x14)[0], "fx": list(t.mem(FXC, 2))}


def main(argv):
    weapon = int(argv[0])
    tag = argv[1] if len(argv) > 1 else str(weapon)
    rec = []
    orig = B.yakuza_eye_open

    def spy(t):
        rec.append(el(t))
        return orig(t)
    B.yakuza_eye_open = spy

    def fight(t, want, r, out):
        B.yakuza(t, want, r, out)
        r["el"] = rec
    fight.weapon = weapon
    # SOMA_BOSS_MUTATE=sheets: the image without m14-sox.md 12.2's free-slot rule (SOMA_MUT_SHEET_SLOTS_OLD)
    ok, res = B.run("sx14-yakuza-" + tag, fight, dict(B.MUT, sheets="SOMA_MUT_SHEET_SLOTS_OLD"), pickups=True)
    out = os.path.join(ROOT, "build", "test", "sx14-yakuza-" + tag)
    with open(os.path.join(out, "el.json"), "w") as f:
        json.dump({"weapon": weapon, "el": rec, "phase1": res.get("phase1", {}).get("steps"),
                   "problems": res.get("problems")}, f, indent=1, default=str)
    for k, e in enumerate(rec[:6]):
        print(k, e)
    print("phase 1 steps:", [s.get("took") for s in (res.get("phase1") or {}).get("steps", [])])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
