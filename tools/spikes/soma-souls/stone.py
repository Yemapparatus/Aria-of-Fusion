#!/usr/bin/env python3
"""soma-souls spike (research only): Catoblepas (blue) and Cockatrice (red), the station's Ice Missiles
(docs/design/00-lead-directives.md, 2026-11-19; docs/design/m8-soma-mode.md 61), as Aria runs them. Made from
red_soul.py and soma-mode/hold_soul.py: the soma-combat lab's image, New as Soma, the soul given and equipped in his
player block, a hand-over to a castle room, a step away from the arrival's door, then a key script; per frame his
place, velocity, state, animation, MP and player flags (+0x10), every entity that was not there before (update
pointer, place relative to him in 16.16, velocity, acceleration, state +0x0A, +0x0B, counter +0x0D, +0x24, +0x26,
angle +0x2C/+0x2E, +0x5C, its hit box from Aria's table at 0x03001A58 + 8 x its +0x73, its OAM matrix) and Aria's
new OAM entries with their affine and mode bits; at chosen frames each entry's tiles and palette found in the ROM
(addresses only). Writes build/soma-combat/stone-<name>/stone.json (positions, pointers and addresses only, no ROM
bytes kept).

    python3 tools/spikes/soma-souls/stone.py NAME [--keys "R:60,none:30"] [--gfx 2,10] [--mp 80] [--dir LEFT]

KEYS is "KEYS:frames,..."; "none" for no key, "+" joins keys (UP+B, R+A). Default: UP+B for a red soul, R held for a
blue one.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402

STRINGS, RED_SOULS, BLUE_SOULS = 0x08506B38, 0x080E1598, 0x080E192C
HITBOXES = 0x03001A58
A_BLUE, A_BLUE_INV = L.ARIA_PLAYER + 0x0E, L.ARIA_PLAYER + 0xF8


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
    ap.add_argument("--keys", default=None)
    ap.add_argument("--dir", default="LEFT")
    ap.add_argument("--gfx", default="2,10")
    ap.add_argument("--mp", type=int, default=80)
    ap.add_argument("--walk", type=int, default=40)
    ap.add_argument("--tag", default=None)
    a = ap.parse_args()
    tag = a.tag or "stone-" + a.name.lower().replace(" ", "-")
    lab = L.Lab(tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    reds = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    blues = [string(img, lab.delta, 0x11A + i) for i in range(25)]
    out = {"name": a.name, "track": []}
    if a.name in reds:
        idx = reds.index(a.name)
        rec = img[RED_SOULS + lab.delta - 0x08000000 + 16 * (idx + 1):][:16]
        out.update(kind="red", byte=idx + 1, record=list(rec))
        keys = a.keys or "UP+B:3,none:60"
    else:
        idx = blues.index(a.name)
        rec = img[BLUE_SOULS + lab.delta - 0x08000000 + 12 * idx:][:12]
        out.update(kind="blue", byte=idx, record=list(rec))
        keys = a.keys or "R:60,none:40"
    # Catoblepas's cloud speeds (SkillCatoblepasUse: 0x080E1A64[+0x26] + 0x8000, three of them), read
    out["vy_table"] = [int.from_bytes(img[0x080E1A64 + lab.delta - 0x08000000 + 4 * i:][:4], "little", signed=True)
                       / 65536.0 for i in range(3)]
    steps = [(k, int(n)) for k, n in (s.split(":") for s in keys.split(","))]
    gfx_frames = {int(x) for x in a.gfx.split(",") if x}
    t = lab.t
    rom = None
    try:
        lab.new_soma()
        lab.aria_goto(a.arrival)
        if out["kind"] == "red":
            lab.equip(red=idx + 1)
        else:
            t.write(A_BLUE_INV + idx // 2, 8, t.read(A_BLUE_INV + idx // 2, 8) | (1 << (4 * (idx & 1))))
            t.write(A_BLUE, 8, idx)
            t.run(3)
        t.write(L.A_MP, 16, a.mp)
        t.keys(a.dir)
        t.run(a.walk)
        t.keys("none")
        t.run(30)
        r0 = lab.aria_row()
        before = {e[0] for e in r0["ents"]}
        out["before"] = {"x": r0["x"], "y": r0["y"], "mp": r0["mp"], "slots": sorted(before),
                         "cam": [t.read(0x0200A098, 32) >> 16, t.read(0x0200A09C, 32) >> 16]}
        oam0 = {(o["tile"], o["pal"]) for o in oam_entries(t.mem(0x07000000, 1024))}
        f = 0
        for k, n in steps:
            t.keys(k)
            for _ in range(n):
                t.run(1)
                r = lab.aria_row()
                e0 = bytes.fromhex(r["e"])
                new = [e for e in r["ents"] if e[0] not in before]
                row = {"f": f, "keys": k, "x": r["x"], "y": r["y"], "vx": r["vx"], "vy": r["vy"], "mp": r["mp"],
                       "anim": r["anim"], "state": r["state"], "b": e0[0x0B],
                       "flags": int.from_bytes(e0[0x10:0x14], "little"),
                       "pflags": t.read(0x020131B8, 32),
                       "cam": [t.read(0x0200A098, 32) >> 16, t.read(0x0200A09C, 32) >> 16], "full": []}
                for e in new:
                    b = t.mem(L.ENT + e[0] * 0x84, 0x84)
                    rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0  # noqa: E731
                    hb = t.mem(HITBOXES + 8 * b[0x73], 8) if b[0x73] != 0xFF else b""
                    m = t.mem(0x07000000 + 32 * (b[0x58] & 0x1F), 32)
                    row["full"].append({"slot": e[0], "upd": e[1], "dx": round(rd(0x40) - r["x"], 4),
                                        "dy": round(rd(0x44) - r["y"], 4), "x": rd(0x40), "y": rd(0x44),
                                        "vx": rd(0x48), "vy": rd(0x4C), "ax": rd(0x50), "ay": rd(0x54),
                                        "st": b[0x0A], "b": b[0x0B], "d": b[0x0D], "e24": rd(0x24),
                                        "e26": int.from_bytes(b[0x26:0x28], "little", signed=True),
                                        "ang": b[0x2C] | b[0x2D] << 8,
                                        "angv": int.from_bytes(b[0x2E:0x30], "little", signed=True),
                                        "flip": b[0x58], "f59": b[0x59], "f5c": b[0x5C], "anim64": b[0x64],
                                        "fr65": b[0x65], "f72": b[0x72], "slot73": b[0x73],
                                        "mtx": [int.from_bytes(m[i:i + 2], "little", signed=True)
                                                for i in (6, 14, 22, 30)],
                                        "boxraw": hb.hex()})
                oam = oam_entries(t.mem(0x07000000, 1024))
                row["oam"] = []
                for o in oam:
                    if o["tile"] < 0x100 or (o["tile"], o["pal"]) in oam0:
                        continue
                    o = dict(o)
                    o["affine"] = (o["a0"] >> 8) & 1
                    o["dbl"] = (o["a0"] >> 9) & 1 if o["affine"] else 0
                    o["mode"] = (o["a0"] >> 10) & 3
                    o["mtx_i"] = (o["a1"] >> 9) & 0x1F if o["affine"] else None
                    o["vflip"] = (o["a1"] >> 13) & 1 if not o["affine"] else 0
                    o["w"], o["h"] = dims(o)
                    row["oam"].append(o)
                row["mtx"] = {i: [int.from_bytes(t.mem(0x07000000 + 32 * i + j, 2), "little", signed=True)
                                  for j in (6, 14, 22, 30)]
                              for i in sorted({o["mtx_i"] for o in row["oam"] if o["affine"]})}
                row["bld"] = [t.read(0x04000050, 16), t.read(0x04000052, 16)]
                out["track"].append(row)
                if f in gfx_frames and row["oam"]:
                    rom = rom or open(L.C.rom("aria"), "rb").read()
                    found = []
                    seen = set()
                    for o in row["oam"]:
                        if (o["tile"], o["w"], o["h"]) in seen:
                            continue
                        seen.add((o["tile"], o["w"], o["h"]))
                        tl = []
                        for r_ in range(o["h"] // 8):
                            for c_ in range(o["w"] // 8):
                                d = t.mem(0x06010000 + (o["tile"] + 32 * r_ + c_) * 32, 32)
                                q = rom.find(d) if any(d) else -1
                                tl.append("0x%08X" % (0x08000000 + q) if q >= 0 else (None if any(d) else "blank"))
                        pb = t.mem(0x05000200 + 32 * o["pal"], 32)
                        q = rom.find(pb)
                        found.append({"tile": o["tile"], "w": o["w"], "h": o["h"], "tiles": tl,
                                      "pal_at": "0x%08X" % (0x08000000 + q) if q >= 0 else None})
                    out.setdefault("gfx", {})[f] = found
                if f in (2, 10, 30):
                    t.shot(os.path.join(lab.out, "stone-%03d.png" % f))
                f += 1
    finally:
        lab.close()
    lab.save("stone.json", out)
    print("%s (%s byte %d): record %r; vy table %r" % (a.name, out["kind"], out["byte"], out["record"],
                                                         out["vy_table"]))
    print("before: (%.2f, %.2f) mp %d cam %r slots %r" % (out["before"]["x"], out["before"]["y"], out["before"]["mp"],
                                                         out["before"]["cam"], out["before"]["slots"]))
    for f, g in sorted(out.get("gfx", {}).items()):
        for x in g:
            print("gfx f%d: tile 0x%03X %dx%d tiles %r pal %s" % (f, x["tile"], x["w"], x["h"], x["tiles"],
                                                                   x["pal_at"]))
    for r in out["track"]:
        print(r["f"], r["keys"], "(%.3f, %.3f) v(%.3f %.3f) mp %d an %s st %d/%d fl %08x" % (
            r["x"], r["y"], r["vx"], r["vy"], r["mp"], r["anim"], r["state"], r["b"], r["flags"]),
            [(e["slot"], e["upd"][-5:], "d(%.3f %.3f) v(%.4f %.4f) a(%.4f %.4f) st %d d %d e24 %.3f e26 %d ang %04x "
              "5c %d box %s" % (e["dx"], e["dy"], e["vx"], e["vy"], e["ax"], e["ay"], e["st"], e["d"], e["e24"],
                                e["e26"], e["ang"], e["f5c"], e["boxraw"][:8])) for e in r["full"]],
            [(hex(o["tile"]), o["w"], o["h"], o["x"], o["y"], o["hflip"], o["vflip"], o["affine"], o["dbl"],
              o["mode"], o["mtx_i"]) for o in r["oam"]][:14], r["mtx"], r["bld"])


if __name__ == "__main__":
    main()
