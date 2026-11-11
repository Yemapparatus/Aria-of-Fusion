#!/usr/bin/env python3
"""Adversarial tests of the soma-proto test unit (docs/design/port-soma-proto.md).

    python3 tools/spikes/test-soma-proto/t.py ident ARRIVAL       # flag clear vs no unit, 600 frames, per-frame pos
    python3 tools/spikes/test-soma-proto/t.py random ARRIVAL SEED  # 3000 frames random d-pad/A/B with Soma on
    python3 tools/spikes/test-soma-proto/t.py watch ARRIVAL       # base image: watch 0x03006000.. in play
    python3 tools/spikes/test-soma-proto/t.py script ARRIVAL NAME  # a scripted plan (SCRIPTS)

Images: build/test-soma-proto/img-<arrival>/ (with unit), base-<arrival>/ (without). Outputs in build/test-soma-proto/.
"""
import json
import os
import random
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "test-soma-proto")
F_MODE, F_AREA, F_ROOM = 0x03000BDE, 0x0300002C, 0x0300002D
SD = 0x03001244
X, Y, POSE = SD + 0x16, SD + 0x18, SD + 1
ENERGY = 0x03001310
FLAG = 0x03006000
WATCH = [(X, 16), (Y, 16), (POSE, 8), (ENERGY, 16), (F_AREA, 8), (F_ROOM, 8), (F_MODE, 16), (FLAG, 8),
         (FLAG + 2, 8), (FLAG + 0x18, 8), (FLAG + 0x20, 8), (SD + 0x20, 8), (SD + 5, 8)]
NAMES = ["x", "y", "pose", "energy", "area", "room", "mode", "on", "grounded", "reqpose", "hatches", "stand", "inv"]


def img(arrival, base=False):
    return os.path.join(OUT, ("base-" if base else "img-") + arrival, "combined.gba")


def boot(t):
    t.cmd("reset")
    t.frames(900, [(F_MODE, 16)], (F_MODE, 16, "==", 1))
    t.run(30)


def run(t, plan, log):
    for keys, n in plan:
        t.keys(keys)
        rows, _ = t.frames(n, WATCH)
        for r in rows:
            d = dict(zip(NAMES, r["v"]), f=r["frame"], k=keys, lit=r["lit"])
            log.append(d)


WALK = [("none", 30), ("LEFT", 120), ("none", 20), ("A", 30), ("none", 30), ("RIGHT", 100), ("RIGHT+A", 40),
        ("RIGHT", 60), ("LEFT", 70), ("LEFT+A", 50), ("none", 50)]   # 600 frames


def ident(arrival):
    res = {}
    for base in (False, True):
        t = T.Tracer(img(arrival, base), os.path.join(OUT, "tmp"), timeout=58)
        log = []
        try:
            boot(t)
            run(t, WALK, log)
        finally:
            t.close()
        res["base" if base else "unit"] = log
    a, b = res["unit"], res["base"]
    diffs = [i for i in range(min(len(a), len(b))) if (a[i]["x"], a[i]["y"], a[i]["pose"]) != (b[i]["x"], b[i]["y"], b[i]["pose"])]
    out = {"frames": len(a), "frames_base": len(b), "differing_frames": len(diffs), "first_diff": diffs[:5],
           "x_range": [min(r["x"] for r in a), max(r["x"] for r in a)], "y_range": [min(r["y"] for r in a), max(r["y"] for r in a)],
           "rooms": sorted(set((r["area"], r["room"]) for r in a)), "flag_seen": sorted(set(r["on"] for r in a))}
    json.dump({"summary": out, "unit": a, "base": b}, open(os.path.join(OUT, "ident-%s.json" % arrival), "w"))
    print(json.dumps(out))


