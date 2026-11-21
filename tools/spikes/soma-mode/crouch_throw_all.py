#!/usr/bin/env python3
"""soma-mode spike (research only): can any red soul be thrown while Soma is crouched, in Aria? (round 6, lane E; the
lead, 2026-11-20: "Only the red souls that Aria allows to throw from a crouch (not sure if any)"; docs/design/
m8-soma-engine-r6.md 2.4).

The soma-combat lab's image (hero units, hero-probe): New as Soma, a hand-over to the castle room of ARRIVAL (default
0x8001, 03-23), a walk of WALK frames away from its door. Then for each red soul of SOULS (Aria's equipped bytes,
"a-b" or a list; default 1-55): the soul given and equipped, MP and maximum MP 400, nothing of a red soul out (Aria's
count of red soul entities, EwramData +0x131BE, 0; waited for), then
  crouched  DOWN 14 frames, DOWN+UP+B 3 frames, DOWN 12 more: the press with the crouch flag set (its throw test, cvaos
            0x0801C298, needs the flags 0x540 clear, 0x400 the crouch);
  standing  (the control, once nothing is out again) UP+B 3 frames, nothing 12: the same soul thrown standing.
Each press is classed "throw" (MP fell, or the state 2), "swing" (the state 1, MP unchanged) or "nothing", with his
state, animation and flags on the press frame.

Writes build/soma-combat/crouch-throw-all<TAGX>/crouch.json (states, counts and classes only, no ROM bytes).

    SOULS=1-20 python3 tools/spikes/soma-mode/crouch_throw_all.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
sys.path.insert(0, os.path.join(HERE, "..", "soma-souls"))
import lab as L  # noqa: E402
from red_soul import string  # noqa: E402

RED_COUNT = 0x02000000 + 0x131BE


def souls_arg(s):
    out = []
    for part in s.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def main():
    souls = souls_arg(os.environ.get("SOULS", "1-55"))
    tag = "crouch-throw-all" + os.environ.get("TAGX", "")
    lab = L.Lab(tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    t = lab.t
    res = {"souls": {}}

    def row():
        e = t.mem(L.ENT, 0x84)
        a = int.from_bytes(e[0x68:0x6C], "little")
        return {"state": e[0x0A], "anim": lab.ptrs.index(a) if a in lab.ptrs else None,
                "flags": "%08X" % int.from_bytes(e[0x10:0x14], "little"), "mp": t.read(L.A_MP, 16),
                "red": t.read(RED_COUNT, 8)}

    def quiet(limit=420):
        t.keys("none")
        for f in range(limit):
            r = row()
            if r["red"] == 0 and r["state"] == 0 and f >= 20:
                return True
            t.run(1)
        return False

    def press(pre, key, hold, after, n_after):
        if pre:
            t.keys(pre)
            t.run(14)
        t.write(L.A_MP, 16, 400)
        r0 = row()
        rows = []
        t.keys(key)
        for f in range(hold + n_after):
            if f == hold:
                t.keys(after)
            t.run(1)
            rows.append(row())
        t.keys("none")
        thrown = any(r["mp"] < r0["mp"] for r in rows[:6]) or any(r["state"] == 2 for r in rows[:6])
        swung = any(r["state"] == 1 for r in rows[:6])
        return {"before": r0, "first": rows[0], "states": [r["state"] for r in rows[:8]],
                "anims": [r["anim"] for r in rows[:8]], "mp": [r0["mp"]] + [r["mp"] for r in rows[:6]],
                "kind": "throw" if thrown else "swing" if swung else "nothing"}

    try:
        lab.new_soma()
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8001"), 0))
        t.write(L.A_MP + 4, 16, 400)
        t.keys("LEFT")
        t.run(int(os.environ.get("WALK", "40")))
        t.keys("none")
        t.run(20)
        for b in souls:
            t.write(L.ARIA_PLAYER + 0xC0 + b - 1, 8, 1)
            t.write(L.ARIA_PLAYER + 0x0D, 8, b)
            q0 = quiet()
            c = press("DOWN", "DOWN+UP+B", 3, "DOWN", 12)
            t.keys("none")
            t.run(30)
            q1 = quiet()
            s = press(None, "UP+B", 3, "none", 12)
            q2 = quiet()
            res["souls"][b] = {"name": names[b - 1], "quiet": [q0, q1, q2], "crouched": c, "standing": s}
            print("%2d %-18s crouched %-7s (state %s anim %s flags %s) standing %-7s" % (
                b, names[b - 1], c["kind"], c["first"]["state"], c["first"]["anim"], c["before"]["flags"], s["kind"]),
                "" if all((q0, q1, q2)) else "(not quiet: %r)" % [q0, q1, q2])
    finally:
        lab.close()
    lab.save("crouch.json", res)


if __name__ == "__main__":
    main()
