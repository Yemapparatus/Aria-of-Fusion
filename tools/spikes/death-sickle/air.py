#!/usr/bin/env python3
"""Spike helper: a heavy swing in the air, Aria's turned entries against the drawing model frame by frame (the model is
weapons.c's rule; on the ground predict.py showed it equal to Aria's OAM), with his place and the weapon entity's
place (16.16) as the castle had them on that frame.

    python3 tools/spikes/death-sickle/air.py build/death-sickle/<run>/capture.json RUN
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-weapons-draw"))
import model as M  # noqa: E402
import turns as T  # noqa: E402


def main():
    d = json.load(open(sys.argv[1]))
    lb = sys.argv[2]
    wid = int(lb[:-1])
    rom = open(T.ROM, "rb").read()
    for f, r in enumerate(d["aria"][lb]):
        got = sorted((e[0], e[1]) for e in r.get("ents", []))
        want = sorted((e[2], e[3]) for e in M.predict(rom, wid, f, True, False, 99))
        his, wpn = r.get("his"), r.get("wpn")
        print("f%2d Aria %-34s model %-34s %s his %s weapon %s" % (
            f, got, want, "same" if got == want else "DIFF",
            his and "%.3f,%.3f" % (his[0] / 65536, his[1] / 65536), wpn and "%.3f,%.3f" % (wpn[0] / 65536, wpn[1] / 65536)))
    for f, r in enumerate(d["station"][lb]):
        print("station f%2d %s" % (f, sorted((e[0], e[1]) for e in r.get("ents", []))[:6]))


if __name__ == "__main__":
    main()