def rnd(arrival, seed):
    rng = random.Random(int(seed))
    plan = []
    total = 0
    while total < 3000:
        d = rng.choice(["none", "LEFT", "RIGHT", "LEFT", "RIGHT", "UP", "DOWN"])
        extra = rng.choice(["", "", "+A", "+B", "+A+B"])
        k = (d + extra) if d != "none" else (extra[1:] or "none")
        n = rng.randint(3, 60)
        plan.append((k, n))
        total += n
    t = T.Tracer(img(arrival), os.path.join(OUT, "tmp"), timeout=58)
    log = []
    try:
        boot(t)
        t.write(FLAG, 8, 1)
        for i, (k, n) in enumerate(plan):
            run(t, [(k, n)], log)
            if i % 25 == 0:
                t.shot(os.path.join(OUT, "rnd-%s-%s-%03d.png" % (arrival, seed, i)))
        t.shot(os.path.join(OUT, "rnd-%s-%s-end.png" % (arrival, seed)))
    finally:
        t.close()
    # Analysis: frozen stretches (hang), falls (y rising without stop), rooms visited, ground flag.
    frozen = 0
    worst = 0
    for i in range(1, len(log)):
        same = all(log[i][k] == log[i - 1][k] for k in ("x", "y", "mode", "lit"))
        frozen = frozen + 1 if same else 0
        worst = max(worst, frozen)
    fall = 0
    wfall = 0
    for i in range(1, len(log)):
        fall = fall + 1 if (log[i]["y"] > log[i - 1]["y"] and log[i]["room"] == log[i - 1]["room"]) else 0
        wfall = max(wfall, fall)
    out = {"frames": len(log), "rooms": sorted(set((r["area"], r["room"]) for r in log)),
           "x": [min(r["x"] for r in log), max(r["x"] for r in log)], "y": [min(r["y"] for r in log), max(r["y"] for r in log)],
           "longest_frozen_run": worst, "longest_continuous_fall": wfall, "modes": sorted(set(r["mode"] for r in log)),
           "flag_end": log[-1]["on"], "energy": [log[0]["energy"], log[-1]["energy"]],
           "hatches": log[-1]["hatches"], "last": log[-1]}
    json.dump({"summary": out, "plan": plan, "log": log}, open(os.path.join(OUT, "rnd-%s-%s.json" % (arrival, seed)), "w"))
    print(json.dumps(out))


def watch(arrival, frames=3000):
    """Base image (no unit): play with random input and record any change of 0x03006000-0x0300603F."""
    rng = random.Random(7)
    t = T.Tracer(img(arrival, True), os.path.join(OUT, "tmp"), timeout=58)
    changes = []
    try:
        t.cmd("reset")
        prev = t.mem(FLAG, 0x40)
        first = prev
        done = 0
        while done < frames:
            k = rng.choice(["none", "LEFT", "RIGHT", "LEFT+A", "RIGHT+A", "B", "RIGHT+B", "START"]) if done > 900 else "none"
            t.keys(k)
            n = 20
            t.run(n)
            done += n
            cur = t.mem(FLAG, 0x40)
            if cur != prev:
                changes.append({"frame": done, "bytes": [i for i in range(0x40) if cur[i] != prev[i]],
                                "vals": cur.hex()})
            prev = cur
        # the canary region widely
        wide = t.mem(0x03005630, 0x7C00 - 0x5630)
    finally:
        t.close()
    nz = [hex(0x03005630 + i) for i in range(len(wide)) if wide[i]]
    out = {"first": first.hex(), "changes": changes[:20], "nchanges": len(changes),
           "nonzero_in_5630_7BFF": len(nz), "first_nonzero": nz[:8], "last_nonzero": nz[-8:]}
    print(json.dumps(out))
    json.dump(out, open(os.path.join(OUT, "watch-%s.json" % arrival), "w"))


SCRIPTS = {
    # Docking hall: jump repeatedly while walking right under the hall's low ceiling / staircase.
    "ceiling": [("none", 20)] + [("RIGHT+A", 30), ("RIGHT", 10)] * 15 + [("LEFT+A", 30), ("LEFT", 10)] * 15,
}


def script(arrival, name, soma=True):
    plan = SCRIPTS[name]
    t = T.Tracer(img(arrival), os.path.join(OUT, "tmp"), timeout=58)
    log = []
    try:
        boot(t)
        if soma:
            t.write(FLAG, 8, 1)
        for i, (k, n) in enumerate(plan):
            run(t, [(k, n)], log)
            if i % 8 == 0:
                t.shot(os.path.join(OUT, "%s-%s-%03d.png" % (name, arrival, i)))
    finally:
        t.close()
    json.dump(log, open(os.path.join(OUT, "%s-%s.json" % (name, arrival)), "w"))
    ys = [r["y"] for r in log]
    print(json.dumps({"frames": len(log), "rooms": sorted(set((r["area"], r["room"]) for r in log)),
                      "ymin": min(ys), "ymax": max(ys), "last": log[-1]}))


if __name__ == "__main__":
    a = sys.argv
    {"ident": lambda: ident(a[2]), "random": lambda: rnd(a[2], a[3]), "watch": lambda: watch(a[2]),
     "script": lambda: script(a[2], a[3])}[a[1]]()
