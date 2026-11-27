"""Lane PA, batch 14 (the lead, 2026-11-26: "In the Stormy Towers section of Quarters, there's a few broken graphics in
the background sky"; docs/design/m15-playtest-castle.md 12; src/aria/doppel.c hud_place_ok).

soma-stormy-sky   Lane D's seed image (drops.seed_build with seed 1 of the generator in its seed tables, as the
                  randomizer composes it: the Doppelganger mark and the castle's compass both there). One tracer
                  session: New as Soma; in 00-00 the mark beside the HUD (BG0 cell (4, 3) naming tile 0x38 in row 13,
                  doppel.c) is there; then the tracer's watch on VRAM 0x06000700-0x0600075F (BG0 tiles 0x38-0x3A: the
                  mark's and the compass's digits, src/aria/compass.c; there 04-00's mode-1 sky has 8-bit tiles on
                  char base 0) from Aria's room request into 04-00 until 150 frames later.
Judged: the mark is drawn in 00-00; no CPU store from our code (0x09000000 on: the units, the kernel) reaches the sky's
tile while 04-00 comes in and plays (Aria's own loader's stores, 32 of them, are its sky's tile); BG2 of 04-00 is the
affine sky on char base 0 (else the room proves nothing).
Breakage (AOF_SKY_MUTATE=shown-only: ARIA_MUT_DG_MARK_SHOWN_ONLY, the mark's and the compass's test of before): they
are written over the sky's tiles.
"""
import os

from . import _common as C
from . import demo_world as W
from .adventure_play import Session, choose, launch, wait_screen
from .crossing_progress import aria_room_request
from . import drops as D

import sram_trace as T  # noqa: E402

MUTATIONS = {"shown-only": {"ARIA_MUT_DG_MARK_SHOWN_ONLY": 1}}
TILE = (0x06000700, 0x06000760)
MARK_CELL, MARK_ENTRY = 0x0600E000 + (3 * 32 + 4) * 2, (13 << 12) | 0x38


def soma_stormy_sky():
    out = C.out_dir("soma-stormy-sky")
    m = os.environ.get("AOF_SKY_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_SKY_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    import copy
    import json
    import rando.gen.core as core
    import rando.gen.data as gdata
    spec = os.path.join(out, "seedspec.json")
    with open(spec, "w") as f:
        json.dump(copy.deepcopy(core.generate({}, 1, gdata.load_dir()).spec), f, indent=1)
    img, info = D.seed_build("stormy-sky" + ("-mut-" + m if m else ""), spec, dict(MUTATIONS[m]) if m else None)
    P, res = [], {"mutation": m}
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    watch = os.path.join(out, "watch.txt")
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        p.run(30)
        res["mark_in_00_00"] = t.read(MARK_CELL, 16) == MARK_ENTRY
        t.cmd("watch 0x%08X 0x%08X %s" % (TILE[0], TILE[1], watch))
        aria_room_request(t, 4, 0, 170, 20)
        t.write(0x020003FC, 32, 100 << 16)
        p.run(30)
        p.aria_ctl(600)
        p.run(150)
        t.cmd("watch off")
        res["room"] = list(W.a_room(t))
        bg2 = t.read(0x0400000C, 16)
        res["bg2"] = {"dispcnt": "0x%04X" % t.read(0x04000000, 16), "bg2cnt": "0x%04X" % bg2}
        res["sky_on_cb0"] = (t.read(0x04000000, 16) & 7) == 1 and ((bg2 >> 2) & 3) == 0
        t.shot(os.path.join(out, "04-00.png"))
    finally:
        r = s.close()
        res["session"] = {k: r[k] for k in ("frames", "violations", "ownership")}
    every = [ln.split() for ln in open(watch)] if os.path.exists(watch) else []
    stores = [f for f in every if int(f[1], 16) >= 0x09000000]        # our code (the units and the kernel)
    res["stores_aria"] = len(every) - len(stores)                     # Aria's own (its loader's CPU copies)
    res["stores"] = len(stores)
    res["store_pcs"] = sorted({f[1] for f in stores})[:6]
    if not res.get("mark_in_00_00"):
        P.append("the Doppelganger mark is not beside the HUD in 00-00")
    if res.get("room") != [4, 0] or not res.get("sky_on_cb0"):
        P.append("04-00 did not come in with its affine sky on char base 0: %r" % res)
    if stores:
        P.append("%d stores of ours reached the sky's tiles from 0x%08X while 04-00 played (pc %r)" % (len(stores), TILE[0],
                                                                                           res["store_pcs"]))
    res["problems"] = P
    return not P, res


CHECKS = {"soma-stormy-sky": soma_stormy_sky}
