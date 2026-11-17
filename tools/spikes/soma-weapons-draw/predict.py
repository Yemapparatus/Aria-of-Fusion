#!/usr/bin/env python3
"""Lane W, piece W1: the drawing model (model.predict) against Aria's own OAM as aria_draw.py measured it.
    python3 tools/spikes/soma-weapons-draw/predict.py TAG [TAG ...] [--right] [--crouch]
Prints, per weapon, the frames where the model and Aria differ (none = the model is Aria's drawing)."""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402

ROM = os.path.join(HERE, "..", "..", "..", "roms", "aria-of-sorrow-usa", "Castlevania - Aria of Sorrow (USA).gba")
OUT = os.path.join(HERE, "..", "..", "..", "build", "soma-weapons-draw")
# the attack state's length N by class and stance (m4-soma-combat.md 2.1; fists measured here: anim 4 like swords)
N = {0: 27, 1: 31, 2: 33, 3: 27}


def px(rom, wid, e):
    w, h = M.dims(e[0], e[1])
    return hashlib.sha1(M.sheet_px(rom, wid, e[6][0] // 8, e[6][1] // 8, w, h)).hexdigest()[:12]


def main():
    rom = open(ROM, "rb").read()
    tags = [a for a in sys.argv[1:] if not a.startswith("--")]
    total = bad = 0
    for tag in tags:
        d = json.load(open(os.path.join(OUT, tag, "aria.json")))
        right, crouch = tag.startswith("right"), tag.startswith("crouch")
        for wid, rows in d.items():
            wid = int(wid)
            nn = sum(1 for r in rows if r["state"] == 1 and r["f"] > 0) + 1
            diffs = []
            for r in rows:
                s = r["f"]
                st = [w for w in rows[s - 1]["wents"] if w["slot"] == 2] if s > 0 else []
                frac = (st[0].get("fx", 0), st[0].get("fy", 0)) if st else (0, 0)
                want = sorted(e[:6] + (px(rom, wid, e), e[7]) for e in M.predict(rom, wid, s, not right, crouch, nn, frac))
                got = sorted((o["shape"], o["size"], o["dx"], o["dy"], o["hflip"] if not o["aff"] else 0,
                              o["vflip"] if not o["aff"] else 0, o["px"],
                              tuple(o["aff"]["abcd"]) if o["aff"] else None) for o in r["other"])
                if any(o["pal"] != 1 for o in r["other"]):
                    diffs.append((s, "palette row", [o["pal"] for o in r["other"]]))
                total += 1
                if want != got:
                    diffs.append((s, want, got))
            bad += bool(diffs)
            print("%-8s %2d %-16s N=%d %s" % (tag, wid, M.name(rom, wid), nn,
                                               "same on every frame" if not diffs else "%d frames differ, first %r" % (len(diffs), diffs[0])))
    print("frames compared", total, "weapons with a difference", bad)


if __name__ == "__main__":
    main()
