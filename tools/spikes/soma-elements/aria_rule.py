#!/usr/bin/env python3
"""soma-elements spike (research only): what Aria's weak and resist do to a hit (docs/design/m11-soma-elements.md 1;
the lead, 2026-11-19: "weak and resist take Aria's own effect on damage").

Read first (cvaos sub_0806B7D8, 0x0806B7D8-0x0806BAB8): the attack's element bits r8 are the weapon's (+0x10) for a
weapon hit (attack flag 2), the equipped red soul's (+0x0C) for a soul hit (flag 8), EwramData +0x131C4 for a guardian
soul's hit (flag 0x10). W = enemy table +0x1A & r8. W with a bit of 0x3F: x1.25 when W & 0x3F is Slash alone, else
x2; the effect index is W's highest element. No such W: resisted (+0x1C) when every element of the hit but Slash is
resisted (or the hit is Slash alone and Slash is resisted): the hit minus half of it, effect 0. Otherwise the hit's
own highest element, Slash made 0. A Curse bit in W first adds a quarter of the enemy's HP. Then the enemy's DEF
(+0x3D): (hit - DEF / 2) x (256 - DEF) / 256, at least 1.

MODE=rule (default): the soma-combat lab's image, New as Soma, a room request to 00-03 (zombies); the nearest zombie
on his side is held at his blade each frame, its HP put to 999 and its DEF (+0x3D) to 0 before every swing; for each
case (weapon, enemy id poked into the zombie's +0x36, so that Aria's table row of that id is its weak and resist
while its own update runs on) one swing (RIGHT+B): the HP it lost, the hit effect entity made (update sub_0806B5DC):
its index n (+0x14). Each weapon's figures are recomputed first by opening and closing Aria's menu (balance.py MENU).
MODE=blue: for each blue soul byte 1-24, EwramData +0x131C4 put to 0xBEEF, the soul given and equipped, MP 400, R
pressed and held 40 frames, then let go: every value +0x131C4 and +0x131C2 took.

Writes build/soma-elements/aria-<MODE>/rule.json (figures only, no ROM bytes).

    python3 tools/spikes/soma-elements/aria_rule.py
    MODE=blue python3 tools/spikes/soma-elements/aria_rule.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
sys.path.insert(0, os.path.join(HERE, "..", "soma-mode"))
import lab as L  # noqa: E402
from soul_door import fn_addr, ents, P0, SLOT, A_MODE, EW  # noqa: E402

PB = L.ARIA_PLAYER
FX_FN = "0x0806B5DC"
FRAMES = int(os.environ.get("FRAMES", "60"))
# (weapon, enemy id): Aria's indices; the ids' rows (vanilla 0x080E9644 + 36 id, +0x1A weak, +0x1C resist) as read:
#   0x06 neither; 0x00 weak Slash; 0x22 weak Flame; 0x3C weak Thunder; 0x02 weak Holy, resists Dark;
#   0x03 weak Slash, Flame and Curse, resists Water; 0x3A weak Thunder and Stone, resists Slash; 0x2A weak Slash, Poison,
#   Stone, resists Flame; 0x23 weak Curse; 0x07 weak Flame, resists Water
CASES = [
    (12, 0x06), (12, 0x00), (12, 0x3A), (12, 0x2A),                 # Durandal (Slash)
    (13, 0x06), (13, 0x22), (13, 0x2A), (13, 0x00), (13, 0x03),     # Laevatain (Slash + Flame)
    (11, 0x06), (11, 0x03), (11, 0x07),                             # Rahab's Sword (Slash + Water)
    (16, 0x06), (16, 0x3C), (16, 0x3A),                             # Vjaya (Thunder)
    (15, 0x06), (15, 0x02), (15, 0x00),                             # Kaladbolg (Slash + Dark)
    (10, 0x06), (10, 0x02), (10, 0x00),                             # Mystletain (Slash + Holy)
    (33, 0x06), (33, 0x23), (33, 0x03),                             # Muramasa (Slash + Curse)
    (27, 0x06), (27, 0x00),                                         # Bamboo Sword (none)
]


def menu(t):
    for k, n in (("START", 2), ("none", 90), ("START", 2), ("none", 90), ("B", 2), ("none", 60)):
        t.keys(k)
        t.run(n)


def to_room(t):
    sys.path.insert(0, L.TOOLS)
    from emu_checks.crossing_progress import aria_room_request
    aria_room_request(t, 0, 3, 300, 159)
    t.run(30)
    for _ in range(300):
        t.run(2)
        if t.read(A_MODE, 8) == 1:
            break
    t.run(40)


def rule(lab):
    t = lab.t
    fx = fn_addr(FX_FN)
    to_room(t)
    me = lab.aria_row()
    cands = [e for e in ents(t, {}) if e["hp"] > 0 and e["kind"] not in (3, 5, 6, 9) and e["cflags"] & 1
             and abs(e["y"] - me["y"]) < 64 and 0 <= e["x"] < 240]
    cands.sort(key=lambda e: abs(e["x"] - me["x"]))
    res = {"me": [me["x"], me["y"]], "cands": cands[:3], "cases": []}
    if not cands:
        return res
    tg = cands[0]["slot"]
    zb = P0 + tg * SLOT
    res["target"], res["id0"] = tg, t.read(zb + 0x36, 8)
    if cands[0]["x"] < me["x"]:                 # face it
        t.keys("LEFT")
        t.run(1)
        t.keys("none")
        t.run(6)
    left = (bytes.fromhex(lab.aria_row()["e"])[0x58] & 0x40) != 0
    res["left"] = left

    def hold(hp=None, eid=None):
        r = lab.aria_row()
        x = int((r["x"] + (-28 if left else 28)) * 65536)
        t.write(zb + 0x40, 32, x & 0xFFFFFFFF)
        t.write(zb + 0x44, 32, int((r["y"] - 0) * 65536) & 0xFFFFFFFF)
        if hp is not None:
            t.write(zb + 0x34, 16, hp)
        t.write(zb + 0x3D, 8, 0)
        if eid is not None:
            t.write(zb + 0x36, 8, eid)
    cur = None
    for w, eid in CASES:
        if w != cur:
            t.write(PB + 0x58 + w, 8, 1)
            t.write(PB + 0x0C, 8, w)
            menu(t)
            cur = w
            res.setdefault("atk", {})[w] = t.read(EW + 0x131EE, 16)
        for _ in range(30):
            hold(999, eid)
            t.run(1)
        before = {e["slot"] for e in ents(t, {})}
        t.keys("B")
        hp0, steps, fxs, seen = 999, [], [], set()
        for f in range(FRAMES):
            if f == 3:
                t.keys("none")
            hold(None, eid)
            t.run(1)
            hp = t.read(zb + 0x34, 16)
            if hp != hp0:
                steps.append((f, hp0 - hp))
                hp0 = hp
            m = bytes(t.mem(P0, 0xD0 * SLOT))
            for e in range(1, 0xD0):
                if e in before or e in seen:
                    continue
                if int.from_bytes(m[e * SLOT:e * SLOT + 4], "little") == fx:
                    seen.add(e)
                    fxs.append((f, int.from_bytes(m[e * SLOT + 0x14:e * SLOT + 0x16], "little")))
        took = steps[0][1] if steps else None
        n = fxs[0][1] if fxs else None
        res["cases"].append({"weapon": w, "id": eid, "took": took, "n": n, "steps": steps, "fx": fxs})
        print("weapon %2d id %02X took %s n %s steps %s fx %s" % (w, eid, took, n, steps, fxs))
    return res


def blue(lab):
    t = lab.t
    out = []
    to_room(t)
    for b in range(1, 25):
        t.write(PB + 0xF8 + b // 2, 8, t.read(PB + 0xF8 + b // 2, 8) | (1 << (4 * (b & 1))))
        t.write(PB + 0x0E, 8, b)
        t.write(L.A_MP + 4, 16, 400)
        t.write(L.A_MP, 16, 400)
        t.write(EW + 0x131C4, 16, 0xBEEF)
        t.write(EW + 0x131C2, 16, 0xBEEF)
        t.run(3)
        seen_el, seen_base = [], []
        t.keys("R")
        for f in range(60):
            if f == 40:
                t.keys("none")
            t.run(1)
            e, bb = t.read(EW + 0x131C4, 16), t.read(EW + 0x131C2, 16)
            if not seen_el or seen_el[-1] != e:
                seen_el.append(e)
            if not seen_base or seen_base[-1] != bb:
                seen_base.append(bb)
        t.keys("none")
        t.run(60)
        out.append({"blue": b, "elements": seen_el, "base": seen_base})
        print("blue %2d elements %s base %s" % (b, ["0x%X" % v for v in seen_el], seen_base))
    return out


def main():
    mode = os.environ.get("MODE", "rule")
    lab = L.Lab("aria-" + mode, None, variant="lab-spear")
    lab.out = os.path.join(L.TOOLS, "..", "build", "soma-elements", "aria-" + mode)
    os.makedirs(lab.out, exist_ok=True)
    try:
        lab.new_soma()
        t = lab.t
        t.write(L.A_MP + 4, 16, 400)
        t.write(L.A_MP, 16, 400)
        t.run(3)
        res = rule(lab) if mode == "rule" else blue(lab)
    finally:
        lab.close()
    with open(os.path.join(lab.out, "rule.json"), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
