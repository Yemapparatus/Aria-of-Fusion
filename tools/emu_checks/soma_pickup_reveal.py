"""A hidden tank revealed shows its own spot's picture (src/fusion/tank_index.c fusion_mars_reveal_slot;
docs/design/m8-soma-pickups.md 21): the lead's note of 2026-11-19, "The mind up in sector 5 near the mimic tank is
missing its graphic".

soma-pickup-reveal   The hero image with --soma-pickups (as soma-canisters builds it: the bare MARS base, the hero units,
                     the test unit hero-probe). One tracer session, about 15 s: New with SOMA, his record from Aria's
                     player block with Mandragora (red soul 37) owned and equipped and MP 200, the probe's hand-over to
                     the station, Fusion's room load into Sector 5 room 12 (its Mimic's room). The seed's Mind Up is
                     MARS's hidden Energy Tank at block (3, 10), in the floor under two breakable blocks, its room's
                     tank slot 0 (MARS's RevealTank takes slot 1 for a hidden Energy Tank: the patcher's clip value for
                     that kind). The room's Mimic (an X as an Energy Tank, waiting on the floor at block 6) is put
                     away so that it does not hurt him while he throws. Soma stands on the floor at block 6 facing left and throws Mandragora (UP+B): its
                     scream runs Fusion's block code with the power bomb's action over its box (combat.c
                     mandragora_step), which reveals the tank through MARS's RevealTank. Judged: the block's clipdata
                     goes from the hidden Energy Tank (0x65) to 0x801C + 0 and its BG1 to MARS's alternate metatile 0x53
                     + 0, the slot the location is in; that slot is the unit's (Px.slots) and its tiles are Aria's Mind
                     Up icon (its record's icon, cut from Aria's sheet in the image as cvaos sub_0801232C cuts it),
                     before and 60 frames after the reveal; then he walks onto it and gets the Mind Up.
Mutation (SOMA_REVEAL_MUTATE=mars, FUSION_MUT_REVEAL_SLOT: MARS's slot, as before): clipdata 0x801D and the block
drawn from slot 1, which holds nothing; the check fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import soma_quarantine_bay as Q
from . import soma_visitor as V
from .soma_life import Play
from .soma_pickups import decode, PK, REC
from .soma_canisters import ARRIVAL, door_into, minor_index, ROOM_TANKS, PX, SEED
from .soma_pickup_pictures import aria_icon, icon_of

import crossings  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"mars": "FUSION_MUT_REVEAL_SLOT"}
AREA, ROOM, BX, BY = 5, 12, 3, 10
STAND = 6                                   # the block he stands over (the floor is row 10, free above to column 9)
MANDRAGORA, MD_BYTE = 37, 38                # red soul 37, its equipped byte (soma-mandragora's)
SLOT_VRAM = 0x06004A00
HIDDEN_ENERGY = 0x65                        # mf CLIPDATA_HIDDEN_ENERGY_TANK's value in the room's clipdata (read)
MIMIC = 0xAD                                # mf PSPRITE_MIMIC_ENERGY_TANK


def soma_pickup_reveal(check="soma-pickup-reveal", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REVEAL_MUTATE", "")
    img_path, info = C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                     hero_screen=True, hero_units=True, test_hooks="hero-probe", soma_pickups=SEED,
                                     defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                     **C.base_opts(base))
    img = open(img_path, "rb").read()
    delta = layout.load().aria_delta
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    seed = SP.load(SEED)
    gets = SP.resolve_gets(seed, SP.aria_rom())
    row = [g for s, g in zip(seed["spots"], gets) if (s["area"], s["room"], s.get("x"), s.get("y")) == (AREA, ROOM, BX, BY)]
    want(len(row) == 1 and len(row[0]) == 1 and row[0][0][0] == "item", "the seed's row at 5/12 (3, 10): %r", row)
    kind, n = row[0][0] if row and row[0] else ("item", 0)
    icon = aria_icon(img, delta, icon_of(img, delta, kind, n))
    name = SP.names(SP.aria_rom())[kind][n]
    res["thing"] = name
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = delta, {}
    t = p.t
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0D] = MD_BYTE
        block[0xC0 + MANDRAGORA // 2] |= 1 << (4 * (MANDRAGORA & 1))
        block[0x24:0x26] = (200).to_bytes(2, "little")
        want(p.put_record(bytes(block), 320, 200) is not None, "the probe could not write his record")
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "no arrival on the station (%r)", aid)
        door = door_into(img, AREA, ROOM)
        res["loaded"] = Q.load_room_from(t, AREA, door)
        want(res["loaded"] == [AREA, ROOM], "not in Sector 5 room 12: %r", res["loaded"])
        t.run(20)
        idx = minor_index(img, AREA, ROOM, BX, BY)
        k = [j for j in range(3) if t.read(ROOM_TANKS + 4 * j + 2, 8) == idx]
        res["idx"], res["slot"] = idx, k
        want(k == [0], "the location %r is not in the room's tank slot 0 alone: %r", idx, k)
        k = k[0] if k else 0
        res["before"] = {"clip": Q.block(t, 0x18, BX, BY),
                         "bg1": Q.block(t, 0x08, BX, BY), "px_slots": t.read(PX, 8)}
        want(res["before"]["clip"] == HIDDEN_ENERGY, "the spot is not the hidden Energy Tank before: %r", res["before"])
        want(res["before"]["px_slots"] >> k & 1 and bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80)) == icon,
             "the unit's slot %d does not hold the %s icon before the reveal", k, name)
        spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))      # the room's Mimic (0xAD) waits at block (6, 10), where he
        mim = [i for i in range(24) if spr[i * Q.SPR] & 1 and spr[i * Q.SPR + 0x1D] == MIMIC]   # stands: put away
        for i in mim:
            t.write(Q.SPRITES + Q.SPR * i, 16, 0)
        res["mimic_slots"] = mim
        want(len(mim) == 1, "the room's Mimic not found: %r", mim)
        t.write(Q.F_X, 16, STAND * 64 + 32)
        t.write(Q.F_Y, 16, BY * 64 - 1)
        t.keys("LEFT")
        t.run(1)
        t.keys("none")
        t.run(20)
        t.keys("UP+B")
        revealed = None
        for f in range(90):
            if f == 4:
                t.keys("none")
            t.run(1)
            if revealed is None and Q.block(t, 0x18, BX, BY) != HIDDEN_ENERGY:
                revealed = f
        t.run(60)
        after = {"clip": Q.block(t, 0x18, BX, BY), "bg1": Q.block(t, 0x08, BX, BY), "px_slots": t.read(PX, 8),
                 "revealed_at": revealed, "slot_tiles_icon": bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80)) == icon,
                 "slot1_tiles_zero": not any(t.mem(SLOT_VRAM + 0x80, 0x80))}
        res["after"] = after
        t.shot(os.path.join(out, "S-revealed.png"))
        want(revealed is not None, "Mandragora's scream did not reveal the hidden tank")
        want(after["clip"] == 0x801C + k and after["bg1"] == 0x53 + k,
             "the revealed block names slot %d, not the location's slot %d: clip %04x, BG1 %04x",
             (after["clip"] - 0x801C) & 0xFFFF, k, after["clip"], after["bg1"])
        want(after["px_slots"] >> k & 1 and after["slot_tiles_icon"],
             "slot %d does not hold the %s icon 60 frames after the reveal", k, name)
        rec0 = bytes(t.mem(REC + 0x10, 0x190))
        t.write(Q.F_X, 16, BX * 64 + 32)
        t.write(Q.F_Y, 16, (BY + 1) * 64 - 1)
        text = None
        for f in range(400):
            t.run(1)
            spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))
            if text is None and any(spr[i * Q.SPR] & 1 and spr[i * Q.SPR + 0x1D] == 0x21
                                    and spr[i * Q.SPR + 0x24] == 0x18 for i in range(24)):
                text = decode([t.read(PK + 0x10 + 2 * i, 16) for i in range(56)])
                t.shot(os.path.join(out, "S-box.png"))
            t.keys("A" if text is not None and f % 20 == 10 else "none")
        t.keys("none")
        rec1 = bytes(t.mem(REC + 0x10, 0x190))
        res["text"] = text
        res["count"] = [rec0[0x38 + n], rec1[0x38 + n]]
        want(text is not None and text[0] == name and res["count"][1] == min(9, res["count"][0] + 1),
             "the revealed spot did not give the %s: box %r, count %r", name, text, res["count"])
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    return not problems, res


CHECKS = {"soma-pickup-reveal": soma_pickup_reveal}
