#!/usr/bin/env python3
"""soma-mode spike (research only): what Aria does to a soul's entities at a room change, and how often a thrown red
soul may hit the same enemy (docs/design/m8-soma-engine-r3.md 2 and 3; the lead's notes of 2026-11-18: "Slime persists
in the same place after a door transition", "Slime only seems to deal damage once, it should be able to hit again on a
ricochet").

The soma-combat lab's image (hero units, hero-probe): New as Soma, the soul given and equipped in his player block.

MODE=door  SOUL=slime|spear|mandragora|buer|ghost|bat|armor|panther|<a red soul's name in Aria, as red_soul.py takes it:
           "Merman", "Axe Armor" ...> [TURN=1]: a hand-over to the Dance Hall's
           transition room 03-23 (arrival 0x8001, its right edge, the crossing to the station; its left door 0 to 03-13 is an ordinary Aria door in
           the lab's links), a walk LEFT to x < GO (default 60); a red soul is thrown (TURN=1: facing right first, so
           that it flies away from the door), a blue soul switched on with R (held with LEFT for the held souls); then
           LEFT is held through the door and on for 80 frames (SCRIPT "name:KEYS:frames,..." replaces those keys;
           POKEREL=n holds a thrown soul n px ahead of him while he walks, so that it meets the door with him). Per frame: the room pointer, the game's sub-mode
           (0x02000064), his place, MP, Aria's red soul count (EwramData +0x131BE) and every entity slot 1-0xDF in use
           (update and draw pointers, place), named when it is one of the souls' own routines.
MODE=hit   SOUL=slime [POKE=1]: a room request to 00-03 (zombies, as balance.py), a Slime thrown at the nearest enemy
           in front of him; per frame the enemy's HP (+0x34), its hit list (+0x74..+0x76 attack kinds, +0x78..+0x7A
           their timers), the Slime's place and the damage numbers made. POKE=1 keeps the Slime on the enemy's middle
           (its place written each frame, its velocity left alone) and the enemy's HP at 999, so the interval between
           hits is the rule's alone; POKE=hp holds only
           the enemy's HP (the Slime flies free).

Writes build/soma-combat/souldoor-<TAG>/souldoor.json (positions, pointers and counts only; no ROM bytes).

    MODE=door SOUL=slime TURN=1 python3 tools/spikes/soma-mode/soul_door.py
    MODE=hit SOUL=slime POKE=1 python3 tools/spikes/soma-mode/soul_door.py
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

P0, SLOT, NSLOT = 0x020004E4, 0x84, 0xE0
EW = 0x02000000
PB = L.ARIA_PLAYER
A_ROOM, A_MODE = 0x02000088, 0x02000064
RED = {"spear": 1, "slime": 32, "mandragora": 38}
BLUE = {"armor": 1, "bat": 2, "panther": 3, "buer": 4, "ghost": 6}
HELD = {"armor", "panther"}
# Routines named in the souls' code (cvaos asm code_080211F0.s, read): the Slime and its trail, Buer and its wheels,
# the damage number (code_08040A38.s).
NAMES = {"0x0802CFC4": "SkillSlimeUse", "0x0802CD6C": "slime-trail", "0x0802DCB0": "slime-trail-draw",
         "0x0802FF40": "SkillBuerUse", "0x0802FDE4": "buer-wheel", "0x08042DE8": "damage-number",
         "0x0802AD78": "SkillMandragoraUse"}


def fn_addr(a):
    out = subprocess.check_output([sys.executable, os.path.join(L.TOOLS, "layout.py"), "aria", a], text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16) | 1


def s32(b, o):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def ents(t, names):
    m = bytes(t.mem(P0, NSLOT * SLOT))
    out = []
    for i in range(1, NSLOT):
        b = m[i * SLOT:(i + 1) * SLOT]
        u = int.from_bytes(b[0:4], "little")
        if not u:
            continue
        out.append({"slot": i, "upd": "%08X" % u, "drw": "%08X" % int.from_bytes(b[4:8], "little"),
                    "name": names.get(u), "x": s32(b, 0x40) >> 16, "y": s32(b, 0x44) >> 16,
                    "hp": int.from_bytes(b[0x34:0x36], "little", signed=True), "kind": b[0x70], "cflags": b[0x72],
                    "list": list(b[0x74:0x77]), "timers": list(b[0x78:0x7B]), "f58": b[0x58], "f59": b[0x59],
                    "life": int.from_bytes(b[0x24:0x26], "little", signed=True)})
    return out


def equip(t, soul):
    if soul in RED:
        r = RED[soul]
        t.write(PB + 0xC0 + r - 1, 8, 1)
        t.write(PB + 0x0D, 8, r)
    else:
        b = BLUE[soul]
        t.write(PB + 0xF8 + b // 2, 8, t.read(PB + 0xF8 + b // 2, 8) | (1 << (4 * (b & 1))))
        t.write(PB + 0x0E, 8, b)
    t.write(L.A_MP + 4, 16, 400)
    t.write(L.A_MP, 16, 400)
    t.run(3)


def door(lab, out, names, soul):
    t = lab.t
    lab.aria_goto(0x8001)       # arrival ids are 0x8000 + index + 1: 03-23, its right edge
    equip(t, soul)
    go = int(os.environ.get("GO", "60"))
    t.keys("LEFT")
    for _ in range(300):
        t.run(1)
        if lab.aria_row()["x"] < go:
            break
    t.keys("none")
    t.run(20)
    room0 = t.read(A_ROOM)
    before = {e["slot"] for e in ents(t, names)}
    seq = []
    if soul in RED:
        if os.environ.get("TURN") == "1":
            seq += [("turn", "RIGHT", 2), ("stand", "none", 4)]
        seq += [("throw", "UP+B", 3), ("after", "none", int(os.environ.get("WAIT", "2")))]
        seq += [("walk", "LEFT", 400)]
    elif soul in HELD:
        seq += [("on", "R", 20), ("walk", "R+LEFT", 400)]
    else:
        seq += [("on", "R", 2), ("wait", "none", 30), ("walk", "LEFT", 400)]
    if os.environ.get("SCRIPT"):        # "name:KEYS:frames,..." in place of the above ("+" joins keys)
        seq = [(a, b, int(c)) for a, b, c in (s_.split(":") for s_ in os.environ["SCRIPT"].split(","))]
    rows, f, changed = [], 0, None
    rel = os.environ.get("POKEREL")     # a red soul held REL px ahead of him (its x written) while he walks, in play
    for name, k, n in seq:
        t.keys(k)
        for i in range(n):
            if rel and name == "walk" and t.read(A_MODE, 8) == 1:
                for e in ents(t, names):
                    if e["name"] in ("SkillSlimeUse", "SkillMandragoraUse") or (soul == "spear" and e["slot"] not in before
                                                                              and e["slot"] < 0x49):
                        px = s32(bytes(t.mem(P0 + 0x40, 4)), 0)
                        t.write(P0 + e["slot"] * SLOT + 0x40, 32, (px - (int(rel) << 16)) & 0xFFFFFFFF)
            t.run(1)
            f += 1
            r = lab.aria_row()
            es = ents(t, names)
            room = t.read(A_ROOM)
            if changed is None and room != room0:
                changed = f
            rows.append({"f": f, "seq": name, "room": "%08X" % room, "mode": t.read(A_MODE, 8), "x": r["x"],
                         "y": r["y"], "mp": r["mp"], "redcount": t.read(EW + 0x131BE, 8), "flags": t.read(PB + 4, 32),
                         "blue_on": t.read(PB + 5, 8), "cam": [t.read(0x0200A098) / 65536.0, t.read(0x0200A09C) / 65536.0],
                         "all": [(e["slot"], e["upd"]) for e in es],
                         "new": [e for e in es if e["slot"] not in before or e["name"]]})
            if changed is None and name == "walk" and i in (0, 20):
                t.shot(os.path.join(out, "d-%s-%03d.png" % (name, i)))
            if changed is not None and f - changed in (0, 1, 5, 20, 40, 79):
                t.shot(os.path.join(out, "d-after-%03d.png" % (f - changed)))
            if changed is not None and f - changed >= 80:
                break
        if changed is not None and f - changed >= 80:
            break
    t.keys("none")
    return {"room0": "%08X" % room0, "changed_at": changed, "rows": rows, "before": sorted(before)}


def hit(lab, out, names, soul):
    t = lab.t
    sys.path.insert(0, L.TOOLS)
    from emu_checks.crossing_progress import aria_room_request
    aria_room_request(t, 0, 3, int(os.environ.get("RX", "300")), 159)
    t.run(30)
    for _ in range(300):
        t.run(2)
        if t.read(A_MODE, 8) == 1:
            break
    t.run(int(os.environ.get("SETTLE", "40")))
    equip(t, soul)
    poke = os.environ.get("POKE") == "1"
    hold_hp = os.environ.get("POKE") in ("1", "hp")
    me = lab.aria_row()
    left = (me["e"] and bytes.fromhex(me["e"])[0x58] & 0x40) != 0
    cands = [e for e in ents(t, names) if e["hp"] > 0 and e["kind"] not in (3, 5, 6, 9) and e["cflags"] & 1
             and abs(e["y"] - me["y"]) < 64 and 0 <= e["x"] < 240]
    cands.sort(key=lambda e: abs(e["x"] - me["x"]))
    target = cands[0]["slot"] if cands else None
    res = {"me": [me["x"], me["y"]], "left": left, "cands": cands[:4], "target": target,
           "all": [(e["slot"], e["upd"], e["x"], e["y"], e["hp"], e["kind"], e["cflags"]) for e in ents(t, names)
                   if e["slot"] < 0x49]}
    if target is None:
        return res
    if (cands[0]["x"] < me["x"]) != left:          # face it
        t.keys("RIGHT" if left else "LEFT")
        t.run(1)
        t.keys("none")
        t.run(6)
    before = {e["slot"] for e in ents(t, names)}
    num_fn = fn_addr("0x08042DE8")
    rows, f, slime = [], 0, None
    t.keys("UP+B")
    for f in range(1, int(os.environ.get("FRAMES", "160")) + 1):
        if f == 4:
            t.keys("none")
        if poke and slime is not None:
            tb = bytes(t.mem(P0 + target * SLOT, SLOT))
            t.write(P0 + slime * SLOT + 0x40, 32, s32(tb, 0x40) & 0xFFFFFFFF)
            t.write(P0 + slime * SLOT + 0x44, 32, (s32(tb, 0x44) - (12 << 16)) & 0xFFFFFFFF)
        if hold_hp:
            t.write(P0 + target * SLOT + 0x34, 16, 999)
        t.run(1)
        es = ents(t, names)
        if slime is None:
            s = [e for e in es if e["name"] == "SkillSlimeUse" and e["slot"] not in before]
            slime = s[0]["slot"] if s else None
        tg = [e for e in es if e["slot"] == target]
        nums = []
        for e in es:
            if int(e["upd"], 16) == num_fn:
                b = bytes(t.mem(P0 + e["slot"] * SLOT, 0x48))
                if b[0x0D] == 1:
                    d = [x for x in b[0x18:0x23] if x != 12]
                    nums.append(int("".join(str(x) for x in d)) if d else None)
        rows.append({"f": f, "target": tg[0] if tg else None,
                     "slime": next((e for e in es if e["slot"] == slime), None) if slime else None, "nums": nums,
                     "redtimer": t.read(EW + 0x1307D, 8)})
        if f in (5, 20, 40):
            t.shot(os.path.join(out, "h-%03d.png" % f))
    res.update(slime=slime, rows=rows)
    return res


def main():
    mode = os.environ.get("MODE", "door")
    soul = os.environ.get("SOUL", "slime")
    tag = os.environ.get("TAG", mode + "-" + soul)
    lab = L.Lab("souldoor-" + tag.replace(" ", "-"), None, variant="lab-spear")
    names = {fn_addr(k): v for k, v in NAMES.items()}
    if soul not in RED and soul not in BLUE:    # round 5: any red soul by Aria's own name (the equipped byte is n + 1)
        sys.path.insert(0, os.path.join(HERE, "..", "soma-souls"))
        from red_soul import string
        img = open(lab.img, "rb").read()
        RED[soul] = [string(img, lab.delta, 0xE3 + i) for i in range(55)].index(soul) + 1
    t = lab.t
    out = {"mode": mode, "soul": soul, "env": {k: v for k, v in os.environ.items() if k in (
        "TURN", "GO", "WAIT", "POKE", "RX", "SETTLE", "FRAMES", "SCRIPT", "POKEREL")}}
    try:
        lab.new_soma()
        if mode == "door":
            out.update(door(lab, lab.out, names, soul))
        else:
            out.update(hit(lab, lab.out, names, soul))
    finally:
        lab.close()
    lab.save("souldoor.json", out)
    if mode == "door":
        ch = out["changed_at"]
        print("room changed at", ch)
        for r in out["rows"]:
            if ch is None or abs(r["f"] - ch) <= 4 or r["f"] in (1, 5, 10) or (r["f"] - ch) % 20 == 0:
                print(r["f"], r["seq"], r["room"], "mode", r["mode"], "x %.1f" % r["x"], "mp", r["mp"], "red",
                      r["redcount"], "flags %08X" % r["flags"],
                      [(e["slot"], e["name"] or e["upd"], e["x"], e["y"]) for e in r["new"]])
    else:
        print({k: out.get(k) for k in ("me", "left", "target", "slime")})
        for e in out.get("all", []):
            print("ent", e)
        for c in out.get("cands", []):
            print("cand", c)
        for r in out.get("rows", []):
            tg, sl = r["target"], r["slime"]
            print(r["f"], "hp", tg and tg["hp"], "list", tg and tg["list"], tg and tg["timers"], "slime",
                  sl and (sl["x"], sl["y"]), "target", tg and (tg["x"], tg["y"]), "nums", r["nums"], "rt",
                  r["redtimer"])


if __name__ == "__main__":
    main()
