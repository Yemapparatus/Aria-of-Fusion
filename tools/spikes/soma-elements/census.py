#!/usr/bin/env python3
"""soma-elements spike (research only): which of Fusion's sprites can appear in which area (docs/design/
m11-soma-elements.md 2).

Reads, from the user's ROMs at run time only, for each Fusion base (vanilla, mars, mars-demo): every room's three
sprite lists (RoomEntryRom +0x20 default, +0x28 first event's, +0x30 second event's; 3 bytes an enemy: y, x, spriteset
slot; mf SpriteLoadRoomSprites) through their spritesets (+0x24, +0x2C, +0x34; sSpritesetPointers, 2 bytes a slot:
sprite id, gfx row). A slot of 0x11 or more is the spriteset's (slot - 0x11) entry; below that, the slot - 1 is a
sprite id itself (exp_scale.py's reading). Prints, per area, the primary sprites that can be placed there and the rooms;
writes build/soma-elements/census-<base>.json (sprite names and room numbers only, no ROM bytes).

    python3 tools/spikes/soma-elements/census.py [CLASS ...]    # CLASS: name parts to report (default: the lead's)
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "hero-gates"))
import fusion_base  # noqa: E402
import fusion_gates as G  # noqa: E402

SPRITESETS = 0x0879ADD8     # sSpritesetPointers (tools/spikes/soma-combat/fusion_damage.py)
STATS = 0x082E4D4C          # sPrimarySpriteStats


def census(rom):
    names = G.enum_names(os.path.join(ROOT, "ref", "mf", "include", "constants", "sprite.h"), "PrimarySpriteId")
    out = {}
    for a in range(7):
        area = out.setdefault(G.AREA[a], {})
        for r in range(G.ROOMS[a]):
            e = struct.unpack_from("<I", rom, G.ROOM_PTRS - G.BASE + 4 * a)[0] - G.BASE + 0x3C * r
            for dp, so, ev in ((0x20, 0x24, None), (0x28, 0x2C, 0x25), (0x30, 0x34, 0x2D)):
                p = struct.unpack_from("<I", rom, e + dp)[0]
                if ev is not None and (rom[e + ev] == 0 or p < G.BASE):
                    continue
                if p < G.BASE:
                    continue
                data = p - G.BASE
                ss = struct.unpack_from("<I", rom, SPRITESETS - G.BASE + 4 * rom[e + so])[0] - G.BASE
                for i in range(24):
                    y, x, slot = rom[data + 3 * i: data + 3 * i + 3]
                    if y == 0xFF:
                        break
                    slot &= 0x7F
                    sid = rom[ss + 2 * ((slot - 1) % 16)] if slot > 0x10 else slot - 1
                    nm = names.get(sid, "?%02X" % sid)
                    rec = area.setdefault("0x%02X %s" % (sid, nm), [])
                    tag = r if ev is None else "%d(ev %d)" % (r, rom[e + ev])
                    if tag not in rec:
                        rec.append(tag)
    return out


def main(argv):
    want = argv or ["ZOMBIE", "ZEBESIAN", "KIHUNTER"]
    os.makedirs(os.path.join(ROOT, "build", "soma-elements"), exist_ok=True)
    for b in ("vanilla", "mars", "mars-demo"):
        try:
            rom = fusion_base.rom(b)
        except Exception as ex:  # noqa: BLE001
            print(b, "unavailable:", ex)
            continue
        c = census(rom)
        with open(os.path.join(ROOT, "build", "soma-elements", "census-%s.json" % b), "w") as f:
            json.dump(c, f, indent=1)
        print("==", b)
        for area, sp in c.items():
            for k, rooms in sorted(sp.items()):
                if any(w in k for w in want):
                    print("  %-14s %-34s rooms %s" % (area, k, rooms))


if __name__ == "__main__":
    main(sys.argv[1:])
