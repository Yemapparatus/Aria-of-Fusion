#!/usr/bin/env python3
"""soma-mode spike (research only): which of Aria's songs start when his weapon hits a zombie, by weapon (the lead's
fourth notes of 2026-11-19: Rahab's Sword's ice sound and Mystletain's holy sound on a hit; docs/design/m8-soma-mode.md
57). The soma-combat lab's image: New as Soma, then for each weapon (WEAPONS, Aria's indices; default 3 Short Sword,
11 Rahab's Sword, 10 Mystletain) the weapon given and equipped, a room request to 00-03 (its zombies), and RIGHT+B
every 30 frames; per frame the song header of Aria's music players 2-6 mapped to song ids (as sound_probe.py) and every
new damage number (as balance.py). Prints the songs started on the frames around each damage number. Writes
build/soma-combat/elem-sound/elem.json.

    python3 tools/spikes/soma-mode/elem_sound.py
    WEAPONS=11 FRAMES=300 python3 tools/spikes/soma-mode/elem_sound.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from balance import fn_addr, P0, SLOT, PB  # noqa: E402

INFO = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]
SONGS = 0x0827CD38


def main():
    weapons = [int(w, 0) for w in os.environ.get("WEAPONS", "3,11,10").split(",")]
    frames = int(os.environ.get("FRAMES", "240"))
    num_fn = fn_addr("0x08042DE8")
    lab = L.Lab("elem-sound", None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    tab = SONGS + lab.delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    t = lab.t
    out = {}
    sys.path.insert(0, L.TOOLS)
    from emu_checks.crossing_progress import aria_room_request
    try:
        lab.new_soma()
        t.run(30)
        for w in weapons:
            t.write(PB + 0x58 + w, 8, 1)
            t.write(PB + 0x0C, 8, w)
            aria_room_request(t, 0, 3, 300, 159)
            t.run(30)
            for _ in range(300):
                t.run(2)
                if t.read(0x02000064, 8) == 1:
                    break
            t.run(40)
            prev, starts, nums, seen = None, [], [], set()
            for i in range(frames):
                t.keys("RIGHT+B" if i % 30 < 2 else "none")
                t.run(1)
                hdr = [ids.get(t.read(INFO[p], 32), -1) for p in range(2, 7)]
                st = [t.read(INFO[p] + 4, 32) for p in range(2, 7)]
                busy = [bool(s & 0xFFFF) and not (s & 0x80000000) for s in st]
                if prev is not None:
                    for p in range(5):
                        if hdr[p] != prev[0][p] or (busy[p] and not prev[1][p]):
                            starts.append((i, p + 2, hdr[p]))
                prev = (hdr, busy)
                for e in range(0x49, 0xD0):
                    b = bytes(t.mem(P0 + e * SLOT, 0x48))
                    if int.from_bytes(b[0:4], "little") == num_fn and b[0x0D] == 1 and (e, b[0x18:0x23]) not in seen:
                        seen.add((e, b[0x18:0x23]))
                        d = [x for x in b[0x18:0x23] if x != 12]
                        nums.append((i, int("".join(str(x) for x in d)) if d else None))
            t.keys("none")
            t.shot(os.path.join(lab.out, "w%d.png" % w))
            out[w] = {"starts": starts, "nums": nums}
            print("weapon", w, "damage numbers", nums[:8])
            print("   songs started (frame, player, song)", starts[:40])
    finally:
        lab.close()
    lab.save("elem.json", {str(k): v for k, v in out.items()})


if __name__ == "__main__":
    main()
