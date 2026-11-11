#!/usr/bin/env python3
"""Verifier check for docs/design/port-samus-hud-items.md section 3: put real enemies through the proposed k and s.

Reads Aria's enemy table from the user's ROM at run time (layout as in enemy_scale.py; DSVEdit Enemy DNA) and prints
derived numbers only (energy lost per hit, hits to empty a tank, shots to kill) for named sample enemies. Formulas are
re-implemented here from the cvaos C source (DamagePlayer, src/code/code_080211F0.c) and the doc's reading of
0x0806B7D8. Writes build/verify-samus-hud-items/verify_scale.json.
"""
import glob, json, os, struct, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "verify-samus-hud-items")
SAMPLES = {0x0E: "Ghost", 0x14: "Winged Skeleton", 0x21: "Creaking Skull (boss)", 0x36: "Manticore (boss)",
           0x6E: "Julius (boss)", 0x6F: "Graham (boss)", 0x70: "Chaos (boss)", 0x0F: "id 0x0F (in doc's boss set)"}


def rows(path):
    rom = open(path, "rb").read()
    off = 0x080E9644 - 0x08000000
    out = {}
    for i in range(113):
        r = rom[off + i * 0x24: off + (i + 1) * 0x24]
        out[i] = dict(hp=struct.unpack_from("<H", r, 0x0C)[0], atk=r[0x13], dfn=r[0x14])
    return out


def enemy_hit(raw, dfn):
    return max(1, ((raw - (dfn >> 1)) * (256 - dfn)) >> 8)


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else glob.glob(os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "*.gba"))[0]
    t = rows(rom)
    # three highest-ATK regular enemies (by id only; no stats written)
    boss = set(range(0x6A, 0x71)) | {0x21, 0x36, 0x3C, 0x45}
    top = sorted((i for i in t if i not in boss and t[i]["hp"]), key=lambda i: -t[i]["atk"])[:3]
    ids = list(SAMPLES) + top
    res = {}
    for k in (0.3, 0.5, 0.727):
        for i in ids:
            e = t[i]
            loss = max(1, round(2 * e["atk"] * k))
            res.setdefault(hex(i), {"name": SAMPLES.get(i, "top-ATK regular")})["k%s_loss_hits_to_kill_99_2099" % k] = \
                [loss, -(-99 // loss), -(-2099 // loss)]
    for s in (12, 17):
        for i in ids:
            e = t[i]
            d = {}
            for lab, dmg in (("beam2", 2), ("ice6", 6), ("chg_ice12", 12), ("missile10", 10), ("super30", 30),
                             ("diffusion45", 45)):
                d[lab] = -(-e["hp"] // enemy_hit(round(dmg * s), e["dfn"]))
            res[hex(i)]["s%d_shots" % s] = d
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "verify_scale.json"), "w"), indent=1)
    for i, v in res.items():
        print(i, json.dumps(v))


if __name__ == "__main__":
    main()
