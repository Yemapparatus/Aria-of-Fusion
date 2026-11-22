#!/usr/bin/env python3
"""Spike helper: per frame of a capture run, his body's place on screen in each world and the weapon entries' screen x
(body + relative), to see whether the frames that differ are those where a turned entry's screen x is negative in one
world only (Aria cuts a turned entry's screen place toward zero: m8-soma-weapons.md 4).

    python3 tools/spikes/death-sickle/edge.py build/death-sickle/<run>/capture.json RUN
"""
import json
import sys


def main():
    d = json.load(open(sys.argv[1]))
    lb = sys.argv[2]
    for f, (a, s) in enumerate(zip(d["aria"][lb], d["station"][lb])):
        ax = [a["body"][0] + e[0] for e in a.get("ents", [])] if a.get("body") else []
        sx = sorted({s["body"][0] + e[0] for e in s.get("ents", [])}) if s.get("body") else []
        print("f%2d %s  castle body %-10s entries x %-18s station body %-10s entries x %s" % (
            f, "same" if a["px"] == s["px"] else "DIFF", a.get("body"), ax, s.get("body"), sx[:8]))


if __name__ == "__main__":
    main()
