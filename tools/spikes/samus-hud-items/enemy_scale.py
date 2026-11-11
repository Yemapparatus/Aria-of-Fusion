#!/usr/bin/env python3
"""Spike for docs/design/port-samus-hud-items.md: the damage and reward scales of Aria's enemies against Fusion's.

Reads, by script and at run time only:
  - Aria's enemy table (vanilla 0x080E9644, 113 records of 0x24 bytes; layout from DSVEdit Enemy DNA as recorded in
    the lead's knowledge base) from the user's Aria ROM;
  - Fusion's primary sprite stats (spawn health, contact damage, weaknesses) from the MIT decomp source ref/mf.
Writes summary statistics only (counts, min/median/max, bit counts) to build/samus-hud-items/enemy_scale.json and
prints a short report. No ROM bytes are written anywhere: per-enemy values stay in memory.

Usage: python3 tools/spikes/samus-hud-items/enemy_scale.py [aria.gba]
"""
import glob
import json
import os
import re
import statistics
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "samus-hud-items")

ENEMY_TABLE = 0x080E9644   # vanilla Aria USA bus address
ENEMY_COUNT = 113
ENEMY_SIZE = 0x24
BOSS_IDS = set(range(0x6A, 0x71)) | {0x0F, 0x21, 0x36, 0x3C, 0x45}  # KB 6.x / 7 (Headhunter..Chaos plus mid-bosses)


def summary(vals):
    vals = sorted(vals)
    if not vals:
        return {}
    q = lambda p: vals[min(len(vals) - 1, int(p * (len(vals) - 1) + 0.5))]
    return {"n": len(vals), "min": vals[0], "p25": q(0.25), "median": statistics.median(vals), "p75": q(0.75),
            "p90": q(0.9), "max": vals[-1]}


def aria_rows(path):
    with open(path, "rb") as f:
        rom = f.read()
    off = ENEMY_TABLE - 0x08000000
    rows = []
    for i in range(ENEMY_COUNT):
        r = rom[off + i * ENEMY_SIZE: off + (i + 1) * ENEMY_SIZE]
        create, update = struct.unpack_from("<II", r, 0)
        drop1, drop2, hp, mp, exp = struct.unpack_from("<HHHHH", r, 8)
        atk, dfn = r[0x13], r[0x14]
        weak, resist = struct.unpack_from("<HH", r, 0x1A)
        rows.append(dict(id=i, create=create, hp=hp, mp=mp, exp=exp, atk=atk, dfn=dfn, weak=weak, resist=resist,
                         drops=int(drop1 != 0) + int(drop2 != 0)))
    return rows


def player_hit(atk, dfn):
    """Aria normal-mode damage to the player: DamagePlayer 0x08021654 (cvaos src/code/code_080211F0.c):
    (ATK*4 - DEF*2) >> 1, at least 1; a resisted element halves once more."""
    return max(1, (atk * 4 - dfn * 2) >> 1)


def enemy_hit(raw, dfn, weak=False, resist=False):
    """Aria damage to an enemy: 0x0806B7D8 (cvaos asm). raw -> x2 if weak (x1.25 for element mask 1 only), /2 if
    resisted, then (raw - DEF/2) * (256 - DEF) >> 8, at least 1."""
    if weak:
        raw *= 2
    elif resist:
        raw -= raw >> 1
    return max(1, ((raw - (dfn >> 1)) * (256 - dfn)) >> 8)


