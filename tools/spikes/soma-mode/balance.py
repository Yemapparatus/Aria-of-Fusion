#!/usr/bin/env python3
"""soma-mode spike (research only): the balance piece, measured in Aria (docs/design/m8-soma-mode.md 47 to 50).

MODE=stats  New as Soma; his derived figures (cvaos EwramData +0x131EE ATK, +0x131F0 DEF, +0x131F2 STR CON INT LCK,
            +0x131FC/+0x131FE the equipment's ATK and DEF, +0x13200 the stats with equipment) read; then a weapon,
            armour and accessory (WEAPON, ARMOR, ACC, numbers) and STR/CON/INT (BASE="s,c,i") put in his player block,
            a hand-over to 00-03 (ROOM) so that Aria loads the record again, and the figures read again.
MODE=hit    The same, then in 00-03 (zombies) a key script (SCRIPT "name:KEYS:frames,..."; "+" joins keys) with a
            soul equipped (RED=n red soul byte, BLUE=n blue soul byte); per frame every new damage number (cvaos
            sub_08042DE8 entities, value from its digits +0x18..+0x22, 12 blank; kind +0x0A 0 = damage), his position,
            MP, +0x131C2 (the soul's damage base) and the entities near him.

Writes build/soma-combat/balance-<TAG>/balance.json.

    MODE=stats WEAPON=1 ARMOR=2 ACC=0x1A python3 tools/spikes/soma-mode/balance.py
    MODE=hit BLUE=4 SCRIPT="on:R:2,wait:none:300" python3 tools/spikes/soma-mode/balance.py
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
EW = 0x02000000
PB = L.ARIA_PLAYER


def fn_addr(a):
    out = subprocess.check_output([sys.executable, os.path.join(L.TOOLS, "layout.py"), "aria", a], text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16) | 1


def oam_all(t):
    m = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(m[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x0300) != 0x0200:
            out.append((i, a0, a1, a2))
    return out


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def figures(t):
    r = {"atk": s16(t.read(EW + 0x131EE, 16)), "def": s16(t.read(EW + 0x131F0, 16)),
         "cur": [s16(t.read(EW + 0x131F2 + 2 * i, 16)) for i in range(4)],
         "eq_atk": s16(t.read(EW + 0x131FC, 16)), "eq_def": s16(t.read(EW + 0x131FE, 16)),
         "with_eq": [t.read(EW + 0x13200 + 2 * i, 16) for i in range(4)], "res": t.read(EW + 0x13208, 16),
         "base": [t.read(PB + 0x26 + 2 * i, 16) for i in range(4)], "level": t.read(PB + 0x1D, 8),
         "weapon": t.read(PB + 0x0C, 8), "armor": t.read(PB + 0x10, 8), "acc": t.read(PB + 0x11, 8),
         "soul_base": t.read(EW + 0x131C2, 16), "flags4": t.read(PB + 4, 32)}
    return r


def main():
    mode = os.environ.get("MODE", "stats")
    tag = os.environ.get("TAG", mode)
    num_fn = fn_addr("0x08042DE8")
    lab = L.Lab("balance-" + tag, None, variant="lab-spear")
    t = lab.t
    out = {"mode": mode, "env": {k: v for k, v in os.environ.items() if k in (
        "WEAPON", "ARMOR", "ACC", "BASE", "RED", "BLUE", "SCRIPT", "ROOM", "GOTO", "MENU", "EXP")}}
    try:
        lab.new_soma()
        t.run(30)
        out["fresh"] = figures(t)
        if "WEAPON" in os.environ:
            w = int(os.environ["WEAPON"], 0)
            t.write(PB + 0x58 + w, 8, 1)
            t.write(PB + 0x0C, 8, w)
        if "ARMOR" in os.environ:
            a = int(os.environ["ARMOR"], 0)
            t.write(PB + 0x93 + a, 8, 1)
            t.write(PB + 0x10, 8, a)
        if "ACC" in os.environ:
            a = int(os.environ["ACC"], 0)
            t.write(PB + 0xAC + a - 0x19, 8, 1)
            t.write(PB + 0x11, 8, a)
        if "BASE" in os.environ:
            for i, v in enumerate(os.environ["BASE"].split(",")):
                t.write(PB + 0x26 + 2 * i, 16, int(v, 0))
        if "RED" in os.environ:
            r = int(os.environ["RED"], 0)
            t.write(PB + 0xC0 + r - 1, 8, 1)
            t.write(PB + 0x0D, 8, r)
        if "BLUE" in os.environ:
            b = int(os.environ["BLUE"], 0)
            t.write(PB + 0xF8 + b // 2, 8, t.read(PB + 0xF8 + b // 2, 8) | (1 << (4 * (b & 1))))
            t.write(PB + 0x0E, 8, b)
        t.write(L.A_MP + 4, 16, 400)
        t.write(L.A_MP, 16, 400)
        t.run(3)
        out["poked"] = figures(t)
        if "MENU" in os.environ:        # Aria's pause menu opened and closed (its exit recomputes his figures)
            for k, n in (("START", 2), ("none", 90), ("START", 2), ("none", 90), ("B", 2), ("none", 60)):
                t.keys(k)
                t.run(n)
            t.shot(os.path.join(lab.out, "menu.png"))
            out["after_menu"] = figures(t)
        if "GOTO" in os.environ:        # a hand-over to a castle arrival: Aria loads his record again
            lab.aria_goto(int(os.environ["GOTO"], 0))
            out["after_goto"] = figures(t)
        sys.path.insert(0, L.TOOLS)
        from emu_checks.crossing_progress import aria_room_request
        room = os.environ.get("ROOM", "0,3,300,159").split(",")
        aria_room_request(t, *[int(v, 0) for v in room])
        t.run(30)
        for _ in range(300):
            t.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        t.run(40)
        out["after_room"] = figures(t)
        t.shot(os.path.join(lab.out, "room.png"))
        if mode == "levelup":           # his experience one short of level 2, swings at the zombies; the sign
            sign_fn = fn_addr("0x08045454")
            t.write(PB + 0x30, 32, int(os.environ.get("EXP", "83")))
            rows, f, seen = [], 0, None
            for i in range(900):
                t.keys("RIGHT+B" if i % 30 < 2 else "none")
                t.run(1)
                f += 1
                ents = [e for e in range(0, 0xD0) if int.from_bytes(bytes(t.mem(P0 + e * SLOT + 4, 4)), "little") == sign_fn]
                if ents and seen is None:
                    seen = f
                    t.keys("none")
                if seen is not None:
                    e = ents[0] if ents else None
                    b = bytes(t.mem(P0 + e * SLOT, SLOT)) if e is not None else b""
                    rows.append({"f": f - seen, "slot": e, "e": b.hex(), "lv": t.read(PB + 0x1D, 8),
                                 "x": int.from_bytes(b[0x40:0x44], "little", signed=True) / 65536.0 if b else None,
                                 "y": int.from_bytes(b[0x44:0x48], "little", signed=True) / 65536.0 if b else None,
                                 "n": b[0x0D] if b else None, "soma": lab.aria_row()["x"],
                                 "oam": [(k, a0, a1, a2) for k, a0, a1, a2 in oam_all(t)],
                                 "aff": [t.read(0x07000006 + 32 * m + 8 * j, 16) for m in range(4) for j in range(4)],
                                 "cam": [t.read(0x0200A098, 32) / 65536.0, t.read(0x0200A09C, 32) / 65536.0]})
                    if f - seen in (0, 1, 2, 4, 8, 16, 30, 50):
                        t.shot(os.path.join(lab.out, "lv-%02d.png" % (f - seen)))
                    if f - seen == 4:
                        out["pal"] = bytes(t.mem(0x05000200, 512)).hex()
                        out["vram"] = bytes(t.mem(0x06010000, 0x8000)).hex()
                    if not ents and f - seen > 4:
                        break
            out["seen"], out["rows"] = seen, rows
            out["end"] = figures(t)
        if mode == "hit":
            script = os.environ.get("SCRIPT", "swing:LEFT+B:2,wait:none:40")
            rows, nums, f = [], [], 0
            for name, k, n in (s.split(":") for s in script.split(",")):
                t.keys(k)
                for i in range(int(n)):
                    t.run(1)
                    f += 1
                    r = lab.aria_row()
                    for e in range(0x49, 0xD0):
                        b = bytes(t.mem(P0 + e * SLOT, 0x48))
                        if int.from_bytes(b[0:4], "little") == num_fn and b[0x0D] == 1:
                            d = [x for x in b[0x18:0x23] if x != 12]
                            nums.append({"f": f, "seq": name, "kind": b[0x0A],
                                         "val": int("".join(str(x) for x in d)) if d else None,
                                         "x": int.from_bytes(b[0x40:0x44], "little", signed=True) >> 16,
                                         "y": int.from_bytes(b[0x44:0x48], "little", signed=True) >> 16,
                                         "soma": [r["x"], r["y"]], "mp": r["mp"]})
                    rows.append({"f": f, "seq": name, "x": r["x"], "y": r["y"], "mp": r["mp"], "anim": r["anim"],
                                 "soul_base": t.read(EW + 0x131C2, 16)})
                    if i == 0 or i == int(n) // 2:
                        t.shot(os.path.join(lab.out, "s-%s-%03d.png" % (name, i)))
            t.keys("none")
            out["nums"], out["rows"] = nums, rows
            out["end"] = figures(t)
    finally:
        lab.close()
    lab.save("balance.json", out)
    for k in ("fresh", "poked", "after_menu", "after_goto", "after_room", "end"):
        if k in out:
            print(k, out[k])
    for n in out.get("nums", []):
        print("num", n)


if __name__ == "__main__":
    main()
