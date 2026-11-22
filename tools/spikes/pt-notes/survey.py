#!/usr/bin/env python3
"""Spike (research only): lane PT's survey of the lead's playtest notes of 2026-11-21 ("the generator's eight
questions; playtest notes", 00-lead-directives.md) in the playtest image's real rooms.

    python3 tools/spikes/pt-notes/survey.py chrono [AREA:ROOM ...]   # Chronomage thrown in each room; what moves
    python3 tools/spikes/pt-notes/survey.py list   [AREA:ROOM ...]   # the sprites of each room after its load
    SID=0xB4 python3 tools/spikes/pt-notes/survey.py engage 5:46      # beside a sprite SID until it shoots, then Chronomage
    python3 tools/spikes/pt-notes/survey.py ridley 1:27               # Red Minotaur in Ridley's fight: slots, tiles, rows
    python3 tools/spikes/pt-notes/survey.py ghost 1:18                # Giant Ghost; the Hippogryph into two pirates
    SID=0x73 DX=-80 python3 tools/spikes/pt-notes/survey.py reflect 1:18   # the ghost against a sprite's shots
    SOUL=38 python3 tools/spikes/pt-notes/survey.py gate 1:14         # a red soul thrown beside a wave gate
    python3 tools/spikes/pt-notes/survey.py samusgate                 # Samus: her Power Bomb, then her beam, at room 14's gate
DEFINES="NAME=1 ..." builds the image with unit defines (a mutation's old behaviour).

The image is soma-boss's (make samus-mode's: the bare MARS base, both hero units, the mode's starts, links and
pickups); one tracer session: New as Soma (New as Samus for samusgate), Mina's Yes, the release in the docking bay,
then each room loaded through one of its own doors (soma_boss.warp). Writes build/pt-notes/<what>.json (sprite ids,
poses and places only). Results: docs/design/m8-soma-souls.md 43.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "pt-notes")
CMB = 0x03006200
SOMA_HP, SOMA_MP = 0x03006030, 0x03006032
CHRONO = 55
PRE = int(os.environ.get("PRE", "60"))          # frames between the first step and the throw
SG = 0x03006EA0
DEFINES = dict(x.split("=") for x in os.environ.get("DEFINES", "").split() if "=" in x)

PIRATE_ROOMS = ["1:18", "1:21", "1:8", "1:16", "1:35", "1:22", "1:25", "1:51", "0:50", "0:51", "4:17", "5:15",
                "5:28", "5:36", "5:45", "5:46", "1:38", "4:5"]


def image():
    sm = json.load(open(os.path.join(ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json", soma_pickups=B.PK_SEED))
    C.set_out(os.path.join(OUT, "test"))
    tag = "".join("-%s%s" % (k, v) for k, v in sorted(DEFINES.items()))
    img, _ = C.build_variant("pt-survey" + tag, units="all", front_end=True, hero_screen=True, hero_units=True,
                             links=sm["links"], defines={k: int(v) for k, v in DEFINES.items()} or None, **opts)
    return img


def door_to(area, room):
    rom = fusion_base.rom("mars")
    return next(d for d in fusion_doors.doors(rom, area) if d["room"] == room)["index"]


def snap(t):
    return {s["i"]: (s["id"], s["sec"], s["pose"], s["x"], s["y"]) for s in B.sprites(t)}


def chrono(t, room):
    """Chronomage thrown where he arrives; every sprite's id, pose and place on each frame of the stop."""
    t.write(SOMA_HP, 16, 9999)
    t.write(CMB + 5, 8, CHRONO)
    t.write(SOMA_MP, 16, 300)
    x0 = t.read(B.F_X, 16)
    t.keys("RIGHT" if x0 < 400 else "LEFT")       # (the release's pose, facing the screen, ends when he moves)
    t.run(3)
    t.keys("none")
    for _ in range(PRE):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
    t.keys("UP+B")
    t.run(1)
    t.run(1)
    t.keys("none")
    dbg = {"cmb": list(t.mem(CMB, 16)), "slots": [t.read(CMB + 0x28 + 0x18 * k, 8) for k in range(6)],
           "fpose": t.read(0x03001245, 8), "soma": list(t.mem(0x03006000, 4)), "mp": t.read(SOMA_MP, 16)}
    print("dbg", dbg)
    rows = []
    for f in range(320):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        rows.append((f, t.read(SG, 8), snap(t)))
    first = rows[8][2]
    moved = {}
    for f, mode, sn in rows[8:290]:
        for i, v in sn.items():
            if i in first and first[i] != v and i not in moved:
                moved[i] = {"frame": f, "was": first[i], "now": v, "mode": mode}
            if i not in first and i not in moved:
                moved[i] = {"frame": f, "new": v, "mode": mode}
    return {"room": room, "sprites0": first, "moved": moved, "modes": sorted({m for _, m, _ in rows[8:290]})}


