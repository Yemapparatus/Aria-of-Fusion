"""Summarize a samus-slopes run log (build/samus-slopes/run-<name>.json): per frame her feet against the true floor
under her centre. Feet pixel = (y sub-px + 1) / 4 (Fusion stands at block top - 1 sub-px). Error in pixels =
feet - floor, for frames whose pose is a ground pose (0 standing, 1 turning, 3 running, as in
mf include/constants/samus.h SPOSE_*) and whose floor was found. Grouped by the Aria cell byte at the floor.

    python3 tools/spikes/samus-slopes/summarize.py NAME [--every N]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
GROUND = {0, 1, 3}


def kind(b):
    if b & 0xC0:
        cls = {1: "slope 1:1", 2: "slope 1:2", 3: "slope 1:4"}[b >> 6]
        return cls + (" ceiling" if b & 2 else "")
    if b == 1:
        return "one-way"
    if b & 2:
        return "flat solid"
    return "air/other 0x%02X" % b


def main():
    name = sys.argv[1]
    every = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[2] == "--every" else 0
    r = json.load(open(os.path.join(ROOT, "build", "samus-slopes", "run-%s.json" % name)))
    worst = {}
    ceil_worst = [999.0, None]
    for i, e in enumerate(r["log"]):
        feet = (e["y"] + 1) / 4.0
        if every and i % every == 0:
            print(i, "x", e["x"] / 4.0, "feet", feet, "floor", e["floor"], "pose", e["pose"], "cell", hex(e["cell"]), "ceil", e.get("ceil"))
        if e["pose"] in GROUND and e["floor"] is not None:
            err = feet - e["floor"]
            k = kind(e["cell"]) if e["cell"] else "air under centre"
            w = worst.setdefault(k, [0, 0.0, None, {}])
            w[0] += 1
            w[3][err] = w[3].get(err, 0) + 1
            if abs(err) > abs(w[1]):
                w[1], w[2] = err, i
        if e.get("ceil") is not None:
            # head top = feet - 31 px (mf sSamusCollisionOffsets standing top -124 sub-px); gap to the ceiling's
            # bottom face; negative = her head is inside the ceiling
            gap = (feet - 31) - (e["ceil"] + 1)
            if gap < ceil_worst[0]:
                ceil_worst[:] = [gap, i]
    print({k: v for k, v in r.items() if k != "log"})
    print("ceiling: smallest head gap %+.2f px (frame %s); negative means her head is inside the ceiling" % tuple(ceil_worst))
    for k, (n, err, i, h) in sorted(worst.items()):
        print("%-22s frames %4d  worst feet-floor %+6.2f px  (frame %s)  histogram %s" % (
            k, n, err, i, " ".join("%+.2f:%d" % kv for kv in sorted(h.items()))))


if __name__ == "__main__":
    main()
