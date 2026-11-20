#!/usr/bin/env python3
"""soma-mode spike (research only): UP+B again while a red soul's entities are out, in Aria (round 5, lane E;
m8-soma-mode.md 45 and 53.6: "whether a second UP+B swings while a soul's drops are out"; m8-soma-souls.md 6 measured
it for the Merman once).

The soma-combat lab's image (hero units, hero-probe): New as Soma, the soul (Aria's name, as red_soul.py takes it) given
and equipped in his player block, MP set, a hand-over to the castle room of ARRIVAL (default 0x8001), a walk of WALK
frames away from its door; then PRE ("KEYS:frames,...", e.g. DOWN:10 for a crouch), then KEY (default UP+B) pressed
(3 frames held) on each frame of PRESSES (default "0,30,60"), REST (default none; DOWN keeps the crouch) otherwise,
FRAMES in all. CANCEL=a,b: L pressed afresh on every other frame from a to b (a back-dash's cancel window); ABIL=1
gives every ability soul (the back-dash needs Grave Keeper). Per frame: his state (+0x0A) and substate (+0x0B), his animation, MP, Aria's count of red
soul entities (EwramData +0x131BE) and the soul's record (cost, most at once). Each press is then classed: "throw" (MP
fell by the cost), "swing" (his state became 1, the attack, with MP unchanged), or "nothing".

Writes build/soma-combat/upb-again-<name>/upb.json (counts and states only, no ROM bytes).

    SOUL=Merman PRESSES=0,30 python3 tools/spikes/soma-mode/upb_again.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
sys.path.insert(0, os.path.join(HERE, "..", "soma-souls"))
import lab as L  # noqa: E402
from red_soul import string, STRINGS, RED_SOULS  # noqa: E402

EW = 0x02000000
PB = L.ARIA_PLAYER


def main():
    soul = os.environ.get("SOUL", "Merman")
    presses = [int(v) for v in os.environ.get("PRESSES", "0,30,60").split(",")]
    frames = int(os.environ.get("FRAMES", str(max(presses) + 60)))
    tag = "upb-again-" + soul.lower().replace(" ", "-") + os.environ.get("TAGX", "")
    lab = L.Lab(tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    idx = names.index(soul)
    rec = img[RED_SOULS + lab.delta - 0x08000000 + 16 * (idx + 1):][:16]     # indexed by the equipped byte (idx + 1)
    record = {"cost": int.from_bytes(rec[6:8], "little"), "most": rec[8], "variant": rec[0xE]}
    t = lab.t
    res = {"soul": soul, "index": idx, "record": record, "presses": presses}
    rows = []
    try:
        lab.new_soma()
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8001"), 0))
        if os.environ.get("ABIL"):                 # every ability soul owned and on (as hippo.py): the back-dash
            for o, v in ((0x02013392, 0x11), (0x02013393, 0x11), (0x02013394, 0x11), (0x02013396, 0x3F)):
                t.write(o, 8, v)
        t.write(PB + 0xC0 + idx, 8, 1)
        t.write(PB + 0x0D, 8, idx + 1)
        mp = int(os.environ.get("MP", "400"))
        t.write(L.A_MP + 4, 16, max(mp, 400))
        t.write(L.A_MP, 16, mp)
        t.keys(os.environ.get("DIR", "LEFT"))
        t.run(int(os.environ.get("WALK", "40")))
        t.keys("none")
        t.run(20)
        key = os.environ.get("KEY", "UP+B")
        rest = os.environ.get("REST", "none")              # held between presses (DOWN: a crouch)
        for k, n in (s_.split(":") for s_ in os.environ.get("PRE", "").split(",") if s_):
            t.keys(k)
            t.run(int(n))
        cfrom, cto = (int(v) for v in os.environ.get("CANCEL", "0,0").split(","))   # L pressed afresh on every other
        for f in range(frames):                                                       # frame of cfrom..cto
            held = any(p <= f < p + 3 for p in presses)
            k = key if held else rest
            if cfrom <= f <= cto and cto and (f - cfrom) % 2 == 0:
                k = "L" if k == "none" else k + "+L"
            t.keys(k)
            t.run(1)
            r = lab.aria_row()
            rows.append({"f": f, "keys": k, "state": r["state"],
                         "sub": int(r["e"][0x0B * 2:0x0B * 2 + 2], 16), "anim": r["anim"], "mp": r["mp"],
                         "red": t.read(EW + 0x131BE, 8), "x": r["x"]})
    finally:
        lab.close()
    res["rows"] = rows
    out = []
    mp_start = mp
    for p in presses:
        if p >= len(rows):
            continue
        before = rows[p - 1] if p else {"mp": mp_start, "red": 0, "state": 0}
        win = rows[p:p + 6]
        mp_fell = any(w["mp"] < before["mp"] for w in win)
        swung = any(w["state"] == 1 for w in win) and before["state"] != 1
        out.append({"press": p, "red_before": before["red"], "mp_before": before["mp"], "mp_after": win[-1]["mp"],
                    "state_before": before["state"], "states": [w["state"] for w in win],
                    "anims": [w["anim"] for w in win], "kind": "throw" if mp_fell else ("swing" if swung else "nothing")})
    res["classes"] = out
    lab.save("upb.json", res)
    print(soul, record, [(c["press"], c["red_before"], c["state_before"], c["kind"]) for c in out])
    print("anims/states around the first press:", [(r["f"], r["keys"], r["state"], r["anim"], r["mp"], r["red"])
                                                    for r in rows[:8]])
    if os.environ.get("CANCEL"):
        print("per frame (f, keys, state, anim, x):", [(r["f"], r["keys"], r["state"], r["anim"], round(r["x"], 1))
                                                      for r in rows[:44]])


if __name__ == "__main__":
    main()
