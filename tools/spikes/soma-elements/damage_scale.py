#!/usr/bin/env python3
"""soma-elements spike (research only; the lead, 2026-11-20: "Damage scaling is very off, some things hit for 1dmg, some
hit for way too much"; docs/design/m11-soma-elements.md 10).

Computes, from the user's ROMs at run time and the unit's own rules (numbers.h, combat.c weapon_worth / red_worth /
blue_worth, life.c soma_damage_in: each of which the soma-balance, soma-redsouls and soma-fixes-1119c checks measure in
the emulator), what his attacks take from the station's enemies and what theirs take from him, against what Aria's own
rule gives in the castle areas each station area stands for (numbers.h SOMA_EXP_PER16's pairs) and what Samus's shots
take on the station:
  - his figures at levels 1, 10, 20 and 30 (a new game's STR 10, CON 12, INT 11, LCK 9; Aria's level-up rule, hero.c
    level_up, with Aria's tables), in Casual Clothes;
  - per station area: the regular enemies placed (every room's default list, bosses left out), their Fusion health
    (min / median / max) and contact figures; per castle area: Aria's regular enemies' HP, DEF and ATK;
  - hits to kill the median enemy: on the station a swing takes (STR + weapon ATK) x SOMA_SWING_NUM / SOMA_SWING_DEN
    (round 6, m11-soma-elements.md 13; SCALE=n/d tries another) / 10 (SOMA_DMG_OUT_K), Samus's beam
    2 (mf NORMAL_BEAM_DAMAGE), her missile 10; in the castle a swing takes Aria's enemy rule (cvaos 0x0806B7D8, as
    tools/spikes/samus-hud-items/enemy_scale.py writes it: (worth - DEF/2) x (256 - DEF) >> 8, at least 1);
  - the red souls (the spear and Mandragora, the unit's red_worth) and Buer (blue_worth), on the same enemies;
  - damage in: his HP cost of the area's lowest, median and highest contact figure (life.c's knots, then 2 x ATK - DEF
    at least 1) at each level's DEF, and how many of the area's enemy kinds cost exactly 1.
Writes build/soma-elements/damage-scale-NUM-DEN.json (summary figures: counts, medians, hits to kill; no ROM bytes) and
prints a report.

    python3 tools/spikes/soma-elements/damage_scale.py
    SCALE=1/1 python3 tools/spikes/soma-elements/damage_scale.py      # round 5's swing
"""
import json
import math
import os
import re
import statistics
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "hero-gates"))
import aria_doors  # noqa: E402
import fusion_gates as G  # noqa: E402
import verify_roms  # noqa: E402

STATS = 0x082E4D4C          # Fusion sPrimarySpriteStats: 7 halfwords a sprite, health, damage
SPRITESETS = 0x0879ADD8
ENEMIES, ENEMY_SIZE = 0x080E9644, 0x24          # Aria's enemy table: +0xC HP, +0x13 ATK, +0x14 DEF
WEAPONS, RED = 0x08505D3C, 0x080E1598
LV_STR, LV_CON, LV_INT = 0x080E1DCC, 0x080E1DE0, 0x080E1DF4
F_BOSS = ("ARACHNUS", "ZAZABI", "SERRIS", "YAKUZA", "NETTORI", "NIGHTMARE", "RIDLEY", "BOX", "SA_X", "CORE_X",
          "MEGA_X", "OMEGA", "NEO_RIDLEY", "BOILER", "ABILITY", "GADORA", "TARGET", "PAD", "GATE", "BANNER", "SPAWNER",
          "X_PARASITE", "STABILIZER_1", "STABILIZER_2", "STABILIZER_3", "STABILIZER_4", "STABILIZER_5", "PLATFORM",
          "ELEVATOR", "GUNSHIP", "WIRE", "ELECTRIC", "BUBBLES", "WATER_DROP", "LAVA", "TOXIC", "CHOZO", "DEBRIS",
          "HUSK", "SCIENTIST", "ANIMALS", "SAMUS_EATER", "PILLAR", "ZORO_COCOON", "SHAKE", "NAVIGATION", "MESSAGE")
