"""List jumps in a t.py random log: take-off frame, rise in sub-px, frames to apex, whether A was held to the apex."""
import json, sys
L = json.load(open(sys.argv[1]))["log"]
for i in range(1, len(L) - 1):
    a, b = L[i - 1], L[i]
    if a["grounded"] and not b["grounded"] and b["y"] < a["y"] and b["room"] == a["room"]:
        y0 = a["y"]; j = i; best = y0
        while j < len(L) and not L[j]["grounded"] and L[j]["room"] == a["room"]:
            if L[j]["y"] < best: best = L[j]["y"]; apex = j
            j += 1
        held = all("A" in L[k]["k"].split("+") for k in range(i, apex + 1))
        print(i, "room", a["area"], a["room"], "x", a["x"], "rise", y0 - best, "apex_after", apex - i + 1, "A held", held)
