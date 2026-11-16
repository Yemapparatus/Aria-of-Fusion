"""samus-speed spike: Aria's own frame counter (0x02000000) against emulated frames, and where her frame goes (the
unit's counters), phase by phase, in one scenario.

  python3 tools/spikes/samus-speed/speed.py KIND SCENARIO [TAG]
    KIND      vanilla | mars (slib.image)
    SCENARIO  00 (the castle corridor: running, and running while firing every 4 frames; m5 43), 03 (three zombies,
              Aria's room request), 05 (the demo's own walk from 00-04 into 00-05, then the pool),
              06 (five skeletons, room request), rr (00-03 and 00-06 three times each, running and firing);
              a trailing "s" plays Soma instead (03s, 05s, 06s)
Output: build/samus-speed/<TAG or KIND-SCENARIO>/result.json, screenshots and m.png."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slib as L  # noqa: E402

kind, scen = sys.argv[1], sys.argv[2]
tag = sys.argv[3] if len(sys.argv) > 3 else "%s-%s" % (kind, scen)
soma = scen.endswith("s")
room = scen.rstrip("s")
out = os.path.join(L.OUT, tag)
s = L.Sess(L.image(kind), out, "s")
t, p = s.t, s.p
res = {"kind": kind, "scenario": scen, "image": L.image(kind), "phases": []}
SEG = ["swap_in", "physics", "collision", "graphics", "swap_out", "aria", "hit", "proj", "draw"]


def phase(name, seq, reps=1, shot_at=None):
    if not soma:
        for i in range(9):
            t.write(L.CTL + 0x98 + i, 8, 0)
        t.write(L.CTL + 0x0A, 16, 0)
        t.write(L.CTL + 0xCD, 8, 0)
    f0 = (t.frame(), t.read(L.A_FRAME, 32))
    c0 = (t.read(L.CTL + 0xEC, 32), t.read(L.CTL + 0xF0, 32)) if not soma else (0, 0)
    rows = []
    n = 0
    for _ in range(reps):
        for k, nf in seq:
            p.keys(k)
            for _ in range(nf):
                p.run(1)
                n += 1
                if shot_at and n == shot_at:
                    s.shot(name.replace(" ", "-"))
                if not soma:
                    seg = t.mem(L.CTL + 0x60, 9)
                    sp = t.mem(0x0203F3E0, 0x12)
                    rows.append((t.read(L.CTL + 0x08, 16), t.read(L.CTL + 0xCC, 8), list(seg), list(sp)))
    p.keys("none")
    f1 = (t.frame(), t.read(L.A_FRAME, 32))
    if not soma:      # Aria's cell lookups a frame: answered from the unit's cache, and made (m5 48)
        c1 = (t.read(L.CTL + 0xEC, 32), t.read(L.CTL + 0xF0, 32))
        cells = [round((c1[i] - c0[i]) / max(1, n), 1) for i in range(2)]
    r = {"name": name, "emulated": f1[0] - f0[0], "aria": f1[1] - f0[1],
         "pct": round(100.0 * (f1[1] - f0[1]) / max(1, f1[0] - f0[0]), 1), "enemies": len(L.enemies(t))}
    if not soma:
        r["cells_cached_made"] = cells
    if rows:
        m = len(rows)
        r["update_mean"] = round(sum(x[0] for x in rows) / m, 1)
        r["update_max"] = t.read(L.CTL + 0x0A, 16)
        r["hook_mean"] = round(sum(x[1] for x in rows) / m, 1)
        r["hook_max"] = t.read(L.CTL + 0xCD, 8)
        r["seg_mean"] = {SEG[i]: round(sum(x[2][i] for x in rows) / m, 1) for i in range(9)}
        LAP = ["scan", "ProjUpd", "flare", "Particle", "DrawF", "SamusDraw", "DrawT", "-", "hud_pb", "hud_mis"]
        r["lap_mean"] = {LAP[i]: round(sum(x[3][i] for x in rows) / m, 1) for i in range(10) if i != 7}
        r["v0_mean"] = round(sum(x[3][8] | x[3][9] << 8 for x in rows) / m, 1)
        r["vhud_mean"] = round(sum(x[3][0xC] | x[3][0xD] << 8 for x in rows) / m, 1)
        r["vhud_minmax"] = (min(x[3][0xC] | x[3][0xD] << 8 for x in rows), max(x[3][0xC] | x[3][0xD] << 8 for x in rows))
        r["clip_mean"] = round(sum(x[3][0x10] | x[3][0x11] << 8 for x in rows) / m, 1)
    if not shot_at:
        s.shot(name.replace(" ", "-"))
    res["phases"].append(r)
    print(r, flush=True)


try:
    if not soma:
        res["cross"] = L.new_samus_to_castle(s).get("room")
    else:
        L.new_soma(s)
        p.aria_ctl()
    res["t_castle"] = s.wall()
    if room == "03":
        res["arrived"] = L.goto_room(s, 0, 3, 60, 159, not soma)
        if not soma:
            L.kit(t)
        p.run(200)
        if soma:
            phase("stand", [("none", 30)], 4)
            phase("swing every 15", [("RIGHT+B", 3), ("none", 12)], 16)
            phase("swing every 30", [("RIGHT+B", 3), ("RIGHT", 27)], 8)
        else:
            phase("stand", [("none", 30)], 4)
            phase("beam every 30", [("RIGHT+B", 3), ("RIGHT", 27)], 8)
            phase("beam every 15", [("RIGHT+B", 3), ("none", 12)], 16, shot_at=100)
            phase("missile every 27", [("R", 6), ("R+B", 3), ("R", 18)], 9, shot_at=40)
            phase("charge every 100", [("B", 80), ("none", 20)], 3, shot_at=84)
    elif room == "06":
        res["arrived"] = L.goto_room(s, 0, 6, 60, 150, not soma)
        if not soma:
            L.kit(t)
        p.run(200)
        for nm, k in (("walk right", "RIGHT"), ("walk left", "LEFT"), ("walk right 2", "RIGHT"),
                      ("walk left 2", "LEFT")):
            phase(nm, [(k, 180)], 1, shot_at=90)
    elif room == "00":
        # m5 43 (the lead, 2026-11-15: "decent slowdown at max fire rate of the full beam while running"): the
        # long castle corridor 00-00, running RIGHT with B tapped every 4 frames (the beam's fastest), her MARS kit
        res["arrived"] = L.goto_room(s, 0, 0, 40, 150, not soma)
        if not soma:
            L.kit(t)
        p.run(120)
        phase("stand", [("none", 30)], 2)
        phase("run", [("RIGHT", 120)], 1, shot_at=60)
        res["back"] = L.goto_room(s, 0, 0, 40, 150, not soma)
        p.run(60)
        phase("run firing every 4", [("RIGHT+B", 2), ("RIGHT", 2)], 60, shot_at=120)
        for sec, rm, x, y in ((0, 3, 40, 159), (0, 6, 40, 150)):
            res["to_%02d" % rm] = L.goto_room(s, sec, rm, x, y, not soma)
            p.run(60)
            phase("%02d run firing every 4" % rm, [("RIGHT+B", 2), ("RIGHT", 2)], 50, shot_at=100)
            res["back_%02d" % rm] = L.goto_room(s, sec, rm, x, y, not soma)
            p.run(60)
            phase("%02d run" % rm, [("RIGHT", 200)], 1)
    elif room == "rr":
        # m5 48: three entries into 00-03 and three into 00-06, each waiting a different time before 200 frames of
        # running and firing every 4 frames: one run follows one chain of the enemies' own behaviour, which any change
        # of timing changes; the mean of three is less of an accident.
        res["arrived"] = L.goto_room(s, 0, 0, 40, 150, not soma)
        if not soma:
            L.kit(t)
        for sec, rm, x, y in ((0, 3, 40, 159), (0, 6, 40, 150)):
            for wait in (60, 90, 120):
                res["to_%02d_%d" % (rm, wait)] = L.goto_room(s, sec, rm, x, y, not soma)
                p.run(wait)
                phase("%02d wait %d run firing every 4" % (rm, wait), [("RIGHT+B", 2), ("RIGHT", 2)], 50)
    elif room == "05":
        res["into_0005"] = L.W.castle_walk(p, "RIGHT", 400)
        p.run(260)                                   # the wooden door's hold
        if not soma:
            L.kit(t)
        phase("walk to the pool", [("RIGHT", 70)], 1)
        phase("stand at the pool", [("none", 60)], 1)
        if soma:
            phase("swing every 15", [("RIGHT+B", 3), ("none", 12)], 12)
        else:
            phase("missiles every 27", [("R", 6), ("R+B", 3), ("R", 18)], 6, shot_at=60)
            phase("power bomb", [("DOWN", 6), ("none", 6), ("DOWN", 6), ("none", 16), ("R+B", 4), ("none", 200)],
                  1, shot_at=110)
            phase("beam every 8", [("UP", 6), ("none", 30), ("RIGHT+B", 3), ("none", 5), ("RIGHT+B", 3), ("none", 5)]
                  + [("B", 3), ("none", 5)] * 24, 1, shot_at=120)
    res["wall"] = s.wall()
finally:
    res["problems"] = s.P
    s.close()
    L.dump(os.path.join(out, "result.json"), res)
L.montage(os.path.join(out, "m.png"), s.shots[:12], cols=4, scale=1)