A_BOSS = set(range(0x6A, 0x71)) | {0x0F, 0x21, 0x36, 0x3C, 0x45}
A_AREA = ["Castle Corridor", "Chapel", "Study", "Dance Hall", "Inner Quarters", "Floating Garden", "Clock Tower",
          "Underground Reservoir", "The Arena", "Top Floor", "Forbidden Area", "Chaotic Realm"]
PAIRS = {0: [0], 1: [1, 2], 2: [3, 4], 4: [5, 6], 3: [7], 6: [8, 9], 5: [10, 11]}     # numbers.h SOMA_EXP_PER16
SAMPLE_WEAPONS = (0, 3, 12, 25)                 # the Knife, the Short Sword, Durandal, Claimh Solais (Aria's numbers)
ARMOUR = 0x085063B0                             # Aria's armour records, 20 B: +0xB DEF (record 0: Casual Clothes)
BOSSES = ("PSPRITE_ARACHNUS", "PSPRITE_SERRIS", "PSPRITE_YAKUZA", "PSPRITE_NETTORI", "PSPRITE_NIGHTMARE",
          "PSPRITE_RIDLEY", "PSPRITE_SA_X_BOSS", "PSPRITE_OMEGA_METROID", "PSPRITE_CHARGE_BEAM_CORE_X",
          "PSPRITE_WIDE_BEAM_CORE_X")


def numbers():
    out = {}
    src = open(os.path.join(ROOT, "src", "soma", "numbers.h")).read()
    for m in re.finditer(r"#define (\w+) (\d+)\b", src):
        out[m.group(1)] = int(m.group(2))
    kn = re.search(r"#define SOMA_DMG_IN_KNOTS (.*?)\n(?!\s)", src, re.S).group(1)
    out["KNOTS"] = [list(map(int, k.split(","))) for k in re.findall(r"\{\s*([\d,\s]+)\}", kn)]
    return out


def med(v):
    return statistics.median(v) if v else 0


def figures(a):
    """STR, CON, INT at levels 1-99 (hero.c level_up)."""
    st, co, it = 10, 12, 11
    out = {1: (st, co, it)}
    for lv in range(1, 99):
        k = lv // 5
        st += a[LV_STR - 0x08000000 + k]
        co += a[LV_CON - 0x08000000 + k]
        it += a[LV_INT - 0x08000000 + k] if lv & 3 else 1
        out[lv + 1] = (st, co, it)
    return out


def station(f):
    names = G.enum_names(os.path.join(ROOT, "ref", "mf", "include", "constants", "sprite.h"), "PrimarySpriteId")
    out = {}
    for a in range(7):
        hp, dmg = [], {}
        for r in range(G.ROOMS[a]):
            e = struct.unpack_from("<I", f, G.ROOM_PTRS - G.BASE + 4 * a)[0] - G.BASE + 0x3C * r
            data = struct.unpack_from("<I", f, e + 0x20)[0] - G.BASE
            ss = struct.unpack_from("<I", f, SPRITESETS - G.BASE + 4 * f[e + 0x24])[0] - G.BASE
            for i in range(24):
                y, x, slot = f[data + 3 * i: data + 3 * i + 3]
                if y == 0xFF:
                    break
                slot &= 0x7F
                sid = f[ss + 2 * ((slot - 1) % 16)] if slot > 0x10 else slot - 1
                nm = names.get(sid, "")
                if any(b in nm for b in F_BOSS):
                    continue
                h, d = struct.unpack_from("<HH", f, STATS - G.BASE + 14 * sid)
                if h:
                    hp.append(h)
                    dmg[sid] = d
        out[a] = {"hp": hp, "dmg": sorted(dmg.values())}
    return out


def castle():
    A = aria_doors.Aria()
    per = {}
    for (sec, rm), hdr in sorted(A.rooms().items()):
        p, k = A.w(hdr + 0x14), 0
        while p and A.h(p) != 0x7FFF and k < 300:
            ty, sub = A.b[p - 0x08000000 + 5], A.b[p - 0x08000000 + 6]
            if ty == 1 and sub not in A_BOSS and sub < 113:
                r = ENEMIES - 0x08000000 + ENEMY_SIZE * sub
                hp = struct.unpack_from("<H", A.b, r + 0xC)[0]
                if hp:
                    per.setdefault(sec, []).append((hp, A.b[r + 0x13], A.b[r + 0x14]))
            p += 12
            k += 1
    return per


