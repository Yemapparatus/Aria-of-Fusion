"""Sector 5's Kagos wake when Soma gains petrification (src/soma/pickups.c soma_pk_event_kago; docs/design/
m8-soma-pickups.md 22): the lead's note of 2026-11-19, "Kagos in sector 5 didn't activate after the data room. Their
activation should be tied to aquisision of petrify".

soma-kago   The hero image with --soma-pickups (as soma-canisters builds it: the bare MARS base, the hero units, the test
            unit hero-probe). One tracer session, about 15 s: New with SOMA, the probe's hand-over to the station with his
            record from Aria's player block (neither Catoblepas nor Cockatrice owned), then Fusion's room load into
            Sector 5 rooms 24 and 39, whose sprite data is the event's (event 0x3A, Fusion's ice missile download) or
            the default's, MARS's CheckEvent answering 0 always. The default data places the Kagos (sprite 0x22)
            uninfected (properties 0x1y: KagoInit's short, solid, harmless form); the event's places Sector 5 room 39's
            infected (0x2y, the tall form that hurts and throws its insects: "active"). Judged, the active Kagos in
            the rooms against those the data places (read from the image):
              - without the souls: the default's (none);
              - Cockatrice (red soul 21) put in his record: both rooms loaded again, the event's;
              - Catoblepas (blue soul 9, its nibble at byte - 1) alone instead: the same.
            Round 5 (m8-soma-pickups.md 34; the lead, 2026-11-20: "The Kagos in Sector 5 are supposed to be gone if
            you have Mandragora (PBs)"): Fusion's event 0x42 (the Power Bomb download; MARS answers it from her Power
            Bombs) picks Sector 5 room 24's second sprite data, which places no Kago, asked before its first. Room 24
            loaded again, its Kagos (sprite 0x22, any properties) counted against what each data places (read):
              - Mandragora (red soul 37) put in his record, Catoblepas taken out: the second data's (none);
              - Mandragora and Catoblepas: the second data's still (it wins over petrification);
              - neither (before the souls, step none): Kagos there (the default data places two; one is
                seen spawned).
            Round 6's playtest batch (m8-soma-pickups.md 45; the lead, 2026-11-21: Bomber Armor "another source of
            Power Bombs"): Bomber Armor (red soul 46) alone put in his record, Mandragora taken out: room 24 loaded
            again, the second data's (none).
Mutations (SOMA_KAGO_MUTATE): mars (SOMA_MUT_PK_KAGO: MARS's answer to 0x3A, as before): no active Kago with either
soul; the check fails. pb (SOMA_MUT_PK_KAGO_PB: MARS's answer to 0x42, her Power Bombs, as before round 5): room 24's
Kagos stay with Mandragora; the check fails. bomber (SOMA_MUT_PK_KAGO_NO_BOMBER: Mandragora alone answers 0x42, as
before the batch): room 24's Kagos stay with Bomber Armor; the check fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import soma_quarantine_bay as Q
from . import soma_visitor as V
from .soma_life import Play
from .soma_pickups import REC
from .soma_canisters import ARRIVAL, door_into, SEED

import crossings  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"mars": "SOMA_MUT_PK_KAGO", "pb": "SOMA_MUT_PK_KAGO_PB", "bomber": "SOMA_MUT_PK_KAGO_NO_BOMBER"}
KAGO = 0x22                                  # mf PSPRITE_KAGO
ROOMS = (24, 39)
ROOM_ENTRIES = 0x0879B8BC                    # mf sAreaRoomEntryPointers (0x3C-byte entries)
SETS = 0x0879ADD8                            # mf sSpritesetPointers (SpriteLoadSpriteset's literal pool)
COCKATRICE = ("red", 0xC0, 21)               # his record's owned nibbles (Aria's player block from +0x10)
CATOBLEPAS = ("blue", 0xF8, 9 - 1)           # blue soul 9: its nibble at byte - 1 (m9-soma-menu.md 6)
MANDRAGORA = ("red", 0xC0, 37)               # round 5: his Power Bombs (red soul 37)
BOMBER = ("red", 0xC0, 46)                   # round 6's playtest batch: Bomber Armor, his other Power Bombs
PB_ROOM = 24                                 # Sector 5 room 24: its second sprite data (event 0x42) places no Kago


def placed_active(img, room, event):
    """How many active Kagos (placed as X absorbable by Samus, properties 0x2y: mf SSP_X_ABSORBABLE_BY_SAMUS; the default
    data places them uninfected, 0x1y, which KagoInit makes the short, solid, harmless form) the room's sprite data
    places: its default data, or its first event's (event 0x3A). A placement is y, x, properties; the properties' low
    nibble, less one, modulo 16, is the set's entry (mf SpriteInitPrimary)."""
    u32 = lambda a: struct.unpack_from("<I", img, a - 0x08000000)[0]
    e = u32(ROOM_ENTRIES + 4 * 5) + 0x3C * room - 0x08000000
    if event:
        assert img[e + 0x25] == 0x3A
    sset, data = (img[e + 0x2C], u32(e + 0x28 + 0x08000000)) if event else (img[e + 0x24], u32(e + 0x20 + 0x08000000))
    p, ents = u32(SETS + 4 * sset) - 0x08000000, []
    while img[p] and len(ents) < 15:
        ents.append(img[p])
        p += 2
    data -= 0x08000000
    n = 0
    while img[data] != 0xFF:
        prop = img[data + 2] & 0x7F
        if prop > 0x10 and (prop & 0xF0) == 0x20:
            k = ((prop - 1) % 16)
            n += k < len(ents) and ents[k] == KAGO
        data += 3
    return n


