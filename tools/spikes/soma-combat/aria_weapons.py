#!/usr/bin/env python3
"""Soma-combat spike, part 2: Aria's weapons as data.

Static part (no emulator): reads the weapon table (59 x 28 B at 0x08505D3C, layout per DSVEdit and the lead's Aria
knowledge base) and the weapon names (string table 0x08506B38, entry 123+i) from the user's Aria ROM and prints
class, ATK, attribute bits and the animation/timing bytes.

Emulator part (--swing): loads the control savestate made by the soma-in-fusion study
(build/soma-in-fusion/aria-control.state), equips one weapon by writing the equipped-weapon byte (0x02013268), presses
B once and samples, every frame for 72 frames: the player state, the weapon entity slots 0x02-0x10 (update pointer,
position, hitbox index +0x73) and the IWRAM box table at 0x03001A58 (8 B per index: hitbox x,y,w,h then hurtbox,
signed, as read by the soma-in-fusion study). Reports start-up (frames until a weapon hitbox exists), active frames,
total until the player can act again, and the union of the hitbox relative to Soma.

Needs DIAMONDSOUL_DIR (for the prebuilt runner; read-only use). One runner session, under 20 s.
Usage: python3 -I tools/spikes/soma-combat/aria_weapons.py [--swing id,id,...]
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "soma-combat")
AOS = os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "Castlevania - Aria of Sorrow (USA).gba")
BASE = 0x08000000
WEAPONS, NAMES = 0x08505D3C, 0x08506B38
CLASS = {0: "sword (one-hand slash)", 1: "heavy (greatsword/katana/axe/hammer)", 2: "thrust (rapier/spear)",
         3: "fist", 4: "gun", 5: "whip (Valmanway)"}
PLAYER = 0x020004E4
SLOT0 = 0x020004E4
BOXES = 0x03001A58


def table(rom):
    u32 = lambda a: struct.unpack_from("<I", rom, a - BASE)[0]
    out = []
    for i in range(59):
        p = u32(NAMES + 4 * (123 + i)) - BASE
        name = bytes(rom[p + 2:p + 40]).split(bytes([6, 10]))[0].decode("latin1")
        e = WEAPONS + 28 * i - BASE
        out.append({"id": i, "name": name, "class": rom[e + 8], "atk": rom[e + 10],
                    "attr": struct.unpack_from("<H", rom, e + 16)[0],
                    "gfx": rom[e + 0x12], "anim": rom[e + 0x14], "b15": rom[e + 0x15], "b16": rom[e + 0x16],
                    "b17": rom[e + 0x17]})
    return out


def swing(ids):
    sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "soma-in-fusion"))
    from emu import Emu  # noqa: E402  (the soma-in-fusion study's runner driver)
    os.chdir(ROOT)   # the runner's command line splits on spaces, so pass a relative path
    state = "build/soma-in-fusion/aria-control.state"
    e = Emu(AOS)
    res = {}
    try:
        for wid in ids:
            e.cmd("loadstate " + state)
            e.wr(0x02013268, 8, wid)
            e.wr(0x020132B4 + wid, 8, 1)
            for _ in range(3):
                e.cmd("step none 1")
            frames = []
            for f in range(72):
                keys = "B" if f < 2 else "none"
                r = e.cmd("step %s 1 0x%X %d 0x%X %d 0x%X 2048" % (keys, SLOT0, 0x84, SLOT0 + 2 * 0x84, 15 * 0x84, BOXES))
                reg = [bytes.fromhex(x["hex"] if isinstance(x, dict) else x) for x in r["regions"]]
                pl, slots, boxes = reg
                px, py = struct.unpack_from("<hh", pl, 0x42)[0], struct.unpack_from("<h", pl, 0x46)[0]
                flip = pl[0x58] & 0x40
                ent = []
                for s in range(15):
                    b = slots[s * 0x84:(s + 1) * 0x84]
                    upd = struct.unpack_from("<I", b, 0)[0]
                    if not upd:
                        continue
                    ex, ey = struct.unpack_from("<h", b, 0x42)[0], struct.unpack_from("<h", b, 0x46)[0]
                    hb = b[0x73]
                    box = list(struct.unpack_from("<bbbb", boxes, 8 * hb)) if 8 * hb + 8 <= len(boxes) else None
                    ent.append({"slot": s + 2, "upd": hex(upd), "dx": ex - px, "dy": ey - py, "hbidx": hb, "box": box})
                frames.append({"f": f, "state": pl[0x0A], "flags": pl[0x10:0x14].hex(), "flip": flip,
                               "ent": ent})
            res[wid] = frames
    finally:
        e.close()
    return res


def summarise(frames):
    active = [fr for fr in frames if any(en["box"] and en["box"][2] > 0 and en["box"][3] > 0 for en in fr["ent"])]
    att = [fr["f"] for fr in frames if int(fr["flags"][:2], 16) & 0x20]
    s = {"attack_flag_frames": [att[0], att[-1]] if att else None}
    if active:
        s["first_hit_frame"] = active[0]["f"]
        s["last_hit_frame"] = active[-1]["f"]
        xs, ys = [], []
        for fr in active:
            for en in fr["ent"]:
                bx = en["box"]
                if bx and bx[2] > 0:
                    xs += [en["dx"] + bx[0], en["dx"] + bx[0] + bx[2]]
                    ys += [en["dy"] + bx[1], en["dy"] + bx[1] + bx[3]]
        s["union_x"] = [min(xs), max(xs)]
        s["union_y"] = [min(ys), max(ys)]
    return s


def main():
    rom = open(AOS, "rb").read()
    t = table(rom)
    os.makedirs(OUT, exist_ok=True)
    print("id name                 class                                  atk  attr    gfx anim b16 b17")
    for w in t:
        print(f"{w['id']:2d} {w['name']:20s} {w['class']} {CLASS.get(w['class'], '?'):36s} {w['atk']:4d} 0x{w['attr']:04X} "
              f"{w['gfx']:3d} {w['anim']:4d} {w['b16']:3d} {w['b17']:3d}")
    by = {}
    for w in t:
        by.setdefault(w["class"], []).append(w["atk"])
    print("\nclass: count, ATK min/max")
    for c, v in sorted(by.items()):
        print(f"  {c} {CLASS[c]:36s} {len(v):2d}  {min(v)}-{max(v)}")
    summary = {"weapons": t}
    if "--swing" in sys.argv:
        ids = [int(x) for x in sys.argv[sys.argv.index("--swing") + 1].split(",")]
        sw = swing(ids)
        summary["swings"] = {}
        for wid, frames in sw.items():
            s = summarise(frames)
            summary["swings"][t[wid]["name"]] = {"summary": s, "frames": frames}
            print(f"\nswing {wid} {t[wid]['name']}: {s}")
    with open(os.path.join(OUT, "aria_weapons.json"), "w") as fh:
        json.dump(summary, fh, indent=1)


if __name__ == "__main__":
    main()
