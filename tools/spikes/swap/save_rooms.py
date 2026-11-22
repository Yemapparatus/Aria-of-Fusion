"""Spike (lane S, round R1; docs/design/m14-swap.md 5): Fusion's save rooms and the escape.

For every room of the seven areas, which of its three sprite lists (the default, the first event's, the second
event's; mf RoomEntryRom +0x20/+0x24, +0x25 the first event, +0x28/+0x2C, +0x2D the second event, +0x30/+0x34) holds a
save pad (PSPRITE_SAVE_PAD) or the gunship (PSPRITE_GUNSHIP), and so which list Fusion loads at each event of the
final escape (mf room.c: the second list from its event on, else the first from its event on, else the default).
Prints a table and writes build/swap/save_rooms.json. Reads the user's ROMs at run time; nothing of them is written
anywhere but build/. Names come from ref/mf's headers at run time.

    python3 tools/spikes/swap/save_rooms.py            # vanilla and, when its patch file is there, mars
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import fusion_base as fbase  # noqa: E402
import projconfig  # noqa: E402
import soma_logic as SL  # noqa: E402

WANT = ("PSPRITE_SAVE_PAD", "PSPRITE_GUNSHIP", "PSPRITE_RECHARGE_PAD")
ESCAPE_EVENTS = ("EVENT_ORBIT_CHANGE_IMPLEMENTED", "EVENT_SKIPPED_BY_NOT_TALKING_TO_COMPUTER_7",
                 "EVENT_ENTERED_SHIP_ROOM", "EVENT_SA_X_KILLED_BY_OMEGA_METROID", "EVENT_ICE_BEAM_ABILITY_RECOVERED",
                 "EVENT_OMEGA_METROID_DEFEATED")


def lists(rom, area, room):
    u32 = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]  # noqa: E731
    e = u32(SL.ROOM_PTRS + 4 * area) - 0x08000000 + 0x3C * room
    out = []
    for po, so, ev in ((0x20, 0x24, None), (0x28, 0x2C, 0x25), (0x30, 0x34, 0x2D)):
        p = struct.unpack_from("<I", rom, e + po)[0]
        event = 0 if ev is None else rom[e + ev]
        ids = []
        if p >= 0x08000000:
            sp = u32(SL.SPRITESETS + 4 * rom[e + so]) - 0x08000000
            for i in range(15):
                if rom[sp + 2 * i] == 0:
                    break
                ids.append(rom[sp + 2 * i])
        placed = []
        if p >= 0x08000000:
            q = p - 0x08000000
            for i in range(24):
                y, x, slot = rom[q + 3 * i:q + 3 * i + 3]
                if y == 0xFF:
                    break
                s = slot & 0x7F
                if s > 0x10 and (s - 1) % 16 < len(ids):
                    placed.append(ids[(s - 1) % 16])
        out.append({"event": event, "valid": p >= 0x08000000, "sprites": placed})
    return out


def active(ls, event):
    """mf room.c: which list Fusion loads at `event`."""
    if ls[2]["event"] and event >= ls[2]["event"]:
        return 2
    if ls[1]["event"] and event >= ls[1]["event"]:
        return 1
    return 0


def survey(rom, names, events):
    ids = {v: k for k, v in names.items()}
    want = {ids[n]: n for n in WANT if n in ids}
    rows = []
    for a in range(7):
        for r in range(SL.ROOMS[a]):
            ls = lists(rom, a, r)
            has = [sorted({want[s] for s in li["sprites"] if s in want}) for li in ls]
            if not any(has):
                continue
            esc = {}
            for en in ESCAPE_EVENTS:
                i = active(ls, events[en])
                esc[en] = {"list": i, "has": has[i]}
            rows.append({"area": a, "room": r, "lists": [{"event": li["event"], "has": h} for li, h in zip(ls, has)],
                         "escape": esc})
    return rows


def main():
    names = SL._enum(SL._ref("include", "constants", "sprite.h"), "PrimarySpriteId")
    ev = {v: k for k, v in SL._enum(SL._ref("include", "constants", "event.h"), "Event").items()}
    events = {n: ev[n] for n in ESCAPE_EVENTS}
    out = {"events": events, "bases": {}}
    for base in ("vanilla", "mars"):
        try:
            rom = fbase.rom(base)
        except fbase.BaseError as e:
            out["bases"][base] = {"skipped": str(e)}
            continue
        rows = survey(rom, names, events)
        out["bases"][base] = rows
        print("== %s: %d rooms with a save pad, the gunship or a recharge pad" % (base, len(rows)))
        orbit = events["EVENT_ORBIT_CHANGE_IMPLEMENTED"]
        for row in rows:
            lists_s = "  ".join("%s@%d" % ("+".join(s.replace("PSPRITE_", "") for s in li["has"]) or "-", li["event"])
                                for li in row["lists"])
            e = row["escape"]["EVENT_ORBIT_CHANGE_IMPLEMENTED"]
            print("  %d/%-3d %-70s at the orbit change (%d): list %d %s" % (
                row["area"], row["room"], lists_s, orbit, e["list"],
                "+".join(s.replace("PSPRITE_", "") for s in e["has"]) or "NONE"))
    d = os.path.join(projconfig.BUILD, "swap")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "save_rooms.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
