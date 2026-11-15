"""The MARS demo's station is open: from the tube room into Sector 1 proper, on the seeded MARS base `make demo-mars`
builds on (since stage 4 the demo itself starts elsewhere and has other links, docs/design/m4-demo-world.md; this
check keeps the image it was written on: no hero units, New in the tube room, crossings/links-statue-loop.json).

mars-open   one tracer session on that image (Fusion base "mars-demo": MARS's base patch plus the demo seed
            seeds/demo-open.json, written by MARS's own patcher). The kernel's screen, New, then Samus:
              * starts with the seed's kit (every ability, every security level, every map);
              * shoots the tube room's hatch and enters room 20;
              * spin-jumps through the four Screw Attack blocks in her way (clip 0x59 at blocks (7..8, 6..7));
              * rolls through the one-block-high tunnel behind them and drops into the cave;
              * space-jumps up the shaft to the ledge at the top right and walks through door 42 into room 0,
                Sector 1's main hall.
            On the bare MARS base (no seed) the same walk stops at the blocks (mars-station proves that), so this
            check is what shows the seed opens the station. It does not come back: the tunnel's mouth is one block
            high above a pit on the cave side, and no way up into it was found (docs/design/m1-mars-base.md).

Deliberate breakage: AOF_TEST_MUTATE=check:mars-open-no-screw clears Samus's Screw Attack bit after New; the walk must
then stop at the blocks and the check must FAIL.

SKIP (not FAIL) when the seeded base cannot be built here because something optional is absent: MARS's base patch, the
patcher clone, or its Python packages (make mars-pydeps). FAIL when they are present but the base does not build.
"""
import hashlib
import os

from . import _common as C
from . import frontend_common as F
from . import adventure_play as AP
from . import fusion_save as FS

import sram_trace  # noqa: E402  (tools/ is on sys.path through _common)

BASE = AP.MARS_DEMO_BASE
EQ = FS.ENERGY                       # gEquipment (mf include/structs/samus.h)
ABILITY_BYTES = {"beams (gEquipment+10)": (EQ + 10, 0x1F), "weapons (gEquipment+11)": (EQ + 11, 0x3F),
                 "suit and misc (gEquipment+12)": (EQ + 12, 0x7F), "security levels (gEquipment+13)": (EQ + 13, 0x1F),
                 "downloaded maps (gEquipment+14)": (EQ + 14, 0x7F)}
SCREW_BIT = 0x08                     # in gEquipment+12 (seen: 0x41 without, 0x49 with Screw Attack as the only change)
ROOM_TUBE, ROOM_CAVE, ROOM_HALL = 49, 20, 0
BLOCKED_X = 417                      # where the Screw Attack blocks stop her (mars-station, and the no-screw mutation)


