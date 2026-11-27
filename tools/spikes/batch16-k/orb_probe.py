#!/usr/bin/env python3
"""batch16-k spike (research only; lane K, R2 batch 16; the lead, 2026-11-27: "Any heal, like a save or Orb in the castle
... should heal both characters back to full"). What Aria's boss orb (Create_BossOrb, cvaos sub_080D6EF8; its update
sub_080D7378) restores, measured with Soma (Aria's own code: no unit hook on the orb): the demo image with the swap rule
"anywhere", New as Soma, his HP and MP set low, Creaking Skull's room 00-10, its body left 1 HP and struck until it
dies, the orb waited for and touched. Prints his HP and MP (and their maxima) before and after the touch, every 10
frames, with the orb's slot. Outputs under build/batch16-k/orb/.

    python3 tools/spikes/batch16-k/orb_probe.py [samus]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

ENT, SZ = 0x020004E4, 0x84
BLK = 0x0201325C                       # Soma's player block: +0x1E HP, +0x20 MP, +0x22, +0x24 their maxima
ORB_UPDATE = 0x080D7378


def sx(v):
    return v - 0x10000 if v & 0x8000 else v


EQ_SWAP = 0x02035800 + 0x1310         # her gEquipment in the Samus unit's swap buffer while Aria runs


def figs(t):
    return {"hp": t.read(BLK + 0x1E, 16), "mp": t.read(BLK + 0x20, 16), "maxhp": t.read(BLK + 0x22, 16),
            "maxmp": t.read(BLK + 0x24, 16), "eq_swap": t.mem(EQ_SWAP, 10).hex()}


def main():
    samus = len(sys.argv) > 1 and sys.argv[1] == "samus"
    out = os.path.join(ROOT, "build", "batch16-k", "orb" + ("-samus" if samus else ""))
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere")
    orb_up = C.layout.load().to_combined("aria", ORB_UPDATE) | 1
    P, res = [], {}
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        p.run(30)
        if samus:
            M.aria_menu_onto_swap(p)
            M.press_a_swap(p, P, "Soma -> Samus", "aria")
            p.run(30)
        aria_room_request(t, 0, 10, 60, 150)
        p.run(240)
        body = next((i for i in range(0x1B, 0xD0) if t.read(ENT + SZ * i, 32) and t.read(ENT + SZ * i + 0x36, 8)
                     == 0x21 and sx(t.read(ENT + SZ * i + 0x34, 16)) > 0), None)
        res["body"] = body
        dead = None
        if body is not None:
            t.write(ENT + SZ * body + 0x34, 16, 1)
            for k in range(400):
                bx, by = t.read(ENT + SZ * body + 0x40, 32), t.read(ENT + SZ * body + 0x44, 32)
                t.write(ENT + 0x40, 32, bx - (24 << 16))
                t.write(ENT + 0x44, 32, by)
                t.keys("B" if k % 16 < 2 else "RIGHT" if k % 16 == 4 else "none")
                t.write(BLK + 0x1E, 16, t.read(BLK + 0x22, 16))
                p.run(1)
                if sx(t.read(ENT + SZ * body + 0x34, 16)) <= 0 or t.read(ENT + SZ * body, 32) == 0:
                    dead = k
                    break
            t.keys("none")
        res["dead_at"] = dead
        res["after_kill"] = figs(t)
        orb, trail = None, []
        for k in range(900):
            t.write(BLK + 0x1E, 16, t.read(BLK + 0x22, 16))
            p.run(1)
            for i in range(0x40, 0xD0):
                if t.read(ENT + SZ * i + 4, 32) == orb_up:
                    orb = i
                    break
            if orb is not None:
                res["orb_after"] = k
                break
        res["orb"] = orb
        if orb is not None:
            p.run(60)
            t.shot(os.path.join(out, "orb.png"))
            t.write(BLK + 0x1E, 16, 30)
            t.write(BLK + 0x20, 16, 3)
            if samus:
                t.write(EQ_SWAP + 8, 8, 1)
            res["before_touch"] = figs(t)
            for k in range(60):
                t.write(ENT + 0x40, 32, t.read(ENT + SZ * orb + 0x40, 32))
                t.write(ENT + 0x44, 32, t.read(ENT + SZ * orb + 0x44, 32) + (16 << 16))
                p.run(1)
                if k % 5 == 0:
                    trail.append([k, figs(t), t.read(ENT + SZ * orb + 4, 32) == orb_up, t.read(ENT + SZ * orb + 0xB, 8)])
            for k in range(40):
                p.run(10)
                trail.append([60 + 10 * k, figs(t), t.read(ENT + SZ * orb + 4, 32) == orb_up])
            t.shot(os.path.join(out, "after.png"))
        res["trail"] = trail
        res["boss_flags"] = "0x%04X" % t.read(0x0200037E, 16)
    finally:
        r = s.close()
        res["session"] = {k: r.get(k) for k in ("frames", "violations")}
    res["problems"] = P
    print(json.dumps(res))


if __name__ == "__main__":
    main()
