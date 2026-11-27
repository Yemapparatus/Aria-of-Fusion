"""The compass in every castle room (batch 16, lane C; the lead, 2026-11-27: "I lost my soul compass in Stormy Towers";
docs/design/m15-compass.md 9).

compass-rooms   The compass check's image (compass.py: the bare MARS base, the hero units, both playtest tables,
                --one-pool and seed 1 given to the seed-region writers with the compass check's places added). Every
                castle room by Aria's room request, the hero placed at (0x80, 0x60) with the camera at the room's
                corner (04-00: (170, 20), the camera 100 px down, castle_sky.py's place): four sessions of New as SOMA (sectors 0-3, 4-6, 7-8, 9-11; his HP held full, so that no fall
                ends a session), and one of New as SAMUS (the probe's hand-over to Sector 1's west tube and LEFT
                through its crossing into the castle) over the rooms of SKY. A room's scene is gone through with A (its
                lines) and START as a player would; no request is made while a door's transition runs (gEwramData+0x64 not 1).
                A scene the check's own request cut short (a player cannot leave a room while its scene runs) leaves
                Aria's scene hold and hidden HP display (gEwramData+0x42C bits 0 and 5) set in every room after it:
                the check clears them once the hero is controllable in the next room, as the scene's own end does.
                In each room, once the HUD stands as in play (gEwramData+0x64 1, BG0CNT 0x1C00, BG0 on, the HP
                display not hidden: gEwramData+0x42C bit 5; Aria's own conditions for drawing it), it is judged:
                  - the compass's cells (6, 3) and (7, 3) name two consecutive BG0 tiles in palette row 13 whose
                    pixels are the number wanted, drawn as compass.py draws it from the ROM's small font: the seed's
                    counted locations of the room's area (compass.py's count, placed by the vanilla Aria ROM's own room
                    lists) less those Aria's collected flags say are taken;
                  - for Soma, the mark's cell (4, 3) names the tile before them, holding his set's letter
                    (soma_menu_r5.castle_glyph, from the ROM's font);
                  - in a room of SKY (BG2 a mode-1 affine layer of 8-bit tiles on char base 0: measured by
                    tools/spikes/c16-compass/sweep.py and tiles.py, the Stormy Towers' 04-00 and 04-10 among them),
                    BG2 is so, and from the room's request to its judging no store of our code (PC 0x09000000 on:
                    the units, the kernel) reaches the sky's tiles under the first place (VRAM
                    0x06000700-0x0600075F: tiles 0x38-0x3A).
Judged: every judged room right; every room of SKY judged, for each hero (but 11-40, Chaos's, whose scene hides the
HUD); at least MIN_JUDGED of the 343 judged for
Soma (the rest are scenes or a door's transition at the reading). Before batch 16 the sky rooms showed nothing (PA's
test of batch 14 kept the mark and the compass off the sky by drawing nothing there).

Mutations (COMPASS_ROOMS_MUTATE, each must make the check fail):
  sky-none   ARIA_MUT_CP_SKY_NONE: nothing where an affine layer lies on char base 0 (as before batch 16).
  sky-low    ARIA_MUT_CP_SKY_LOW: there too the first place (tiles 0x38-0x3A), over the sky's tiles.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py). About a minute.
"""
import json
import os

from . import _common as C
from . import aria_save as AS
from . import compass as CP
from . import frontend_common as F
from . import soma_menu_r5 as R5
from .crossing_progress import aria_room_request
from .demo_world import a_room
from .foreign_items import aria_in_play, TUBE_ROOM
from .soma_life import Play

import aria_doors  # noqa: E402
import layout  # noqa: E402
import verify_roms  # noqa: E402

BASE = CP.BASE
MUT_DEFINES = {"sky-none": "ARIA_MUT_CP_SKY_NONE", "sky-low": "ARIA_MUT_CP_SKY_LOW"}
SKY = ((4, 0), (4, 10), (5, 14), (6, 4), (6, 5), (6, 10), (6, 12), (6, 13), (6, 14), (6, 21), (6, 22), (6, 25),
       (7, 37), (11, 0), (11, 7), (11, 20), (11, 32), (11, 33), (11, 34), (11, 35), (11, 38), (11, 39), (11, 40))
HUD_OFF = ((11, 40),)        # Chaos's room: its scene hides the HUD (measured, both heroes); not judged
PARTS = ((0, 1, 2, 3), (4, 5, 6), (7, 8), (9, 10, 11))
MIN_JUDGED = 300
AT = (0x80, 0x60, 0)          # the hero's place (x, y on screen) and the camera's y
AT_ROOM = {(4, 0): (170, 20, 100)}   # 04-00: (0x80, 0x60) is in its door to 04-01 (castle_sky.py's place)
E64, HUD_FLAGS = 0x02000064, 0x0200042C
SKY_TILES = (0x06000700, 0x06000760)
MARK_CELL = (4, 3)


