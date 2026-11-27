#!/usr/bin/env python3
"""swap-anywhere spike (research only; the lead, 2026-11-24: "I swapped characters next to an open boss door in the
castle, when I finished the swap, the door had closed, and wouldn't open"). Creaking Skull's room 00-10 entered by
Aria's room request with his beaten bit (gEwramData+0x37E) set or not; the boss doors (special objects 0x02, 0x04: their
update pointers) listed with their state; then a swap from the menu next to each door and the doors listed again.
Outputs under build/swap-anywhere/door/.

    python3 tools/spikes/swap-anywhere/door_probe.py BITS X Y
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

ENT, SIZE = 0x020004E4, 0x84
BITS = 0x0200037E


def doors(t):
    L = C.layout.load()
    ups = {L.to_combined("aria", a) | 1: n for a, n in ((0x0804E0F8, "door02"), (0x0804E8C4, "door04"),
                                                        (0x0804DFAC, "create02"), (0x0804E770, "create04"))}
    out = []
    for i in range(0x80):
        e = ENT + SIZE * i
        u = t.read(e, 32) | 1
        if u in ups:
            out.append({"slot": i, "kind": ups[u], "state": t.read(e + 0xA, 8), "sub": t.read(e + 0xB, 8),
                        "varA": t.read(e + 0x30, 16), "varB": t.read(e + 0x32, 16),
                        "x": t.read(e + 0x26, 16), "y": t.read(e + 0x2A, 16)})
    return out


def main():
    bits = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0
    x = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x20
    y = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x80
    out = os.path.join(ROOT, "build", "swap-anywhere", "door", "b%x-x%x" % (bits, x))
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere")
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "aria", "New as Soma", P)
    p.aria_ctl(300)
    p.run(200)
    t.write(BITS, 16, t.read(BITS, 16) | bits)
    aria_room_request(t, 0, 10, x, y)
    p.run(150)
    p.aria_ctl(300)
    res = {"room": list(W.a_room(t)), "x": W.a_x(t), "bits": t.read(BITS, 16), "doors": doors(t)}
    if len(sys.argv) > 4:                    # the fight won: the boss's entity gone, its beaten bit set, the fight bit off
        for i in range(0x80):
            e = ENT + SIZE * i
            if 0x6A <= t.read(e + 0x36, 8) <= 0x70 and t.read(e, 32):
                res["boss_slot"] = i
                t.write(e, 32, 0)
        t.write(BITS, 16, t.read(BITS, 16) | int(sys.argv[4], 0))
        t.write(0x0200042C, 32, t.read(0x0200042C, 32) & ~2)
        p.run(150)
        res["won"] = {"doors": doors(t), "fight": t.read(0x0200042C, 32) & 2}
    t.shot(os.path.join(out, "1-in.png"))
    M.aria_menu_onto_swap(p)
    p.keys("A")
    M.reentry(p, P, "swap", "aria")
    p.run(60)
    res["after"] = {"room": list(W.a_room(t)), "x": W.a_x(t), "bits": t.read(BITS, 16), "doors": doors(t)}
    t.shot(os.path.join(out, "2-after.png"))
    res["problems"] = P
    print(json.dumps(res, indent=0))
    t.close()


if __name__ == "__main__":
    main()
