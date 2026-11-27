"""Print a sweep's JSON lines (sweep.py) one room a line; ALL=1 also the rooms where the compass is drawn."""
import json
import os
import sys

for path in sys.argv[1:]:
    n = d = 0
    for ln in open(path):
        f = json.loads(ln)
        drawn = (f["c0"], f["c1"]) in (("0xD039", "0xD03A"), ("0xD3E1", "0xD3E2"))
        n += 1
        d += drawn
        if drawn and not os.environ.get("ALL"):
            continue
        print(f.get("want"), f["room"], f["dispcnt"], f["bgcnt"], f["e64"], "hid" if f["hud_hidden"] else "-",
              f["mark"], f["c0"], f["c1"], f["cb0_layers"], "ctl" if f["ctl"] else "NOCTL",
              "DRAWN" if drawn else "none")
    print(path, n, "lines,", d, "drawn")