def mutation():
    m = os.environ.get("COMPASS_ROOMS_MUTATE", "")
    if m and m not in MUT_DEFINES:
        raise ValueError("COMPASS_ROOMS_MUTATE must be one of %s" % ", ".join(MUT_DEFINES))
    return m


def standing(t):
    """The HUD stands as in play: Aria's own conditions for its HP display (play, BG0 the HUD's, its flag clear)."""
    d = t.read(0x04000000, 16)
    return (t.read(E64, 8) == 1 and t.read(0x04000008, 16) == 0x1C00 and d & 0x100
            and not t.read(HUD_FLAGS) & 0x20)


def sky_layer(t):
    """BG2 an affine layer (mode 1) on char base 0, shown or set up (05-14's and 11-32's is set up, not shown: its
    tiles fill char base 0 all the same)."""
    d, c = t.read(0x04000000, 16), t.read(0x0400000C, 16)
    return (d & 7) == 1 and ((d & 0x400) or c) and ((c >> 2) & 3) == 0


def cell(t, x, y):
    return t.read(CP.BG0_MAP + 2 * (y * 32 + x), 16)


def shown(t, rom):
    """(number or None, first tile or None, facts): the compass's cells must name consecutive tiles in row 13."""
    c0, c1 = cell(t, *CP.CELL), cell(t, CP.CELL[0] + 1, CP.CELL[1])
    got = {"cells": ["0x%04X" % c0, "0x%04X" % c1]}
    k = c0 & 0x3FF
    if c0 >> 12 != CP.ROW or c1 != c0 + 1 or not k:
        return None, None, got
    pal = [t.read(CP.BG_PAL + CP.ROW * 32 + 2 * i, 16) for i in range(16)]
    words = list(__import__("struct").unpack("<16I", bytes(t.mem(0x06000000 + k * 32, 64))))
    for v in range(100):
        if CP.castle_glyphs(rom, pal, v) == words:
            return v, k, got
    return None, k, got


def settle(t):
    for _ in range(40):
        if t.read(E64, 8) == 1 and AS.controllable(t):
            return True
        t.run(10)
    return False


def visit(t, sector, room, soma, watch_path=None, pressed=0):
    """The room request, the wait, a scene gone through; returns (whether the HUD stands, whether a scene's flags
    left behind were cleaned up, the presses a scene here took). pressed: the presses the previous room's scene took."""
    settle(t)
    # A scene still running when the check leaves its room (a player cannot leave a room while its scene runs) is cut
    # short by the request and leaves Aria's scene hold and hidden HP display (gEwramData+0x42C bits 0 and 5) set in
    # every room after it: cleared once the hero is controllable in the next room, as the scene's own end clears them.
    cut = (not AS.controllable(t) and bool(t.read(HUD_FLAGS) & 0x20)) or pressed > 0
    left = False
    if soma:
        t.write(AS.MAXHP, 16, 999)
        t.write(AS.HP, 16, 999)
    if watch_path:
        t.cmd("watch 0x%08X 0x%08X %s" % (SKY_TILES[0], SKY_TILES[1], watch_path))
    x, y, cy = AT_ROOM.get((sector, room), AT)
    aria_room_request(t, sector, room, x, y)
    t.write(0x020003FC, 32, cy << 16)
    t.run(20)
    settle(t)
    if cut and AS.controllable(t) and t.read(HUD_FLAGS) & 0x21:
        t.write(HUD_FLAGS, 32, t.read(HUD_FLAGS) & ~0x21)
        left = True
    presses = 0
    for k in range(120):                     # a scene: its lines advanced with A, START now and then (skips)
        if AS.controllable(t):
            break
        if t.read(E64, 8) == 1:
            presses += 1
            t.keys("START" if k % 4 == 3 else "A")
            t.run(2)
            t.keys("none")
            t.run(8)
        else:
            t.run(10)
    t.run(40)
    return standing(t), left, presses


