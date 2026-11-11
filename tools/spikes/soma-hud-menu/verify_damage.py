#!/usr/bin/env python3
"""Independent check of the damage-in numbers of port-soma-hud-menu.md, with Aria's real stat rules.

Rules read in ref/cvaos (MIT): level-up growth sub_08033CAC (src/code_08033CAC.c, growth tables inlined there),
start stats sub_08033DA4; Update_Player_Stats 0x0804AD9C -> sub_0804ACD4 sums equipment ATK/DEF (weapon table
0x08505D3C stride 28, armour/accessory table 0x085063B0 stride 20, ATK byte +0x0A, DEF byte +0x0B, stat mods +0x0C..);
sub_08021F64/F84: ATK = STR + equipment ATK, DEF = CON/2 + equipment DEF; DamagePlayer sub_08021654 normal mode:
dmg = (4*A - 2*DEF) >> 1, >= 1. Equipment values are read from the user's Aria ROM at run time; Fusion enemy
values come from build/soma-hud-menu/stats.json (written by stats.py from the Fusion ROM). Prints numbers only.
Writes build/verify-soma-hud-menu/damage.json.
"""
import json, os, statistics, struct
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ARIA = os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "Castlevania - Aria of Sorrow (USA).gba")
OUT = os.path.join(ROOT, "build", "verify-soma-hud-menu")
B = 0x08000000
HPT = [1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 2, 2, 1, 1, 1, 1, 1, 1]  # STR (sUnk_080E1DCC)
CON = [1, 1, 1, 2, 2, 2, 2, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1]  # sUnk_080E1DE0
INT = [1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 2, 2, 2, 1, 1, 1, 1, 1, 1]
MP = [5, 5, 6, 8, 10, 11, 12, 12, 13, 13, 13, 14, 15, 16, 16, 16, 17, 18, 19, 20]


def level_stats(L):
    s = dict(lv=1, hp=320, mp=80, str=10, con=12, int=11, lck=9)
    while s["lv"] < L:
        i = s["lv"] // 5
        s["hp"] += 12; s["mp"] += MP[i]; s["str"] += HPT[i]; s["con"] += CON[i]
        s["int"] += INT[i] if s["lv"] & 3 else 1
        s["lck"] += 1; s["lv"] += 1
    return s


def main():
    a = open(ARIA, "rb").read()
    def rows(base, stride, n):
        r = []
        for i in range(n):
            o = base - B + stride * i
            r.append({"id": i, "atk": a[o + 0x0A], "def": a[o + 0x0B],
                      "mods": list(struct.unpack_from("<4b", a, o + 0x0C))})
        return r
    weap = rows(0x08505D3C, 28, 59)
    arm = rows(0x085063B0, 20, 64)
    fus = json.load(open(os.path.join(ROOT, "build", "soma-hud-menu", "stats.json")))
    reg = fus["fusion"]["regular_detail"]
    defs = sorted(set(x["def"] for x in arm))
    res = {"weapon0": weap[0], "armour_table_first": arm[:4], "armour_def_values": defs,
           "levels": {}}
    # DEF cases: start armour (id 0) only; a mid armour; best armour + best accessory-DEF (upper bound)
    best = sorted((x["def"] for x in arm), reverse=True)
    for L in (1, 20, 40):
        s = level_stats(L)
        base_def = s["con"] // 2
        cases = {"start_armour": base_def + arm[0]["def"],
                 "median_nonzero_item": base_def + int(statistics.median([d for d in defs if d > 0])),
                 "best_two_items": base_def + best[0] + best[1]}
        row = {"stats": s, "def_cases": cases, "atk_start_weapon": s["str"] + weap[0]["atk"]}
        for c in (0.786, 1.0):
            for name, df in cases.items():
                hits = []; ones = 0
                for v in reg.values():
                    atk = int(v["damage"] * c)
                    d = max(1, (4 * atk - 2 * df) >> 1)
                    ones += d == 1
                    hits.append(-(-s["hp"] // d))
                row["c%.3f_%s_def%d" % (c, name, df)] = {"median_hits": statistics.median(hits), "min_hits": min(hits),
                                                          "enemies_doing_1": ones, "n": len(hits)}
        res["levels"][L] = row
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "damage.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


main()
