#!/usr/bin/env python3
"""SP-07 spike: drive the soma-weapons test unit in mGBA (tools/sram_trace.py tracer) and log what Soma does.

    python3 tools/spikes/soma-weapons/run.py build      # image under build/soma-weapons/img (test unit soma-weapons)
    python3 tools/spikes/soma-weapons/run.py SCRIPT     # one session (< 60 s); SCRIPT is one of SCRIPTS below

Writes build/soma-weapons/<script>.json (per-frame rows) and screenshots. Positions are Samus's sub-pixels (4 per px).
"""
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "soma-weapons")
ARRIVAL = os.environ.get("SOMA_ARRIVAL", "md-docking-hall")   # a crossings/fusion.json arrival name
IMG = os.path.join(OUT, "img-" + ARRIVAL, "combined.gba")
F_MODE, F_AREA, F_ROOM = 0x03000BDE, 0x0300002C, 0x0300002D
SD = 0x03001244            # gSamusData
X, Y, POSE, INV, DIR = SD + 0x16, SD + 0x18, SD + 1, SD + 5, SD + 0x12
ENERGY = 0x03001310        # gEquipment.currentEnergy
WS = 0x03006040            # soma-weapons WeapState
FLAG = 0x03006000          # soma-weapons switch and state (soma.c struct SomaState)
SL = 0x03000140 + 0x38      # sprite slot 1 (SW_SLOT changes it)
SL = 0x03000140 + int(os.environ.get("SW_SLOT", "1")) * 0x38
WATCH = [(X, 16), (Y, 16), (ENERGY, 16), (F_ROOM, 8), (FLAG + 0x1B, 8), (FLAG + 0x20, 8),
         (SL, 16), (SL + 0x14, 16), (SL + 0x1D, 8), (SL + 0x24, 8),
         (WS + 3, 8), (WS + 1, 8), (WS + 2, 8), (WS + 0x22, 8), (WS + 0x23, 8), (WS + 0x25, 8), (WS + 0x26, 16),
         (WS + 0x29, 8), (WS + 0x20, 8), (WS + 0x21, 8), (WS + 0x28, 8), (FLAG + 0x1A, 8)]
NAMES = ["x", "y", "energy", "room", "hits", "hatches", "s1status", "s1hp", "s1id", "s1pose",
         "wt", "wcls", "watk", "blocked", "lastdmg", "lastweak", "dealt", "kills", "souls", "soulslot", "caa", "attack"]
CENSUS = []


def build(arrival=ARRIVAL):
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "build_combined.py"), "--out-dir",
                           os.path.join(OUT, "img-" + arrival), "--test-hooks", "soma-weapons",
                           "--cold-boot-arrival", "fusion:" + arrival], stdout=subprocess.DEVNULL)


def run_keys(t, plan, log):
    """plan: list of (keys, frames)."""
    for keys, n in plan:
        if keys.startswith("tps "):         # test teleport onto sprite slot N, offset dx sub-pixels
            _, slot, dx = keys.split()
            b = 0x03000140 + int(slot) * 0x38
            t.write(X, 16, t.read(b + 4, 16) + int(dx))
            t.write(Y, 16, t.read(b + 2, 16) - 1)
            keys = "none"
        if keys.startswith("spr "):         # test: move sprite slot N to the hero's position + dx (sprite comes to him)
            _, slot, dx = keys.split()
            b = 0x03000140 + int(slot) * 0x38
            t.write(b + 4, 16, t.read(X, 16) + int(dx))
            t.write(b + 2, 16, t.read(Y, 16) + 1)
            keys = "none"
        if keys == "en":                    # test: refill energy so contact damage does not end the run
            t.write(ENERGY + 2, 16, 999)
            t.write(ENERGY, 16, 999)
            t.write(SD + 5, 8, 200)         # invincibility frames: no knockback during the test swing
            keys = "none"
        if keys == "cen":                   # test: record a sprite census
            CENSUS.append(census(t))
            keys = "none"
        if keys.startswith("w "):           # test: select Aria weapon index N (the RAM selector)
            t.write(WS, 8, int(keys.split()[1]))
            keys = "none"
        if keys.startswith("id "):          # test: poke sprite slot N's spriteId (its weakness row)
            _, slot, v = keys.split()
            t.write(0x03000140 + int(slot) * 0x38 + 0x1D, 8, int(v, 0))
            keys = "none"
        if keys.startswith("hp "):          # test: set sprite slot N's health
            _, slot, v = keys.split()
            t.write(0x03000140 + int(slot) * 0x38 + 0x14, 16, int(v))
            keys = "none"
        if keys.startswith("tp "):          # test teleport: write Samus's position (Soma re-seeds from it)
            _, x, y = keys.split()
            t.write(X, 16, int(x))
            t.write(Y, 16, int(y))
            keys = "none"
        t.keys(keys)
        rows, _ = t.frames(n, WATCH)
        for r in rows:
            log.append(dict(zip(NAMES, r["v"]), f=r["frame"], k=keys))


def summary(log, frm=0, to=None):
    seg = log[frm:to]
    xs = [r["x"] for r in seg]
    ys = [r["y"] for r in seg]
    return {"frames": len(seg), "x": [xs[0], xs[-1], min(xs), max(xs)], "y": [ys[0], ys[-1], min(ys), max(ys)],
            "rooms": sorted(set(r["room"] for r in seg)), "energy": [seg[0]["energy"], seg[-1]["energy"]],
            "hits": seg[-1]["hits"]}


