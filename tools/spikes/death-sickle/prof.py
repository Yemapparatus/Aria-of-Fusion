#!/usr/bin/env python3
"""Spike helper: a SW_PROF capture's scanlines per frame (weapons.c PROF: 0 entry; packed path 1 the fields found,
2-4 after each part's turn, 5 after the entries; the two-part path 1-5 each part's unpack and turn; 6 exit), as lines
since the V-blank began.

    python3 tools/spikes/death-sickle/prof.py build/death-sickle/<run>/capture.json RUN
"""
import json
import sys


def main():
    d = json.load(open(sys.argv[1]))
    for f, r in enumerate(d["station"][sys.argv[2]][:27]):
        print("f%2d %s" % (f, " ".join("%3d" % v for v in r["prof"])))


if __name__ == "__main__":
    main()