def compass_rooms(check="compass-rooms"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = mutation()
    path, spec, ids = CP.seedspec(out)
    o = dict(C.base_opts(BASE))
    o.update(units="all", front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
             samus_pickups=CP.castle_seed(out), soma_pickups="seeds/soma-pickups.json", one_pool=True,
             defines={MUT_DEFINES[mut]: 1} if mut else None, seed_tables=path)
    img, info = C.build_variant("compass-rooms" + ("-" + mut if mut else ""), **o)
    img_bytes = open(img, "rb").read()
    rom = verify_roms.verified_rom("aria")
    castle, station, cem = CP.counted(spec, img_bytes)
    mark_glyphs = {}
    problems, rooms = [], {}
    res = {"base": BASE, "mutation": mut or None, "rooms": rooms}

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    last = {"presses": 0}

    def judge(t, hero, sector, room, watch_path, session):
        key = "%s %s %02d-%02d" % (hero, session, sector, room)
        ok, left, last["presses"] = visit(t, sector, room, hero == "soma", watch_path, last["presses"])
        if watch_path:
            t.cmd("watch off")
        r = rooms[key] = {"room": list(a_room(t)), "standing": bool(ok)}
        if left:
            r["scene_cut_before"] = True
        if not ok:
            r["why"] = {"e64": t.read(E64, 8), "ctl": AS.controllable(t), "bg0cnt": "0x%04X" % t.read(0x04000008, 16),
                        "dispcnt": "0x%04X" % t.read(0x04000000, 16), "hud_hidden": bool(t.read(HUD_FLAGS) & 0x20)}
        if (sector, room) in SKY:
            r["sky_layer"] = bool(sky_layer(t))
            every = [ln.split() for ln in open(watch_path)] if watch_path and os.path.exists(watch_path) else []
            ours = sorted({f[1] for f in every if int(f[1], 16) >= 0x09000000})
            r["our_stores_on_sky"] = len([f for f in every if int(f[1], 16) >= 0x09000000])
            want(not ours, "%s: %d stores of ours into the sky's tiles 0x%08X-0x%08X (pc %r)", key,
                 r["our_stores_on_sky"], SKY_TILES[0], SKY_TILES[1] - 1, ours[:4])
        if not ok:
            return False
        area, n = CP.want_castle(t, castle, cem)
        v, k, got = shown(t, rom)
        r.update({"area": area, "want": n, "shown": v, "tile": k and "0x%03X" % k, "cells": got["cells"]})
        want(v == n, "%s (in %02d-%02d): the compass shows %r, wanted %r (%r)", key, r["room"][0], r["room"][1], v,
             n, got)
        if hero == "soma" and k:
            m = cell(t, *MARK_CELL)
            px = R5.tile_nibbles(t.mem(0x06000000 + (m & 0x3FF) * 32, 32))
            if not mark_glyphs:
                for ch in "AB":
                    mark_glyphs[ch] = R5.castle_glyph(img_bytes, t, ch)[0]
            r["mark"] = "0x%04X" % m
            r["mark_letter"] = next((ch for ch, g in mark_glyphs.items() if g == px), None)
            want(m == (CP.ROW << 12 | (k - 1)) and r["mark_letter"] is not None,
                 "%s: the mark's cell is 0x%04X (wanted 0x%04X) holding %r", key, m, CP.ROW << 12 | (k - 1),
                 r["mark_letter"])
        return True

    judged = {"soma sweep": 0, "soma sky": 0, "samus sky": 0}

    def sky_session(hero):
        last["presses"] = 0
        p = Play(img, out, "tmp-%s-sky" % hero)
        t = p.t
        try:
            if hero == "soma":
                aid = p.new(soma=True)
                want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
            else:
                aid = p.new(soma=False)
                want(aid is not None and p.fusion_lit(), "New as Samus did not reach the station (%r)", aid)
                aid = p.exit_to(TUBE_ROOM)
                want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in Sector 1's tube room (%r)", aid)
                t.keys("LEFT")
                aid = F.catch_entry(t, 400)
                t.keys("none")
                want(aid is not None and aid & 0x8000 and aria_in_play(t), "LEFT made no crossing into the castle (%r)",
                     aid)
            for s, r in SKY:
                if judge(t, hero, s, r, os.path.join(out, "watch-%s-%02d-%02d.txt" % (hero, s, r)), "sky"):
                    judged[hero + " sky"] += 1
                if (s, r) in ((4, 0), (4, 10), (6, 4), (11, 0)):
                    t.shot(os.path.join(out, "%s-%02d-%02d.png" % (hero, s, r)))
        finally:
            t.close()

    sky_session("soma")
    sky_session("samus")
    for part in PARTS:
        last["presses"] = 0
        p = Play(img, out, "tmp-soma-%d" % part[0])
        t = p.t
        try:
            aid = p.new(soma=True)
            want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
            for s in part:
                for r in range(aria_doors.ROOM_COUNTS[s]):
                    wp = os.path.join(out, "watch-sweep-%02d-%02d.txt" % (s, r)) if (s, r) in SKY else None
                    if judge(t, "soma", s, r, wp, "sweep"):
                        judged["soma sweep"] += 1
        finally:
            t.close()
    res["judged"] = judged
    for hero in ("soma", "samus"):
        for s, r in SKY:
            if (s, r) in HUD_OFF:
                continue
            x = rooms.get("%s sky %02d-%02d" % (hero, s, r), {})
            want(x.get("standing") and x.get("room") == [s, r] and x.get("sky_layer"),
                 "%s %02d-%02d: a sky room not judged (%r)", hero, s, r, x)
    want(judged["soma sweep"] >= MIN_JUDGED, "only %d rooms judged in Soma's sweep (at least %d wanted)",
         judged["soma sweep"], MIN_JUDGED)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"compass-rooms": compass_rooms}
