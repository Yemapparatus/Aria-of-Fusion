#!/usr/bin/env python3
"""soma-souls spike (research only, lane O2 of round 4): one blue soul as Aria runs it, for its port to the station
(docs/design/m8-soma-souls.md 9). The soma-combat lab's image: New as Soma, the blue soul owned and equipped in his
player block (+0x0E, its inventory nibble), a hand-over to a castle room, a walk away from the door, then a key plan
(R for the soul, then what follows); per frame his place, MP, animation, state, and every entity that was not there
before (slot, update pointer, place relative to him, velocity, state, flip +0x58, +0x59, animation +0x64 / frame
+0x65, +0x72, its hit box from Aria's table at 0x03001A58 + 8 x +0x73), the hit-box globals 0x020131C2 / 0x020131C4,
and Aria's OAM entries not seen before the plan. At chosen frames the OAM entries' tiles and palette are found in the
ROM (addresses only). Writes build/soma-combat/blue-<name>/blue.json (positions and addresses only, no ROM bytes).

    python3 tools/spikes/soma-souls/blue_soul.py INDEX [--plan "R:3,none:20,B:3,none:40"] [--arrival 0x8002]
                                                       [--dir LEFT] [--walk 40] [--mp 80] [--gfx 10,30] [--tag T]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402

HITBOXES = 0x03001A58
A_BLUE, A_BLUE_INV = L.ARIA_PLAYER + 0x0E, L.ARIA_PLAYER + 0xF8     # equippedBlueSoul; blueSoulInventory (nibbles, byte b at b - 1)


def dims(o):
    w = {0: [8, 16, 32, 64], 1: [16, 32, 32, 64], 2: [8, 8, 16, 32]}[o["shape"]][o["size"]]
    h = {0: [8, 16, 32, 64], 1: [8, 8, 16, 32], 2: [16, 32, 32, 64]}[o["shape"]][o["size"]]
    return w, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("index", type=int)
    ap.add_argument("--plan", default="R:3,none:30,B:3,none:50")
    ap.add_argument("--arrival", type=lambda s: int(s, 0), default=0x8002)
    ap.add_argument("--dir", default="LEFT")
    ap.add_argument("--walk", type=int, default=40)
    ap.add_argument("--mp", type=int, default=80)
    ap.add_argument("--gfx", default="")
    ap.add_argument("--shots", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--inv", type=lambda s: int(s, 0), default=None, help="the blue inventory's offset, if not +0xF8")
    ap.add_argument("--red", type=int, default=None, help="a red soul's equipped byte, owned and equipped too")
    ap.add_argument("--allo", default="", help="frames to keep every OAM entry (with its index) at")
    ap.add_argument("--settle", type=int, default=30, help="(lane O2d) frames still after the walk")
    ap.add_argument("--late", action="store_true", help="(lane O2d) the soul and MP written again after the walk")
    ap.add_argument("--mem", default="", help="(lane O2d) ADDR:LEN,... of memory to keep each frame (hex)")
    ap.add_argument("--hp", type=int, default=None, help="(round 6) his HP written before the plan (Alura Une)")
    a = ap.parse_args()
    lab = L.Lab("blue-%d%s" % (a.index, a.tag), None, variant="lab-spear")
    t = lab.t
    inv = L.ARIA_PLAYER + a.inv if a.inv is not None else A_BLUE_INV
    out = {"index": a.index, "plan": a.plan, "track": []}
    gfx_frames = {int(x) for x in a.gfx.split(",") if x}
    allo = {int(x) for x in a.allo.split(",") if x}
    shots = {int(x) for x in a.shots.split(",") if x}
    rom = None
    try:
        lab.new_soma()
        lab.aria_goto(a.arrival)
        i = a.index
        t.write(inv + (i - 1) // 2, 8, t.read(inv + (i - 1) // 2, 8) | (1 << (4 * ((i - 1) & 1))))
        t.write(A_BLUE, 8, i)
        if a.red is not None:
            lab.equip(red=a.red)
        t.write(L.A_MP, 16, a.mp)
        t.keys(a.dir)
        t.run(a.walk)
        t.keys("none")
        t.run(a.settle)
        if a.late:
            t.write(inv + (i - 1) // 2, 8, t.read(inv + (i - 1) // 2, 8) | (1 << (4 * ((i - 1) & 1))))
            t.write(A_BLUE, 8, i)
            t.write(L.A_MP, 16, a.mp)
            t.run(2)
        if a.hp is not None:
            t.write(L.A_HP, 16, a.hp)
            t.run(1)
        r0 = lab.aria_row()
        before = {e[0] for e in r0["ents"]}
        out["before"] = {"x": r0["x"], "y": r0["y"], "mp": r0["mp"], "slots": sorted(before)}
        oam0 = {(o["tile"], o["pal"]) for o in oam_entries(t.mem(0x07000000, 1024))}
        f = 0
        for step in a.plan.split(","):
            k, n = step.split(":")
            t.keys(k if k != "none" else None)
            for _ in range(int(n)):
                t.run(1)
                r = lab.aria_row()
                new = [e for e in r["ents"] if e[0] not in before]
                row = {"f": f, "keys": k, "x": r["x"], "y": r["y"], "mp": r["mp"], "anim": r["anim"],
                       "state": r["state"], "flip": r["flip"], "c2": t.read(0x020131C2, 16),
                       "c4": t.read(0x020131C4, 16), "full": []}
                for e in new:
                    b = t.mem(L.ENT + e[0] * 0x84, 0x84)
                    rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0  # noqa: E731
                    hb = t.mem(HITBOXES + 8 * b[0x73], 8) if b[0x73] != 0xFF else b""
                    row["full"].append({"slot": e[0], "upd": e[1], "dx": round(rd(0x40) - r["x"], 3),
                                        "dy": round(rd(0x44) - r["y"], 3), "vx": rd(0x48), "vy": rd(0x4C),
                                        "st": b[0x0A], "d": b[0x0D], "flip": b[0x58], "f59": b[0x59],
                                        "f5c": b[0x5C], "anim64": b[0x64], "fr65": b[0x65], "f6c": b[0x6C],
                                        "f72": b[0x72], "slot73": b[0x73], "e20": b[0x20] | b[0x21] << 8,
                                        "e28": int.from_bytes(b[0x28:0x2C], "little", signed=True),
                                        "e2c": int.from_bytes(b[0x2C:0x30], "little", signed=True),
                                        # (lane O2d) the familiars' and sickles' fields: speed +0x1C, target +0x30,
                                        # heading or offset +0x34, the parent +0x14
                                        "e1c": int.from_bytes(b[0x1C:0x20], "little", signed=True),
                                        "e30": int.from_bytes(b[0x30:0x34], "little"),
                                        "e34": int.from_bytes(b[0x34:0x38], "little", signed=True),
                                        "e14": int.from_bytes(b[0x14:0x18], "little"),
                                        "x16": int.from_bytes(b[0x40:0x44], "little", signed=True),
                                        "y16": int.from_bytes(b[0x44:0x48], "little", signed=True),
                                        "box": [int.from_bytes(hb[j:j + 1], "little", signed=(j < 2))
                                                for j in range(4)] if hb else None, "boxraw": hb.hex()})
                raw = t.mem(0x07000000, 1024)
                oam = oam_entries(raw)
                row["oam"] = [o for o in oam if o["tile"] >= 0x100 and (o["tile"], o["pal"]) not in oam0]
                row["mtx0"] = [int.from_bytes(raw[i:i + 2], "little", signed=True) for i in (6, 14, 22, 30)]
                # (round 5, lane O2c) every matrix the new entries name (rotating companions: Creaking Skull's neck)
                row["mtx"] = {m: [int.from_bytes(raw[(m * 4 + j) * 8 + 6:(m * 4 + j) * 8 + 8], "little", signed=True)
                                  for j in range(4)]
                              for m in sorted({(o["a1"] >> 9) & 31 for o in row["oam"] if o["a0"] & 0x100})}
                for m in [x for x in a.mem.split(",") if x]:
                    ad, ln = m.split(":")
                    row.setdefault("mem", {})[ad] = t.mem(int(ad, 16), int(ln, 16)).hex()
                if f in allo:
                    row["allo"] = oam
                out["track"].append(row)
                if f in shots:
                    t.shot(os.path.join(lab.out, "blue-%03d.png" % f))
                if f in gfx_frames and row["oam"]:
                    rom = rom or open(L.C.rom("aria"), "rb").read()
                    found = []
                    for o in row["oam"]:
                        w, h = dims(o)
                        tl = []
                        for r_ in range(h // 8):
                            for c_ in range(w // 8):
                                d = t.mem(0x06010000 + (o["tile"] + 32 * r_ + c_) * 32, 32)
                                q = rom.find(d) if any(d) else -1
                                tl.append("0x%08X" % (0x08000000 + q) if q >= 0 else (None if any(d) else "blank"))
                        pb = t.mem(0x05000200 + 32 * o["pal"], 32)
                        q = rom.find(pb)
                        found.append({"oam": o, "w": w, "h": h, "tiles": tl,
                                      "pal_at": "0x%08X" % (0x08000000 + q) if q >= 0 else None})
                    out.setdefault("gfx", {})[f] = found
                f += 1
        t.keys("none")
    finally:
        lab.close()
    lab.save("blue.json", out)
    print("before: soma (%.2f, %.2f) mp %d slots %r" % (out["before"]["x"], out["before"]["y"], out["before"]["mp"],
                                                       out["before"]["slots"]))
    for r in out["track"]:
        print(r["f"], r["keys"], "soma (%.2f, %.2f) mp %d anim %s st %d fl %02x c2 %d c4 %d" % (
            r["x"], r["y"], r["mp"], r["anim"], r["state"], r["flip"], r["c2"], r["c4"]),
              [(e["slot"], e["upd"][-5:], "d(%.2f %.2f) st %d d %d fl %02x/%02x an %d/%d 6c %02x 72 %02x box %s" % (
                  e["dx"], e["dy"], e["st"], e["d"], e["flip"], e["f59"], e["anim64"], e["fr65"], e["f6c"], e["f72"],
                  e["box"])) for e in r["full"]],
              [(hex(o["tile"]), o["pal"], o["shape"], o["size"], o["x"], o["y"], o["hflip"]) for o in r["oam"]][:6])


if __name__ == "__main__":
    main()
