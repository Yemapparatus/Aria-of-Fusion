"""Spike (lane PA; docs/design/m15-playtest-castle.md 4): Samus's speed in the castle's big rooms (the lead,
2026-11-22: "I'm still having a bit of lag as Samus in the castle especially as Samus in the big rooms").

The MARS demo image of this tree (make demo-mars; KIND=vanilla for make demo's), New as SAMUS, the ride and the
crossing, her kit (slib.kit), then Aria's room request into each room of ROOMS (sector-room:x:y, the room-request
position) and three phases there: standing 120 frames, running 120 frames (RIGHT, or LEFT when RUN=LEFT), running and
firing every 4 frames 120 frames. Per phase: Aria's frame counter against emulated frames, the unit's update and draw
hook means (CTL+0x08, CTL+0xCC) and its nine segments (samus.c seg: swap in, physics, collision, graphics, swap out,
Aria's camera and streaming, hit pass, projectiles, draw), and the room's live entities. PROF=room:N also writes a
profile of N frames of running in that room (the tracer's prof command) to build/pa-castle/bigrooms/<tag>/prof.txt.

    python3 tools/spikes/pa-castle/bigrooms.py [TAG]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "samus-speed"))
import slib as L  # noqa: E402

SEG = ["swap_in", "physics", "collision", "graphics", "swap_out", "aria", "hit", "proj", "draw"]
DEFAULT = "0-0:40:150,0-5:40:150,1-6:200:100,4-1:60:100,7-19:60:100,3-1:60:100"


def main():
    kind = os.environ.get("KIND", "mars")
    tag = sys.argv[1] if len(sys.argv) > 1 else kind
    out = os.path.join(L.ROOT, "build", "pa-castle", "bigrooms", tag)
    s = L.Sess(L.image(kind), out, "s", timeout=120)
    t, p = s.t, s.p
    res = {"kind": kind, "image": L.image(kind), "rooms": []}
    prof = os.environ.get("PROF")

    def phase(name, seq, reps=1):
        for i in range(9):
            t.write(L.CTL + 0x98 + i, 8, 0)
        f0 = (t.frame(), t.read(L.A_FRAME, 32))
        c0 = (t.read(L.CTL + 0xEC, 32), t.read(L.CTL + 0xF0, 32), t.read(L.CTL + 4, 32))
        rows = []
        for _ in range(reps):
            for k, nf in seq:
                p.keys(k)
                for _ in range(nf):
                    p.run(1)
                    rows.append((t.read(L.CTL + 0x08, 16), t.read(L.CTL + 0xCC, 8), list(t.mem(L.CTL + 0x60, 9))))
        p.keys("none")
        f1 = (t.frame(), t.read(L.A_FRAME, 32))
        c1 = (t.read(L.CTL + 0xEC, 32), t.read(L.CTL + 0xF0, 32), t.read(L.CTL + 4, 32))
        ups = max(1, c1[2] - c0[2])
        m = max(1, len(rows))
        r = {"name": name, "pct": round(100.0 * (f1[1] - f0[1]) / max(1, f1[0] - f0[0]), 1),
             "update": round(sum(x[0] for x in rows) / m, 1), "hook": round(sum(x[1] for x in rows) / m, 1),
             "seg": {SEG[i]: round(sum(x[2][i] for x in rows) / m, 1) for i in range(9)},
             "enemies": len(L.enemies(t)),
             "cells_hit_miss_per_update": [round((c1[0] - c0[0]) / ups, 1), round((c1[1] - c0[1]) / ups, 1)],
             "entities": sum(1 for e in range(0x1B, 0xD0) if t.read(L.P0 + e * 0x84, 32))}
        return r

    try:
        res["cross"] = L.new_samus_to_castle(s).get("room")
        L.kit(t)
        run = os.environ.get("RUN", "RIGHT")
        for spec in os.environ.get("ROOMS", DEFAULT).split(","):
            rm, x, y = spec.split(":")
            sec, r = (int(v) for v in rm.split("-"))
            x, y = int(x), int(y)
            cy = max(0, y - 100)
            L.aria_room_request(t, sec, r, x, y - cy)
            t.write(0x020003FC, 32, cy << 16)
            p.run(30)
            ok = L.wait_castle_control(s)
            p.run(30)
            p.run(60)
            room = {"room": rm, "arrived": ok, "game_room": list(L.W.a_room(t))}
            room["stand"] = phase("stand", [("none", 120)])
            s.shot(rm + "-stand")
            if prof and prof.split(":")[0] == rm:
                p.keys(run)
                print(t.cmd("prof %s %s" % (prof.split(":")[1], os.path.join(out, "prof-%s.txt" % rm))))
                p.keys("none")
            room["run"] = phase("run", [(run, 120)])
            room["fire"] = phase("run firing every 4", [(run + "+B", 2), (run, 2)], 30)
            if prof and prof.split(":")[0] == rm:
                # the profile of running and firing every 4 frames: 2-frame profiles, B held in every other one
                acc = {}
                for k in range(int(prof.split(":")[1]) // 2):
                    p.keys(run + "+B" if k % 2 == 0 else run)
                    f = os.path.join(out, "prof-part.txt")
                    t.cmd("prof 2 %s" % f)
                    for line in open(f):
                        a, c = line.split()
                        acc[a] = acc.get(a, 0) + int(c)
                p.keys("none")
                with open(os.path.join(out, "prof-fire-%s.txt" % rm), "w") as fh:
                    for a, c in sorted(acc.items(), key=lambda x: -x[1]):
                        fh.write("%s %d\n" % (a, c))
            s.shot(rm + "-fire")
            res["rooms"].append(room)
            print(json.dumps(room), flush=True)
    finally:
        res["problems"] = s.P
        s.close()
        with open(os.path.join(out, "result.json"), "w") as fh:
            json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