def put(t, x, y):
    """Him at Fusion sub-pixels (x, y), still (soma_fixes_1119b.put)."""
    t.write(B.F_X, 16, x)
    t.write(B.F_Y, 16, y)
    t.write(0x03006004, 32, x << 8)
    t.write(0x03006008, 32, y << 8)
    t.write(0x03006010, 32, 0)


def engage(t, room, sid, dx=160):
    """He put dx sub-pixels beside the first sprite `sid` on its floor; once a secondary sprite of its slot (its shot) is
    out, Chronomage: the pirate's and its shots' places and poses through the stop."""
    x0 = t.read(B.F_X, 16)
    t.keys("RIGHT" if x0 < 400 else "LEFT")
    t.run(3)
    t.keys("none")
    pr = B.find(t, sid)
    if pr is None:
        return {"room": room, "none": sid, "sprites": snap(t)}
    put(t, pr["x"] + dx, pr["y"])
    shot = None
    for f in range(400):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        sh = [s for s in B.sprites(t) if s["sec"] and t.read(B.SPRITES + 0x38 * s["i"] + 0x23, 8) == pr["i"]]
        if sh:
            shot = f
            break
    t.write(CMB + 5, 8, CHRONO)
    t.write(SOMA_MP, 16, 300)
    t.keys("UP+B")
    t.run(2)
    t.keys("none")
    rows = []
    for f in range(300):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        rows.append((f, t.read(SG, 8), snap(t)))
    first = rows[6][2]
    moved = {}
    for f, mode, sn in rows[6:290]:
        for i, v in sn.items():
            if i in first and first[i] != v and i not in moved:
                moved[i] = {"frame": f, "was": first[i], "now": v, "mode": mode}
    return {"room": room, "pirate": pr, "shot_after": shot, "sprites0": first, "moved": moved,
            "modes": sorted({m for _, m, _ in rows[6:290]})}


def oam_use(t):
    """OBJ tiles and palette rows the hardware OAM uses (entries not hidden)."""
    o = bytes(t.mem(0x07000000, 1024))
    tiles, rows = set(), set()
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(o[8 * i + 2 * j:8 * i + 2 * j + 2], "little") for j in range(3))
        if (a0 & 0x300) == 0x200:
            continue
        tiles.add(a2 & 0x3FF)
        rows.add(a2 >> 12)
    return sorted(tiles), sorted(rows)


