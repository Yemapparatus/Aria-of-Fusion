#!/usr/bin/env python3
"""soma-mode spike (research only): the experience factor for station kills (docs/design/m8-soma-mode.md 20).

Reads, from the user's ROMs at run time only:
  - Fusion: every room's default enemy list (RoomEntryRom +0x20, 3 bytes an enemy: y, x, spriteset slot; mf
    SpriteLoadRoomSprites), its spriteset (+0x24; sSpritesetPointers, 2 bytes a slot: sprite id, gfx row) and each
    primary sprite's spawn health (sPrimarySpriteStats, US 0x082E4D4C, 7 halfwords a sprite, health first);
  - Aria: every room's entity list (type 1 = enemy, subtype = enemy id) and each enemy's experience (enemy table
    0x080E9644, 0x24 bytes a record, experience the halfword at +0x10: the kill code at 0x08068446 reads it there).
Bosses are left out on both sides (they are fought once). Prints and writes totals per area only (counts and sums,
no per-enemy figures): build/soma-mode/exp_scale.json.

    python3 tools/spikes/soma-mode/exp_scale.py
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "hero-gates"))
import aria_doors  # noqa: E402
import fusion_gates as G  # noqa: E402
import verify_roms  # noqa: E402

STATS = 0x082E4D4C          # sPrimarySpriteStats (ref/mf-zm-info/sym/mf_u.sym)
SPRITESETS = 0x0879ADD8     # sSpritesetPointers (tools/spikes/soma-combat/fusion_damage.py)
ENEMIES = 0x080E9644        # Aria's enemy table (tools/spikes/samus-hud-items/enemy_scale.py)
F_BOSS = ("ARACHNUS", "ZAZABI", "SERRIS", "YAKUZA", "NETTORI", "NIGHTMARE", "RIDLEY", "BOX", "SA_X", "CORE_X",
          "MEGA_X", "OMEGA", "NEO_RIDLEY", "BOILER")
A_BOSS = set(range(0x6A, 0x71)) | {0x0F, 0x21, 0x36, 0x3C, 0x45}   # enemy_scale.py BOSS_IDS
A_AREA = ["Castle Corridor", "Chapel", "Study", "Dance Hall", "Inner Quarters", "Floating Garden", "Clock Tower",
          "Underground Reservoir", "The Arena", "Top Floor", "Forbidden Area", "Chaotic Realm", "(12)"]


def fusion(rom):
    names = G.enum_names(os.path.join(ROOT, "ref", "mf", "include", "constants", "sprite.h"), "PrimarySpriteId")
    out = []
    for a in range(7):
        n = s = 0
        for r in range(G.ROOMS[a]):
            e = struct.unpack_from("<I", rom, G.ROOM_PTRS - G.BASE + 4 * a)[0] - G.BASE + 0x3C * r
            data = struct.unpack_from("<I", rom, e + 0x20)[0] - G.BASE
            ss = struct.unpack_from("<I", rom, SPRITESETS - G.BASE + 4 * rom[e + 0x24])[0] - G.BASE
            for i in range(24):
                y, x, slot = rom[data + 3 * i: data + 3 * i + 3]
                if y == 0xFF:
                    break
                slot &= 0x7F
                sid = rom[ss + 2 * ((slot - 1) % 16)] if slot > 0x10 else slot - 1
                if any(b in names.get(sid, "") for b in F_BOSS):
                    continue
                hp = struct.unpack_from("<H", rom, STATS - G.BASE + 14 * sid)[0]
                if hp:
                    n += 1
                    s += hp
        out.append({"area": G.AREA[a], "enemies": n, "health": s})
    return out


def aria():
    A = aria_doors.Aria()
    per = {}
    for (sec, rm), hdr in sorted(A.rooms().items()):
        p, k = A.w(hdr + 0x14), 0
        while p and A.h(p) != 0x7FFF and k < 300:
            ty, sub = A.b[p - 0x08000000 + 5], A.b[p - 0x08000000 + 6]
            if ty == 1 and sub not in A_BOSS:
                xp = A.h(ENEMIES + 0x24 * sub + 0x10)
                if xp:
                    d = per.setdefault(sec, [0, 0])
                    d[0] += 1
                    d[1] += xp
            p += 12
            k += 1
    return [{"area": A_AREA[s], "enemies": v[0], "experience": v[1]} for s, v in sorted(per.items())]


def need(level):
    """Aria's experience for a level (sub_08033CAC: f(x) = x (x + 1) (3x + 8))."""
    return level * (level + 1) * (3 * level + 8)


def main():
    f, a = fusion(verify_roms.verified_rom("fusion")), aria()
    fh, ax = sum(r["health"] for r in f), sum(r["experience"] for r in a)
    first_f = sum(r["health"] for r in f[:3])               # Main Deck, Sectors 1 and 2: the first slice
    first_a = sum(r["experience"] for r in a[:3])           # Corridor, Chapel, Study
    # each Fusion area against the castle areas of the same rank (Fusion's vanilla order MD, S1, S2, S4, S3, S6, S5;
    # Aria's by area number): the factor per 16 of health, numbers.h SOMA_EXP_PER16, by Fusion area number
    groups = {0: [0], 1: [1, 2], 2: [3, 4], 4: [5, 6], 3: [7], 6: [8, 9], 5: [10, 11]}
    per16 = [round(16 * sum(a[i]["experience"] for i in groups[k]) / f[k]["health"]) for k in range(7)]
    res = {"fusion": f, "aria": a, "fusion_health": fh, "aria_experience": ax, "factor_whole": ax / fh,
           "per16": per16, "groups": groups,
           "factor_first_three": first_a / first_f,
           "levels": {str(L): need(L) for L in (2, 5, 10, 15, 20, 25, 30, 40, 50)}}
    out = os.path.join(ROOT, "build", "soma-mode")
    os.makedirs(out, exist_ok=True)
    json.dump(res, open(os.path.join(out, "exp_scale.json"), "w"), indent=1)
    for r in f:
        print("%-16s %4d enemies  health %6d" % (r["area"], r["enemies"], r["health"]))
    for r in a:
        print("%-22s %4d enemies  experience %6d" % (r["area"], r["enemies"], r["experience"]))
    print("station health %d, castle experience %d: factor %.3f (first three areas each: %.3f)"
          % (fh, ax, res["factor_whole"], res["factor_first_three"]))
    print("SOMA_EXP_PER16 (by Fusion area):", per16)
    print("experience for level:", res["levels"])


if __name__ == "__main__":
    main()
