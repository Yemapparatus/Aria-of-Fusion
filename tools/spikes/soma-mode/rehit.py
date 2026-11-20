#!/usr/bin/env python3
"""soma-mode spike (research only): how often Aria's spear (the Winged Skeleton's soul) and Mandragora hit the same enemy
(docs/design/m8-soma-engine-r4.md 2, round 4's E15: "the spear's and Mandragora's re-hit waits measured in Aria").

Read first (cvaos asm code_080211F0.s): the spear's hit entity (sub_08025F70, made by SkillWingedSkeletonUse through
sub_08023530) calls sub_08042A54(1, 0x14) and gives itself a 16 x 16 box (sub_08042884(e, 0x1010F8F8)); SkillMandragoraUse
calls sub_08042A54(1, 0x3C). So Aria's red-soul wait (EwramData +0x1307D, m8-soma-engine-r3.md 3.1) is 20 for the spear
and 60 for Mandragora (the Slime's 15).

The soma-combat lab's image (hero units, hero-probe): New as Soma, a room request to 00-03 (zombies, as soul_door.py's
MODE=hit), the soul given and equipped, MP 400, the nearest zombie on the screen faced, UP+B. Per frame: the zombie's HP
(+0x34), its hit list (+0x74..+0x76 kinds, +0x78..+0x7A waits), every new entity (update pointer, place, +0x0A state),
EwramData +0x1307D.

SOUL=spear|mandragora
HOLD=1   the zombie's place written each frame onto the soul's hit entity (the spear's sub_08025F70; Mandragora itself)
         and its HP held at 999: the hits come as often as the rule allows, for as long as the soul's box lives
HOLD=hp  only its HP held (the soul flies free)
WALK=a:n RIGHT held from frame a for n frames (the camera follows him, so a soul stopped far ahead comes back on the
         screen: Aria leaves enemies off the screen out of the hits)

Writes build/soma-combat/rehit-<SOUL>-<HOLD>/rehit.json (places, pointers and counts only; no ROM bytes).

    SOUL=spear HOLD=1 python3 tools/spikes/soma-mode/rehit.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from soul_door import fn_addr, ents, equip, s32, P0, SLOT, A_MODE, EW  # noqa: E402

NAMES = {"0x08026008": "SkillWingedSkeletonUse", "0x08025F70": "spear-hit", "0x0802AD78": "SkillMandragoraUse",
         "0x08042DE8": "damage-number"}


def run(lab, names, soul, hold):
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
    me = lab.aria_row()
    left = (bytes.fromhex(me["e"])[0x58] & 0x40) != 0
    cands = [e for e in ents(t, names) if e["hp"] > 0 and e["kind"] not in (3, 5, 6, 9) and e["cflags"] & 1
             and abs(e["y"] - me["y"]) < 64 and 0 <= e["x"] < 240]
    cands.sort(key=lambda e: abs(e["x"] - me["x"]))
    res = {"me": [me["x"], me["y"]], "left": left, "cands": cands[:4]}
    if not cands:
        return res
    tg = cands[0]["slot"]
    res["target"] = tg
    if (cands[0]["x"] < me["x"]) != left:
        t.keys("RIGHT" if left else "LEFT")
        t.run(1)
        t.keys("none")
        t.run(6)
    before = {e["slot"] for e in ents(t, names)}
    want = "spear-hit" if soul == "spear" else "SkillMandragoraUse"
    rows, src = [], None
    walk = [int(v) for v in os.environ["WALK"].split(":")] if os.environ.get("WALK") else None
    t.keys("UP+B")
    for f in range(1, int(os.environ.get("FRAMES", "130")) + 1):
        if f == 4:
            t.keys("none")
        if walk and f == walk[0]:
            t.keys("RIGHT")
        if walk and f == walk[0] + walk[1]:
            t.keys("none")
        if hold == "1" and src is not None and t.read(P0 + src * SLOT, 32):
            sb = bytes(t.mem(P0 + src * SLOT, SLOT))
            t.write(P0 + tg * SLOT + 0x40, 32, s32(sb, 0x40) & 0xFFFFFFFF)
            t.write(P0 + tg * SLOT + 0x44, 32, (s32(sb, 0x44) + (12 << 16)) & 0xFFFFFFFF)
        if hold in ("1", "hp"):
            t.write(P0 + tg * SLOT + 0x34, 16, 999)
        t.run(1)
        es = ents(t, names)
        if src is None:
            s = [e for e in es if e["name"] == want and e["slot"] not in before]
            src = s[0]["slot"] if s else None
        z = next((e for e in es if e["slot"] == tg), None)
        new = [(e["slot"], e["name"] or e["upd"], e["x"], e["y"], e["life"])
               for e in es if e["slot"] not in before and e["slot"] < 0x49]
        st = None
        if src is not None:
            sb = bytes(t.mem(P0 + src * SLOT, SLOT))
            st = (sb[0x0A], sb[0x70], sb[0x72], s32(sb, 0x40) >> 16, s32(sb, 0x44) >> 16)
        rows.append({"f": f, "hp": z and z["hp"], "list": z and z["list"], "timers": z and z["timers"],
                     "zx": z and z["x"], "zy": z and z["y"], "new": new, "src": src, "src_state": st,
                     "redwait": t.read(EW + 0x1307D, 8)})
        if f in (5, 30, 60):
            t.shot(os.path.join(lab.out, "r-%03d.png" % f))
    t.keys("none")
    res["rows"] = rows
    res["hits"] = [r["f"] for r in rows if r["hp"] is not None and r["hp"] < 999] if hold in ("1", "hp") else None
    return res


def main():
    soul = os.environ.get("SOUL", "spear")
    hold = os.environ.get("HOLD", "1")
    lab = L.Lab("rehit-%s-%s" % (soul, hold), None, variant="lab-spear")
    names = {fn_addr(k): v for k, v in NAMES.items()}
    try:
        lab.new_soma()
        out = run(lab, names, soul, hold)
    finally:
        lab.close()
    out.update(soul=soul, hold=hold)
    lab.save("rehit.json", out)
    print({k: out.get(k) for k in ("me", "left", "target", "hits")})
    for r in out.get("rows", []):
        print(r["f"], "hp", r["hp"], r["list"], r["timers"], "z", (r["zx"], r["zy"]), "src", r["src"], r["src_state"],
              "rw", r["redwait"], r["new"])


if __name__ == "__main__":
    main()
