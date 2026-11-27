#!/usr/bin/env python3
"""Lane SX, batch 14 (the lead, 2026-11-26: "The Mimic Soma needs way more health and a bit less strength";
docs/design/m14-sox.md 13.1): the mimic fight's length, both ways, as the lead plays it.

    python3 tools/spikes/sx14/mimic_len.py A|B [IMAGE] [SAV] [TAG]

IMAGE and SAV default to `make sox-playtest-mode`'s pair (build/sox-playtest-mode/): Continue on the new/continue
screen (Soma in room 44, level 30, Death's Sickle, Demon's Mail, Satan's Ring, Valkyrie, Black Panther, Succubus);
RIGHT through room 81 into the Operations Deck (13), put on its top-left ledge: the SA-X comes and the mirror takes it.
  A  he fights: his HP held; a bot walks to within 40 px of the mirror, faces it and swings (B 3 frames in 12, no
     charge, no soul); until the SA-X's health is 0 (its kneel) or 3,600 frames. Records the frames, his swings, the
     falls of its health.
  B  he stands where he lands (no key), his HP his own: until he dies or 3,600 frames. Records the frames, the costs
     of its hits (life.c struct Life), its figures (struct Mir atk, def, str, intl) and the SA-X's health.
Written to build/sx14/mimic-TAG/result.json.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402

IMG = os.path.join(ROOT, "build", "sox-playtest-mode", "aria-of-fusion-sox-mode.gba")
SAV = os.path.join(ROOT, "build", "sox-playtest-mode", "aria-of-fusion-sox-mode.sav")
MH_ON, MH_SLOT = 0x03006C41, 0x03006C42     # mirror.c struct Mh +1 on, +2 the SA-X's slot
MIR = 0x02019C00                            # struct Mir: +0x38 atk, def, str, intl
LIFE = 0x03006180                           # life.c struct Life: +2 last raw, +4 last cost, +6 hits
LEDGE = (288, 703)
SOMA_DYING = 0x03006004                     # (read below as his HP 0 instead: dying is soma.c's)


def walk_to_ops(t):
    """gomode_save.py's walk: RIGHT, a swing at a shut hatch when stopped against it; his HP held."""
    last, still, swing, moved, rooms = None, 0, 0, False, [[t.read(B.AREA, 8), t.read(B.ROOM, 8)]]
    for i in range(2400):
        x = t.read(B.F_X, 16)
        still = still + 1 if x == last else 0
        if last is not None and x != last:
            moved = True
        last = x
        if swing:
            swing -= 1
            kk = "RIGHT+B" if swing > 46 else "RIGHT"
        elif still >= 10 and moved:
            swing, still = 50, 0
            kk = "RIGHT+B"
        else:
            kk = "RIGHT"
        t.keys(kk)
        t.write(B.SOMA_HP, 16, 9999)
        t.run(1)
        room = [t.read(B.AREA, 8), t.read(B.ROOM, 8)]
        if room != rooms[-1]:
            rooms.append(room)
            moved, last = False, None
        if room == [0, 13]:
            break
    t.keys("none")
    return rooms


