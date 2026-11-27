"""Spike (lane C, batch 16): which BG tiles of 0x000-0x3FF (VRAM 0x06000000-0x06007FFF, BG0's reach from char base 0)
the castle's rooms name or fill. For each room of ROOMS (default: the rooms with an affine layer on char base 0 found
by sweep.py) as Soma on IMG: the affine layer's map (from its BGxCNT: screen base, size), the 8-bit tiles it names and
so the 4-bit slots they cover (2n, 2n+1), BG0's named tiles, and the slots holding any pixel; twice, FRAMES apart.
Writes build/c16-compass/tiles-<TAG>.json and prints, per room, the highest slot named by the sky and the free slots
(unnamed and empty both times) in 0x000-0x3FF.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks.adventure_play import Play, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

SKY = ("4-0,4-10,5-14,6-4,6-5,6-10,6-12,6-13,6-14,6-21,6-22,6-25,7-37,11-0,11-7,11-20,11-32,11-33,11-34,11-35,"
       "11-38,11-39,11-40")


def snap(t):
    io = t.mem(0x04000000, 0x10)
    d = io[0] | io[1] << 8
    cnt = [io[8 + 2 * i] | io[9 + 2 * i] << 8 for i in range(4)]
    vram = t.mem(0x06000000, 0x10000)
    filled = {n for n in range(0x400) if any(vram[n * 32:(n + 1) * 32])}
    named, layers = set(), {}
    for i in range(4):
        c = cnt[i]
        if not ((d >> (8 + i)) & 1):
            continue
        cb, sb, size = (c >> 2) & 3, (c >> 8) & 31, c >> 14
        affine = (d & 7) == 1 and i == 2 or (d & 7) == 2 and i >= 2
        if affine:
            side = 16 << size
            m = vram[sb * 0x800: sb * 0x800 + side * side]
            tiles = set(m)
            base = cb * 0x200                         # in 4-bit slots of 32 bytes from 0x06000000
            slots = {base + 2 * n for n in tiles} | {base + 2 * n + 1 for n in tiles}
            layers[i] = {"affine": True, "cb": cb, "sb": sb, "max_tile": max(tiles), "n_tiles": len(tiles)}
        else:
            nmaps = (1, 2, 2, 4)[size]
            m = vram[sb * 0x800: sb * 0x800 + nmaps * 0x800]
            ents = {m[2 * k] | m[2 * k + 1] << 8 for k in range(len(m) // 2)}
            per = 2 if not (c & 0x80) else 1
            slots = set()
            for e in ents:
                tn = e & 0x3FF
                s0 = cb * 0x200 + tn * (2 if c & 0x80 else 1)
                slots.add(s0)
                if c & 0x80:
                    slots.add(s0 + 1)
            layers[i] = {"affine": False, "cb": cb, "sb": sb, "per": per}
        named |= {s for s in slots if s < 0x400}
        layers[i]["named_lt_400"] = len([s for s in slots if s < 0x400])
    return {"dispcnt": d, "bgcnt": cnt, "filled": filled, "named": named, "layers": layers}


def main():
    tag = os.environ.get("TAG", "sky")
    out = os.path.join(projconfig.BUILD, "c16-compass")
    C.set_out(os.path.join(out, "spike"))
    img = os.environ.get("IMG", os.path.join(projconfig.BUILD, "leadseed", "lead.gba"))
    t = T.Tracer(img, os.path.join(out, "tmp-tiles"))
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    P = []
    p = Play(t, P)
    res = {}
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        for _ in range(120):
            if AS.controllable(t):
                break
            p.press("START", 2, 8)
        p.run(30)
        for spec in os.environ.get("ROOMS", SKY).split(","):
            s, r = (int(v) for v in spec.split("-"))
            t.write(AS.MAXHP, 16, 999)
            t.write(AS.HP, 16, 999)
            aria_room_request(t, s, r, 0x80, 0x60)
            t.write(0x020003FC, 32, 0)
            t.run(20)
            for _ in range(30):
                if AS.controllable(t):
                    break
                t.run(10)
            t.run(30)
            a = snap(t)
            t.run(int(os.environ.get("FRAMES", "120")))
            b = snap(t)
            used = a["filled"] | b["filled"] | a["named"] | b["named"]
            free = [n for n in range(0x400) if n not in used]
            sky = [L for L in a["layers"].values() if L["affine"]]
            row = {"room": list(C.__dict__.get("x", [s, r])), "dispcnt": "0x%04X" % a["dispcnt"],
                   "bgcnt": ["0x%04X" % v for v in a["bgcnt"]], "layers": a["layers"],
                   "named_max": max(a["named"] | b["named"]) if (a["named"] | b["named"]) else None,
                   "filled_lt_200": len([n for n in used if n < 0x200]),
                   "free_lt_200": [n for n in free if n < 0x200], "free_200_400": [n for n in free if n >= 0x200],
                   "sky_max_tile": [L["max_tile"] for L in sky], "changed": sorted(a["filled"] ^ b["filled"])[:20]}
            res[spec] = row
            fr = row["free_lt_200"]
            print(spec, row["dispcnt"], row["bgcnt"], "sky max tile", row["sky_max_tile"], "free<0x200:",
                  len(fr), ("0x%03X-0x%03X" % (fr[0], fr[-1])) if fr else "-", "free 0x200-0x3FF:",
                  len(row["free_200_400"]), "changed", row["changed"][:6], flush=True)
    finally:
        t.close()
        with open(os.path.join(out, "tiles-%s.json" % tag), "w") as fh:
            json.dump(res, fh, indent=1, default=lambda o: sorted(o) if isinstance(o, set) else str(o))


if __name__ == "__main__":
    main()
