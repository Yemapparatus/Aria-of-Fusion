#!/usr/bin/env python3
"""Lane S, round 6's third batch (docs/design/m12-sax-soma.md 16.6): the passage from the SA-X's first phase to its
monster (the lead, 2026-11-21: "The transition from Mimic Soma to Monster second phase could be smoother").

    python3 tools/spikes/sax-soma/transition.py TAG [soma|samus] [EVERY]

The soma-sax checks' image and start (tools/emu_checks/soma_sax.py to_fight: New as SOMA, go mode, the Operations Deck,
the ledge, the floor) and, for `samus`, tools/spikes/sax-soma/samus_monster.py's (New as SAMUS, the same room). Once the
SA-X shows itself (the mirror takes it, or Fusion's SA-X for Samus) its health is set to 0 (for Samus its pose to 0x51,
Fusion's kneel); then every frame until 90 frames after the monster (0xC1) is spawned: the SA-X sprite's pose, work1,
work2, Fusion's gSaXData (screenFlag, pose, currentAnimationFrame), the mirror's struct Mh (+1 on, +5 frame, +0xB
flash), the OAM entries in tiles 0x200-0x3FF by row, the colours of rows 8-12, the monster's pose and place; a
screenshot every EVERY frames (default 4). Writes build/sax-soma/trans-<TAG>/log.jsonl and PNGs. Emulator only.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_sax as X  # noqa: E402
import samus_monster as SMON  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

SAX_DATA = 0x03001458


def log(out, rec):
    with open(os.path.join(out, "log.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")


def oam_rows(t):
    raw = bytes(t.mem(0x07000000, 1024))
    rows = {}
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * i)
        if (a0 & 0x300) == 0x200:
            continue
        tl = a2 & 0x3FF
        if tl >= 0x200:
            k = "%x/%d" % (tl >> 6 << 6, a2 >> 12)
            rows[k] = rows.get(k, 0) + 1
    return rows


def main():
    tag, hero = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "soma")
    every = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    out = os.path.join(projconfig.BUILD, "sax-soma", "trans-" + tag)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".png") or f == "log.jsonl":
            os.remove(os.path.join(out, f))
    sm = json.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("sax-trans", units="all", front_end=True, hero_screen=True, hero_units=True,
                             links=sm["links"], **opts)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        if hero == "soma":
            r = {}
            X.to_fight(t, p, P, lambda c, m, *a: None, r)
            for i in range(300):
                t.run(1)
                if X.mh(t)["on"] == 1:
                    break
            for i in range(600):        # (until it stands on a floor: its kneel is where it is)
                t.run(1)
                if X.mir(t)["grounded"] and X.mir(t)["state"] == 0:
                    break
            s = X.sax(t)
            t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
        else:
            # (samus_monster.to_monster's start; it also waits for the monster, so its first part is written out here)
            t.sram_load(b"\xff" * T.SRAM_SIZE)
            t.cmd("reset")
            SMON.H.new_game(p, 0, P, "New as SAMUS")
            SMON.SM.release(t)
            ptr = t.read(SMON.METROID_COUNT_PTR, 32)
            t.write(SMON.INFANT, 8, t.read(ptr + 1, 8))
            B.warp(t, 0, 193)
            for i in range(160):
                B.hold(t, "RIGHT", 1)
                s = B.find(t, 0xC0)
                if s and t.read(B.SPRITES + 0x38 * s["i"] + 0x2E, 8):
                    break
            t.write(B.F_X, 16, SMON.FLOOR[0])
            t.write(B.F_Y, 16, SMON.FLOOR[1])
            for i in range(400):
                t.write(SMON.EQ, 16, 999)
                t.run(1)
                s = B.find(t, 0xC0)
                if s and s["pose"] >= 0x45:
                    break
            t.run(60)
            s = B.find(t, 0xC0)
            t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
            t.write(B.SPRITES + 0x38 * s["i"] + 0x24, 8, 0x51)
        s = B.find(t, 0xC0)
        hold = (s["x"] - 48 * 4, s["y"])   # (the hero held beside it, at its height: the transformation in view)
        mon_at = None
        for i in range(900):
            t.write(B.F_X, 16, hold[0])
            t.write(B.F_Y, 16, hold[1])
            if hero == "samus":
                t.write(SMON.EQ, 16, 999)
            else:
                t.write(X.SOMA_HP, 16, 9999)
            t.run(1)
            s = B.find(t, 0xC0)
            m = B.find(t, 0xC1)
            d = bytes(t.mem(SAX_DATA, 0x14))
            h = bytes(t.mem(X.MH, 16))
            rec = {"f": i, "sax": s and [s["pose"], t.read(B.SPRITES + 0x38 * s["i"] + 0x2E, 8),
                                         t.read(B.SPRITES + 0x38 * s["i"] + 0x2F, 8), s["x"], s["y"]],
                   "saxdata": [d[0], d[1], d[0x13]], "mh": [h[1], h[5], h[0xB]], "oam": oam_rows(t),
                   "monster": m and [m["pose"], m["x"], m["y"]],
                   "pal": [list(struct.unpack("<16H", bytes(t.mem(0x05000200 + 32 * r, 32))))[1:4] for r in range(8, 13)]}
            log(out, rec)
            if i % every == 0:
                t.shot(os.path.join(out, "t-%04d.png" % i))
            if m and mon_at is None:
                mon_at = i
            if mon_at is not None and i - mon_at > 90:
                break
        log(out, {"monster_at": mon_at})
    finally:
        t.close()


if __name__ == "__main__":
    main()
