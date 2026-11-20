#!/usr/bin/env python3
"""soma-mode spike (research only): what Aria draws of Soma while Black Panther runs (the lead, 2026-11-19: "Can you make
Panther flicker like it does in Aria?"; docs/design/m8-soma-engine-r4.md 6).

The soma-combat lab's image: New as Soma, Black Panther (blue soul 3) given and equipped, MP 400, a hand-over to the
castle room of arrival 0x8001 (as hold_soul.py), then SCRIPT (default: 10 frames still, 50 frames R+LEFT, 20 frames
R, 20 frames nothing). Per frame: the hardware OAM entries (y, x, tile, palette, priority, mode bits), the player
entity's +0x58..+0x5F and +0x6D (its animation), EwramData +0x13260 (the player flags the souls OR into), BLDCNT,
BLDALPHA, his place. Screenshots of frames 30-35 of the dash. Writes build/soma-combat/panther-flicker/flicker.json.

    python3 tools/spikes/soma-mode/panther_flicker.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

A_BLUE, A_BLUE_INV = L.ARIA_PLAYER + 0x0E, L.ARIA_PLAYER + 0xF8
FLAGS = 0x02013260
DEFAULT = "still:none:10,dash:R+LEFT:50,hold:R:20,off:none:20"


def oam(t):
    m = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(m[i * 8 + q:i * 8 + q + 2], "little") for q in (0, 2, 4))
        if (a0 & 0x300) == 0x200:
            continue
        out.append((i, a0 & 0xFF, a1 & 0x1FF, a2 & 0x3FF, a2 >> 12, (a2 >> 10) & 3, (a0 >> 10) & 3, a0 >> 14, a1 >> 14))
    return out


def main():
    lab = L.Lab("panther-flicker", None, variant="lab-spear")
    t = lab.t
    rows = []
    try:
        lab.new_soma()
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8001"), 16))
        t.write(A_BLUE_INV + 1, 8, t.read(A_BLUE_INV + 1, 8) | 0x10)
        t.write(A_BLUE, 8, 3)
        t.write(L.A_MP + 4, 16, 400)
        t.write(L.A_MP, 16, 400)
        t.run(5)
        f = 0
        for step in os.environ.get("SCRIPT", DEFAULT).split(","):
            name, keys, n = step.split(":")
            t.keys(keys)
            for i in range(int(n)):
                t.run(1)
                f += 1
                e = bytes(t.mem(L.ENT, 0x84))
                rows.append({"f": f, "step": name, "i": i, "x": int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536,
                             "e58": e[0x58:0x60].hex(), "anim": e[0x6D], "entry": e[0x6E], "tick": e[0x6F],
                             "tiles": __import__("hashlib").sha1(bytes(t.mem(0x06010000 + 0x390 * 32, 64 * 32))).hexdigest()[:8], "flags": "%08X" % t.read(FLAGS, 32),
                             "bldcnt": "%04X" % t.read(0x04000050, 16), "bldalpha": "%04X" % t.read(0x04000052, 16),
                             "oam": oam(t), "pal0": t.mem(0x05000200, 32).hex(),
                             "ents": [(i, "%08X" % int.from_bytes(b[0:4], "little"), "%08X" % int.from_bytes(b[4:8], "little"),
                                       int.from_bytes(b[0x42:0x44], "little", signed=True),
                                       int.from_bytes(b[0x46:0x48], "little", signed=True), b[0x58:0x5C].hex())
                                      for i in range(1, 0x49) for b in [bytes(t.mem(L.ENT + i * 0x84, 0x60))]
                                      if int.from_bytes(b[0:4], "little")]})
                if name == "dash" and 30 <= i <= 35:
                    t.shot(os.path.join(lab.out, "dash-%02d.png" % i))
        t.keys("none")
    finally:
        lab.close()
    lab.save("flicker.json", {"rows": rows})
    for r in rows:
        mine = [o for o in r["oam"] if o[4] == 0 or o[7] == 1]
        print(r["f"], r["step"], r["i"], "x %.1f" % r["x"], r["e58"], "anim", r["anim"], r["entry"], r["tick"],
              "tiles", r["tiles"], [o for o in mine if o[3] in range(0x380, 0x400)][:4])


if __name__ == "__main__":
    main()
