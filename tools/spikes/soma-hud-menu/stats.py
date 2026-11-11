#!/usr/bin/env python3
"""Soma HUD/menu spike: the two games' combat numbers, side by side, read from the user's ROMs.

Reads (vanilla USA addresses; nothing copied into the repository, only derived numbers are printed):
  Fusion  sPrimarySpriteStats   0x082E4D4C  [PSPRITE_END][7] u16  health, damage, suit-reduction type, weakness,
                                                                  yellow-X, green-X, red-X probabilities (/1024)
          sSecondarySpriteStats 0x082E589E  [SSPRITE_END][4] u16 health, damage, suit-reduction type, weakness
          sSuitDamageReductionPercent 0x082E493C [4][3] u16       (tenths: power, varia, gravity)
  Aria    enemy table  0x080E9644, 113 x 0x24  (+0x0C HP, +0x0E MP, +0x10 EXP, +0x13 ATK, +0x14 DEF)
          weapon table 0x08505D3C,  59 x 28    (+0x0A ATK, +0x0B DEF)
Addresses: ref/mf-zm-info sym (addresses only), the lead's diamondsoul knowledge base (DSVEdit layouts).
Names: enums parsed from ref/mf (MIT). Placement counts, when present, come from build/soma-combat/fusion_damage.json
(another spike's output; optional).

Writes build/soma-hud-menu/stats.json. Usage: python3 -I tools/spikes/soma-hud-menu/stats.py
"""
import json
import os
import re
import statistics
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "soma-hud-menu")
FUSION = os.path.join(ROOT, "roms", "metroid-fusion-usa", "Metroid Fusion (USA, Australia).gba")
ARIA = os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "Castlevania - Aria of Sorrow (USA).gba")
B = 0x08000000

BOSS_WORDS = ("ARACHNUS", "ZAZABI", "SERRIS", "YAKUZA", "NETTORI", "NIGHTMARE", "RIDLEY", "OMEGA_METROID",
              "BOX", "SA_X", "CORE_X", "GERUBOSS")


def enum(path, name):
    t = open(path).read()
    i = t.index("enum " + name)
    body = t[t.index("{", i) + 1:t.index("}", i)]
    out, v = [], 0
    for line in body.splitlines():
        line = line.split("//")[0].strip().rstrip(",")
        if not line or line.startswith("#"):
            continue
        m = re.match(r"([A-Z0-9_]+)\s*(?:=\s*(\S+))?$", line)
        if not m:
            continue
        if m.group(2):
            v = int(m.group(2), 0)
        out.append((v, m.group(1)))
        v += 1
    return {k: n for k, n in out}


def u16s(rom, addr, n):
    o = addr - B
    return list(struct.unpack_from("<%dH" % n, rom, o))


def q(vals):
    vals = sorted(vals)
    if not vals:
        return {}
    return {"n": len(vals), "min": vals[0], "median": statistics.median(vals), "p90": vals[int(len(vals) * 0.9) - 1 if len(vals) > 1 else 0],
            "max": vals[-1]}


def level_for(xp):
    """Aria's level rule (ref/cvaos src/code_08033CAC.c, MIT): level L+1 needs L'(L'+1)(3L'+8) EXP with L' = L+1."""
    lv = 1
    while lv < 99 and (lv + 1) * (lv + 2) * (3 * (lv + 1) + 8) <= xp:
        lv += 1
    return lv


