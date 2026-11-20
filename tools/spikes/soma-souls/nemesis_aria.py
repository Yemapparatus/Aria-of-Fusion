#!/usr/bin/env python3
"""soma-souls spike (research only, round 6 lane O): what Aria's enemies do while Nemesis is out
(docs/design/m8-soma-souls.md 41). The soma-combat lab's image: New as Soma, a hand-over to a castle arrival, a walk,
then either Nemesis thrown (UP+B with soul byte 52 worn) or nothing, and per frame every entity of Aria's table (slots
1-63: update pointer, place, speed, state +0x0A, counter +0x0D, flip +0x58), his place and HP, and Aria's target word
(gEwramData + 0x13168). Writes build/soma-combat/<tag>/nemesis.json (pointers and places only, no ROM bytes).

    python3 tools/spikes/soma-souls/nemesis_aria.py list ARRIVAL [ARRIVAL ...]       # the entities after arriving
    python3 tools/spikes/soma-souls/nemesis_aria.py run TAG --arrival A [--walk N] [--dir D] [--frames N] [--nemesis]
                                                    [--then "KEYS:frames,..."]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

EWRAM_PTR = 0x03000004          # unused: gEwramData is the fixed 0x02000000 block in cvaos (ewram.h)
TARGET = 0x02000000 + 0x13168   # cvaos gEwramData->unk_13110.unk_13168: the enemies' target (0: none)
NEMESIS = 52


def ents(t):
    out = []
    for i in range(1, 64):
        b = t.mem(L.ENT + i * 0x84, 0x84)
        upd = int.from_bytes(b[0:4], "little")
        if not upd:
            continue
        rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0  # noqa: E731
        out.append({"slot": i, "upd": "%08X" % upd, "x": round(rd(0x40), 3), "y": round(rd(0x44), 3),
                    "vx": round(rd(0x48), 3), "vy": round(rd(0x4C), 3), "st": b[0x0A], "b": b[0x0B], "d": b[0x0D],
                    "flip": b[0x58], "anim": b[0x64], "fr": b[0x65], "hp": int.from_bytes(b[0x30:0x32], "little")})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["list", "run"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--arrival", type=lambda s: int(s, 0), default=0x8001)
    ap.add_argument("--walk", type=int, default=0)
    ap.add_argument("--dir", default="LEFT")
    ap.add_argument("--frames", type=int, default=240)
    ap.add_argument("--nemesis", action="store_true")
    ap.add_argument("--target0", action="store_true", help="hold Aria's target word at 0 (none) from the THROW step on: "
                    "Nemesis's own effect (SkillNemesisUse, read), without the throw")
    ap.add_argument("--then", default="", help="keys after the throw (or the same frame without it): KEYS:frames,...")
    ap.add_argument("--wait", type=int, default=90, help="frames still after the arrival, before anything")
    ap.add_argument("--soul", type=int, default=NEMESIS, help="the red soul's equipped byte (Biphron 37)")
    ap.add_argument("--dump", default="", help="entity slots whose 0x84 bytes are kept each frame (hex)")
    ap.add_argument("--hp", type=int, default=0, help="his HP and max set to this first (0: as is)")
    a = ap.parse_args()
    tag = "nem-" + (a.args[0] if a.mode == "run" else "list")
    lab = L.Lab(tag, None, variant="lab-spear")
    t = lab.t
    out = {}
    try:
        lab.new_soma()
        if a.mode == "list":
            for arr in a.args:
                lab.aria_goto(int(arr, 0))
                if a.walk:
                    t.keys(a.dir)
                    t.run(a.walk)
                    t.keys("none")
                r = lab.aria_row()
                out[arr] = {"soma": [r["x"], r["y"]], "ents": ents(t)}
                print(arr, "soma (%.1f, %.1f)" % (r["x"], r["y"]),
                      [(e["slot"], e["upd"], int(e["x"]), int(e["y"])) for e in out[arr]["ents"]])
        else:
            lab.aria_goto(a.arrival)
            t.run(a.wait)
            lab.equip(red=a.soul)
            if a.hp:
                t.write(L.ARIA_PLAYER + 0x22, 16, a.hp)
                t.write(L.A_HP, 16, a.hp)
            t.write(L.ARIA_PLAYER + 0x24, 16, 200)
            t.write(L.A_MP, 16, 200)
            if a.walk:
                t.keys(a.dir)
                t.run(a.walk)
            t.keys("none")
            t.run(10)
            plan = []
            for step in [s_ for s_ in a.then.split(",") if s_]:
                if step.startswith("MOVE"):                 # MOVE/slot/x: that entity put at screen x (16.16)
                    plan.append(step)
                    continue
                if step == "THROW":                     # UP+B for 3 frames with --nemesis, else nothing
                    plan += ["UP+B" if a.nemesis else ("T0" if a.target0 else "none")] * 3
                    continue
                k, n = step.split(":")
                plan += [k] * int(n)
            rows = []
            hold = False
            for f in range(max(a.frames, len(plan))):
                if f < len(plan) and plan[f] == "T0":
                    hold = True
                    plan[f] = "none"
                k = plan[f] if f < len(plan) else "none"
                if k.startswith("MOVE"):
                    _, sl, x = k.split("/")
                    if x.startswith("r"):                    # r-60: 60 px before him (his x - 60)
                        x = int(lab.aria_row()["x"]) + int(x[1:])
                    t.write(L.ENT + int(sl) * 0x84 + 0x40, 32, (int(x) << 16) & 0xFFFFFFFF)
                    k = "none"
                t.keys(k)
                if hold:
                    t.write(TARGET, 32, 0)
                t.run(1)
                if hold:
                    t.write(TARGET, 32, 0)
                r = lab.aria_row()
                dumps = {sl: bytes(t.mem(L.ENT + int(sl) * 0x84, 0x84)).hex() for sl in a.dump.split(",") if sl}
                rows.append({"f": f, "keys": plan[f] if f < len(plan) else "none", "dump": dumps,
                             "soma": [round(r["x"], 3), round(r["y"], 3)], "hp": r["hp"], "mp": r["mp"],
                             "target": "%08X" % t.read(TARGET, 32), "ents": ents(t)})
            out = {"arrival": "0x%04X" % a.arrival, "nemesis": a.nemesis, "walk": a.walk, "dir": a.dir,
                   "then": a.then, "rows": rows}
    finally:
        lab.close()
    lab.save("nemesis.json", out)


if __name__ == "__main__":
    main()