def aria_hit(worth, dfn):
    return max(1, ((worth - (dfn >> 1)) * (256 - dfn)) >> 8)


def knots_atk(k, f):
    if f <= k[0]:
        return f * k[3] / k[0]
    if f <= k[1]:
        return k[3] + (f - k[0]) * (k[4] - k[3]) / (k[1] - k[0])
    if f <= k[2]:
        return k[4] + (f - k[1]) * (k[5] - k[4]) / (k[2] - k[1])
    return f * k[5] / k[2]


def cost_in(k, f, dfn):
    return max(1, int((2 * int(knots_atk(k, f) * 16) + 8) // 16) - dfn)


def main():
    N = numbers()
    a, f = verify_roms.verified_rom("aria"), verify_roms.verified_rom("fusion")
    K, BK, MIS = N["SOMA_DMG_OUT_K"], N["BOSS_DMG_OUT_K"], N["SOMA_RED_MISSILE"]
    # round 6 (m11-soma-elements.md 13): his swing's scale on regular sprites, numbers.h SOMA_SWING_NUM / DEN, or
    # SCALE=n/d to try another (1/1 is round 5's)
    sn, sd = N.get("SOMA_SWING_NUM", 1), N.get("SOMA_SWING_DEN", 1)
    if os.environ.get("SCALE"):
        sn, sd = map(int, os.environ["SCALE"].split("/"))

    def sw(worth):
        return (worth * sn // sd) / K           # soma.c swing_hit: Aria's figure x NUM / DEN, then / K
    fig = figures(a)
    watk = {w: a[WEAPONS - 0x08000000 + 28 * w + 0xA] for w in range(59)}
    ms = struct.unpack_from("<H", a, RED - 0x08000000 + 16 * 1 + 0xA)[0]
    ref = N["SOMA_RED_AT_STR"] * ms // 10 + (N["SOMA_RED_AT_INT"] >> 2) + ms * 6

    def red(m, lv):
        s, _, i = fig[lv]
        return (s * m // 10 + (i >> 2) + m * 6) * (MIS * K) / ref / K       # Fusion damage a hit

    st, ca = station(f), castle()
    clothes = a[ARMOUR - 0x08000000 + 0xB]
    names = G.enum_names(os.path.join(ROOT, "ref", "mf", "include", "constants", "sprite.h"), "PrimarySpriteId")
    ids = {v: k for k, v in names.items()}
    res = {"levels": {}, "areas": {}, "weapons": {w: watk[w] for w in SAMPLE_WEAPONS}, "scale": [sn, sd]}
    for lv in (1, 10, 20, 30):
        s, c, i = fig[lv]
        res["levels"][lv] = {"STR": s, "CON": c, "INT": i, "DEF": c // 2 + clothes,
                             "swing": {w: sw(s + watk[w]) for w in SAMPLE_WEAPONS},
                             "swing_boss": {w: (s + watk[w]) / BK for w in SAMPLE_WEAPONS},
                             "spear": red(ms, lv), "mandragora": red(400, lv),
                             "buer": (12 + (12 >> 3) * (i >> 1)) / K}
    for fa in range(7):
        hp = st[fa]["hp"]
        rows = [r for s in PAIRS[fa] for r in ca.get(s, [])]
        mh = med(hp)
        area = {"station": {"n": len(hp), "hp_min": min(hp), "hp_med": mh, "hp_max": max(hp),
                            "dmg": [min(st[fa]["dmg"]), med(st[fa]["dmg"]), max(st[fa]["dmg"])]},
                "castle": {"areas": [A_AREA[s] for s in PAIRS[fa]], "n": len(rows),
                           "hp_med": med([r[0] for r in rows]), "def_med": med([r[2] for r in rows]),
                           "atk_med": med([r[1] for r in rows])},
                "samus": {"beam": math.ceil(mh / 2), "missile": math.ceil(mh / 10)},
                "hits": {}, "in": {}}
        for lv in (1, 10, 20, 30):
            s, c, i = fig[lv]
            h = {}
            for w in SAMPLE_WEAPONS:
                worth = s + watk[w]
                h[w] = {"station": math.ceil(mh / sw(worth)), "station_max": math.ceil(max(hp) / sw(worth)),
                        "castle": math.ceil(area["castle"]["hp_med"] / aria_hit(worth, int(area["castle"]["def_med"])))}
            h["spear"] = math.ceil(mh / red(ms, lv))
            area["hits"][lv] = h
            k = N["KNOTS"][fa]
            dfn = c // 2 + clothes
            costs = [cost_in(k, x, dfn) for x in st[fa]["dmg"]]
            area["in"][lv] = {"low_med_high": [cost_in(k, x, dfn) for x in area["station"]["dmg"]],
                              "ones": sum(1 for x in costs if x == 1), "kinds": len(costs),
                              "castle_med": max(1, 2 * int(area["castle"]["atk_med"]) - dfn)}
        res["areas"][G.AREA[fa]] = area
    res["bosses"] = {}
    for b in BOSSES:
        sid = ids.get(b)
        if sid is None:
            continue
        h = struct.unpack_from("<H", f, STATS - G.BASE + 14 * sid)[0]
        res["bosses"][b[8:]] = {"hp": h, "samus_missiles": math.ceil(h / 10),
                                "swings": {lv: {w: math.ceil(h / ((fig[lv][0] + watk[w]) / BK)) for w in SAMPLE_WEAPONS}
                                           for lv in (10, 20)},
                                "spears": {lv: math.ceil(h / red(ms, lv)) for lv in (10, 20)}}
    out = os.path.join(ROOT, "build", "soma-elements")
    os.makedirs(out, exist_ok=True)
    json.dump(res, open(os.path.join(out, "damage-scale-%d-%d.json" % (sn, sd)), "w"), indent=1)
    print("swing scale on regular sprites: x %d / %d" % (sn, sd))
    for lv, v in res["levels"].items():
        print("level %2d: STR %d CON %d INT %d DEF %d | swing (Knife, Short Sword, Durandal, Claimh) %s | boss %s | "
              "spear %.1f Mandragora %.1f Buer %.1f" % (lv, v["STR"], v["CON"], v["INT"], v["DEF"],
                                                      ["%.1f" % x for x in v["swing"].values()],
                                                      ["%.1f" % x for x in v["swing_boss"].values()],
                                                      v["spear"], v["mandragora"], v["buer"]))
    for nm, ar in res["areas"].items():
        s, c = ar["station"], ar["castle"]
        print("%s: %d enemies, health %d / %s / %d, contact %s | castle %s: HP %s DEF %s ATK %s | Samus beam %d, "
              "missile %d" % (nm, s["n"], s["hp_min"], s["hp_med"], s["hp_max"], s["dmg"], c["areas"], c["hp_med"],
                              c["def_med"], c["atk_med"], ar["samus"]["beam"], ar["samus"]["missile"]))
        for lv in (1, 10, 20, 30):
            h = ar["hits"][lv]
            print("   L%-2d swings to kill the median (station / castle): %s  spear %d | the toughest %s | hits in: %s, "
                  "%d of %d kinds cost 1, castle median %d" % (lv, " ".join("%d/%d" % (h[w]["station"], h[w]["castle"])
                                                             for w in SAMPLE_WEAPONS), h["spear"],
                                                " ".join("%d" % h[w]["station_max"] for w in SAMPLE_WEAPONS),
                                                ar["in"][lv]["low_med_high"], ar["in"][lv]["ones"],
                                                ar["in"][lv]["kinds"], ar["in"][lv]["castle_med"]))
    for b, v in res["bosses"].items():
        print("%-22s health %4d (Samus's missiles %3d) | swings L10 %s L20 %s | spears L10 %d L20 %d"
              % (b, v["hp"], v["samus_missiles"], list(v["swings"][10].values()), list(v["swings"][20].values()),
                 v["spears"][10], v["spears"][20]))


if __name__ == "__main__":
    main()
