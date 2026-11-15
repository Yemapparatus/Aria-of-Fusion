#!/usr/bin/env python3
"""samus-castle spike: what Aria lets the player hit, watched through Death's fight (m5 section 30).

The lead, 2026-11-15: "It seemed that his body was vulnerable during phase 1 when only the scythe should be
vulnerable until phase 2." Aria's collision step (vanilla 0x080421AC, which every enemy update calls at the end
of its own) skips an entity before any box is tested when its byte +0x72 has bit 2 set. This enters room 157 by
its header pointer, finds Death's body and his scythe, and prints both entities' +0x72, HP, state (+0x0A) and
position every 20 frames while his fight runs. With "fire" it also stands her under his body and fires upward,
which is what takes his HP down when the bit is ignored.

    python3 tools/spikes/samus-castle/deathflags.py [soma|samus] [fire] [any]

"any" builds with SM_MUT_HIT_ANY, the hit pass of before 2026-11-15, for the comparison.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402
from emu_checks import _common as C  # noqa: E402

ROOM_LIST = 0x0850E9AC              # vanilla: the room header pointers, one per room index
P0, SLOT = 0x020004E4, 0x84
DEATH, SCYTHE = 0x080BF5FC, 0x080BD358
PLAYER = 0x02013110                 # Aria's player entity pointer
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
SD = 0x02035800 + 0x1244            # her gSamusData in the swap buffer
HITS, STEPS = 0x0203B042, 0x0203DD00 + 0x34
ROOM, AT = 157, (256, 128)


def enter(t, room, x, y):
    hdr = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + room * 4)
    t.write(C.A_ROOM, 32, 0)
    t.write(0x020003F8, 32, hdr)
    t.write(0x020003FC, 32, 0)
    t.write(0x02000400, 32, (x & 0xFFFF) | ((y & 0xFFFF) << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    t.until(600, C.A_ROOM, 32, "==", hdr)
    for _ in range(200):
        t.run(4)
        if t.read(0x02000064, 8) == 1:
            break
    t.run(30)


def main():
    args = sys.argv[1:]
    hero = args[0] if args else "samus"
    fire, anyhit = "fire" in args, "any" in args
    samus = hero == "samus"
    img, _ = L.build("deathflags-" + hero + ("-any" if anyhit else ""), hero,
                     defines={"SM_MUT_HIT_ANY": 1} if anyhit else None)
    s = L.Sess(img, os.path.join(L.OUT, "deathflags"), hero, timeout=120)
    t = s.t
    delta = C.layout.load().aria_delta
    try:
        if not L.wait_play(t, samus):
            print("never reached play")
            return
        enter(t, ROOM, AT[0], AT[1])
        slots = {}
        for e in range(0x1B, 0x49):
            fn = t.read(P0 + e * SLOT, 32)
            if fn and (fn & ~1) - delta in (DEATH, SCYTHE):
                slots["body" if (fn & ~1) - delta == DEATH else "scythe"] = P0 + e * SLOT
        print("room %d, hero %s, firing %s, the old hit pass %s" % (ROOM, hero, fire, anyhit))
        if len(slots) < 2:
            print("Death is not in the room:", slots)
            return
        for n in range(30):
            if fire and samus:
                bx = L.sx(t.read(slots["body"] + 0x42, 16)) + t.read(CAM_X, 16)
                t.write(SD + 0x16, 16, (bx + 64) * 4)      # stand under his body
                for _ in range(5):
                    t.cmd("keys UP+B")
                    t.run(2)
                    t.cmd("keys UP")
                    t.run(2)
                t.cmd("keys none")
            else:
                t.run(20)
            row = []
            for k in ("body", "scythe"):
                ent = slots[k]
                row.append("%s hp %5d +72 %02X state %02X at %4d,%4d"
                           % (k, t.read(ent + 0x34, 16), t.read(ent + 0x72, 8), t.read(ent + 0x0A, 8),
                              L.sx(t.read(ent + 0x42, 16)) + t.read(CAM_X, 16),
                              L.sx(t.read(ent + 0x46, 16)) + t.read(CAM_Y, 16)))
            pl = t.read(PLAYER, 32)
            print("  %4d  player +70 %02X +72 %02X  her hits %3d shot steps %4d   %s"
                  % (n * 20, t.read(pl + 0x70, 8), t.read(pl + 0x72, 8), t.read(HITS, 16), t.read(STEPS, 32),
                     "  |  ".join(row)))
        s.shot("after")
    finally:
        s.close()


if __name__ == "__main__":
    main()
