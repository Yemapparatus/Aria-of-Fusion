#!/usr/bin/env python3
"""soma-mode spike (research only): the Hippogryph (ability soul 4) at a ceiling and its refresh in mid-air, as Aria
runs it, for the station (docs/design/m8-soma-mode.md 42). The soma-combat lab's image: New as Soma, every ability
soul owned and switched on in his player block, a hand-over to a castle room (default 0x8001, whose ceiling a held
jump meets), a step (STEP), then each trial of TRIALS from standing; per frame his position, velocity, state byte
(+0x0A), the flag word (+0x10: bit 1 airborne, bit 2 double jump used, bit 4 Hippogryph used, read in cvaos
sub_08019180 and sub_080190E0), animation. Writes build/soma-combat/hippo/hippo.json.

    python3 tools/spikes/soma-mode/hippo.py [ARRIVAL]

Each trial is "name=KEYS:frames;KEYS:frames;..." ("+" joins keys, "none" no key)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

TRIALS = os.environ.get("TRIALS", ";".join([
    "ground=UP:2,UP+L:2,none:70",
    "air=A:6,A+L:2,none:70",
    "hdh=A:4,A+L:2,none:20,A:2,none:10,L:2,none:20,A:2,none:10,L:2,none:60",
    "dhd=A:4,none:4,A:2,none:10,L:2,none:20,A:2,none:10,L:2,none:60",
    "hh=A:4,A+L:2,none:20,L:2,none:60",
]).replace(";", "|"))


def main():
    arrival = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8001
    lab = L.Lab(os.environ.get("TAG", "hippo"), None, variant="lab-spear")
    t = lab.t
    out = {"trials": {}, "ftrials": {}}
    try:
        lab.new_soma()
        if arrival:
            lab.aria_goto(arrival)
        for o, v in ((0x02013392, 0x11), (0x02013393, 0x11), (0x02013394, 0x11), (0x02013396, 0x3F)):
            t.write(o, 8, v)
        t.keys(os.environ.get("STEP", "LEFT"))
        t.run(int(os.environ.get("STEP_N", "40")))
        t.keys("none")
        t.run(40)
        for trial in TRIALS.split("|"):
            name, script = trial.split("=")
            rows = []
            for i, step in enumerate(script.split(",")):
                k, n = step.split(":")
                t.keys(k)
                for f in range(int(n)):
                    t.run(1)
                    r = lab.aria_row()
                    e = bytes.fromhex(r["e"])
                    rows.append({"k": k, "x": r["x"], "y": r["y"], "vx": r["vx"], "vy": r["vy"], "st": r["state"],
                                 "fl": "%08X" % int.from_bytes(e[0x10:0x14], "little"), "anim": r["anim"],
                                 "e16": int.from_bytes(e[0x16:0x18], "little"),
                                 "e14": int.from_bytes(e[0x14:0x16], "little")})
            out["trials"][name] = rows
            t.keys("none")
            t.run(60)
        if os.environ.get("STATION", "1") == "1":
            # The Main Deck's docking hall (0x0002), his feet put on its floor (row 11) at x 200 px as soma-float
            # does, and a ceiling poked into its clipdata RAM: row CEIL_ROW (6: its underside 36 px above his head,
            # Aria's room of 0x8001 gives 38.6), columns 8-17, SOLID.
            st = lab.to_station(0x0002)
            out["station"] = st
            ceil_row = int(os.environ.get("CEIL_ROW", "6"))
            clip, cw = t.read(0x0300009C, 32), t.read(0x030000A0, 16)
            out["cells"] = {r: [t.read(clip + 2 * (r * cw + c), 16) for c in range(8, 18)] for r in range(4, 12)}
            for c in range(8, 18):
                t.write(clip + 2 * (ceil_row * cw + c), 16, 0x10)

            def place():
                t.write(0x03001244 + 0x16, 16, 200 * 4)
                t.write(0x03001244 + 0x18, 16, 11 * 64 - 1)
                t.run(10)
                t.keys("RIGHT")
                t.run(1)
                t.keys("none")
                t.run(30)
            for trial in TRIALS.split("|"):
                name, script = trial.split("=")
                rows = []
                place()
                for step in script.split(","):
                    k, n = step.split(":")
                    t.keys(k)
                    for f in range(int(n)):
                        t.run(1)
                        r = lab.fusion_row()
                        mv = t.mem(0x03006140, 4)
                        rows.append({"k": k, "x": r["x"], "y": r["y"], "vx": r["vx"], "vy": r["vy"],
                                     "g": r["grounded"], "anim": r["anim"], "mv": mv.hex(),
                                     "dj": t.read(0x03006025, 8)})
                out["ftrials"][name] = rows
                t.keys("none")
                t.run(60)
    finally:
        lab.close()
    lab.save("hippo.json", out)
    for name, rows in out["trials"].items():
        print("==", name)
        for i, r in enumerate(rows):
            print("%3d %-6s x %8.3f y %8.3f vy %8.3f st %2d fl %s an %s e14 %d" % (
                i, r["k"], r["x"], r["y"], r["vy"], r["st"], r["fl"], r["anim"], r["e14"]))
    for name, rows in out["ftrials"].items():
        print("== station", name)
        for i, r in enumerate(rows):
            print("%3d %-6s y %8.3f vy %8.3f g %d mv %s an %s dj %d" % (
                i, r["k"], r["y"], r["vy"], r["g"], r["mv"], r["anim"], r["dj"]))


if __name__ == "__main__":
    main()
