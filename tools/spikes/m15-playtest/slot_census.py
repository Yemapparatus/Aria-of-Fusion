"""Spike (lane PC, batch 14, 2026-11-26): the sprite graphics slots each station tank room's sprite sets leave free.

The lead's playtest: "There was a broken charged swing canister pre-Mega X E-tank check in sector 6". A canister of the
station's table is drawn in the lowest sprite graphics slot the room's set leaves free (src/soma/pickups.c cn_room,
set_free_slots: each sprite of the set takes the slot it starts in and, when its graphics are longer, the slots
after it; sSpritesGraphicsLength); with none free it keeps P6's half picture. Every room with one of MARS's 103 minor
spots, every sprite set its room entry can load (the default, the first and the second, by event): the slots taken
and left free, on the vanilla ROM and the bare MARS base.

    python3 tools/spikes/m15-playtest/slot_census.py [AREA ...]
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fusion_base  # noqa: E402
import verify_roms  # noqa: E402

SETS = 0x0879ADD8                 # sSpritesetPointers (MARS's sym SpritesetPtrs; vanilla address)
ROOMS = 0x0879B8BC                # sAreaRoomEntryPointers
GFX_LEN = 0x082E4A50              # sSpritesGraphicsLength (u32 by sprite id - 0x10)
MINORS_PTR = 0x087FF004           # MARS address: the minor locations' array
NAMES = {0x10: "debug"}


def u32(b, a):
    return struct.unpack_from("<I", b, a - 0x08000000)[0]


def spriteset(rom, n):
    p = u32(rom, SETS + 4 * n) - 0x08000000
    out = []
    for j in range(15):
        sid, slot = rom[p + 2 * j], rom[p + 2 * j + 1]
        if sid == 0x00 or sid == 0xFF and slot == 0xFF:
            break
        out.append((sid, slot))
    return out


def taken(rom, entries):
    used = 0
    for sid, slot in entries:
        if sid < 0x10 or sid == 0x10:
            continue
        n = (u32(rom, GFX_LEN + 4 * (sid - 0x10)) + 0x7FF) >> 11
        for s in range(slot & 7, min(8, (slot & 7) + n)):
            used |= 1 << s
    return used


def room_sets(rom, area, room):
    e = u32(rom, ROOMS + 4 * area) - 0x08000000 + 0x3C * room
    sets = [("default", rom[e + 0x24], 0)]
    if rom[e + 0x25]:
        sets.append(("first", rom[e + 0x2C], rom[e + 0x25]))
    if rom[e + 0x2D]:
        sets.append(("second", rom[e + 0x34], rom[e + 0x2D]))
    return sets


def main():
    areas = [int(a) for a in sys.argv[1:]] or list(range(7))
    mars = fusion_base.rom("mars")
    van = verify_roms.verified_rom("fusion")
    arr = u32(mars, MINORS_PTR) - 0x08000000
    rooms = sorted({(mars[arr + 16 * i], mars[arr + 16 * i + 1]) for i in range(103)})
    for area, room in rooms:
        if area not in areas:
            continue
        for tag, rom in (("vanilla", van), ("mars", mars)):
            for which, n, ev in room_sets(rom, area, room):
                ent = spriteset(rom, n)
                used = taken(rom, ent)
                free = [s for s in range(8) if not used >> s & 1]
                flag = "  <-- none free" if not free else ("  <-- one free" if len(free) == 1 else "")
                print("%d/%-3d %-7s %-7s set 0x%02X (event %2d): free %s  [%s]%s" % (
                    area, room, tag, which, n, ev, free, " ".join("%02X@%d" % e for e in ent), flag))


if __name__ == "__main__":
    main()
