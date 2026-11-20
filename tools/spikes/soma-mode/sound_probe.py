#!/usr/bin/env python3
"""soma-mode spike (research only): which of Aria's songs start, on which frame, while Soma uses a blue soul in the
castle (docs/design/m8-soma-mode.md 38; the Giant Bat's and Black Panther's sounds). The soma-combat lab's image: New
as Soma, the soul (SOUL="Giant Bat" default) given and equipped, a hand-over to a castle room, a step LEFT, then a key
script; per frame the song header of Aria's music players 2-6 (gMPlayTable's info RAM, as
tools/spikes/hero-sound/aria_probe.py reads it) mapped to song ids through the image's gSongTable; prints every frame
a player's header changes or its status goes from idle to busy. Writes build/soma-combat/sound-<tag>/sound.json.

    SOUL="Black Panther" python3 tools/spikes/soma-mode/sound_probe.py [ARRIVAL] [SCRIPT]
    RED=38 MP=200 TAG=mandragora python3 tools/spikes/soma-mode/sound_probe.py 0x8001 "UP+B:3,none:80"

RED=n (round 3, m8-soma-engine-r3.md 7) gives and equips Aria's red soul byte n (38 Mandragora) as well; TAG names the
output folder (default: the blue soul's name); MP=n his MP (and maximum) before the script.

SCRIPT is "KEYS:frames,..." (KEYS "none" or keys joined with "+"). FROM=1 (round 6, m8-soma-engine-r6.md 5) watches
Aria's player 1 too.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from ghost import string, A_BLUE, A_BLUE_INV  # noqa: E402

INFO = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]
SONGS = 0x0827CD38
DEFAULT = "R:3,none:60,R:3,none:40"


def main():
    arrival = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8001
    script = sys.argv[2] if len(sys.argv) > 2 else DEFAULT
    steps = [(k, int(n)) for k, n in (s.split(":") for s in script.split(","))]
    soul_name = os.environ.get("SOUL", "Giant Bat")
    tag = os.environ.get("TAG", soul_name.lower().replace(" ", "-"))
    lab = L.Lab("sound-" + tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0x11A + i) for i in range(25)]
    soul = names.index(soul_name)
    tab = SONGS + lab.delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    lo = int(os.environ.get("FROM", "2"))        # round 6 (lane E): FROM=1 watches player 1 too (players FROM-6)
    n_pl = 7 - lo
    watch = [(INFO[p], 32) for p in range(lo, 7)] + [(INFO[p] + 4, 32) for p in range(lo, 7)] + [(L.A_MP, 16), (L.ENT + 0x42, 16)]
    t = lab.t
    rows, events = [], []
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        t.write(A_BLUE_INV + soul // 2, 8, t.read(A_BLUE_INV + soul // 2, 8) | (1 << (4 * (soul & 1))))
        t.write(A_BLUE, 8, soul)
        if "RED" in os.environ:
            red = int(os.environ["RED"], 0)
            t.write(L.A_RED_INV + red - 1, 8, 1)
            t.write(L.A_RED, 8, red)
        mp = int(os.environ.get("MP", "80"), 0)       # MP=200 for Mandragora (its cost 110)
        if mp > 80:
            t.write(L.A_MP + 4, 16, mp)
        t.write(L.A_MP, 16, mp)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        f0 = 0
        for k, n in steps:
            t.keys(k)
            got, _ = t.frames(n, watch)
            for i, r in enumerate(got):
                v = r["v"]
                rows.append({"f": f0 + i, "k": k, "hdr": [ids.get(h, h) for h in v[0:n_pl]], "st": v[n_pl:2 * n_pl],
                             "mp": v[2 * n_pl], "x": v[2 * n_pl + 1]})
            f0 += n
        t.keys("none")
    finally:
        lab.close()
    prev = None
    for r in rows:
        for p in range(n_pl):
            busy = bool(r["st"][p] & 0xFFFF) and not (r["st"][p] & 0x80000000)
            if prev is not None:
                pb = bool(prev["st"][p] & 0xFFFF) and not (prev["st"][p] & 0x80000000)
                if r["hdr"][p] != prev["hdr"][p] or (busy and not pb):
                    events.append((r["f"], r["k"], p + lo, r["hdr"][p], busy))
        prev = r
    lab.save("sound.json", {"soul": soul_name, "script": script, "rows": rows, "events": events})
    for e in events:
        print("frame %d keys %s: player %d song %r busy %r" % e, "x", rows[e[0]]["x"])


if __name__ == "__main__":
    main()