def mars_open():
    na = C.base_unavailable(BASE)
    if na:
        return na
    out = C.out_dir("mars-open")
    img, info = C.build_variant("adventure-demo" + C.base_suffix(BASE), units="all", front_end=True,
                                links=AP.DEMO_LINKS, **C.base_opts(BASE))
    res, P = {"image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest(), "fusion_base": info.get("fusion_base")}, []
    t = sram_trace.Tracer(img, os.path.join(out, "scratch"), timeout=58)

    def st():
        return {"area": t.read(FS.AREA, 8), "room": t.read(FS.ROOM, 8), "x": t.read(FS.X, 16), "y": t.read(FS.Y, 16),
                "pose": t.read(FS.POSE, 8), "energy": t.read(EQ, 16)}

    def playing():
        return t.read(FS.MODE, 16) == FS.IN_GAME and t.read(FS.SUB1, 16) == FS.SUB_PLAYING

    def hold(keys, frames, alt=None, stop=None):
        for i in range(frames):
            t.keys(alt if (alt and i % 6 < 2) else keys)
            t.run(1)
            if stop and stop():
                t.keys("none")
                return i + 1
        t.keys("none")
        return None

    def fly(direction, frames, stop):
        """Space Jump: hold a direction and press A for 10 frames in every 24."""
        for i in range(frames):
            d = direction()
            t.keys("+".join(k for k in (d, "A" if i % 24 < 10 else None) if k) or "none")
            t.run(1)
            if stop():
                t.keys("none")
                return i + 1
        t.keys("none")
        return None

    try:
        F.wait_screen(t, 200)               # the screen, past its title (m6)
        t.press("A", 3, 8)
        t.press("A", 3, 8)                  # FILE 1, NEW
        for _ in range(60):
            t.run(5)
            if playing():
                break
        t.run(30)
        res["new"] = st()
        if not (playing() and (res["new"]["area"], res["new"]["room"]) == (1, ROOM_TUBE)):
            P.append("New did not put Samus in the tube room: %r" % res["new"])
        kit = {n: t.read(a, 8) for n, (a, _) in ABILITY_BYTES.items()}
        res["kit"] = {n: "0x%02X" % v for n, v in kit.items()}
        for n, (a, want) in ABILITY_BYTES.items():
            if kit[n] != want:
                P.append("starting kit: %s is 0x%02X, the demo seed gives 0x%02X (seeds/demo-open.json changed? "
                         "then update this check)" % (n, kit[n], want))
        if C.check_mutation("mars-open-no-screw"):
            t.write(EQ + 12, 8, kit["suit and misc (gEquipment+12)"] & ~SCREW_BIT)
            res["mutation"] = "Screw Attack bit cleared after New"

        res["to_cave_frames"] = hold("RIGHT", 900, alt="RIGHT+B",
                                     stop=lambda: t.read(FS.ROOM, 8) == ROOM_CAVE and playing())
        if res["to_cave_frames"] is None:
            P.append("the tube room's hatch into room %d did not let Samus through: %r" % (ROOM_CAVE, st()))
        else:
            hold("RIGHT", 150)
            res["at_the_blocks"] = st()
            hold("LEFT", 25)
            hold("RIGHT+A", 40)
            hold("RIGHT", 40)
            hold("RIGHT+A", 40)
            hold("RIGHT", 120)
            res["past_the_blocks"] = st()
            if res["past_the_blocks"]["x"] <= 700:
                P.append("Samus did not get through the Screw Attack blocks (x %d; she is stopped at x %d without "
                         "Screw Attack)" % (res["past_the_blocks"]["x"], BLOCKED_X))
            else:
                hold("none", 12)
                hold("DOWN", 4)
                hold("none", 8)
                hold("DOWN", 4)
                hold("none", 8)
                hold("RIGHT", 180)
                res["after_the_tunnel"] = st()
                if res["after_the_tunnel"]["x"] < 1700:
                    P.append("Samus did not roll through the tunnel into the cave: %r" % res["after_the_tunnel"])
                hold("UP", 4)
                hold("none", 10)
                hold("UP", 4)
                hold("none", 20)
                gx = lambda: t.read(FS.X, 16) / 64.0        # noqa: E731
                gy = lambda: t.read(FS.Y, 16) / 64.0        # noqa: E731
                fly(lambda: "LEFT" if gx() > 23.5 else ("RIGHT" if gx() < 21.5 else None), 500, lambda: gy() < 8.2)
                res["ledge_frames"] = fly(lambda: "RIGHT", 300, lambda: gx() > 28.6 and gy() < 9.2)
                res["on_the_ledge"] = st()
                res["to_hall_frames"] = hold("RIGHT", 300, alt="RIGHT+B",
                                             stop=lambda: t.read(FS.ROOM, 8) != ROOM_CAVE and playing())
                t.run(30)
                res["in_the_hall"] = st()
                t.shot(os.path.join(out, "hall.png"))
                if not (playing() and (res["in_the_hall"]["area"], res["in_the_hall"]["room"]) == (1, ROOM_HALL)):
                    P.append("Samus did not reach Sector 1's main hall (room %d): %r" % (ROOM_HALL, res["in_the_hall"]))
                if res["in_the_hall"]["energy"] <= 0:
                    P.append("Samus has no energy left in the hall")
    finally:
        t.close()
    res["problems"] = P
    return not P, res


CHECKS = {"mars-open": mars_open}
