#!/usr/bin/env python3
"""f-castle-speed spike: which bytes of the Samus unit's IWRAM swap windows (src/samus/samus.c `narrow`) her update
touches between the swap in and the swap out (the tracer's "access" map, gated on CTL+0xBC holding the unit's
SALL_MAGIC, which it does from just after the swap in to just before the swap out; m5-samus-speed.md 11).

    python3 tools/spikes/f-castle-speed/access.py SCENARIO [TAG]
      SCENARIO  play (00-03 and 00-00: walking, jumps, beam, missiles, charge, the ball, bombs, a power bomb, running
                into the Speed Booster, a shinespark, zombies' hits) | water (00-05: the walk into the pool, in and out of
                the water, firing there) | graham (09-04, his three phases, firing) | death (her energy to 0 in 00-03)
Output: build/f-castle-speed/access-<TAG>/access.txt ("ADDR READMASK WRITEMASK", the tracer's) and ranges.txt."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flib as F  # noqa: E402

LO, HI = 0x03000000, 0x03005400
GATE, MAGIC = F.CTL + 0xBC, 0x53414D55
EQ = 0x02035800 + 0x1310            # her gEquipment in the swap buffer (SB)


def keys(t, seq):
    for k, n in seq:
        t.keys(k)
        t.run(n)
    t.keys("none")


def main():
    scen = sys.argv[1]
    tag = sys.argv[2] if len(sys.argv) > 2 else scen
    s = F.Sess("samus", "access-" + tag, timeout=110)
    t = s.t
    try:
        s.start()
        s.room(0, 3, 300, 159)
        t.cmd("access 0x%X 0x%X 0x%X 0x%X" % (LO, HI, GATE, MAGIC))
        if scen == "play":
            for i in range(3):
                s.keep_hp()
                s.window(F.walk_keys, 160)
            keys(t, [("R", 6), ("R+B", 3), ("R", 20), ("R+B", 3), ("R", 20), ("none", 10)])
            keys(t, [("B", 90), ("none", 30), ("UP+B", 90), ("UP", 4), ("none", 30)])
            keys(t, [("DOWN", 4), ("none", 4), ("DOWN", 4), ("none", 10), ("B", 3), ("none", 30), ("B", 3),
                     ("none", 40), ("R+B", 3), ("none", 120), ("UP", 4), ("none", 20)])
            keys(t, [("A", 20), ("none", 4), ("A", 20), ("none", 4), ("A", 30), ("none", 40)])
            s.keep_hp()
            s.room(0, 0, 100, 150)
            keys(t, [("RIGHT", 150), ("DOWN", 4), ("none", 20), ("A", 2), ("RIGHT+A", 30), ("none", 60)])
            keys(t, [("LEFT", 60), ("LEFT+A", 20), ("LEFT", 20), ("none", 30)])
            s.room(0, 3, 300, 159)
            for i in range(6):
                s.keep_hp()
                t.run(30)
        elif scen == "water":
            s.room(0, 5, 96, 380)
            for i in range(4):
                s.keep_hp()
                s.window(F.walk_keys, 160)
            keys(t, [("R", 6), ("R+B", 3), ("R", 30), ("B", 60), ("none", 20), ("A", 20), ("none", 40)])
        elif scen == "graham":
            import lag
            res = {"rooms": []}
            lag.graham(s, res, False)
        elif scen == "death":
            t.write(F.A_HP, 16, 1)
            t.write(EQ, 16, 1)
            t.run(240)
        n = t.cmd("access dump %s" % os.path.join(s.out, "access.txt"))["bytes"]
        print("bytes touched", n)
    finally:
        s.close()


if __name__ == "__main__":
    main()
