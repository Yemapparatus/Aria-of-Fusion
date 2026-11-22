#!/usr/bin/env python3
"""soma-menu spike (research only; round 6's third batch, lane P: the lead, 2026-11-21, of the 100% go-mode save: "I
didn't see those items in that save", the Hard Mode and Boss Rush things and the Chaos Ring). Continue from the save
(tools/gomode_save.py) in its image, open his station menu's EQUIP page and each slot's list (HAND, BODY, ACCESSORY),
and read what the list holds (amenu.c struct Wk +5 its count, +0x10 its entries) against what his record holds.

    python3 tools/spikes/soma-menu/full_save_lists.py [IMAGE] [SAV]

IMAGE defaults to build/samus-mode/aria-of-fusion-samus-mode.gba, SAV to build/gomode-save/<its SHA-1, 12>.sav.
Writes build/soma-menu/full-save-lists/result.json and a picture of each page of each list (the cursor four rows on
each time).
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_menu as SM  # noqa: E402

ROOT = projconfig.ROOT
OUT = os.path.join(ROOT, "build", "soma-menu", "full-save-lists")
PB = SM.PB
SLOTS = (("HAND", 0x58, 0, 59), ("BODY", 0x93, 0, 25), ("ACCESSORY", 0x93, 0x19, 45))


def main(argv):
    img = os.path.abspath(argv[0] if argv else os.path.join(ROOT, "build", "samus-mode", "aria-of-fusion-samus-mode.gba"))
    sha = hashlib.sha1(open(img, "rb").read()).hexdigest()
    sav = argv[1] if len(argv) > 1 else os.path.join(ROOT, "build", "gomode-save", sha[:12] + ".sav")
    os.makedirs(OUT, exist_ok=True)
    P, r = [], {"image": sha}
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=120)
    p = AP.Play(t, P)
    try:
        t.sram_load(open(sav, "rb").read())
        t.cmd("reset")
        AP.wait_screen(p)
        AP.choose(p, "A")
        AP.launch(p, "fusion", "Continue", P)
        for _ in range(240):
            t.run(1)
            if t.read(B.F_MODE, 16) == 1 and t.read(B.F_SUB, 16) == 2 and t.read(B.F_POSE, 8) != 61:
                break
        t.run(30)
        t.keys("RIGHT")                 # off the save pad (Continue stands him on it)
        t.run(40)
        t.keys("none")
        t.run(30)
        held = {name: [i for i in range(first, n) if t.read(PB + off + i, 8)] for name, off, first, n in SLOTS}
        r["held"] = held
        r["am0"] = SM.am(t)
        SM.press(t, "START", 40)
        r["am_start"] = SM.am(t)
        t.shot(os.path.join(OUT, "start.png"))
        SM.press(t, "DOWN", 8)
        SM.press(t, "A", 40)
        r["page"] = SM.am(t)["page"]
        t.shot(os.path.join(OUT, "equip.png"))
        for k, (name, off, first, n) in enumerate(SLOTS):
            if k:
                SM.press(t, "DOWN", 8)
            SM.press(t, "A", 12)
            cnt = t.read(SM.WK_COUNT, 8)
            lst = [t.read(SM.WK_LIST + j, 8) for j in range(min(cnt, 80))]
            t.shot(os.path.join(OUT, "%s-00.png" % name.lower()))
            for j in range(1, 20):               # four rows a page: DOWN four times, until the cursor is on the last
                if SM.am(t)["cur"] >= cnt - 2:
                    break
                for _ in range(4):
                    SM.press(t, "DOWN", 6)
                t.shot(os.path.join(OUT, "%s-%02d.png" % (name.lower(), j)))
            listed = [v for v in lst if v != 0xFF]
            r[name] = {"count": cnt, "list": lst, "am": SM.am(t),
                       "missing": [i for i in held[name] if i not in listed]}
            SM.press(t, "B", 12)
        SM.press(t, "B", 40)
        SM.press(t, "B", 60)
    finally:
        t.close()
    r["problems_play"] = P
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps({k: {"count": r[k]["count"], "missing": r[k]["missing"]} for k in ("HAND", "BODY", "ACCESSORY")}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
