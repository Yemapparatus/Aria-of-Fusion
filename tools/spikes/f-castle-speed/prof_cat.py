#!/usr/bin/env python3
"""f-castle-speed spike: a tracer profile (lag.py PROF=1, "ADDR CYCLES" per 16-byte block) summed by who runs the code,
in scanlines per Aria frame (pass) and per video frame. DMA cycles are not in a profile (sram_trace.c prof).

    python3 tools/spikes/f-castle-speed/prof_cat.py RESULT.json      # every window of a lag.py result with a profile
Categories: Fusion's ROM (0x08000000-0x087FFFFF, her engine), Aria's ROM (0x08800000-), the units (0x09..., by the
build report of the image), the Samus unit's IWRAM image, the rest of IWRAM (Aria's: its mixer, its sprite list
routine), EWRAM code, the BIOS."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
LINE = 1232


def units_of(image):
    info = os.path.join(os.path.dirname(image), "combined.json")
    if not os.path.exists(info):
        return [], None
    u = json.load(open(info))["units"]
    rows = [(int(v["base"], 16), int(v["base"], 16) + v["bytes"], k) for k, v in u.items()]
    iw = u.get("samus", {}).get("iwram")
    if iw:
        rows.append((int(iw["load"], 16), int(iw["load"], 16) + int(iw["end"], 16) - int(iw["start"], 16), "samus"))
    return rows, ((int(iw["start"], 16), int(iw["end"], 16)) if iw else None)


def cat(a, units, iw, vanilla):
    if a < 0x02000000:
        return "BIOS"
    if a >> 24 == 2:
        return "EWRAM code"
    if a >> 24 == 3:
        return "samus IWRAM" if iw and iw[0] <= a < iw[1] else "Aria IWRAM"
    if vanilla:
        return "Aria ROM"
    if a < 0x08800000:
        return "Fusion ROM"
    if a < 0x09000000:
        return "Aria ROM"
    for lo, hi, n in units:
        if lo <= a < hi:
            return "unit " + n
    return "other ROM"


def main(path):
    res = json.load(open(path))
    units, iw = units_of(res["image"])
    vanilla = res["hero"] == "vanilla"
    wins = [(r.get("room") or "graham-" + r.get("phase", "?"), r) for r in res.get("rooms", []) + res.get("phases", [])]
    for name, r in wins:
        pr = r.get("prof")
        if not pr:
            continue
        tot = {}
        for ln in open(os.path.join(ROOT, pr["file"])):
            a, c = ln.split()
            k = cat(int(a, 16), units, iw, vanilla)
            tot[k] = tot.get(k, 0) + int(c)
        n, g = pr["frames"], max(1, pr["aria"])
        print("%s %s: %d video frames, %d passes; scanlines a pass (a video frame)" % (res["hero"], name, n, g))
        for k, c in sorted(tot.items(), key=lambda x: -x[1]):
            print("   %6.1f (%6.1f)  %s" % (c / LINE / g, c / LINE / n, k))
        print("   %6.1f (%6.1f)  all" % (sum(tot.values()) / LINE / g, sum(tot.values()) / LINE / n))


if __name__ == "__main__":
    main(sys.argv[1])