def placed_all(img, room, which):
    """Every Kago (sprite 0x22, any properties) a room's sprite data places: which 0 the default's, 1 the first
    event's, 2 the second's (mf RoomEntryRom +0x20/+0x24, +0x28/+0x2C, +0x30/+0x34); with its event."""
    u32 = lambda a: struct.unpack_from("<I", img, a - 0x08000000)[0]
    e = u32(ROOM_ENTRIES + 4 * 5) + 0x3C * room - 0x08000000
    po, so, eo = ((0x20, 0x24, None), (0x28, 0x2C, 0x25), (0x30, 0x34, 0x2D))[which]
    sset, data = img[e + so], u32(e + po + 0x08000000) - 0x08000000
    p, ents = u32(SETS + 4 * sset) - 0x08000000, []
    while img[p] and len(ents) < 15:
        ents.append(img[p])
        p += 2
    n = 0
    while img[data] != 0xFF:
        k = ((img[data + 2] & 0x7F) - 1) % 16
        n += k < len(ents) and ents[k] == KAGO
        data += 3
    return n, (img[e + eo] if eo else None)


def kagos_all(t):
    """Kagos in the room, any properties."""
    spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))
    return sum(1 for i in range(24) if spr[i * Q.SPR] & 1 and spr[i * Q.SPR + 0x1D] == KAGO)


def kagos_here(t):
    """Active Kagos in the room (sprite 0x22 spawned with properties 0x2y)."""
    spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))
    return sum(1 for i in range(24) if spr[i * Q.SPR] & 1 and spr[i * Q.SPR + 0x1D] == KAGO
               and spr[i * Q.SPR + 0x2A] & 0x70 == 0x20)


def soma_kago(check="soma-kago", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_KAGO_MUTATE", "")
    img_path, info = C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                     hero_screen=True, hero_units=True, test_hooks="hero-probe", soma_pickups=SEED,
                                     defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                     **C.base_opts(base))
    img = open(img_path, "rb").read()
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["placed"] = {r: placed_active(img, r, True) for r in ROOMS}
    res["placed_default"] = {r: placed_active(img, r, False) for r in ROOMS}
    want(any(res["placed"].values()) and not any(res["placed_default"].values()),
         "the event's sprite data places no active Kago, or the default data does: %r, %r", res["placed"],
         res["placed_default"])
    res["pb_placed"] = {w: placed_all(img, PB_ROOM, w) for w in (0, 1, 2)}
    want(res["pb_placed"][2] == (0, 0x42) and res["pb_placed"][0][0] > 0, "room %d's data: %r", PB_ROOM,
         res["pb_placed"])
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = layout.load().aria_delta, {}
    t = p.t

    def nib_set(soul, on):
        _, off, i = soul
        a = REC + 0x10 + off + i // 2
        b = t.read(a, 8)
        m = 0xF0 if i & 1 else 0x0F
        t.write(a, 8, (b & ~m & 0xFF) | ((0x10 if i & 1 else 0x01) if on else 0))

    def pb_visit(tag):
        loaded = Q.load_room_from(t, 5, door_into(img, 5, PB_ROOM))
        t.run(10)
        t.shot(os.path.join(out, "pb-%s-5-%d.png" % (tag, PB_ROOM)))
        return kagos_all(t) if loaded == [5, PB_ROOM] else None

    def visit(tag):
        got = {}
        for r in ROOMS:
            loaded = Q.load_room_from(t, 5, door_into(img, 5, r))
            t.run(10)
            got[r] = kagos_here(t) if loaded == [5, r] else None
            t.shot(os.path.join(out, "%s-5-%d.png" % (tag, r)))
        return got

    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        for soul in (COCKATRICE, CATOBLEPAS, MANDRAGORA, BOMBER):
            _, off, i = soul
            block[off + i // 2] &= 0x0F if i & 1 else 0xF0
        want(p.put_record(bytes(block), 320, 80) is not None, "the probe could not write his record")
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "no arrival on the station (%r)", aid)
        res["none"] = visit("none")
        want(res["none"] == res["placed_default"], "active Kagos without petrification: %r", res["none"])
        res["pb_none"] = pb_visit("none")
        want(res["pb_none"], "room %d without Mandragora: no Kago (its default data places %r)", PB_ROOM,
             res["pb_placed"][0][0])
        nib_set(COCKATRICE, True)
        res["cockatrice"] = visit("cockatrice")
        want(res["cockatrice"] == res["placed"], "with Cockatrice: Kagos %r, the event's data places %r",
             res["cockatrice"], res["placed"])
        nib_set(COCKATRICE, False)
        nib_set(CATOBLEPAS, True)
        res["catoblepas"] = visit("catoblepas")
        want(res["catoblepas"] == res["placed"], "with Catoblepas: Kagos %r, the event's data places %r",
             res["catoblepas"], res["placed"])
        nib_set(MANDRAGORA, True)                      # round 5: Mandragora (and Catoblepas): room 24's Kagos gone
        res["pb_both"] = pb_visit("mandragora-catoblepas")
        nib_set(CATOBLEPAS, False)
        res["pb_mandragora"] = pb_visit("mandragora")
        want(res["pb_mandragora"] == 0 and res["pb_both"] == 0, "room %d with Mandragora: %r Kagos (with Catoblepas "
             "too %r), its second data (event 0x42) places none", PB_ROOM, res["pb_mandragora"], res["pb_both"])
        nib_set(MANDRAGORA, False)                     # round 6's batch: Bomber Armor alone
        nib_set(BOMBER, True)
        res["pb_bomber"] = pb_visit("bomber")
        want(res["pb_bomber"] == 0, "room %d with Bomber Armor alone: %r Kagos, its second data (event 0x42) places "
             "none", PB_ROOM, res["pb_bomber"])
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    return not problems, res


CHECKS = {"soma-kago": soma_kago}
