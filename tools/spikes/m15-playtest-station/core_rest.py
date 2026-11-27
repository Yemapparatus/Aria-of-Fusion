"""Lane PB (m15-playtest-station.md 10; the lead, 2026-11-26: "Several Core-X become grabbable at a point slightly too
high in the air for Soma to reach without any height upgrades"). Every Core-X target of the station (mf
PSPRITE_CORE_X_TARGET in any of a room's three sprite lists; mf target.c TargetCoreX writes its place into
gAbilityRestingY/X every frame, and a freed Core-X goes there and waits, mf core_x.c and beam_core_x.c), read from the
base's ROM: its place, the other primary sprites of the room (which boss), and the floor under it: the first solid cell
below the target's block in its own column and in the two beside it.

    python3 tools/spikes/m15-playtest-station/core_rest.py [vanilla|mars]

A sprite stands on its block's bottom (soma_logic.room_sprites): the rest's y is (block y + 1) * 64, its x the block's
middle. Heights are in pixels (64 sub-pixels a block, 4 a pixel). Prints one line per target and writes
build/m15-core-rest/<base>.json.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import fusion_base  # noqa: E402
import projconfig  # noqa: E402
import soma_logic as L  # noqa: E402


def room_primaries(rom, names):
    """{(area, room): [(name, x, y, list)]}: every primary sprite of each room's three lists."""
    u32 = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]  # noqa: E731
    out = {}
    for a in range(7):
        for r in range(L.ROOMS[a]):
            e = u32(L.ROOM_PTRS + 4 * a) - 0x08000000 + 0x3C * r
            for k, (po, so) in enumerate(((0x20, 0x24), (0x28, 0x2C), (0x30, 0x34))):
                p = struct.unpack_from("<I", rom, e + po)[0]
                if p < 0x08000000:
                    continue
                sp = u32(L.SPRITESETS + 4 * rom[e + so]) - 0x08000000
                ids = []
                for i in range(15):
                    if rom[sp + 2 * i] == 0:
                        break
                    ids.append(rom[sp + 2 * i])
                q = p - 0x08000000
                for i in range(24):
                    y, x, slot = rom[q + 3 * i:q + 3 * i + 3]
                    if y == 0xFF:
                        break
                    s = slot & 0x7F         # mf SpriteInitPrimary: over 0x10 a spriteset entry, else the id + 1
                    sid = ids[(s - 1) % 16] if s > 0x10 and (s - 1) % 16 < len(ids) else s - 1 if s else None
                    if sid is not None:
                        out.setdefault((a, r), []).append((names.get(sid, hex(sid)), x, y, k))
    return out


def floor_under(rm, bx, by):
    """The first solid cell's row below block row `by` in column bx, or None."""
    for yy in range(by + 1, rm["h"]):
        if rm["k"][yy * rm["w"] + bx] in ("solid", "elev") or rm["k"][yy * rm["w"] + bx].startswith("hatch"):
            return yy
    return None


def main(argv):
    base = argv[1] if len(argv) > 1 else "mars"
    rom = fusion_base.rom(base)
    names = L._enum(L._ref("include", "constants", "sprite.h"), "PrimarySpriteId")
    rms = L.rooms(rom)
    prim = room_primaries(rom, names)
    rows = []
    for (a, r), sps in sorted(prim.items()):
        for name, bx, by, k in sps:
            if name != "PSPRITE_CORE_X_TARGET":
                continue
            rm = rms[(a, r)]
            rest_y = (by + 1) * 64
            fl = {}
            for dx in (-1, 0, 1):
                f = floor_under(rm, bx + dx, by)
                fl[dx] = None if f is None else (f * 64 - rest_y) / 4.0
            others = sorted({n.replace("PSPRITE_", "") for n, _, _, _ in sps if n != "PSPRITE_CORE_X_TARGET"})
            rows.append({"area": a, "room": r, "list": k, "block": [bx, by], "rest": [bx * 64 + 32, rest_y],
                         "floor_px": fl, "sprites": others})
            print("%d/%-2d list %d block (%2d, %2d) rest (%4d, %4d) floor below (px) %s  %s" % (
                a, r, k, bx, by, bx * 64 + 32, rest_y, " ".join("%s" % fl[d] for d in (-1, 0, 1)),
                ", ".join(others)))
    out = os.path.join(projconfig.BUILD, "m15-core-rest")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "%s.json" % base), "w") as f:
        json.dump(rows, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
