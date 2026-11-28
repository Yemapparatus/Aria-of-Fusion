#!/usr/bin/env python3
"""batch16-k spike (research only; lane K, R2 batch 16; the lead, 2026-11-27: "Missile block guarding mini-fridge re-formed
when I went to exit"). The station demo image (MARS demo, swap rule anywhere): New as Samus, missiles given, Sector 5's
Flooded Tower (5/45) loaded through its door; Samus held beside the missile block (3, 27) and a missile shot at it; then
the scenario named on the command line; prints the never-reform list of Sector 5 (EWRAM 0x02036000 + 6 * 512), its
count (IWRAM 0x03000033 + 5) and the block's clip tile after each step. Outputs under build/batch16-k/nr/.

    python3 tools/spikes/batch16-k/nr_probe.py plain|swap14|drift
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.heroes_play import EQ_FUSION  # noqa: E402
import sram_trace as T  # noqa: E402

AREA = 5
TOWER, FRIDGE = 45, 14
BLOCK = (3, 27)
NR = 0x02036000 + (AREA + 1) * 512
NR_COUNT = 0x03000033 + AREA


def nr(t):
    d = t.mem(NR, 3 * 24)
    out = []
    for i in range(24):
        e = d[3 * i:3 * i + 3]
        out.append("%02X.%02X.%02X" % tuple(e))
    return {"count": t.read(NR_COUNT, 8), "list": out}


def give_missiles(t):
    t.write(EQ_FUSION + 4, 16, 50)
    t.write(EQ_FUSION + 6, 16, 50)
    t.write(EQ_FUSION + 0xB, 8, t.read(EQ_FUSION + 0xB, 8) | 1)


def shoot_block(p, res):
    """Samus held at (bx + 1.5 blocks, y) facing left, R held (missiles armed), B tapped; y scanned until the block breaks."""
    t = p.t
    bx, by = BLOCK
    for dy in range(0, 72, 6):
        y = (by + 1) * 64 + dy
        for k in range(40):
            t.write(W.F_X, 16, (bx + 2) * 64 + 8)
            t.write(W.F_Y, 16, y)
            t.write(0x0300125E, 16, 0)          # x velocity
            t.write(0x03001260, 16, 0)          # y velocity
            t.write(0x03001256, 16, 0x20)       # facing left
            t.keys("LEFT" if k < 3 else "R+B" if k in (10, 11, 12) else "R")
            p.run(1)
            if dy == 24 and k == 14:
                t.shot(os.path.join(ROOT, "build", "batch16-k", "nr", "shot-%d.png" % y))
            if M.f_clip_at(t, bx, by) == 0:
                res["shot_y"] = y
                t.keys("none")
                return True
    t.keys("none")
    return False


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "plain"
    out = os.path.join(ROOT, "build", "batch16-k", "nr", what)
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    P, res = [], {"what": what}
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        launch(p, "fusion", "New as Samus", P)
        W.ride_in(p, P, "ride")
        p.run(10)
        give_missiles(t)
        if what == "drift":
            # a swap in another Sector 5 room with a broken block: 5/45's crumble row made air (as walked over)
            res["tower0"] = M.warp(p, AREA, M.door_into(t, AREA, TOWER))
            p.fusion_playing(300)
            p.run(20)
            for x in range(7, 13):
                t.write(t.read(0x0300009C, 32) + 2 * (12 * t.read(0x030000A0, 16) + x), 16, 0)
            t.write(0x03001249, 8, 60)
            M.open_l(p)
            p.press("LEFT", 2, 8)
            M.press_a_swap(p, P, "drift swap", "fusion")
            res["nr_after_swap"] = nr(t)
            M.soma_menu_onto_swap(p)
            M.press_a_swap(p, P, "drift swap back", "fusion")
            res["nr_after_swap_back"] = nr(t)
            give_missiles(t)
            res["fridge0"] = M.warp(p, AREA, M.door_into(t, AREA, FRIDGE))     # an ordinary door: the cleanup
            p.fusion_playing(300)
            p.run(10)
            res["nr_after_door"] = nr(t)
            # G0: a never-reform block broken somewhere in Sector 5 (Fusion's own store, as BlockStoreSingle... does)
            l = t.mem(NR, 512)
            i = next(k for k in range(170) if l[3 * k] == 0xFF)
            t.write(NR + 3 * i, 8, 99)
            t.write(NR + 3 * i + 1, 8, 1)
            t.write(NR + 3 * i + 2, 8, 1)
            t.write(NR_COUNT, 8, t.read(NR_COUNT, 8) + 1)
            res["nr_after_g0"] = nr(t)
        res["tower"] = M.warp(p, AREA, M.door_into(t, AREA, TOWER))
        p.fusion_playing(300)
        p.run(20)
        res["block_before"] = "0x%04X" % M.f_clip_at(t, *BLOCK)
        res["missiles0"] = t.read(EQ_FUSION + 4, 16)
        res["broke"] = shoot_block(p, res)
        res["missiles1"] = t.read(EQ_FUSION + 4, 16)
        res["eq"] = t.mem(EQ_FUSION, 16).hex()
        p.run(30)
        res["nr_after_break"] = nr(t)
        t.shot(os.path.join(out, "broken.png"))
        res["fridge"] = M.warp(p, AREA, M.door_into(t, AREA, FRIDGE))
        p.fusion_playing(300)
        p.run(30)
        res["nr_in_fridge"] = nr(t)
        if what in ("swap14", "drift"):
            t.write(0x03001249, 8, 60)
            M.open_l(p)
            p.press("LEFT", 2, 8)
            M.press_a_swap(p, P, "swap in 5/14", "fusion")
            res["nr_after_fridge_swap"] = nr(t)
        res["back"] = M.warp(p, AREA, 68)
        p.fusion_playing(300)
        p.run(30)
        res["block_back"] = "0x%04X" % M.f_clip_at(t, *BLOCK)
        res["nr_back"] = nr(t)
        res["where"] = M.f_where(t)
        t.shot(os.path.join(out, "back.png"))
    finally:
        r = s.close()
        res["session"] = {k: r.get(k) for k in ("frames", "violations")}
    res["problems"] = P
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