def proposal(reg, placed, boss, reg_a):
    """Candidate conversion rules, evaluated on the placed regular Fusion enemies."""
    out = {}
    # Damage in: Fusion contact damage read as an Aria ATK (x k_in), then Aria's normal-mode player damage rule
    # damage = (4*ATK - 2*DEF) >> 1 = 2*ATK - DEF, at least 1 (ref/cvaos src/code/code_080211F0.c sub_08021654).
    # DEF 40 / 70 at levels 20 / 40 are ASSUMED (armour included); HP follows Aria's +12 per level.
    for k_in in (0.5, 0.786, 1.0):
        row = {}
        for lvl, df, hp in ((1, 11, 320), (20, 40, 548), (40, 70, 788)):
            hits = []
            for v in reg.values():
                atk = int(v["damage"] * k_in)
                dmg = max(1, (4 * atk - 2 * df) >> 1)
                hits.append(-(-hp // dmg))
            row["L%d_def%d_hp%d" % (lvl, df, hp)] = {"median_hits_to_die": statistics.median(hits), "min": min(hits)}
        out["damage_in_k%.3f" % k_in] = row
    samus_hits = [-(-v["damage"] // 1) for v in reg.values()]
    out["samus_power_suit_hits_to_die_from_99"] = statistics.median([-(-99 // v["damage"]) for v in reg.values()])
    # Damage out: Soma's Aria damage divided by k_out into Fusion health, with a fraction carried per sprite
    for k_out in (5, 10, 19.444):
        row = {}
        for atk in (15, 50, 100):
            hits = [-(-(v["health"] * k_out) // atk) for v in reg.values()]
            row["atk%d" % atk] = {"median_hits": statistics.median(hits), "max": max(hits)}
        row["bosses_aria_hp"] = {n: round(v["health"] * k_out) for n, v in boss.items() if 1 < v["health"] < 60000}
        out["damage_out_k%s" % k_out] = row
    out["samus_normal_beam_median_hits"] = statistics.median([-(-v["health"] // 2) for v in reg.values()])
    # EXP: health times e_rate; one kill of every placed regular enemy
    for e_rate in (5, 10.833):
        tot = 0
        for n, v in reg.items():
            cnt = placed.get(n, {}).get("placements", 1) if placed else 1
            tot += round(v["health"] * e_rate) * cnt
        out["exp_rate_%s" % e_rate] = {"one_kill_each_placed": tot, "level_reached_from_L1": level_for(tot),
                                       "hornoad_exp": round(4 * e_rate)}
    out["aria_level_xp"] = {L: L * (L + 1) * (3 * L + 8) for L in (2, 5, 10, 20, 30, 40, 50, 99)}
    return out


def main():
    f = open(FUSION, "rb").read()
    a = open(ARIA, "rb").read()
    inc = os.path.join(ROOT, "ref", "mf", "include", "constants", "sprite.h")
    pnames = enum(inc, "PrimarySpriteId")
    snames = enum(inc, "SecondarySpriteId")
    pend = max(k for k, v in pnames.items() if v == "PSPRITE_END")
    send = max(k for k, v in snames.items() if v == "SSPRITE_END")

    sdr = [u16s(f, 0x082E493C + 6 * i, 3) for i in range(4)]
    prim = {}
    for i in range(pend):
        h, d, r, w, xy, xg, xr = u16s(f, 0x082E4D4C + 14 * i, 7)
        prim[pnames.get(i, "P%02X" % i)] = {"id": i, "health": h, "damage": d, "sdrt": r & 3, "weak": w,
                                            "x_yellow": xy, "x_green": xg, "x_red": xr}
    sec = {}
    for i in range(send):
        h, d, r, w = u16s(f, 0x082E589E + 8 * i, 4)
        sec[snames.get(i, "S%02X" % i)] = {"id": i, "health": h, "damage": d, "sdrt": r & 3}

    placed = {}
    pj = os.path.join(ROOT, "build", "soma-combat", "fusion_damage.json")
    if os.path.exists(pj):
        placed = json.load(open(pj)).get("placed_primary_detail", {})

    def is_boss(n):
        return any(w in n for w in BOSS_WORDS)

    # Fusion: placed regular enemies (health > 0, damage > 0, not boss)
    reg = {n: v for n, v in prim.items() if v["health"] > 0 and v["damage"] > 0 and not is_boss(n)
           and (not placed or n in placed)}
    boss = {n: v for n, v in prim.items() if is_boss(n) and v["health"] > 0}
    dmg_all = [v["damage"] for v in prim.values() if v["damage"] > 0] + [v["damage"] for v in sec.values() if v["damage"] > 0]

    # Aria
    en = []
    for i in range(113):
        o = 0x080E9644 - B + 0x24 * i
        hp, mp, exp = struct.unpack_from("<HHH", a, o + 0x0C)
        atk, df = a[o + 0x13], a[o + 0x14]
        en.append({"id": i, "hp": hp, "mp": mp, "exp": exp, "atk": atk, "def": df})
    reg_a = [e for e in en if e["id"] < 0x6A and e["hp"] > 0 and e["atk"] > 0]
    weap = []
    for i in range(59):
        o = 0x08505D3C - B + 28 * i
        weap.append({"id": i, "atk": a[o + 0x0A], "def": a[o + 0x0B]})

    # Map Fusion regular-enemy damage to a Soma-scale damage: match medians of the two games' regular enemies
    f_med_dmg = statistics.median([v["damage"] for v in reg.values()])
    a_med_atk = statistics.median([e["atk"] for e in reg_a])
    f_med_hp = statistics.median([v["health"] for v in reg.values()])
    a_med_hp = statistics.median([e["hp"] for e in reg_a])
    a_med_exp = statistics.median([e["exp"] for e in reg_a])

    res = {
        "fusion": {
            "suit_reduction_tenths": sdr,
            "regular_enemies": len(reg),
            "regular_health": q([v["health"] for v in reg.values()]),
            "regular_damage": q([v["damage"] for v in reg.values()]),
            "all_damage_primary_and_secondary": q(dmg_all),
            "bosses": {n: {"health": v["health"], "damage": v["damage"]} for n, v in sorted(boss.items())},
            "x_drop_prob_sum_regular": q([v["x_yellow"] + v["x_green"] + v["x_red"] for v in reg.values()]),
            "regular_detail": {n: {k: v[k] for k in ("health", "damage", "sdrt", "x_yellow", "x_green", "x_red")}
                               for n, v in sorted(reg.items())},
        },
        "aria": {
            "regular_enemies": len(reg_a),
            "regular_hp": q([e["hp"] for e in reg_a]),
            "regular_atk": q([e["atk"] for e in reg_a]),
            "regular_def": q([e["def"] for e in reg_a]),
            "regular_exp": q([e["exp"] for e in reg_a]),
            "boss_hp_atk_def_exp": {hex(e["id"]): [e["hp"], e["atk"], e["def"], e["exp"]] for e in en if e["id"] >= 0x6A},
            "weapon_atk": q([w["atk"] for w in weap if w["atk"] > 0]),
        },
        "scales": {
            "fusion_median_contact_damage": f_med_dmg, "aria_median_enemy_atk": a_med_atk,
            "atk_per_fusion_damage": round(a_med_atk / f_med_dmg, 3),
            "fusion_median_health": f_med_hp, "aria_median_hp": a_med_hp,
            "aria_hp_per_fusion_health": round(a_med_hp / f_med_hp, 3),
            "aria_median_exp": a_med_exp,
            "exp_per_fusion_health": round(a_med_exp / f_med_hp, 3),
        },
        "placements_joined": bool(placed),
    }
    res["proposal"] = proposal(reg, placed, boss, reg_a)
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "stats.json"), "w"), indent=1)
    for k in ("fusion", "aria"):
        print(k, {kk: vv for kk, vv in res[k].items() if kk not in ("regular_detail",)})
    print("scales", res["scales"])
    print("proposal", json.dumps(res["proposal"], indent=1))


if __name__ == "__main__":
    main()
