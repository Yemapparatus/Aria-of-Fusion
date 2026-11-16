#!/usr/bin/env python3
"""samus-mode spike (the lead, 2026-11-16: "It might be worth doing a frozen enemy audit on all enemies"). For every
enemy id the castle places (the first placement of each, read from the user's Aria ROM), one tracer session: New as
SAMUS on the MARS demo image (her kit, the Ice Beam), Aria's room request beside it (48 px to its left, at its height),
her beam fired RIGHT three times, then UP three times; then, over 90 frames,
every entity of that id or a child of one: frozen (a record at EWRAM 0x0203D300), moved while frozen, not frozen.
Runs JOBS sessions at a time (the emulator slots). Output build/samus-mode/freeze-audit.json and a table on stdout.

    python3 tools/spikes/samus-mode/freeze_audit.py [JOBS]          (all)
    python3 tools/spikes/samus-mode/freeze_audit.py one ID ROOM X Y  (one session, JSON on stdout)"""
import glob
import json
import os
import re
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
ROOT = os.path.normpath(os.path.join(TOOLS, ".."))
sys.path.insert(0, TOOLS)
P0, SLOT = 0x020004E4, 0x84


def placements():
    import aria_doors
    A = aria_doors.Aria()
    labels = {}
    for f in glob.glob(os.path.join(ROOT, "ref", "cvaos", "asm", "code", "*.s")):
        for m in re.finditer(r"^Enemy(\w+)Create: @ 0x([0-9A-F]{8})", open(f).read(), re.M):
            labels[int(m.group(2), 16)] = m.group(1)
    first, seen = {}, set()
    for (s, r), hdr in sorted(A.rooms().items()):
        if hdr in seen:
            continue
        seen.add(hdr)
        ep = A.w(hdr + 0x14)
        for e in range(80):
            p = ep + 12 * e
            x, y = struct.unpack_from("<hh", A.b, p - 0x08000000)
            if x == 0x7FFF:
                break
            if A.b[p + 5 - 0x08000000] == 1:
                i = A.b[p + 6 - 0x08000000]
                if i not in first:
                    c = struct.unpack_from("<I", A.b, 0x080E9644 + 36 * i - 0x08000000)[0] & ~1
                    first[i] = {"id": i, "name": labels.get(c, "?"), "room": "%02d-%02d" % (s, r), "x": x, "y": y}
    return [first[i] for i in sorted(first)]


def one(i, room, x, y):
    from emu_checks import _common as C  # noqa: F401
    from emu_checks import adventure_play as AP
    from emu_checks import demo_world as W
    from emu_checks import heroes_play as H
    from emu_checks.crossing_progress import aria_room_request
    import sram_trace as T
    img = os.path.join(ROOT, "build", "demo-mars", "combined.gba")
    out = os.path.join(ROOT, "build", "samus-mode", "freeze-audit", "%02X" % i)
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
    p = AP.Play(t, [])
    res = {"id": i}

    def group():
        sel = {P0 + e * SLOT for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32)
               and t.read(P0 + e * SLOT + 0x36, 8) == i}
        o = {}
        for e in range(0x1B, 0xD0):
            a = P0 + e * SLOT
            if t.read(a, 32) and (a in sel or t.read(a + 0x1C, 32) in sel):
                o[e] = (AP.AC.sx(t.read(a + 0x42, 16)) + t.read(0x0200A09A, 16),
                        AP.AC.sx(t.read(a + 0x46, 16)) + t.read(0x0200A09E, 16))
        return o

    def frozen():
        rec = bytes(t.mem(0x0203D300, 40 * 6))
        return {rec[k * 6 + 4] for k in range(40) if rec[k * 6 + 5]}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, [], "New")
        W.ride_in(p, [], "r")
        W.step_off_and_board(p, 0, [], "b")
        W.elevator_to_castle(p, [], "c")
        p.run(100)
        aria_room_request(t, int(room[:2]), int(room[3:]), max(16, x - 48), max(16, y - 60))
        p.run(40)
        res["room_ok"] = list(W.a_room(t)) == [int(room[:2]), int(room[3:])]
        r0 = t.read(0x0203DC98, 16)
        e0 = t.read(0x02036B12, 16)                      # her energy (gEquipment +2 in her swap buffer)
        t.keys("RIGHT")
        p.run(3)
        best = (0, None, None)
        for keys in ("B", "B", "B", "UP+B", "UP+B", "UP+B"):
            t.keys(keys)
            p.run(2)
            t.keys("UP" if "UP" in keys else "none")
            p.run(14)
            g, fz = group(), frozen()
            n = sum(1 for e in g if e in fz)
            if n > best[0]:
                best = (n, g, fz)
        t.keys("none")
        g0, fz = (best[1], best[2]) if best[1] else (group(), frozen())
        p.run(90)
        g1, fz1 = group(), frozen()
        still_frozen = [e for e in g0 if e in fz and e in fz1]
        res.update({"parts": len(g0), "frozen": sum(1 for e in g0 if e in fz),
                    "moved_frozen": sum(1 for e in still_frozen if g1.get(e) != g0[e]),
                    "refused": t.read(0x0203DC98, 16) - r0, "her_energy_lost": e0 - t.read(0x02036B12, 16)})
        t.shot(os.path.join(out, "end.png"))
    except Exception as ex:                              # noqa: BLE001 - an audit row, not a check
        res["error"] = repr(ex)[:200]
    finally:
        t.close()
    return res


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "one":
        print(json.dumps(one(int(sys.argv[2], 0), sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))))
        return
    jobs = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    rows = placements()

    def run(r):
        o = subprocess.run([sys.executable, __file__, "one", str(r["id"]), r["room"], str(r["x"]), str(r["y"])],
                           capture_output=True, text=True, timeout=300)
        try:
            res = json.loads(o.stdout.strip().splitlines()[-1])
        except Exception:                                # noqa: BLE001
            res = {"error": (o.stderr or o.stdout)[-300:]}
        res.update(r)
        return res
    with ThreadPoolExecutor(jobs) as ex:
        results = list(ex.map(run, rows))
    path = os.path.join(ROOT, "build", "samus-mode", "freeze-audit.json")
    json.dump(results, open(path, "w"), indent=1)
    for r in results:
        print("%02X %-18s %s %5d,%4d  parts %2s frozen %2s moved %2s refused %2s %s" % (
            r["id"], r["name"][:18], r["room"], r["x"], r["y"], r.get("parts", "-"), r.get("frozen", "-"),
            r.get("moved_frozen", "-"), r.get("refused", "-"), r.get("error", "")[:60]))


if __name__ == "__main__":
    main()
