#!/usr/bin/env python3
"""swap-anywhere spike (research only; docs/design/m15-swap-anywhere.md 3): the castle's pause menu's SWAP on an image
with the swap rule "anywhere": New as Soma, a few steps into 00-00, START, UP (SWAP), A; who stands where after.
Screenshots under build/swap-anywhere/castle/. Nothing is changed.

    python3 tools/spikes/swap-anywhere/castle_try.py [rule]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.heroes_play import HOOK  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "swap-anywhere", "castle")
A_ENT = 0x020004E4


def who(t):
    return {"room": list(W.a_room(t)), "x": W.a_x(t), "y": t.read(A_ENT + 0x2A, 16),
            "samus": t.read(HOOK, 32) == 0x56495331, "left": bool(t.read(A_ENT + 0x58, 8) & 0x40),
            "mode": t.read(0x02000064, 8), "cursor": t.read(0x02025553, 8)}


def main():
    rule = sys.argv[1] if len(sys.argv) > 1 else "anywhere"
    os.makedirs(OUT, exist_ok=True)
    C.set_out(OUT) if hasattr(C, "set_out") else None
    opts = dict(W.starts())
    img, info = C.build_variant("swapany-castle-" + rule, units="all", front_end=True, hero_screen=True,
                                hero_units=True, links=W.LINKS, swap_rule=rule, **opts)
    P = []
    s = Session(OUT, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "aria", "New as Soma", P)
    p.aria_ctl(300)
    res = {"ctl": who(t), "f0": t.read(0x02000000, 32)}
    p.run(200)
    res["f1"] = t.read(0x02000000, 32)
    t.shot(os.path.join(OUT, "0-start.png"))
    p.keys("LEFT")
    p.run(60)
    p.keys("none")
    p.run(20)
    res["before"] = who(t)
    p.press("START", 3, 50)
    res["menu_mode"] = t.read(0x02000064, 8)
    t.shot(os.path.join(OUT, "1-menu.png"))
    p.press("UP", 3, 12)
    res["on_swap"] = who(t)
    t.shot(os.path.join(OUT, "2-on-swap.png"))
    p.press("A", 3, 0)
    for i in range(120):
        p.run(1)
        if t.read(HOOK, 32) == 0x56495331 and t.read(0x02000064, 8) == 1:
            break
    p.run(60)
    res["after"] = who(t)
    t.shot(os.path.join(OUT, "3-after.png"))
    p.press("START", 3, 50)
    p.press("UP", 3, 12)
    t.shot(os.path.join(OUT, "4-samus-menu.png"))
    p.press("A", 3, 0)
    for i in range(120):
        p.run(1)
        if t.read(HOOK, 32) != 0x56495331 and t.read(0x02000064, 8) == 1:
            break
    p.run(60)
    res["back"] = who(t)
    t.shot(os.path.join(OUT, "5-soma.png"))
    res["problems"] = P
    print(json.dumps(res, indent=1))
    t.close()


if __name__ == "__main__":
    main()
