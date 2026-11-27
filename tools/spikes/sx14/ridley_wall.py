#!/usr/bin/env python3
"""Lane SX, batch 14 (the lead, 2026-11-26: "Ridley let me go after grabbing me (Soma) and I zipped through the wall and
out of bounds"; docs/design/m14-sox.md 13.3): where Ridley's claw carries him, and where its letting go leaves him.

    python3 tools/spikes/sx14/ridley_wall.py [TAG] [--early N]

soma_boss.py's soma-boss-ridley start (the playtest image with his pickups, Sector 1 room 27, Ridley come), then jumps
until the claw holds him. While it holds: every frame his place (Fusion's sub-pixels, feet), Ridley's, and how many of
his body's probes (12 x 28 px about his feet: corners and middles, as soma.c's) are in solid clipdata (air and solid
read as soma.c soma_clip_kind does from Fusion's tables; other kinds counted apart). B is held all along (a charge);
on the first frame his body is in a wall with the charge full (or after N frames with --early), B is let go with
Ridley's count since its last scream at 499 (gBossWork5): the charged swing hurts Ridley, it screams and drops him.
Then 240 frames: his place, the probes, the room's bounds. Pictures at the letting go and after. build/sx14/ridley-TAG/.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import soma_boss as B  # noqa: E402

BG = 0x03000084                         # gBackgroundsData: +0x18 the clip map, +0x1C width, +0x1E height (blocks)
TCP = 0x03004DDC                        # gTilemapAndClipPointers: +4 the clip types of the room's values
COLL_TYPES = 0x083BF5C0                 # sClipdataTilemapCollisionTypes (values with bit 15)
HALF_W, HEIGHT = 24, 112                # soma.c: 12 px wide, 28 px tall, in sub-pixels
CH = 0x03006E60                         # charge.c struct Chg +0: the count (64 full)


class Room:
    def __init__(self, t):
        self.t = t
        self.w, self.h = t.read(BG + 0x1C, 16), t.read(BG + 0x1E, 16)
        self.map = t.read(BG + 0x18, 32)
        self.types = t.read(TCP + 4, 32)
        self.cache = {}

    def kind(self, ys, xs):
        if xs < 0 or (xs >> 6) >= self.w:
            return 1
        if ys < 0:
            return 0
        if (ys >> 6) >= self.h:
            return 1
        k = (ys >> 6) * self.w + (xs >> 6)
        if k not in self.cache:
            c = self.t.read(self.map + 2 * k, 16)
            self.cache[k] = self.t.read(COLL_TYPES + (c & 0x7FFF), 8) if c & 0x8000 else self.t.read(self.types + c, 8)
        return self.cache[k]

    def probes(self, x, y):
        pts = [(y - 1, x - HALF_W + 1), (y - 1, x + HALF_W - 1), (y - HEIGHT // 2, x - HALF_W + 1),
               (y - HEIGHT // 2, x + HALF_W - 1), (y - HEIGHT + 1, x - HALF_W + 1), (y - HEIGHT + 1, x + HALF_W - 1),
               (y - HEIGHT // 2, x)]
        ks = [self.kind(a, b) for a, b in pts]
        return {"solid": sum(1 for k in ks if k == 1), "other": sum(1 for k in ks if k > 1)}


def main(argv):
    tag = argv[0] if argv and not argv[0].startswith("--") else "now"
    early = int(argv[argv.index("--early") + 1]) if "--early" in argv else None
    at_x = int(argv[argv.index("--at-x") + 1]) if "--at-x" in argv else None    # let go once x >= it (< 0: x <= -it)
    out = os.path.join(ROOT, "build", "sx14", "ridley-" + tag)
    os.makedirs(out, exist_ok=True)
    log = {"held": [], "after": []}

    def fight(t, want, r, out_):
        r["room"] = B.warp(t, 1, 58)
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
        B.hold(t, "LEFT", 70)
        for i in range(0, 900, 2):
            rd = B.find(t, B.RIDLEY)
            if rd and not rd["st"] & 0x8000:
                break
            t.run(2)
        t.write(B.REC_CHG if hasattr(B, "REC_CHG") else 0x0203E800 + 0x10 + 0x190 + 8, 8,
                t.read(0x0203E800 + 0x10 + 0x190 + 8, 8) | 1)
        grab = None
        for i in range(1500):
            t.write(B.SOMA_HP, 16, 9999)
            t.keys("A+B" if i % 45 < 20 else "B")      # (a charge held from the start: ready at once under the claw)
            t.run(1)
            if B.ridley_claw(t):
                grab = i
                break
        r["grab_after"] = grab
        if grab is None:
            return
        room = Room(t)
        r["room_blocks"] = [room.w, room.h]
        r["solid_rows"] = ["".join("#" if room.kind(by * 64 + 32, bx * 64 + 32) == 1 else
                                   ("/" if room.kind(by * 64 + 32, bx * 64 + 32) > 1 else ".") for bx in range(room.w))
                           for by in range(room.h)]
        let = None
        for i in range(1200):
            t.write(B.SOMA_HP, 16, 9999)
            x, y = B.pos(t)
            rd = B.find(t, B.RIDLEY)
            pr = room.probes(x, y)
            held = bool(B.ridley_claw(t))
            log["held"].append([i, x, y, rd and [rd["x"], rd["y"], rd["pose"]], pr["solid"], pr["other"], held,
                                t.read(CH, 8)])
            if not held:
                r["dropped_on_its_own"] = i
                break
            if at_x is not None:
                go = x >= at_x if at_x > 0 else x <= -at_x
            else:
                go = pr["solid"] if early is None else i >= early
            if let is None and t.read(CH, 8) >= 64 and go:
                let = i
                t.write(B.BOSS_WORK5, 16, 499)
                t.keys("none")              # B let go: the charged swing
                t.shot(os.path.join(out, "let-go.png"))
            else:
                t.keys("B" if let is None else "none")
            t.run(1)
        r["let_go_at"] = let
        t.keys("none")
        for i in range(240):
            t.write(B.SOMA_HP, 16, 9999)
            x, y = B.pos(t)
            pr = room.probes(x, y)
            log["after"].append([i, x, y, pr["solid"], pr["other"], bool(B.ridley_claw(t)),
                                 [t.read(B.AREA, 8), t.read(B.ROOM, 8)]])
            if i in (0, 10, 30, 60, 120):
                t.shot(os.path.join(out, "after-%03d.png" % i))
            t.run(1)
    fight.weapon = B.BROADSWORD
    ok, res = B.run("sx14-ridley-" + tag, fight, B.MUT, pickups=True)
    res["log"] = log
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    held = log["held"]
    ins = [h for h in held if h[4]]
    print("grab after", res.get("grab_after"), "room blocks", res.get("room_blocks"), "held frames", len(held),
          "frames in a wall while held", len(ins), "first", ins[:2])
    print("let go at", res.get("let_go_at"), "dropped on its own", res.get("dropped_on_its_own"))
    a = log["after"]
    rel = next((h for h in a if not h[5]), None)
    print("after: first free frame", rel)
    print("after: in a wall", [h[:5] for h in a if h[3]][:8])
    print("after: last", a[-1] if a else None, "x range", (min(h[1] for h in a), max(h[1] for h in a)) if a else None)
    print("problems", res.get("problems"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
