#!/usr/bin/env python3
"""Spike (lane X2, round R2): what a vanilla door entry from each Aria transition room into its neighbour leaves, so
the neighbour-door ends (docs/design/m14-crossings.md 8) can arrive where vanilla does.

    python3 tools/spikes/x2-neighbour-ends/measure.py [soma|samus]   # -> build/x2-measure/<hero>.json

Uses lane X's x-aria tours (tools/emu_checks/x_crossings.py): two tracer sessions, each linking one end of every
transition room; at each arrival the hero walks across the room and through its other, vanilla door into the
neighbour room. Recorded per neighbour side, frame by frame from the door's trigger: the first frame in the neighbour
room (room pointer changed) and the first controllable frame there: the player's screen position (entity +0x42,
+0x46), the camera, the facing bit, the current sector/room bytes and the room-entry variables 0x02000334-0x0200033A
(camera x, y, player screen x, y), which an arrival writes. Numbers only; nothing of the ROM is written.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import x_crossings as X  # noqa: E402
from emu_checks.aria_crossing import P, A_PRIO, A_CAM_X, A_CAM_Y, sx  # noqa: E402
import sram_trace as T  # noqa: E402

ENTRY = 0x02000334
WATCH = [(C.A_ROOM, 32), (C.A_MENU, 8), (A_PRIO, 8), (C.A_GS, 8), (P + 0x42, 16), (P + 0x46, 16), (A_CAM_X, 16),
         (A_CAM_Y, 16), (P + 0x58, 8), (X.A_CUR, 8), (X.A_CUR + 1, 8), (ENTRY, 16), (ENTRY + 2, 16), (ENTRY + 4, 16),
         (ENTRY + 6, 16), (C.A_PUPD, 32)]


def state(v):
    return {"room": "0x%08X" % v[0], "menu": v[1], "prio": v[2] >> 2, "gs": v[3], "px": [sx(v[4]), sx(v[5])],
            "camera": [v[6], v[7]], "facing_left": bool(v[8] & 0x40), "cur": [v[9], v[10]],
            "entry": {"cam": [v[11], v[12]], "xy": [sx(v[13]), sx(v[14])]}, "pupd": "0x%08X" % v[15]}


class Measure(X.Tour):
    found = {}

    def aria_walk_and_exit(self, rec, name, nxt):
        t = self.t
        inward = "LEFT" if rec["facing"] else "RIGHT"
        room0 = t.read(C.A_ROOM)
        t.keys(inward)
        met, _ = t.until(400, C.A_MENU, 8, "==", 3)
        rows, _ = t.frames(150, WATCH, stop=(C.A_MENU, 8, "==", 1))
        more, _ = t.frames(4, WATCH)
        rows += more
        t.keys("none")
        first = next((r for r in rows if r["v"][0] != room0 and r["v"][3] == 4), None)
        ctl = next((r for r in rows if r["v"][0] != room0 and r["v"][1] == 1 and r["v"][2] >> 2 == 0 and r["v"][15]),
                   None)
        side = "right" if inward == "RIGHT" else "left"
        key = name.split("/", 1)[1].rsplit("-", 1)[0] + "-" + side   # bound-SS-RR-<side of the door walked out of>
        self.found[key] = {"from_arrival": name, "trigger": met, "first": first and dict(state(first["v"]),
                                                                                         frame=first["frame"]),
                           "control": ctl and dict(state(ctl["v"]), frame=ctl["frame"]),
                           "before_rows": len(rows)}
        t.run(6)
        # back into the transition room and out through the end itself (as the check), so the tour goes on
        outward = "RIGHT" if inward == "LEFT" else "LEFT"
        t.keys(outward)
        met, _ = t.until(600, C.A_MENU, 8, "==", 3)
        if met:
            met, _ = t.until(120, C.A_MENU, 8, "==", 1)
        t.run(2)
        met, fr = t.until(400, C.A_MENU, 8, "==", 3)
        t.keys("none")
        return {"exit_trigger_frame": fr}, ([] if met else ["exit never triggered"])


def main(argv):
    hero = argv[0] if argv else "soma"
    out = os.path.join(projconfig.BUILD, "x2-measure")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    tours, by = X.tours_aria()
    recs = X.records()
    rom_aria = X.aria_rom_facts()
    for ti, order in enumerate(tours):
        img, info = X._image("measure%d" % ti, hero, order, None, out)
        t = T.Tracer(img, os.path.join(out, "scratch"), timeout=X.TIMEOUT)
        m = Measure(t, out, hero, info, None, rom_aria, None, recs)
        try:
            hops = m.run(order, by, shots=False)
        finally:
            t.close()
        print("tour %d: %d hops, problems %s" % (ti, len(hops), [h["problems"] for h in hops if h["problems"]]))
    with open(os.path.join(out, "%s.json" % hero), "w", encoding="utf-8") as f:
        json.dump(Measure.found, f, indent=1, sort_keys=True)
    print("%d neighbour sides measured -> %s" % (len(Measure.found), os.path.join(out, "%s.json" % hero)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
