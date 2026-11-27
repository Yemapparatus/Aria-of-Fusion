"""Spike (lane G, batch 16): Arachnus's arena (Main Deck room 38) and its sprite slots. The lead's seed's image (the
probe; lead_rooms.py builds it), New as Samus, Fusion's own room load of room 38 twice: as the game starts (Arachnus
not beaten) and with MARS's major-location bit of Arachnus set (MiscProgress +8 bit 1, 0x030006B4), as after the fight.
Each: the live sprites (slot, id, graphics slot, palette row, pose) at frames 0-6, 10, 30 and 60 after the load, struct
Cn, and the set's sprites (mf gSpritesetSpriteIds, gSpritesetSpriteGfxSlots).

    python3 tools/spikes/station-pictures/arachnus.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(__file__))
from emu_checks import drops as D  # noqa: E402
from emu_checks import soma_canisters as K  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
import lead_rooms as L  # noqa: E402

MISC_MAJORS = 0x030006B4
SET_IDS, SET_SLOTS = 0x03000680, 0x0300068F


def live(t):
    out = []
    for i in range(24):
        a = L.SPRITES + L.SPR * i
        if t.read(a, 16) & 1:
            out.append((i, "%02X" % t.read(a + 0x1D, 8), t.read(a + 0x1F, 8), t.read(a + 0x20, 8),
                        "%02X" % t.read(a + 0x24, 8), "block x %.1f y %.1f" % (t.read(a + 4, 16) / 64,
                                                                           t.read(a + 2, 16) / 64)))
    return out


def main():
    img, info, spec = L.image()
    rom = open(img, "rb").read()
    res = {}
    s = D.Session(img, info, L.OUT, "tmp-arachnus")
    t = s.t
    try:
        s.p.new(soma=False)
        s.p.fusion_lit()
        for tag, bit in (("before", 0), ("beaten", 1)):
            if bit:
                t.write(MISC_MAJORS, 32, t.read(MISC_MAJORS, 32) | 2)
            door = K.door_into(rom, 0, 38)
            t.write(Q.F_AREA, 8, 0)
            t.write(Q.F_DOOR, 8, door)
            t.write(Q.F_SUB1, 16, 0)
            frames = []
            for f in range(300):
                t.run(1)
                if t.read(Q.F_SUB1, 16) == 2:
                    break
            for f in range(61):
                if f in (0, 1, 2, 3, 4, 5, 6, 10, 30, 60):
                    frames.append({"f": f, "live": live(t), "cn": list(t.mem(L.CN, 0x10))})
                t.run(1)
            res[tag] = {"room": [t.read(Q.F_AREA, 8), t.read(Q.F_ROOM, 8)], "frames": frames,
                        "set": [("%02X" % t.read(SET_IDS + i, 8), t.read(SET_SLOTS + i, 8)) for i in range(15)]}
    finally:
        s.close()
    with open(os.path.join(L.OUT, "arachnus.json"), "w") as f:
        json.dump(res, f, indent=1)
    for k, v in res.items():
        print(k, v["room"], v["set"][:4])
        for fr in v["frames"]:
            print("  ", fr)


if __name__ == "__main__":
    main()