def ridley(t, room):
    """Ridley's room: the set's slots, Ridley's tiles and rows, then Red Minotaur thrown: the axe's slot, and which of
    Ridley's tiles (0x200-0x3FF) and colours (rows 8-15) are not what they were after the axe."""
    r = {"room": room}
    t.write(SOMA_HP, 16, 9999)
    t.keys("LEFT")
    t.run(70)
    t.keys("none")
    for i in range(900):
        t.write(SOMA_HP, 16, 9999)
        rd = B.find(t, 0xCB)
        if rd and not rd["st"] & 0x8000:
            break
        t.run(1)
    r["ridley_after"] = i
    t.run(60)
    r["set"] = [list(t.mem(0x03000680, 15)), list(t.mem(0x0300068F, 15))]
    r["oam"] = oam_use(t)
    vr0, pal0 = bytes(t.mem(0x06014000, 0x4000)), bytes(t.mem(0x05000300, 0x100))
    t.write(CMB + 5, 8, int(os.environ.get("SOUL", "48")))
    t.write(SOMA_MP, 16, 300)
    t.keys("UP+B")
    t.run(2)
    t.keys("none")
    slots = []
    for f in range(140):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        slots.append(t.read(0x03006EC0, 8))
        if f == 40:
            r["oam40"] = oam_use(t)
    vr1, pal1 = bytes(t.mem(0x06014000, 0x4000)), bytes(t.mem(0x05000300, 0x100))
    r["axe_slots"] = sorted(set(slots))
    r["tiles_changed"] = sorted({0x200 + i // 32 for i in range(0, 0x4000, 32) if vr0[i:i + 32] != vr1[i:i + 32]})
    r["colours_changed"] = sorted({8 + i // 32 for i in range(0, 0x100, 2) if pal0[i:i + 2] != pal1[i:i + 2]})
    t.shot(os.path.join(OUT, "ridley-after.png"))
    return r


REC = 0x0203E800
BLUE, BLUE_OWN = REC + 0x10 + 0x0E, REC + 0x10 + 0xF8
GHOST = 6
GUARD = 0x030061C4
SOMA_ABIL = 0x03006022
EL_SCREWS = 0x03006D5A
GR = 0x03006E48


def ghost_on(t):
    t.write(BLUE_OWN + GHOST // 2, 8, t.read(BLUE_OWN + GHOST // 2, 8) | (1 << (4 * (GHOST & 1))))
    t.write(BLUE, 8, GHOST)
    t.write(GUARD + 1, 8, GHOST)
    t.write(GUARD, 8, 0)
    t.write(SOMA_MP, 16, 300)
    t.run(2)
    t.keys("R")
    t.run(2)
    t.keys("none")
    t.run(12)
    return t.read(GUARD, 8), t.read(GUARD + 1, 8)


CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth


def open_spot(t, air=9):
    """A floor cell with `air` empty cells above it (clip 0) and empty cells beside them, nearest to him: his feet's
    place there (Fusion sub-pixels)."""
    base, w = t.read(CLIP[0], 32), t.read(CLIP[1], 16)
    h = t.read(0x030000A2, 16)
    cells = t.mem(base, 2 * w * h)
    c = lambda x, y: int.from_bytes(cells[2 * (y * w + x):2 * (y * w + x) + 2], "little") if 0 <= x < w and 0 <= y < h else 1  # noqa: E731
    hx, hy = t.read(B.F_X, 16) // 64, t.read(B.F_Y, 16) // 64
    best = None
    for y in range(air + 1, h - 1):
        for x in range(2, w - 2):
            if c(x, y) and all(c(x + dx, y - k) == 0 for k in range(1, air + 1) for dx in (-1, 0, 1)) and c(x - 1, y) and c(x + 1, y):
                d = abs(x - hx) + abs(y - hy)
                if best is None or d < best[0]:
                    best = (d, x, y)
    if best is None:
        return None
    return best[1] * 64 + 32, best[2] * 64 - 1


def sprite_at(t, i, x, y):
    t.write(B.SPRITES + 0x38 * i + 4, 16, x & 0xFFFF)
    t.write(B.SPRITES + 0x38 * i + 2, 16, y & 0xFFFF)


def ghost(t, room):
    """Giant Ghost out; two of the room's ground Zebesians put over him (the second a copy of the first in a free
    slot), held there; UP+L, the Hippogryph: his HP, the kills. Then a Zebesian put 5 blocks before him, facing him:
    its beams against the ghost."""
    r = {"room": room}
    x0 = t.read(B.F_X, 16)
    t.keys("RIGHT" if x0 < 400 else "LEFT")
    t.run(3)
    t.keys("none")
    t.run(20)
    r["ghost"] = ghost_on(t)
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 0x10)
    zb = B.find(t, 0x73) or B.find(t, 0xB4) or B.find(t, 0xA2)
    if zb is None:
        r["none"] = B.sprites(t)
        return r
    i0 = zb["i"]
    free = next(i for i in range(24) if not t.read(B.SPRITES + 0x38 * i, 16) & 1)
    t.write(B.SPRITES + 0x38 * free, 32, 0)
    for o in range(0, 0x38, 4):
        t.write(B.SPRITES + 0x38 * free + o, 32, t.read(B.SPRITES + 0x38 * i0 + o, 32))
    spot = open_spot(t)
    r["spot"] = spot
    if spot:
        put(t, *spot)
        t.run(10)
    hx, hy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
    top = t.read(B.SPRITES + 0x38 * i0 + 0x0A, 16)
    top = top - 0x10000 if top & 0x8000 else top
    gap = int(os.environ.get("GAP", "40")) * 4
    places = {i0: (hx, hy - 28 * 4 - 8 * 4), free: (hx + int(os.environ.get("DX2", "0")) * 4, hy - 28 * 4 - 8 * 4 + top - gap)}
    hp0 = 9000
    t.write(SOMA_HP, 16, hp0)
    k0 = t.read(EL_SCREWS, 8)
    rows = []
    for f in range(40):
        for i, (x, y) in places.items():
            if t.read(B.SPRITES + 0x38 * i + 0x14, 16) and t.read(B.SPRITES + 0x38 * i + 0x24, 8) < 0x57:
                sprite_at(t, i, x, y)
        t.keys("UP+L" if f < 2 else "none")
        t.run(1)
        rows.append((f, t.read(B.F_Y, 16), t.read(SOMA_HP, 16), t.read(0x03001249, 8),
                     [(t.read(B.SPRITES + 0x38 * i + 0x14, 16), t.read(B.SPRITES + 0x38 * i + 0x24, 8)) for i in places]))
    r["hippo"] = {"hp": [hp0, t.read(SOMA_HP, 16)], "kills": t.read(EL_SCREWS, 8) - k0, "rows": rows[:24]}
    t.keys("none")
    t.run(60)
    return r


def reflect(t, room, sid=0x73, dx=-80):
    """Giant Ghost out and grown, on an open floor; the room's sprite `sid` put dx px from him on his floor, facing him,
    held there: its shots against the ghost's box (struct Gr), his HP."""
    r = {"room": room}
    x0 = t.read(B.F_X, 16)
    t.keys("RIGHT" if x0 < 400 else "LEFT")
    t.run(3)
    t.keys("none")
    spot = open_spot(t, 4)
    r["spot"] = spot
    if spot:
        put(t, *spot)
    t.run(20)
    r["ghost"] = ghost_on(t)
    zb = B.find(t, sid)
    if zb is None:
        r["none"] = B.sprites(t)
        return r
    i0 = zb["i"]
    hx, hy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
    gr0 = list(t.mem(GR, 4))
    hp0 = 9000
    t.write(SOMA_HP, 16, hp0)
    rows, shots = [], set()
    for f in range(int(os.environ.get("FRAMES", "240"))):
        if t.read(B.SPRITES + 0x38 * i0 + 0x14, 16):
            sprite_at(t, i0, hx + dx * 4, hy)
            st = t.read(B.SPRITES + 0x38 * i0, 16)
            t.write(B.SPRITES + 0x38 * i0, 16, (st | 0x40) if dx < 0 else (st & ~0x40))
        t.run(1)
        sec = [(s["i"], s["id"], s["x"], s["y"]) for s in B.sprites(t) if s["sec"]]
        for s in sec:
            shots.add(s[1])
        rows.append((f, t.read(SOMA_HP, 16), list(t.mem(GR, 4)), sec))
    r["hp"] = [hp0, t.read(SOMA_HP, 16)]
    r["gr"] = [gr0, list(t.mem(GR, 4))]
    r["shot_ids"] = sorted(shots)
    r["rows"] = [q for q in rows if q[3]][:12]
    r["hurt_at"] = next((q[0] for q in rows if q[1] < hp0), None)
    return r


GATE_SWITCH = 0x0F
EQUIP = 0x03001310                # mf gEquipment: +8 power bombs, +9 their maximum, +0xB weaponsStatus, +0xC suitMisc
PB = 0x03000130                   # (read from the symbol table at run time below)


def switch_of(t):
    for s in B.sprites(t):
        if s["sec"] and s["id"] == GATE_SWITCH:
            return s
    return None


def soma_gate(t, room, soul=38):
    """Soma beside the room's gate switch (on the floor under it): a red soul thrown (Mandragora 38, Bomber Armor 47, the
    Winged Skeleton's spear 1): the switch's health and the gate."""
    r = {"room": room, "soul": soul}
    x0 = t.read(B.F_X, 16)
    t.keys("RIGHT" if x0 < 400 else "LEFT")
    t.run(3)
    t.keys("none")
    sw = switch_of(t)
    r["switch0"] = sw
    if sw is None:
        r["sprites"] = B.sprites(t)
        return r
    put(t, sw["x"] + int(os.environ.get("GDX", "128")), sw["y"] - 1)
    t.run(30)
    t.keys(os.environ.get("FACE", "LEFT"))
    t.run(1)
    t.keys("none")
    t.run(4)
    r["him0"] = (t.read(B.F_X, 16), t.read(B.F_Y, 16), t.read(0x03006002, 8))
    t.write(SOMA_HP, 16, 9999)
    t.write(CMB + 5, 8, soul)
    t.write(SOMA_MP, 16, 300)
    t.keys("UP+B")
    t.run(2)
    t.keys("none")
    hist = []
    for f in range(int(os.environ.get("FRAMES", "200"))):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        s = switch_of(t)
        hist.append(None if s is None else s["hp"])
    r["switch_hp"] = sorted(set(map(str, hist)))
    r["switch_after"] = switch_of(t)
    t.shot(os.path.join(OUT, "gate-%d-%d-%d.png" % (room[0], room[1], soul)))
    return r


def samus_gate(t, p, P, out_rows):
    """Samus (Fusion's own code): New as SAMUS, Sector 1 room 14 through one of its doors, Morph Ball and power bombs
    given (gEquipment), on the floor 2 blocks right of the gate: a Power Bomb laid (DOWN, DOWN, then R+B): the switch's
    health through the explosion. Then, with the room loaded again, her beam aimed up under the switch's box (the
    control: the switch is weak to beams)."""
    from emu_checks import heroes_play as H
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 0, P, "New as SAMUS")
    t.run(120)
    for _ in range(20):
        p.press("A", 4, 8)
    res = {}
    for trial in ("pb", "beam"):
        got = B.warp(t, 1, door_to(1, 14))
        t.run(30)
        t.write(EQUIP + 0xC, 8, t.read(EQUIP + 0xC, 8) | 0x40)               # SMF_MORPH_BALL
        t.write(EQUIP + 0xB, 8, t.read(EQUIP + 0xB, 8) | 0x20 | 0x10)        # MBF_POWER_BOMBS, MBF_BOMBS
        t.write(EQUIP + 8, 8, 5)
        t.write(EQUIP + 9, 8, 5)
        sw = switch_of(t)
        r = {"room": got, "switch0": sw}
        if sw is None:
            res[trial] = r
            continue
        t.keys("RIGHT")
        t.run(6)
        t.keys("none")
        t.run(10)
        r["pose_moved"] = t.read(B.F_POSE, 8)
        if trial == "pb":
            t.write(B.F_X, 16, sw["x"] + 128)
            t.write(B.F_Y, 16, sw["y"] - 1)
            t.run(30)
            p.press("DOWN", 3, 12)
            p.press("DOWN", 3, 20)
            r["pose_ball"] = t.read(B.F_POSE, 8)
            t.keys("R")
            t.run(4)
            t.keys("R+B")
            t.run(3)
            t.keys("none")
        else:
            for _ in range(3):
                p.press("UP", 3, 12)                    # (out of the ball, standing)
            t.write(B.F_X, 16, sw["x"] - 33 * 4)
            t.write(B.F_Y, 16, sw["y"] - 1)
            t.run(30)
            for _ in range(6):
                t.keys("UP")
                t.run(4)
                t.keys("UP+B")
                t.run(3)
            t.keys("none")
        hist, pbst = [], set()
        for f in range(300):
            t.run(1)
            s = switch_of(t)
            hist.append(None if s is None else s["hp"])
            pbst.add(t.read(0x03000110, 8))
        r.update(pb_states=sorted(pbst), pbs=t.read(EQUIP + 8, 8), switch_hp=sorted(set(map(str, hist))), switch_after=switch_of(t),
                 him=(t.read(B.F_X, 16), t.read(B.F_Y, 16), t.read(B.F_POSE, 8)))
        t.shot(os.path.join(OUT, "samus-gate-%s.png" % trial))
        res[trial] = r
    return res


def main(argv):
    what = argv[0] if argv else "chrono"
    rooms = argv[1:] or PIRATE_ROOMS
    os.makedirs(OUT, exist_ok=True)
    img = image()
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    res = {}
    try:
        if what == "samusgate":
            res = samus_gate(t, p, P, None)
            print(json.dumps(res, default=str)[:3000])
            rooms = []
        else:
            B.to_station(t, p, P, lambda c, m, *a: None if c else print("want:", m % a if a else m))
        for r in rooms:
            a, rm = (int(x) for x in r.split(":"))
            got = B.warp(t, a, door_to(a, rm))
            t.run(40)
            if what == "gate":
                res[r] = soma_gate(t, got, int(os.environ.get("SOUL", "38")))
            elif what == "reflect":
                res[r] = reflect(t, got, int(os.environ.get("SID", "0x73"), 0), int(os.environ.get("DX", "-80")))
            elif what == "ghost":
                res[r] = ghost(t, got)
            elif what == "ridley":
                res[r] = ridley(t, got)
            elif what == "engage":
                res[r] = engage(t, got, int(os.environ.get("SID", "0xB4"), 0))
            elif what == "list":
                res[r] = {"at": got, "sprites": snap(t)}
            else:
                res[r] = dict(chrono(t, got), at=got)
            print(r, json.dumps(res[r], default=str)[:1500])
    finally:
        t.close()
    with open(os.path.join(OUT, what + ".json"), "w") as f:
        json.dump(res, f, indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1:])
