#!/usr/bin/env python3
"""swap-anywhere spike (research only; the lead, 2026-11-26: a swap keeps the room's broken blocks, castle too). Soma
taken by Aria's room request beside a breakable wall (walls_census.py), his attacks until it breaks, his walk into its
place, the menu's Swap: whether the wall is back and where the hero stands. Outputs under build/swap-anywhere/wall/.

    python3 tools/spikes/swap-anywhere/wall_probe.py SECTOR ROOM X Y FACE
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
from emu_checks.swap_statue import at  # noqa: E402
import sram_trace as T  # noqa: E402

ENT, SIZE = 0x020004E4, 0x84


def walls(t):
    L = C.layout.load()
    up8 = L.to_combined("aria", 0x0805008C) | 1
    out = []
    for i in range(0x80):
        e = ENT + SIZE * i
        if (t.read(e, 32) | 1) == up8:
            out.append({"slot": i, "state": t.read(e + 0xA, 8), "varA": t.read(e + 0x30, 16),
                        "varB": t.read(e + 0x32, 16)})
    return out


def main():
    sec, room, x, y = (int(v, 0) for v in sys.argv[1:5])
    face = sys.argv[5] if len(sys.argv) > 5 else "LEFT"
    out = os.path.join(ROOT, "build", "swap-anywhere", "wall", "%02d-%02d" % (sec, room))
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
    ptr = aria_room_request(t, sec, room, x, y)
    p.until(lambda r: r["a_room"] == ptr, 600)
    p.aria_ctl(1200)
    p.run(60)
    res = {"in": at(t), "walls": walls(t), "flags": "0x%08X" % t.read(0x02000348, 32)}
    t.shot(os.path.join(out, "1-in.png"))
    p.press(face, 2, 10)
    for i in range(30):
        p.press("B", 3, 20)
        if not walls(t):
            break
    p.run(60)
    res["hit"] = {"walls": walls(t), "flags": "0x%08X" % t.read(0x02000348, 32), "at": at(t)}
    t.shot(os.path.join(out, "2-broken.png"))
    p.keys(face)
    p.run(40)
    p.keys("none")
    p.run(20)
    res["place"] = at(t)
    M.aria_menu_onto_swap(p)
    p.keys("A")
    res["swap"] = {k: v for k, v in M.reentry(p, P, "swap", "aria").items() if k in ("entry", "black_frames")}
    p.run(30)
    res["after"] = {"walls": walls(t), "at": at(t)}
    t.shot(os.path.join(out, "3-after.png"))
    p.keys("LEFT" if face == "RIGHT" else "RIGHT")
    p.run(40)
    p.keys("none")
    res["moved"] = at(t)
    res["problems"] = P
    print(json.dumps(res))
    t.close()


if __name__ == "__main__":
    main()