def fusion_sprites():
    src = open(os.path.join(ROOT, "ref", "mf", "src", "data", "sprite_data.c")).read()
    body = src[src.index("sPrimarySpriteStats["):]
    body = body[:body.index("};")]
    out = []
    for name, block in re.findall(r"\[(PSPRITE_\w+)\]\s*=\s*\{([^}]*)\}", body):
        f = [x.strip() for x in block.split(",") if x.strip()]
        try:
            hp, dmg = int(f[0], 0), int(f[1], 0)
        except ValueError:
            continue
        out.append(dict(name=name, hp=hp, dmg=dmg, weak=f[3]))
    return out


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else glob.glob(os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "*.gba"))[0]
    rows = aria_rows(rom)
    live = [r for r in rows if r["hp"] > 0]
    reg = [r for r in live if r["id"] not in BOSS_IDS]
    boss = [r for r in live if r["id"] in BOSS_IDS]
    bits_w = [sum(1 for r in live if r["weak"] >> b & 1) for b in range(16)]
    bits_r = [sum(1 for r in live if r["resist"] >> b & 1) for b in range(16)]
    fus = fusion_sprites()
    fus_live = [s for s in fus if s["hp"] > 0 and s["dmg"] > 0]

    # Aria hits on Soma at a mid-game DEF (KB: player DEF is armor + CON-derived; 20 and 50 as sample points).
    soma_hits = {d: summary([player_hit(r["atk"], d) for r in reg]) for d in (5, 20, 50)}
    # Proposed Samus scale: energy = Aria damage at DEF 0 * k; pick k so a median regular hit costs about what a
    # median Fusion contact hit costs Samus.
    fus_med = statistics.median(s["dmg"] for s in fus_live)
    aria_med0 = statistics.median(player_hit(r["atk"], 0) for r in reg)
    k = fus_med / aria_med0
    # Beam side: scale s so that Samus's normal beam (2) kills a median regular Aria enemy in as many shots as it
    # kills a median Fusion enemy.
    fus_hp_med = statistics.median(s["hp"] for s in fus_live)
    aria_hp_med = statistics.median(r["hp"] for r in reg)
    s = aria_hp_med / fus_hp_med
    shots = {}
    for label, dmg in (("normal 2", 2), ("charge 10", 10), ("wide 3", 3), ("plasma 3", 3), ("missile 10", 10),
                       ("super 30", 30), ("diffusion 45", 45), ("pb 50", 50)):
        per = [enemy_hit(round(dmg * s), r["dfn"]) for r in reg]
        shots[label] = summary([-(-r["hp"] // p) for r, p in zip(reg, per)])
    result = {
        "aria_rom": os.path.basename(rom),
        "aria_enemies_with_hp": len(live), "aria_regular": len(reg), "aria_boss_set": len(boss),
        "aria_hp_regular": summary([r["hp"] for r in reg]), "aria_hp_boss": summary([r["hp"] for r in boss]),
        "aria_atk_regular": summary([r["atk"] for r in reg]), "aria_atk_boss": summary([r["atk"] for r in boss]),
        "aria_def_regular": summary([r["dfn"] for r in reg]), "aria_def_boss": summary([r["dfn"] for r in boss]),
        "aria_exp_regular": summary([r["exp"] for r in reg]), "aria_exp_boss": summary([r["exp"] for r in boss]),
        "aria_with_drops": sum(1 for r in live if r["drops"]),
        "aria_weak_bit_counts": bits_w, "aria_resist_bit_counts": bits_r,
        "aria_hits_on_soma_by_def": soma_hits,
        "fusion_sprites_parsed": len(fus), "fusion_damaging": len(fus_live),
        "fusion_contact_damage": summary([s_["dmg"] for s_ in fus_live]),
        "fusion_spawn_hp": summary([s_["hp"] for s_ in fus_live]),
        "proposed_energy_factor_k": round(k, 3),
        "aria_hits_on_samus_k": summary([max(1, round(player_hit(r["atk"], 0) * k)) for r in reg]),
        "aria_boss_hits_on_samus_k": summary([max(1, round(player_hit(r["atk"], 0) * k)) for r in boss]),
        "proposed_beam_factor_s": round(s, 2),
        "shots_to_kill_regular_at_s": shots,
        "median_shots_by_scale": {str(sc): {lab: statistics.median(-(-r["hp"] // enemy_hit(round(d * sc), r["dfn"]))
                                                for r in reg if r["dfn"] < 255)
                                          for lab, d in (("normal 2", 2), ("plasma 3", 3), ("charged normal 10", 10),
                                                         ("missile 10", 10), ("super 30", 30))}
                                  for sc in (6, 8, 12, 17)},
        "median_shots_boss_by_scale": {str(sc): {lab: statistics.median(-(-r["hp"] // enemy_hit(round(d * sc), r["dfn"]))
                                                     for r in boss)
                                               for lab, d in (("normal 2", 2), ("plasma 3", 3), ("missile 10", 10),
                                                              ("super 30", 30))}
                                       for sc in (6, 8, 12, 17)},
        "aria_def_255_count": sum(1 for r in live if r["dfn"] == 255),
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "enemy_scale.json"), "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
