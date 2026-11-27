#!/usr/bin/env python3
"""Spike (lane S of batch 16, the lead's 2026-11-27 note "make the ship full size and park it up higher so that it
matches the docking bay"): how Fusion itself draws the gunship in the docking bay (Main Deck room 0). The Samus playtest
mode's image (MARS base), New as Samus: after her release under the ship, and while the beam takes her again, per
frame: the gunship's sprite (pose, its y and x in the room), Samus's y, the camera, the BG layers' priorities and
every OAM entry in the gunship's palette rows (8, 9) with its screen place, size, tile and priority. Screenshots of
the bay without the prompt. Numbers and screenshots only, under build/.

    python3 tools/spikes/ship-full/dock_probe.py        # -> build/ship-full/dock.json, dock-*.png
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import ship_swap as SS  # noqa: E402
import sram_trace as T  # noqa: E402

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
         (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}
CAM_X, CAM_Y = 0x030013B8, 0x030013BA          # ASSUMED gBg1XPosition/gBg1YPosition; recorded, not relied on


def oam_rows(t, rows=(8, 9)):
    raw = t.mem(0x07000000, 1024)
    out = []
    for i in range(128):
        a0 = raw[8 * i] | raw[8 * i + 1] << 8
        a1 = raw[8 * i + 2] | raw[8 * i + 3] << 8
        a2 = raw[8 * i + 4] | raw[8 * i + 5] << 8
        if (a0 >> 8) & 3 == 2 or (a2 >> 12) not in rows:
            continue
        y, x = a0 & 0xFF, a1 & 0x1FF
        w, h = SIZES.get((a0 >> 14, a1 >> 14), (8, 8))
        out.append({"i": i, "x": x - 512 if x >= 256 else x, "y": y - 256 if y >= 160 else y, "w": w, "h": h,
                    "hf": a1 >> 12 & 1, "tile": a2 & 0x3FF, "prio": a2 >> 10 & 3, "row": a2 >> 12,
                    "blend": (a0 >> 10) & 3})
    return out


def regs(t):
    return {"dispcnt": hex(t.read(0x04000000, 16)), "bgcnt": [hex(t.read(0x04000008 + 2 * k, 16)) for k in range(4)],
            "bldcnt": hex(t.read(0x04000050, 16)), "bldalpha": hex(t.read(0x04000052, 16))}


def main(argv):
    out = os.path.join(projconfig.BUILD, "ship-full")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img, _ = C.build_variant("dock-probe", units="all", front_end=True, hero_screen=True, hero_units=True,
                             **SS.mode_opts())
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
    p = AP.Play(t, [])
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, [], "New as SAMUS")
        rel = []
        for i in range(160):
            t.run(1)
            s = SS.ship(t)
            if i % 4 == 0:
                rel.append({"i": i, "pose": s and s["pose"], "samus_y": t.read(SM.Y, 16) / 4,
                            "beam": [o for o in oam_rows(t) if o["tile"] in (704, 706)]})
            if i in (10, 30, 50, 70, 90):
                t.shot(os.path.join(out, "dock-release-%03d.png" % i))
        res["release"] = rel
        t.run(30)
        t.shot(os.path.join(out, "dock-released.png"))
        pal = t.mem(0x05000200 + 8 * 32, 64)
        res["pal_rows_8_9"] = [pal[2 * k] | pal[2 * k + 1] << 8 for k in range(32)]
        res["released"] = {"ship": SS.ship(t), "samus_y": t.read(SM.Y, 16) / 4, "samus_x": t.read(SM.X, 16) / 4,
                           "regs": regs(t), "oam": oam_rows(t)}
        seq = []
        for i in range(120):
            t.run(1)
            pal = t.mem(0x05000200 + 9 * 32 + 22, 10)
            v = [pal[2 * k] | pal[2 * k + 1] << 8 for k in range(5)]
            if not seq or seq[-1][1] != v:
                seq.append((i, v))
        res["row9_11_15"] = [(i, [hex(c) for c in v]) for i, v in seq]
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        t.shot(os.path.join(out, "dock-aside.png"))
        res["aside"] = {"oam": oam_rows(t), "regs": regs(t)}
        frames = []
        SS.walk_under(t)
        for i in range(140):
            t.run(1)
            s = SS.ship(t)
            if i % 4 == 0:
                frames.append({"i": i, "pose": s and s["pose"], "samus_y": t.read(SM.Y, 16) / 4,
                               "oam": oam_rows(t)})
            if i in (20, 50, 80, 110):
                t.shot(os.path.join(out, "dock-beam-%03d.png" % i))
        res["boarding"] = frames
    finally:
        t.close()
    with open(os.path.join(out, "dock.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res["released"], indent=None)[:3000])


if __name__ == "__main__":
    main(sys.argv[1:])
