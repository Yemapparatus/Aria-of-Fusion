"""Spike (lane PA; docs/design/m15-playtest-castle.md 4.2): is IWRAM above the Samus unit's image free while she plays
the castle? The coordinating session asked for about 300 bytes more for her collision code, with evidence, before
anything is taken.

The MARS demo image of this tree (make demo-mars; KIND=vanilla for make demo's), New as SAMUS, the ride and the
crossing, her kit (slib.kit). Then, in each scenario below (each by Aria's room request, so Aria is not booted again
and IWRAM is not cleared), a canary pattern is written over CANARY (default 0x03006F84-0x03007C00, everything above
her image up to a little above the deepest stack seen before) at a frame's end, the scenario is played, and the range
is read back: the words that changed. The stack grows down from Aria's main loop (about 0x03007Cxx), so the changed
words that run down from the top without a gap are stack; the lowest of them is the stack's depth in that scenario,
and any changed word below a gap is someone's data. The tracer's watch on the same range names the code of each store
below 0x03007800 (CPU stores; DMA and the BIOS are seen only by the canary).

Scenarios: 00-05 running and firing (stairs, the pool), 08-09 firing her Ice Beam among its enemies, 06-07 Death's
scythe (beam and Screw Attack), 01-06 the Manticore (missiles, Screw Attack), a power bomb in 00-03, her pause screen
(START, then START), a save at 00-14's statue.

    python3 tools/spikes/pa-castle/iwram_free.py [TAG]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "samus-speed"))
import slib as L  # noqa: E402

PATTERN = 0x5AA5C33C


def main():
    kind = os.environ.get("KIND", "mars")
    tag = sys.argv[1] if len(sys.argv) > 1 else kind
    lo, hi = (int(v, 0) for v in os.environ.get("CANARY", "0x03006F84:0x03007C00").split(":"))
    lo &= ~3
    out = os.path.join(L.ROOT, "build", "pa-castle", "iwram", tag)
    s = L.Sess(L.image(kind), out, "s", timeout=120)
    t, p = s.t, s.p
    res = {"kind": kind, "range": ["0x%08X" % lo, "0x%08X" % hi], "scenarios": []}

    def arm():
        for a in range(lo, hi, 4):
            t.write(a, 32, PATTERN)

    def read(name, watch):
        d = t.mem(lo, hi - lo)
        changed = [lo + i for i in range(0, hi - lo, 4) if int.from_bytes(d[i:i + 4], "little") != PATTERN]
        top = hi
        while top - 4 in changed:
            top -= 4
        below = [a for a in changed if a < top]
        r = {"name": name, "changed": len(changed), "stack_low": "0x%08X" % top if top < hi else None,
             "below_stack": ["0x%08X" % a for a in below[:20]], "n_below": len(below)}
        if watch and os.path.exists(watch):
            pcs = {}
            for line in open(watch):
                f = line.split()
                if len(f) >= 4 and int(f[3], 16) < 0x03007800:
                    pcs[f[1]] = pcs.get(f[1], 0) + 1
            r["stores_below_0x03007800_by_pc"] = dict(sorted(pcs.items(), key=lambda x: -x[1])[:10])
        res["scenarios"].append(r)
        print(json.dumps(r), flush=True)

    def scenario(name, room, x, y, seq, reps=1, setup=None):
        cy = max(0, y - 100)
        L.aria_room_request(t, room[0], room[1], x, y - cy)
        t.write(0x020003FC, 32, cy << 16)
        p.run(30)
        L.wait_castle_control(s)
        p.run(30)
        if setup:
            setup()
        arm()
        watch = os.path.join(out, "watch-%s.txt" % name)
        t.cmd("watch 0x%08X 0x%08X %s" % (lo, hi, watch))
        if callable(seq):
            seq()
        else:
            for _ in range(reps):
                for k, n in seq:
                    p.keys(k)
                    p.run(n)
        p.keys("none")
        p.run(20)
        t.cmd("watch off")
        s.shot(name)
        read(name, watch)

    try:
        res["cross"] = L.new_samus_to_castle(s).get("room")
        L.kit(t)
        t.write(L.EQ + 0x0C, 8, t.read(L.EQ + 0x0C, 8) | 0x08)          # her Screw Attack
        fire = [("RIGHT+B", 2), ("RIGHT", 2)]
        scenario("00-05", (0, 5), 40, 150, fire, 60)
        scenario("08-09", (8, 9), 100, 100, fire + [("LEFT+B", 2), ("LEFT", 2)], 60)
        scenario("06-07", (6, 7), 200, 128, [("RIGHT", 6), ("RIGHT+A", 40), ("none", 20), ("UP+B", 3), ("UP", 9)], 8)
        scenario("01-06", (1, 6), 200, 830, [("RIGHT", 6), ("RIGHT+A", 40), ("R", 6), ("R+B", 3), ("none", 20)], 6)
        scenario("00-03-pb", (0, 3), 60, 159, [("DOWN", 6), ("none", 6), ("DOWN", 6), ("none", 16), ("R+B", 4),
                                                ("none", 200)])
        scenario("pause", (0, 3), 60, 159, [("START", 3), ("none", 90), ("START", 3), ("none", 60)])
        def save():
            from emu_checks import statue_twice as ST, swap_statue as SS
            ST.walk_to_statue(p)
            res["save_dialogue"] = SS.open_dialogue(p)
            SS.save_here(p)
            res["saves"] = SS.facts(t.sram())["saves"]
        scenario("00-14-save", (0, 14), 0x60, 0x80, save)
        res["hero_room"] = list(L.W.a_room(t))
    finally:
        res["problems"] = s.P
        s.close()
        with open(os.path.join(out, "result.json"), "w") as fh:
            json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
