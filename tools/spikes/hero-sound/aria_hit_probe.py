#!/usr/bin/env python3
"""hero-sound spike: what Aria's players start when a castle enemy hits the hero, and at the hero's death.

    python3 tools/spikes/hero-sound/aria_hit_probe.py LABEL [soma]

The samus-in-aria check's image; New as SAMUS (or SOMA), RIGHT through 03-23's door 1 into corridor 00-00 (zombies),
walk RIGHT until a hit; then energy 1 (Soma: HP 1) and walk on until the death. Logs every frame the eight players.
Output build/hero-sound/LABEL/hit.json. About 30 s of emulator."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import samus_in_aria as SI  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
import sram_trace as T  # noqa: E402
from aria_probe import WATCH, starts  # noqa: E402


def main(argv):
    label = argv[0]
    hero = 1 if "soma" in argv[1:] else 0
    out = os.path.join(projconfig.BUILD, "hero-sound", label)
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img, info = SI._image(None, "samus-aria")
    upd = SI.unit_symbol(info, "samus", "sm_update")
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows, res = [], {"hero": hero}

    def ready():
        return SI.wait_her(t, upd) if hero == 0 else AS.wait_control(t, 900)

    def hp():
        return t.read(SI.EQ, 16) if hero == 0 else t.read(SI.HP, 16)

    def walk(label, maxf, stop):
        t.keys("RIGHT")
        for _ in range(maxf // 4):
            got, _ = t.frames(4, WATCH)
            for r in got:
                rows.append({"f": r["frame"], "k": "RIGHT", "s": label, "hdr": r["v"][0:8], "st": r["v"][8:16],
                             "rev": r["v"][16], "src": [0] + r["v"][17:24]})
            if stop():
                break
        t.keys("none")
        got, _ = t.frames(90, WATCH)
        for r in got:
            rows.append({"f": r["frame"], "k": "none", "s": label + "-after", "hdr": r["v"][0:8],
                         "st": r["v"][8:16], "rev": r["v"][16], "src": [0] + r["v"][17:24]})

    try:
        t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
        t.cmd("reset")
        SI.choose(t, hero)
        ready()
        res["out"] = AS.walk_out(t, SI.LOOP_TARGET)
        res["in_00"] = ready()
        h0 = hp()
        walk("hit", 1200, lambda: hp() < h0)
        res["hp"] = [h0, hp()]
        res["hit_frame"] = t.frame()
        t.shot(os.path.join(out, "hit.png"))
        if hero == 0:
            t.write(SI.EQ, 16, 1)
        else:
            t.write(SI.HP, 16, 1)
        t.run(2)
        walk("death", 1200, lambda: hp() == 0 or (hero == 0 and t.read(SI.P0) != upd))
        res["death_frame"] = t.frame()
        t.shot(os.path.join(out, "death.png"))
        got, _ = t.frames(240, WATCH)
        for r in got:
            rows.append({"f": r["frame"], "k": "none", "s": "dying", "hdr": r["v"][0:8], "st": r["v"][8:16],
                         "rev": r["v"][16], "src": [0] + r["v"][17:24]})
        t.shot(os.path.join(out, "dying.png"))
    finally:
        t.close()
    res["starts"] = starts(rows)
    res["reverb"] = sorted({r["rev"] for r in rows})
    with open(os.path.join(out, "hit.json"), "w") as fh:
        json.dump({"res": res, "rows": rows}, fh)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