def census(t):
    """Live sprites: slot, id, pose, y, x, health, hitbox (top, bottom, left, right), properties."""
    import struct
    m = t.mem(0x03000140, 24 * 0x38)
    out = []
    for i in range(24):
        b = m[i * 0x38:(i + 1) * 0x38]
        st, y, x = struct.unpack_from("<HHH", b, 0)
        if st & 1:
            out.append({"slot": i, "id": b[0x1D], "pose": b[0x24], "y": y, "x": x,
                        "hp": struct.unpack_from("<H", b, 0x14)[0], "box": struct.unpack_from("<hhhh", b, 0x0A),
                        "props": b[0x34]})
    return out


def session(name, plan, soma=True, shots=()):
    t = T.Tracer(IMG, os.path.join(OUT, "tmp"), timeout=58)
    log = []
    try:
        t.cmd("reset")
        rows, met = t.frames(900, [(F_MODE, 16)], (F_MODE, 16, "==", 1))
        t.run(30)   # let the door fade finish
        start = {"frame": t.frame(), "area": t.read(F_AREA, 8), "room": t.read(F_ROOM, 8),
                 "mode": t.read(F_MODE, 16), "x": t.read(X, 16), "y": t.read(Y, 16)}
        start["sprites"] = census(t)
        if soma:
            t.write(FLAG, 8, 1)
        for i, (keys, n) in enumerate(plan):
            run_keys(t, [(keys, n)], log)
            if i in shots:
                t.shot(os.path.join(OUT, "%s-%s-%d.png" % (name, ARRIVAL, i)))
        t.shot(os.path.join(OUT, "%s-%s-end.png" % (name, ARRIVAL)))
        end_sprites = census(t)
        end_sprites.append({"hatches": list(t.mem(0x03004DEC, 24))})
    finally:
        t.close()
    res = {"census": CENSUS, "end_sprites": end_sprites, "start": start, "summary": summary(log), "log": log}
    tag = "-off" if not soma else ""
    with open(os.path.join(OUT, "%s-%s%s.json" % (name, ARRIVAL, tag)), "w") as f:
        json.dump(res, f)
    return res


SCRIPTS = {
    # Walk left (the Docking Hall entry faces left), stand, jump in place, walk right, jump while walking.
    "walk": [("none", 60), ("LEFT", 120), ("none", 30), ("A", 40), ("none", 30), ("RIGHT", 90), ("RIGHT+A", 40),
             ("RIGHT", 60), ("LEFT", 60), ("LEFT+A", 50), ("none", 20)],
    "wall": [("none", 40), ("LEFT", 400), ("LEFT+A", 3), ("LEFT", 60), ("LEFT+A", 3), ("LEFT", 60), ("none", 30)],
    "hatch": [("none", 40), ("LEFT", 400), ("none", 10), ("B", 4), ("none", 40), ("LEFT", 100), ("none", 6)],
    "hatchback": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 200), ("none", 6)],
    "hatchctl": [("none", 40), ("LEFT", 3), ("none", 10), ("none", 4), ("none", 60), ("LEFT", 200), ("none", 6)],
    "enemy": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 140), ("tp 300 575", 1),
              ("none", 30), ("RIGHT", 40), ("none", 100), ("B", 2), ("none", 30), ("B", 2), ("none", 30), ("B", 2),
              ("none", 30), ("B", 2), ("none", 30), ("B", 2), ("none", 30)],
    "enemy2": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 140), ("tps 1 0", 1),
               ("none", 120), ("tps 1 -60", 1), ("RIGHT", 2), ("B", 2), ("none", 20), ("tps 1 -60", 1), ("RIGHT", 2),
               ("B", 2), ("none", 20), ("tps 1 -60", 1), ("RIGHT", 2), ("B", 2), ("none", 20), ("tps 1 -60", 1),
               ("RIGHT", 2), ("B", 2), ("none", 40)],
    "enemy3": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10),
               ("spr 1 40", 1), ("none", 150), ("spr 1 -100", 1), ("LEFT", 2), ("B", 2), ("none", 20),
               ("spr 1 -100", 1), ("B", 2), ("none", 20), ("spr 1 -100", 1), ("B", 2), ("none", 40)],
    "melee": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10)]
             + [("spr 1 -100", 1), ("B", 2), ("none", 20)] * 3 + [("hp 1 2", 1), ("spr 1 -100", 1), ("B", 2),
                                                                 ("none", 60)],
    "ceiling": [("none", 40), ("A", 50), ("none", 10), ("RIGHT", 20), ("RIGHT+A", 50), ("RIGHT", 60), ("RIGHT+A", 50),
                ("RIGHT", 60), ("RIGHT+A", 50), ("none", 10)],
    "savepad": [("none", 40), ("RIGHT", 64), ("none", 300)],
    "look": [("none", 40), ("RIGHT", 200), ("none", 20)],
    "samus": [("none", 60), ("LEFT", 120), ("none", 30), ("A", 40), ("none", 30), ("RIGHT", 90)],
}


def plan_from_env():
    """SW_PLAN='w 3;spr 1 -100;B 2;none 40' style plan (a key entry is 'KEYS N')."""
    plan = []
    for item in os.environ["SW_PLAN"].split(";"):
        parts = item.split()
        if parts[0] in ("w", "id", "hp", "spr", "tps", "tp", "cen", "en"):
            plan.append((item, 1))
        else:
            plan.append((parts[0], int(parts[1])))
    return plan


def main(argv):
    if argv[1:2] == ["build"]:
        build(*argv[2:3])
        return 0
    name = argv[1]
    plan = plan_from_env() if name.startswith("x-") else SCRIPTS[name]
    res = session(name, plan, soma=(name != "samus" and not os.environ.get("SOMA_OFF")), shots=range(len(plan)))
    print(json.dumps({"start": res["start"], "summary": res["summary"], "end_sprites": res["end_sprites"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
