#!/usr/bin/env python3
"""soma-souls spike (research only): one red soul as Aria runs it, for its port to the station
(docs/design/m8-soma-souls.md, round 3). The soma-combat lab's image (hero units, hero-probe): New as Soma, the soul
given and equipped in his player block, a hand-over to a castle room, a step away from the arrival's door, UP+B; per
frame the entities that were not there before (slot, update pointer, position relative to him in 16.16, velocity,
acceleration, state +0x0A, counter +0x0D, angle +0x2C, its hit box from Aria's table at 0x03001A58 + 8 x its +0x73),
his position and MP, Aria's OAM entries; at chosen frames the OAM entries' tiles and palette found in the ROM (addresses
only). Also the soul's record in Aria's red soul table (cost, how many at once, multiplier, +0xC, +0xE). Writes
build/soma-combat/red-<name>/red.json (positions, pointers and addresses only, no ROM bytes).

    python3 tools/spikes/soma-souls/red_soul.py NAME [--arrival 0x8001] [--frames 90] [--dir LEFT] [--gfx 6,12]
                                                     [--shots 4,10,20] [--mp 80] [--again N]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402

STRINGS, RED_SOULS = 0x08506B38, 0x080E1598
HITBOXES = 0x03001A58


def string(img, delta, sid):
    q = int.from_bytes(img[STRINGS + delta - 0x08000000 + 4 * sid:][:4], "little") - 0x08000000
    q += 2 if img[q] == 1 else 0
    out = ""
    while 0x20 <= img[q] < 0x7F and len(out) < 40:
        out += chr(img[q])
        q += 1
    return out


def dims(o):
    w = {0: [8, 16, 32, 64], 1: [16, 32, 32, 64], 2: [8, 8, 16, 32]}[o["shape"]][o["size"]]
    h = {0: [8, 16, 32, 64], 1: [8, 8, 16, 32], 2: [16, 32, 32, 64]}[o["shape"]][o["size"]]
    return w, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--arrival", type=lambda s: int(s, 0), default=0x8001)
    ap.add_argument("--frames", type=int, default=90)
    ap.add_argument("--dir", default="LEFT")
    ap.add_argument("--gfx", default="6,12")
    ap.add_argument("--shots", default="4,10,20")
    ap.add_argument("--mp", type=int, default=80)
    ap.add_argument("--again", type=int, default=0, help="UP+B again on this frame (0: never)")
    ap.add_argument("--walk", type=int, default=40, help="frames walked away from the arrival's door first")
    ap.add_argument("--idle", type=int, default=30, help="frames still before the press (lane O5: to sink in water)")
    ap.add_argument("--then", default="", help="more keys before the press, \"KEYS:frames,...\" (lane O5)")
    ap.add_argument("--kill", default="", help="update pointers (combined) of entities moved below the room each "
                    "frame (lane O5: the fish of 07-04, as tools/spikes/soma-mode/water.py KILL)")
    a = ap.parse_args()
    tag = "red-" + a.name.lower().replace(" ", "-")
    lab = L.Lab(tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    idx = names.index(a.name)
    rec = img[RED_SOULS + lab.delta - 0x08000000 + 16 * (idx + 1):][:16]
    out = {"name": a.name, "red_index": idx, "byte": idx + 1, "cost": int.from_bytes(rec[6:8], "little"),
           "max": rec[8], "mult": int.from_bytes(rec[0xA:0xC], "little"), "c": int.from_bytes(rec[0xC:0xE], "little"),
           "e": int.from_bytes(rec[0xE:0x10], "little"), "fn": "0x%08X" % int.from_bytes(rec[0:4], "little"),
           "track": []}
    gfx_frames = {int(x) for x in a.gfx.split(",") if x}
    shots = {int(x) for x in a.shots.split(",") if x}
    t = lab.t
    rom = None
    kill = [int(k, 16) for k in a.kill.split(",") if k]

    def run(n):
        if not kill:
            t.run(n)
            return
        for _ in range(n):
            t.run(1)
            for i in range(1, 64):
                if t.read(L.ENT + i * 0x84, 32) in kill:
                    t.write(L.ENT + i * 0x84 + 0x44, 32, 0x7F000000)
    try:
        lab.new_soma()
        lab.aria_goto(a.arrival)
        lab.equip(red=idx + 1)
        if a.mp > t.read(L.ARIA_PLAYER + 0x24, 16):     # (lane O4: maxMP, cvaos ewram.h 0x13280: Chronomage costs 96)
            t.write(L.ARIA_PLAYER + 0x24, 16, a.mp)
        t.write(L.A_MP, 16, a.mp)
        t.keys(a.dir)
        run(a.walk)
        t.keys("none")
        run(a.idle)
        for step in [s for s in a.then.split(",") if s]:     # (lane O5: "KEYS:frames,...", KEYS "none" for none)
            k, n = step.split(":")
            t.keys(k)
            run(int(n))
        t.keys("none")
        r0 = lab.aria_row()
        before = {e[0] for e in r0["ents"]}
        out["before"] = {"x": r0["x"], "y": r0["y"], "mp": r0["mp"], "slots": sorted(before)}
        oam0 = {(o["tile"], o["pal"]) for o in oam_entries(t.mem(0x07000000, 1024))}
        t.keys("UP+B")
        for f in range(a.frames):
            if f == 3:
                t.keys("none")
            if a.again and f == a.again:
                t.keys("UP+B")
            if a.again and f == a.again + 3:
                t.keys("none")
            run(1)
            r = lab.aria_row()
            new = [e for e in r["ents"] if e[0] not in before]
            row = {"f": f, "x": r["x"], "y": r["y"], "mp": r["mp"], "anim": r["anim"], "state": r["state"],
                   "full": []}
            for e in new:
                b = t.mem(L.ENT + e[0] * 0x84, 0x84)
                rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0  # noqa: E731
                hb = t.mem(HITBOXES + 8 * b[0x73], 8) if b[0x73] != 0xFF else b""
                m = t.mem(0x07000000 + 32 * (b[0x58] & 0x1F), 32)      # its OAM matrix (Aria: +0x58 bits 0-4)
                row["full"].append({"slot": e[0], "upd": e[1], "dx": round(rd(0x40) - r["x"], 3),
                                    "dy": round(rd(0x44) - r["y"], 3), "x": rd(0x40), "y": rd(0x44),
                                    "vx": rd(0x48), "vy": rd(0x4C), "ax": rd(0x50), "ay": rd(0x54),
                                    "st": b[0x0A], "b": b[0x0B], "d": b[0x0D], "ang": b[0x2C] | b[0x2D] << 8,
                                    "angv": int.from_bytes(b[0x2E:0x30], "little", signed=True),
                                    "e1e": b[0x1E] | b[0x1F] << 8, "e20": b[0x20] | b[0x21] << 8,
                                    "flip": b[0x58], "f59": b[0x59], "anim64": b[0x64], "fr65": b[0x65],
                                    "f72": b[0x72], "slot73": b[0x73],
                                    "mtx": [int.from_bytes(m[i:i + 2], "little", signed=True)
                                            for i in (6, 14, 22, 30)],
                                    "box": [int.from_bytes(hb[i:i + 1], "little", signed=(i < 2)) for i in range(4)]
                                    if hb else None, "boxraw": hb.hex()})
            oam = oam_entries(t.mem(0x07000000, 1024))
            row["oam"] = [o for o in oam if o["tile"] >= 0x100 and (o["tile"], o["pal"]) not in oam0]
            out["track"].append(row)
            if f in shots:
                t.shot(os.path.join(lab.out, "red-%03d.png" % f))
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
    finally:
        lab.close()
    lab.save("red.json", out)
    print("%s: red index %d (byte %d), routine %s, cost %d, at once %d, multiplier %d, +C %d, +E %d" % (
        a.name, idx, idx + 1, out["fn"], out["cost"], out["max"], out["mult"], out["c"], out["e"]))
    print("before: soma (%.2f, %.2f) mp %d slots %r" % (out["before"]["x"], out["before"]["y"], out["before"]["mp"],
                                                       out["before"]["slots"]))
    for f, g in sorted(out.get("gfx", {}).items()):
        for x in g:
            o = x["oam"]
            print("gfx f%d: tile 0x%03X pal %d %dx%d at (%d,%d) hflip %d prio %d -> tiles %r pal %s" % (
                f, o["tile"], o["pal"], x["w"], x["h"], o["x"], o["y"], o["hflip"], o["prio"], x["tiles"][:8],
                x["pal_at"]))
    for r in out["track"]:
        print(r["f"], "soma (%.2f, %.2f) mp %d anim %s st %d" % (r["x"], r["y"], r["mp"], r["anim"], r["state"]),
              [(e["slot"], e["upd"][-5:], "d(%.2f %.2f) v(%.3f %.3f) a(%.4f %.4f) st %d b %d d %d ang %04x/%d box %s"
                % (e["dx"], e["dy"], e["vx"], e["vy"], e["ax"], e["ay"], e["st"], e["b"], e["d"], e["ang"], e["angv"],
                   e["box"])) for e in r["full"]],
              [(hex(o["tile"]), o["pal"], o["shape"], o["size"], o["x"], o["y"], o["hflip"]) for o in r["oam"]][:8])


if __name__ == "__main__":
    main()
