#!/usr/bin/env python3
"""samus-freeze spike 3: her freeze on one of Aria's enemies, frame by frame (docs/design/m7-samus-freeze.md).

    python3 tools/spikes/samus-freeze/castle_freeze.py [sector-room] [--base vanilla|mars-demo] [--define NAME]

A cold-boot image into the castle with Samus (hero units in). In the room (default 00-06) the first live enemy
that has a box is shot with her beam (Ice Beam only) from 60 px, level with its box, until it freezes; then every
frame for 520: whether its update is the stub, its position, its palette field, the drawn rows; a contact test; a
drop onto it. Output: build/samus-freeze/castle/*.json and screenshots.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-castle"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-freeze", "castle")
TABLE = 0x03001A58
FZ = 0x0203DC90


def s8(v):
    return v - 0x100 if v & 0x80 else v


def box(t, ent):
    b = t.mem(TABLE + 8 * t.read(ent + 0x73, 8) + 4, 4)
    if b[2] <= 1 or b[3] <= 1:
        return None
    ex = L.sx(t.read(ent + 0x42, 16)) + t.read(L.CAM_X, 16)
    ey = L.sx(t.read(ent + 0x46, 16)) + t.read(L.CAM_Y, 16)
    f = t.read(ent + 0x58, 8)
    x0 = ex - s8(b[0]) - b[2] + 1 if f & 0x40 else ex + s8(b[0])
    y0 = ey - s8(b[1]) - b[3] + 1 if f & 0x80 else ey + s8(b[1])
    return [x0, y0, x0 + b[2] - 1, y0 + b[3] - 1]


def fz(t):
    d = t.mem(FZ, 0x30)
    u16 = lambda o: d[o] | d[o + 1] << 8
    return {"live": d[1], "made": u16(2), "thawed": u16(4), "killed": u16(6), "refused": u16(8), "stood": u16(0x0A),
            "plfirst": d[0x0C], "pln": d[0x0D], "bursts": d[0x0E], "saved": d[0x0F], "full": d[0x2E], "away": d[0x2F],
            "recs": [(d[0x10 + 6 * i + 4], d[0x10 + 6 * i + 5]) for i in range(5)]}


def hold_her(t, x, feet, face):
    t.write(L.SD + 0x16, 16, (x + 64) * 4)
    t.write(L.SD + 0x18, 16, feet * 4)
    t.write(L.SD + 0x1A, 16, 0)
    t.write(L.SD + 0x1C, 16, 0)
    t.write(L.SD + 0x12, 16, face)
    t.write(L.EQ, 16, 900)


def freeze_it(t, ent, stub, hx, face, keys="B", hp=200, maxf=160):
    b = box(t, ent)
    mid = (b[1] + b[3]) // 2
    for f in range(maxf):
        hold_her(t, hx, mid + 21, face)
        if hp is not None:
            t.write(ent + 0x34, 16, hp)
        t.cmd(("keys " + keys) if f % 8 == 0 else ("keys R" if "R" in keys else "keys none"))
        t.run(1)
        if t.read(ent, 32) == stub:
            t.cmd("keys none")
            return f
    t.cmd("keys none")
    return None


def phases(s, t, ent, slot, stub, hx, face):
    out = {}
    t.run(60)
    # contact, unfrozen: her in its box for 40 frames
    def contact(n=40):
        b = box(t, ent)
        e0, falls = t.read(L.EQ, 16), 0
        for f in range(n):
            hold_her(t, (b[0] + b[2]) // 2, b[3], face)
            t.write(L.EQ, 16, 900) if f == 0 else None
            t.run(1)
            e = t.read(L.EQ, 16)
            falls += e < e0
            e0 = e
            b = box(t, ent) or b
        return falls
    out["contact unfrozen: frames her energy fell"] = contact()
    t.run(80)
    out["refreeze after"] = freeze_it(t, ent, stub, hx, face)
    t.run(10)
    out["contact frozen: frames her energy fell"] = contact()
    out["still frozen"] = t.read(ent, 32) == stub
    # a drop onto it from 40 px above its top, at its middle
    b = box(t, ent)
    cx = (b[0] + b[2]) // 2
    for _ in range(4):
        t.write(L.SD + 0x16, 16, (cx + 64) * 4)
        t.write(L.SD + 0x18, 16, (b[1] - 12) * 4)
        t.write(L.SD + 0x1A, 16, 0)
        t.write(L.SD + 0x1C, 16, 0)
        t.run(1)
    ys = []
    dbg = []
    for f in range(50):
        t.run(1)
        ys.append(t.read(L.SD + 0x18, 16) / 4.0)
        pl = t.mem(0x0203F640, 0x22)
        dbg.append({"y": t.read(L.SD + 0x18, 16) / 4.0, "vy": L.sx(t.read(L.SD + 0x1C, 16)),
                    "st": t.read(L.SD + 0x20, 8), "pose": t.read(L.SD + 1, 8),
                    "prevy": t.read(L.SB + 0x1344, 16) / 4.0, "x": t.read(L.SD + 0x16, 16) / 4.0 - 64,
                    "n": pl[0x20], "plats": [L.sx(pl[i] | pl[i + 1] << 8) for i in range(0, 8 * pl[0x20], 2)],
                    "stub": t.read(ent, 32) == stub})
    out["drop: trace"] = dbg
    out["drop: box"] = b
    out["drop: her feet"] = ys[-10:]
    out["drop: standing status"] = t.read(L.SD + 0x20, 8)
    out["drop: pose"] = t.read(L.SD + 1, 8)
    s.shot("standing")
    # walk off
    t.write(L.SD + 0x16, 16, (hx + 64) * 4)
    t.run(20)
    # thaw it for the save test: wait until not stub
    for f in range(600):
        if t.read(ent, 32) != stub:
            break
        t.run(1)
    out["thawed for the save test"] = t.read(ent, 32) != stub
    t.run(20)
    # the ice missile's save: HP 1, unfrozen, a missile
    t.write(L.EQ + 4, 16, 50)
    hp_before = None
    got = None
    b = box(t, ent)
    mid = (b[1] + b[3]) // 2
    for f in range(160):
        hold_her(t, hx, mid + 21, face)
        if t.read(ent, 32) != stub:
            t.write(ent + 0x34, 16, 1)
        t.cmd("keys R+B" if f % 10 == 0 else "keys R")
        t.run(1)
        if t.read(ent, 32) == stub:
            got = f
            break
    t.cmd("keys none")
    out["ice missile on 1 HP: frozen after"] = got
    out["ice missile on 1 HP: HP"] = L.sx(t.read(ent + 0x34, 16))
    out["fz after save"] = fz(t)
    # kill while frozen: HP 1, beam
    t.run(12)
    killed = None
    for f in range(120):
        hold_her(t, hx, mid + 21, face)
        t.cmd("keys B" if f % 8 == 0 else "keys none")
        t.run(1)
        if t.read(ent, 32) != stub:
            killed = f
            break
    t.cmd("keys none")
    out["beam on the frozen 1 HP one: update back after"] = killed
    out["its HP then"] = L.sx(t.read(ent + 0x34, 16))
    t.run(60)
    out["60 frames later: update, HP"] = ["0x%08X" % t.read(ent, 32), L.sx(t.read(ent + 0x34, 16))]
    out["fz end"] = fz(t)
    return out


def main():
    args = [a for a in sys.argv[1:]]
    base = "mars-demo"
    defines = None
    rooms = []
    while args:
        a = args.pop(0)
        if a == "--base":
            base = args.pop(0)
        elif a == "--define":
            defines = dict(defines or {}, **{args.pop(0): 1})
        else:
            rooms.append(tuple(int(v) for v in a.split("-")))
    sec, rm = rooms[0] if rooms else (0, 6)
    os.makedirs(OUT, exist_ok=True)
    img, info = L.build("freeze-castle-" + base + ("-" + "-".join(sorted(defines)) if defines else ""), "samus",
                        base=base, defines=defines)
    from emu_checks.samus_in_aria import unit_symbol
    stub = unit_symbol(info, "samus", "sm_frozen_update")
    s = L.Sess(img, OUT, "c", timeout=120)
    res = {"base": base, "defines": defines, "stub": "0x%08X" % stub}
    try:
        if not L.wait_play(s.t, True):
            raise SystemExit("never reached play")
        t = s.t
        if not L.goto(s, True, sec, rm, 120, 120):
            raise SystemExit("room not reached")
        t.write(0x0201327A, 16, 900)
        L.give_kit(t)
        t.write(L.EQ + 0x0A, 8, 0x10)                   # the Ice Beam alone
        t.write(L.EQ + 0x0B, 8, 0x3F)                   # every missile, bombs, power bombs (the demo's kit)
        t.run(40)
        cand = [e for e in L.entities(t, alive_only=True) if box(t, L.P0 + e["slot"] * 0x84)
                and t.read(L.P0 + e["slot"] * 0x84 + 0x73, 8)]
        res["live"] = cand
        if not cand:
            raise SystemExit("no enemy with a box")
        slot = cand[0]["slot"]
        ent = L.P0 + slot * 0x84
        res["slot"] = slot
        b = box(t, ent)
        res["box before"] = b
        mid = (b[1] + b[3]) // 2
        left = b[0] > 110
        hx, face = (b[0] - 60, 0x10) if left else (b[2] + 60, 0x20)
        frozen_at = None
        for f in range(240):
            hold_her(t, hx, mid + 21, face)
            t.write(ent + 0x34, 16, 200)              # it must survive the hit to freeze
            t.cmd("keys B" if f % 8 == 0 else "keys none")
            t.run(1)
            for o in L.entities(t, alive_only=True):
                if o["slot"] != slot and t.read(L.P0 + o["slot"] * 0x84, 32) == stub:
                    t.write(L.P0 + o["slot"] * 0x84 + 0x34, 16, 0)   # not the one asked for: out of the way
            if t.read(ent, 32) == stub:
                frozen_at = f
                break
        t.cmd("keys none")
        res["frozen after frames of fire"] = frozen_at
        res["fz at freeze"] = fz(t)
        if frozen_at is None:
            raise SystemExit("never froze: %r" % fz(t))
        # her out of the way, high above, held
        trace = []
        for f in range(520):
            hold_her(t, hx, b[3] + 1, face)
            t.run(1)
            d = t.mem(ent, 0x84)
            trace.append({"f": f, "stub": int.from_bytes(d[0:4], "little") == stub,
                          "x": L.sx(d[0x42] | d[0x43] << 8) + t.read(L.CAM_X, 16),
                          "y": L.sx(d[0x46] | d[0x47] << 8) + t.read(L.CAM_Y, 16),
                          "row": (d[0x5A] >> 3) & 15, "f2D": d[0x2D], "timer": fz(t)["recs"]})
            if f == 30:
                res["palette row 14"] = list(t.mem(0x05000200 + 14 * 32, 32))
                res["rows drawn while frozen"] = sorted({o["pal"] for o in L.oam(t)})
                s.shot("frozen")
            if f == 505:
                s.shot("thawed")
        res["trace"] = trace
        res["fz after"] = fz(t)
        res["phases"] = phases(s, t, ent, slot, stub, hx, face)
    finally:
        s.close()
    L.dump(os.path.join(OUT, "%02d-%02d-%s.json" % (sec, rm, base)), res)
    tr = res.get("trace", [])
    st = [r["f"] for r in tr if r["stub"]]
    print("slot", res.get("slot"), "frozen after", res.get("frozen after frames of fire"), "frames of fire")
    print("frozen frames", len(st), "first", st[:1], "last", st[-1:] if st else None)
    print("positions while frozen", sorted({(r["x"], r["y"]) for r in tr if r["stub"]}))
    print("positions after", sorted({(r["x"], r["y"]) for r in tr if not r["stub"]})[:10])
    rows = [(r["f"], r["row"]) for r in tr]
    ch = [rows[0]] + [rows[i] for i in range(1, len(rows)) if rows[i][1] != rows[i - 1][1]]
    print("row changes", ch[:60])
    print("fz", res.get("fz after"))
    print("rows drawn", res.get("rows drawn while frozen"), "pal14", res.get("palette row 14"))
    print(json.dumps(res.get("phases"), indent=1))


if __name__ == "__main__":
    main()