def main(argv):
    mode = argv[0]
    img = argv[1] if len(argv) > 1 else IMG
    sav = argv[2] if len(argv) > 2 else SAV
    tag = argv[3] if len(argv) > 3 else mode
    out = os.path.join(ROOT, "build", "sx14", "mimic-" + tag)
    os.makedirs(out, exist_ok=True)
    r = {"mode": mode, "image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest()}
    P = []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    p = AP.Play(t, P)
    try:
        t.sram_load(open(sav, "rb").read())
        t.cmd("reset")
        AP.wait_screen(p)
        AP.choose(p, "A")
        AP.launch(p, "fusion", "Continue", P)
        t.run(60)
        hp_full = t.read(B.SOMA_HP, 16)
        r["rooms"] = walk_to_ops(t)
        t.run(30)
        t.write(B.F_X, 16, LEDGE[0])
        t.write(B.F_Y, 16, LEDGE[1])
        came = None
        for i in range(600):
            t.keys("RIGHT" if i < 8 else "none")
            t.write(B.SOMA_HP, 16, 9999 if mode == "A" else hp_full)
            t.run(1)
            if t.read(MH_ON, 8) == 1:
                came = i
                break
        t.keys("none")
        r["mirror_after"] = came
        if came is None:
            return 1
        t.write(B.F_X, 16, 1100)            # (onto the arena's floor, as soma_sax.to_fight puts him: the mirror comes
        t.write(B.F_Y, 16, 1855)            # to him there; from the ledge it keeps away)
        t.run(2)
        sax = lambda: B.find(t, 0xC0)
        s0 = sax()
        r["sax_health0"] = s0 and s0["hp"]
        r["mirror_figs"] = [t.read(MIR + 0x38 + 2 * k, 16) for k in range(4)]
        if mode == "B":
            t.write(B.SOMA_HP, 16, hp_full)
        falls, swings, end, hp_last, costs = [], 0, None, s0["hp"], []
        hits0 = t.read(LIFE + 6, 16)
        for i in range(3600):
            s = sax()
            if s is None or s["hp"] == 0 or s["pose"] in (0x51, 0x52, 0x53, 0x54):
                end = i
                break
            if mode == "A":
                t.write(B.SOMA_HP, 16, 9999)
                t.write(0x03001249, 8, 30)  # mf gSamusData.invincibilityTimer: no hurt state to cut his swings
                x = t.read(B.F_X, 16)
                right = bool(t.read(B.F_DIR, 16) & 0x10)
                kk = []
                if abs(s["x"] - x) < 80 and not t.read(0x03006200, 8):
                    t.write(B.F_X, 16, x - 4 if s["x"] > x else x + 4)    # (a step back: his blade is in front)
                if (s["x"] > x) != right:
                    kk.append("RIGHT" if s["x"] > x else "LEFT")
                elif abs(s["x"] - x) > 160:
                    kk.append("RIGHT" if s["x"] > x else "LEFT")
                elif i % 12 < 3:
                    kk.append("B")
                    swings += i % 12 == 0
                t.keys("+".join(kk) or "none")
            else:
                t.keys("none")
                if t.read(B.SOMA_HP, 16) == 0:
                    end = i
                    break
            hb = t.read(LIFE + 6, 16)
            if i % 30 == 0:
                r.setdefault("trace", []).append([i, [t.read(B.F_X, 16), t.read(B.F_Y, 16)], [s["x"], s["y"], s["pose"],
                                                  s["hp"], s["pr"]], t.read(0x03006200, 8), t.read(0x03006040, 8)])
            t.run(1)
            if mode == "B" and t.read(LIFE + 6, 16) != hb:
                costs.append([i, t.read(LIFE + 2, 16), t.read(LIFE + 4, 16), t.read(B.SOMA_HP, 16)])
            s = sax()
            if s and s["hp"] < hp_last:
                falls.append([i, hp_last - s["hp"]])
            if s:
                hp_last = s["hp"]
        t.keys("none")
        r.update(end=end, his_hp_full=hp_full, swings=swings, falls=falls[:40], n_falls=len(falls),
                 costs=costs[:20], hits=t.read(LIFE + 6, 16) - hits0, his_hp_end=t.read(B.SOMA_HP, 16),
                 sax_end=sax())
        t.shot(os.path.join(out, "end.png"))
        r["problems_play"] = P + p.violations
    finally:
        t.close()
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(r, f, indent=1, default=str)
    print(json.dumps({k: r.get(k) for k in ("mirror_after", "sax_health0", "mirror_figs", "end", "his_hp_full",
                                            "swings", "n_falls", "falls", "costs", "hits", "his_hp_end")})[:1500])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
