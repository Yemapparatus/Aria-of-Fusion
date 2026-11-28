#!/usr/bin/env python3
"""f-castle-speed spike: lag.py results side by side, room by room (lag frames of the window, and the mean and 90th
percentile of the main loop's work a pass in scanlines; her update's mean where she plays).

    python3 tools/spikes/f-castle-speed/table.py COL=TAG[,TAG...] [COL=TAG...]
e.g. table.py vanilla=vanilla-graham soma=soma-graham,soma-rooms1 before=before-graham,before-samus-rooms1"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "build", "f-castle-speed"))


def rows_of(tags):
    out = {}
    for tag in tags.split(","):
        p = os.path.join(OUT, tag, "result.json")
        if not os.path.exists(p):
            continue
        r = json.load(open(p))
        for x in r.get("rooms", []):
            out[x["room"] + ("" if x.get("stayed", True) else " (left)")] = x
        for x in r.get("phases", []):
            out["graham " + x["phase"]] = x
    return out


def main(args):
    cols = [a.split("=", 1) for a in args]
    data = [(c, rows_of(t)) for c, t in cols]
    keys = []
    for _, d in data:
        for k in d:
            if k not in keys:
                keys.append(k)
    print("| room | " + " | ".join("%s: lag / work mean, p90 / update" % c for c, _ in data) + " |")
    print("|---|" + "---|" * len(data))
    for k in keys:
        cells = []
        for _, d in data:
            x = d.get(k)
            if not x:
                cells.append("-")
                continue
            cells.append("%d / %s, %s%s" % (x["lag"], x.get("work_mean"), x.get("work_p90"),
                                             " / %s" % x["update_mean"] if "update_mean" in x else ""))
        print("| %s | %s |" % (k, " | ".join(cells)))


if __name__ == "__main__":
    main(sys.argv[1:])
