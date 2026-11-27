#!/usr/bin/env python3
"""swap-anywhere spike (research only; batch 14): after Soma takes 00-05's pickup (flag 17), the castle menu's swap
fade leaves a few pixels lit (warp-start's judge: no black frame before the hand-over). The demo with rule anywhere,
New as Soma, the pickup taken, 00-36, START, UP, A: a picture of each fade frame with under 200 lit pixels, the OAM
entries shown then, and BLDCNT. Outputs under build/swap-anywhere/fade/.

    python3 tools/spikes/swap-anywhere/fade_probe.py [pickup|none]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402


def oam(t):
    out = []
    for i in range(128):
        a0, a1, a2 = (t.read(0x07000000 + 8 * i + 2 * k, 16) for k in range(3))
        if (a0 & 0x0300) == 0x0200:
            continue                                  # hidden
        out.append({"i": i, "y": a0 & 0xFF, "x": a1 & 0x1FF, "mode": (a0 >> 10) & 3, "tile": a2 & 0x3FF,
                    "prio": (a2 >> 10) & 3, "pal": a2 >> 12})
    return out


def main():
    how = sys.argv[1] if len(sys.argv) > 1 else "pickup"
    out = os.path.join(ROOT, "build", "swap-anywhere", "fade", how)
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere")
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {}
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "aria", "New as Soma", P)
    p.aria_ctl(300)
    p.run(60)
    if how == "pickup":
        ptr = aria_room_request(t, 0, 5, 208, 248)
        p.until(lambda r: r["a_room"] == ptr, 600)
        for _ in range(8):
            p.run(30)
            p.press("A", 2, 10)
        p.aria_ctl(1200)
        p.run(300)
    ptr = aria_room_request(t, 0, 36, 0x80, 0x80)
    p.until(lambda r: r["a_room"] == ptr, 600)
    p.aria_ctl(1200)
    p.run(60)
    M.aria_menu_onto_swap(p)
    p.keys("A")
    frames = []
    for i in range(40):
        r = p.run(1)[0]
        if r["token"] is not None:
            break
        if r["lit"] < 200:
            frames.append({"i": i, "lit": r["lit"], "bldcnt": "0x%04X" % t.read(0x04000050, 16),
                           "bldy": t.read(0x04000054, 16), "dispcnt": "0x%04X" % t.read(0x04000000, 16),
                           "oam": oam(t)[:12]})
            t.shot(os.path.join(out, "f%02d.png" % i))
        p.keys("none")
    res["frames"] = frames
    res["problems"] = P
    print(json.dumps(res))
    t.close()


if __name__ == "__main__":
    main()
