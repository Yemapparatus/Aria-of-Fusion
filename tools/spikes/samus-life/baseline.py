#!/usr/bin/env python3
"""Scratch: the faults of docs/design/m4-samus-life.md reproduced on an image built from the tree as it was before
m4 (pass the image; its combined.json must sit beside it), with the measures of tools/emu_checks/samus_life.py:
    python3 tools/spikes/samus-life/baseline.py build/sl/base/images-j0/samus-aria/combined.gba
Three sessions: figures (HUD and pause screen at energy 57), energy 0 with no hit pending, a zombie's hit at energy 1.
Screenshots under build/samus-life/baseline/."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks import samus_life as SL  # noqa: E402
from emu_checks.samus_in_aria import EQ, HP, LOOP_TARGET, P0, VISV, choose, unit_symbol, wait_her  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    img = sys.argv[1]
    with open(os.path.join(os.path.dirname(img), "combined.json")) as fh:
        info = json.load(fh)
    upd = unit_symbol(info, "samus", "sm_update")
    out = os.path.join(ROOT, "build", "samus-life", "baseline")
    os.makedirs(out, exist_ok=True)
    S = C.savelayout.load()
    res = {}

    def session(body):
        t = T.Tracer(img, os.path.join(out, "tmp"))
        try:
            t.sram_load(bytes([0xFF]) * S.chip_size)
            t.cmd("reset")
            choose(t, 0)
            wait_her(t, upd)
            body(t)
        finally:
            t.close()

    def figures(t):
        t.write(EQ, 16, 57)
        t.write(EQ + 4, 16, 7)
        t.write(EQ + 6, 16, 10)
        h = SL.wait_hud(t, "57", 600)
        t.shot(os.path.join(out, "hud-energy57.png"))
        res["hud"] = {"number": h["number"], "second_row": [h["missiles"], h["bombs"]], "hp_word": t.read(HP, 16),
                      "mp_word": t.read(SL.MP, 16)}
        t.press("START", 4, 60)
        pg = SL.pause_page(t)
        t.shot(os.path.join(out, "pause.png"))
        res["pause"] = {"hp": pg["hp"], "mp": pg["mp"], "pb": pg["pb"],
                        "portrait_cells": len(set(pg["portrait"])), "name": pg["name"]}

    def no_hit(t):
        t.write(EQ, 16, 0)
        rows = []
        for i in range(10):
            t.run(30)
            rows.append({"frame": 30 * (i + 1), "upd_is_hers": t.read(P0) == upd, "state": t.read(C.A_MENU, 8),
                         "hp_word": t.read(HP, 16), "energy": t.read(EQ, 16), "deaths": t.read(VISV + 0x18)})
        t.shot(os.path.join(out, "energy0-after-300.png"))
        res["energy0_no_hit"] = rows[::3]
        t.keys("LEFT")
        t.run(30)
        t.keys("none")
        res["energy0_can_walk"] = t.read(C.A_MENU, 8) == 1

    def hit(t):
        AS.walk_out(t, LOOP_TARGET)
        wait_her(t, upd)
        t.keys("RIGHT")
        t.run(300)
        t.keys("none")
        t.write(EQ, 16, 1)
        n = None
        for i in range(1500):
            t.run(1)
            if t.read(P0) != upd:
                n = i
                break
        res["hit_at_energy_1"] = {"frames_to_hit": n, "slot0_update": "0x%08X" % t.read(P0), "hers": upd == t.read(P0)}
        for k in (10, 40, 80, 120):
            t.run(k if k == 10 else 40 if k > 40 else 30)
            t.shot(os.path.join(out, "hit-death-%03d.png" % k))
        met, _ = t.until(900, VISV + 4, 8, "==", 0)
        res["hit_at_energy_1"]["restored"] = met

    for b in (figures, no_hit, hit):
        try:
            session(b)
        except Exception as e:  # noqa: BLE001
            res[b.__name__ + "_error"] = repr(e)
    print(json.dumps(res, indent=1))
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
