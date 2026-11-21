#!/usr/bin/env python3
"""Lane P, round 6 (m8-soma-pickups.md 39): Killer Mantle against the Powamp that the logic finds in the way, Sector 4
room 36 (a Powamp at block (23, 13), in a notch under the one-block passage of row 12 that joins the room's halves).
The cape's boxes (15-46 px ahead of him, 21-33 px above his feet: read from Aria's soul graphics entry 26) against the
risen Powamp (0-35 px above its foot) say it is met from below its foot, not from above: so from the column at x 20
(rows 13-15), not from the shaft at x 25-26 whose floor is row 12. This probe measures where, and the Winged
Skeleton's spear (a Powamp is weak only to the speed booster and the screw attack: no red soul but the cape hurts it).
Measured (2026-11-20, mars base): killed with his feet at 223, 239, 244, 248 and 252 px (its foot at 224), from three
blocks before its column and from one; not at 255 (standing on row 15, two rows below its foot's row); not from the
shaft's floor (feet 207, facing left two blocks off); the spear never hurts it. Its box rose to -140 sub-pixels (35
px) each time. So tools/soma_logic.py MANTLE_ROWS is (0, 1): its foot's row and the next, standing tall.

    python3 tools/spikes/soma-pickups/powamp.py

The hero image with --soma-pickups (as tools/spikes/soma-pickups/tunnel.py builds it), the probe's hand-over with his
record from Aria's player block (Killer Mantle owned, MP 200), Fusion's room load into 4/36 for each try (the Powamp
back), Soma held where the try puts him (Fusion's x, y written each frame: the place stays exact), facing the Powamp,
UP+B with the try's red soul equipped; the Powamp's sprite slot watched for 40 frames (its health, its status, its box
top). Output: build/soma-pickups/powamp/result.json and a picture per try. One tracer session, under a minute.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_life import Play  # noqa: E402
from emu_checks.soma_canisters import ARRIVAL, door_into, SEED  # noqa: E402
from emu_checks.soma_pickups import REC  # noqa: E402

import crossings  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

AREA, ROOM = 4, 36
SPRITES = 0x03000140                          # mf gSpriteData[24], 0x38 each
POWAMP = 0xBD                                 # mf PSPRITE_POWAMP
C_SOUL = 0x03006205                           # combat.c struct Cmb +5: the red soul equipped (byte: Aria's index + 1)
SOMA_MP = 0x03006032
MANTLE, SPEAR = 53, 1                         # equipped bytes: Killer Mantle (red soul 52), the Winged Skeleton (0)
# (name, red soul byte, his block x, his feet (px; the Powamp's foot is at 224, the bottom of row 13), keys to face it)
TRIES = [("west-mantle-row15", MANTLE, 20, 255, "RIGHT"),   # standing on the column's floor (row 15's bottom)
         ("west-mantle-252", MANTLE, 20, 252, "RIGHT"),     # held in the air: the edge between rows 14 and 15
         ("west-mantle-248", MANTLE, 20, 248, "RIGHT"),
         ("west-mantle-244", MANTLE, 20, 244, "RIGHT"),
         ("west-mantle-row14", MANTLE, 20, 239, "RIGHT"),   # row 14's bottom (its foot's row + 1)
         ("west-mantle-row13", MANTLE, 20, 223, "RIGHT"),   # row 13's bottom (its foot's row)
         ("west-mantle-x22", MANTLE, 22, 223, "RIGHT"),     # a block before its column (in the notch's wall: held)
         ("east-mantle", MANTLE, 25, 207, "LEFT"),          # the shaft's floor (row 12's bottom), above its foot
         ("west-spear", SPEAR, 20, 239, "RIGHT")]           # another red soul where the cape kills: not hurt


def powamp(t):
    for i in range(24):
        a = SPRITES + 0x38 * i
        if t.read(a, 16) & 1 and t.read(a + 0x1D, 8) == POWAMP:
            top = t.read(a + 0x0A, 16)
            return {"slot": i, "y": t.read(a + 2, 16), "x": t.read(a + 4, 16), "hp": t.read(a + 0x14, 16),
                    "pose": t.read(a + 0x24, 8), "top": top - 0x10000 if top & 0x8000 else top}
    return None


def main(argv):
    out = os.path.join(projconfig.ROOT, "build", "soma-pickups", "powamp")
    os.makedirs(out, exist_ok=True)
    img_path, _ = C.build_variant("soma-powamp-probe", units="all", front_end=True, hero_screen=True,
                                  hero_units=True, test_hooks="hero-probe", soma_pickups=SEED, **C.base_opts("mars"))
    img = open(img_path, "rb").read()
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = layout.load().aria_delta, {}
    t = p.t
    res = {"tries": []}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0xC0 + 52 // 2] |= 1                    # Killer Mantle owned (red soul 52: +0xDA low nibble)
        block[0x0D] = MANTLE
        p.put_record(bytes(block), 320, 200)
        m = crossings.resolve(crossings.load(), layout.load())
        p.exit_to(crossings.parse_arrival(ARRIVAL, m))
        res["lit"] = p.fusion_lit()
        door = door_into(img, AREA, ROOM)
        res["door"] = door
        for name, soul, bx, feet, face in TRIES:
            loaded = Q.load_room_from(t, AREA, door)
            t.run(10)
            r = {"try": name, "loaded": loaded, "at": [bx, feet], "before": powamp(t), "frames": []}
            t.write(C_SOUL, 8, soul)
            t.write(REC + 0x10 + 0x0D, 8, soul)
            px, py = bx * 64 + 32, feet * 4 + 3
            for f in range(70):
                t.write(Q.F_X, 16, px)
                t.write(Q.F_Y, 16, py)
                t.write(SOMA_MP, 16, 200)
                if f == 20:
                    t.keys(face)
                elif f == 22:
                    t.keys("none")
                elif f == 30:
                    t.keys("UP+B")
                elif f == 32:
                    t.keys("none")
                t.run(1)
                if f >= 28:
                    r["frames"].append(powamp(t))
                if f == 40:
                    t.shot(os.path.join(out, "%s.png" % name))
            seen = [s for s in r["frames"] if s]
            r["risen_top"] = min((s["top"] for s in seen), default=None)
            r["hp_min"] = min((s["hp"] for s in seen), default=None)
            r["killed"] = r["before"] is not None and (not seen or seen[-1]["hp"] == 0 or seen[-1]["pose"] >= 0x62
                                                       or len(seen) < len(r["frames"]))
            del r["frames"][3:]
            res["tries"].append(r)
            print({k: r[k] for k in ("try", "loaded", "before", "risen_top", "hp_min", "killed")})
            for _ in range(200):                      # (a kill's LEVEL UP stands the world still: wait it out)
                if not t.read(0x0300648A, 8):
                    break
                t.run(1)
    finally:
        t.close()
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv)
