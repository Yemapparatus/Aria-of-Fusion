#!/usr/bin/env python3
"""Lane B of Soma's round-6 playtest batch (docs/design/m8-soma-bosses.md 12): Arachnus's rumble and a ledge, the
Core-X and the bomb souls, B.O.X. and X-B.O.X. from above, Yakuza's slam, Ridley's grab while he flinches. Probes in
the playtest image as `make samus-mode` builds it (Soma's pickups too), one tracer session each from a blank chip: New
as SOMA (or SAMUS with HERO=samus), the station, then a scenario. Writes build/soma-bosses/r6-<tag>/. Reuses round 4's
spike (r4.py) for the station, the room map, the log and `look`/`keys`.

    python3 tools/spikes/soma-bosses/r6.py TAG SCENARIO [ARG ...]

Environment: as r4.py (IMAGE, DEFINES, HERO=samus, WEAPON=n, BASE=mars|vanilla).

Scenarios: look AREA DOOR [FRAMES EVERY]; keys STEP...; ledge (Arachnus's arena: hang on a ledge, Arachnus rolls and
bonks; a line every frame of the hero's pose and Fusion's horizontal shake); corex SOUL (the Charge Core-X: SOUL buer,
mandragora, spear: its eye's health); box AREA (3: B.O.X., 6: B.O.X. 2: its parts' boxes every 30 frames); slam (Yakuza:
held, slammed, then after it the hero's place, pose, invincibility and Yakuza's pose until it grabs again); ridley MODE
(Ridley's claw: mode plain, or flinch: his air knockback set as the claw comes).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
import sram_trace as T  # noqa: E402

os.environ.setdefault("PICKUPS", "soma")
import drive  # noqa: E402
import r4  # noqa: E402

SD = 0x03001244                 # mf gSamusData: +1 pose, +3 forcedMovement, +5 invincibility, +0xF counter
EQ = 0x03001310                 # mf gEquipment: +0 energy, +2 max
SHAKE_X, SHAKE_Y = 0x030000F4, 0x030000F0     # mf gScreenShakeX, gScreenShakeY: +0 timer
LAD = 0x030061E0                # soma.c struct Ladder: +0 kind (4 a ledge), +5 lets, +6 why
SOMA_S = 0x03006000
log = r4.log
samus = os.environ.get("HERO") == "samus"


def hero_line(t):
    return {"f": t.frame(), "at": B.pos(t), "pose": "%02X" % t.read(SD + 1, 8), "inv": t.read(SD + 5, 8),
            "lad": t.read(LAD, 8), "knock": t.read(SOMA_S + 3, 8), "kk": t.read(SOMA_S + 0x3E, 8),
            "gr": t.read(SOMA_S + 2, 8), "hp": t.read(EQ, 16) if samus else t.read(B.SOMA_HP, 16),
            "shx": t.read(SHAKE_X, 8), "shy": t.read(SHAKE_Y, 8)}


def full(t):
    if samus:
        t.write(EQ + 2, 16, 999)
        t.write(EQ, 16, 999)
    else:
        t.write(B.SOMA_HP, 16, 9999)


# ---------------------------------------------------------------- Arachnus

ARACHNUS = 0x3A


ARENA_FLOOR = (3400, 1983)     # room 0/38: the arena's floor (row 30, x 48-59)
NOTCH = (3100, 1690)            # in the air beside the left wall's notch (block 47, row 24): a ledge at (47, 25)


def ledge(t, out, frames="1500", x="", y="", face="LEFT"):
    """Arachnus's arena (Main Deck room 38, loaded through door 89): on the arena's floor until Arachnus has formed
    from its Core-X, then put at (x, y) (default NOTCH) with `face` held, so that the ledge grab of the wall's notch
    takes; then each frame a line while Arachnus sees the hero on the ledge (mf ArachnusDetermineAttack:
    SpriteUtilCheckSamusHangingOnLedge rolls), rolls into the wall and bonks (ScreenShakeStartHorizontal(40, 0x81))."""
    from emu_checks.soma_fixes_1119b import door_to, put
    r = B.warp(t, 0, door_to(0, 38))
    log(out, {"room": r, "at": B.pos(t)})
    r4.room_map(t, out, "map")
    for i in range(1500):
        full(t)
        if not samus:
            put(t, *ARENA_FLOOR)
        else:
            t.write(B.F_X, 16, ARENA_FLOOR[0])
            t.write(B.F_Y, 16, ARENA_FLOOR[1])
        t.run(1)
        a = B.find(t, ARACHNUS)
        if a and a["pose"] not in (0, 1) and i > 60:
            break
    log(out, {"formed": i, "ar": a})
    t.run(120)
    px, py = (int(x), int(y)) if x else NOTCH
    if samus:
        t.write(B.F_X, 16, px)
        t.write(B.F_Y, 16, py)
    else:
        put(t, px, py)
        t.write(SOMA_S + 2, 8, 0)
    t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    rows = []
    for i in range(int(frames)):
        full(t)
        t.keys(face)
        t.run(1)
        h = hero_line(t)
        a = B.find(t, ARACHNUS)
        if a and os.environ.get("HURRY") and a["pose"] == 2 and t.read(B.SPRITES + a["i"] * 0x38 + 0x2E, 8) > 1:
            t.write(B.SPRITES + a["i"] * 0x38 + 0x2E, 8, 1)     # ARACHNUS_ATTACK_TIMER (work1): its choice now
        h["ar"] = a and ("%02X" % a["pose"], a["x"], a["y"], a["hp"], "st%04X" % a["st"],
                         list(t.mem(B.SPRITES + a["i"] * 0x38 + 0x16, 8)), t.read(B.SPRITES + a["i"] * 0x38 + 0x2D, 8),
                         t.read(B.SPRITES + a["i"] * 0x38 + 0x2E, 8))
        rows.append(h)
        if i % 60 == 0:
            log(out, h)
    t.keys("none")
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    t.shot(os.path.join(out, "end.png"))


def clips(t, out, area, door, *cells):
    """The room through `door`: each cell "X,Y"'s clip value and its behaviour (the room's table, gTilemapAndClipPointers
    +8; a tilemap clip through Fusion's own table is not read here)."""
    from emu_checks.soma_fixes_1118 import clip_addr
    r = B.warp(t, int(area), int(door))
    ptr = t.read(0x03004DDC + 8, 32)
    rows = []
    for c in cells:
        x, y = (int(v) for v in c.split(","))
        v = t.read(clip_addr(t, x, y), 16)
        rows.append((x, y, "%04X" % v, None if v & 0x8000 else "%02X" % t.read(ptr + 2 * v, 16)))
    log(out, {"room": r, "cells": rows})


def hang(t, out, x, y, face="LEFT", frames="30"):
    """Room 0/38 through door 88; put at (x, y) in the air with `face` held; a line a frame: the hero, Fusion's
    direction, struct Ladder +0, +5, +6."""
    from emu_checks.soma_fixes_1119b import door_to, put
    B.warp(t, 0, door_to(0, 38))
    B.hold(t, face, 4)
    put(t, int(x), int(y))
    t.write(SOMA_S + 2, 8, 0)
    t.keys(face)
    for i in range(int(frames)):
        t.run(1)
        log(out, {"i": i, "hero": hero_line(t), "dir": t.read(SD + 0x12, 16), "lad": list(t.mem(LAD, 7))})
    t.keys("none")


def ledgecut(t, out, bx="47", by="25"):
    """Hanging in Arachnus's left notch (as `ledge`, before Arachnus forms), the ledge's block (bx, by) is made air in
    the room's clipdata: Fusion's BgClipCheckGrabbingCrumbleBlock then finds no solid block at the hand and asks the
    mid-air pose (as a crumble block it breaks does). A line a frame for 10 frames: the hero's pose, struct Ladder."""
    from emu_checks.soma_fixes_1119b import door_to, put
    from emu_checks.soma_fixes_1118 import clip_addr
    B.warp(t, 0, door_to(0, 38))
    if samus:
        t.write(B.F_X, 16, NOTCH[0])
        t.write(B.F_Y, 16, NOTCH[1])
    else:
        put(t, *NOTCH)
        t.write(SOMA_S + 2, 8, 0)
    t.keys("LEFT")
    t.run(40)
    log(out, {"hanging": hero_line(t), "why": t.read(LAD + 6, 8)})
    t.write(clip_addr(t, int(bx), int(by)), 16, 0)
    for i in range(10):
        t.run(1)
        log(out, {"i": i, "hero": hero_line(t), "why": t.read(LAD + 6, 8)})
    t.keys("none")


# ---------------------------------------------------------------- the Core-X and his souls

REC = 0x0203E800                # hero.c's record buffer: player block at +0x10
CMB_SOUL = 0x03006205           # combat.c struct Cmb +5: the red soul equipped
GUARD = 0x030061C4              # combat.c struct Guard: +0 on, +1 blue soul
SOULS = {"buer": ("blue", 4), "mandragora": ("red", 38), "spear": ("red", 1), "none": (None, 0)}


def equip_soul(t, name):
    kind, n = SOULS[name]
    if kind == "red":
        t.write(REC + 0x10 + 0x0D, 8, n)
        t.write(CMB_SOUL, 8, n)
    elif kind == "blue":
        t.write(REC + 0x10 + 0xF8 + n // 2, 8, t.read(REC + 0x10 + 0xF8 + n // 2, 8) | (1 << (4 * (n & 1))))
        t.write(REC + 0x10 + 0x0E, 8, n)
        t.write(GUARD + 1, 8, n)
        t.write(GUARD, 8, 0)


def corex(t, out, soul="buer", frames="900"):
    """The Charge Core-X (Sector 1 room 40, as soma-boss-charge): his Knife breaks the statue's ball; once the Core-X
    sits on him, `soul` is equipped and used for `frames` (buer: R pressed, then held; mandragora, spear: UP+B every
    60 frames, his MP kept up). A line on every change of the eye's or the shell's health; at the end what his souls
    dealt (combat.c struct Cmb +0xE) and the blue souls' count (struct Bal)."""
    r = B.warp(t, 1, 82)
    log(out, {"room": r})
    B.hold(t, "LEFT", 4)
    B.to_x(t, 500)
    for i in range(300):
        B.hold(t, "B" if i % 12 < 3 else "none", 1)
        if B.find(t, B.CHARGE_CORE):
            break
    t.run(150)
    full(t)
    equip_soul(t, soul)
    d0 = t.read(B.SOUL_DEALT, 16)
    last = None
    if soul in ("mandragora", "spear") and not os.environ.get("INPLACE"):
        B.to_x(t, 1100, hop=True)
        rec = []

        def eye():
            e = B.find(t, B.CHARGE_EYE, True)
            full(t)
            if e is None or not e["hp"]:
                return None
            s = B.find(t, B.CHARGE_SHELL, True)
            cur = (e["hp"], s and s["hp"])
            if not rec or rec[-1][1:] != cur:
                rec.append((t.frame(),) + cur)
            return None if len(rec) and t.frame() - rec[0][0] > int(frames) else dict(e, shut=bool(e["st"] & 0x8000))
        win = (40, 140) if soul == "mandragora" else (100, 360)
        took = B.range_bot(t, eye, int(frames), B.CHARGE_FLOOR, lo=30 if soul == "mandragora" else 100, window=win,
                           every=80 if soul == "mandragora" else 12)
        log(out, {"took": took, "steps": rec, "thrown": t.read(0x03006209, 8), "refused": t.read(0x0300620A, 8),
                  "soul_dealt": t.read(B.SOUL_DEALT, 16) - d0, "eye": B.find(t, B.CHARGE_EYE, True),
                  "shell": B.find(t, B.CHARGE_SHELL, True)})
        t.shot(os.path.join(out, "end.png"))
        return
    for i in range(int(frames)):
        full(t)
        t.write(B.SOMA_MP, 16, 80)
        kk = "none"
        if soul == "buer":
            kk = "R"
        elif soul in ("mandragora", "spear") and i % 60 < 2:
            kk = "UP+B"
        t.keys(kk)
        t.run(1)
        e, s = B.find(t, B.CHARGE_EYE, True), B.find(t, B.CHARGE_SHELL, True)
        cur = (e and e["hp"], s and s["hp"])
        if cur != last:
            log(out, {"i": i, "eye": e and (e["hp"], "st%04X" % e["st"], e["isft"]), "shell": s and (s["hp"],
                      s["isft"]), "at": B.pos(t), "guard": t.read(GUARD, 8)})
            last = cur
    t.keys("none")
    log(out, {"end": i, "thrown": t.read(0x03006209, 8), "refused": t.read(0x0300620A, 8),
              "soul_dealt": t.read(B.SOUL_DEALT, 16) - d0, "eye": B.find(t, B.CHARGE_EYE, True),
              "shell": B.find(t, B.CHARGE_SHELL, True), "fx_shell_stuns": t.read(B.FX_SHELL_STUNS, 16)})
    t.shot(os.path.join(out, "end.png"))


# ---------------------------------------------------------------- B.O.X. and X-B.O.X.

BOX_IDS = {3: (0x62, 0x31), 6: (0x55, 0x6C)}      # area: (primary, its part's secondary id)
BOX_DOORS = {6: 31}


def box(t, out, area="3", frames="1200", every="30"):
    """B.O.X. (Sector 3 room 23, gEventCounter poked to its rumble, 39) or B.O.X. 2 (Sector 6 room 16 through door 31):
    every `every` frames each part's room slot, pose, place, hitbox (l, r, t, b), health, status and properties."""
    from emu_checks.soma_fixes_1119b import door_to
    area = int(area)
    pid, part = BOX_IDS[area]
    if area == 3:
        t.write(0x03000B87, 8, 39)
        r = B.warp(t, 3, door_to(3, 23))
    else:
        r = B.warp(t, 6, BOX_DOORS[6])
    log(out, {"room": r, "at": B.pos(t)})
    r4.room_map(t, out, "map")
    for i in range(int(frames)):
        full(t)
        t.run(1)
        if i % int(every) == 0:
            rows = []
            for s in B.sprites(t):
                if (s["id"] == pid and not s["sec"]) or (s["id"] == part and s["sec"]):
                    rows.append((s["slot0"], "p%02X" % s["pose"], s["x"], s["y"], B.hitbox(t, s), s["hp"],
                                 "st%04X" % s["st"], "pr%02X" % s["pr"], s["isft"]))
            log(out, {"i": i, "at": B.pos(t), "box": rows})
    t.shot(os.path.join(out, "end.png"))


DK_MAY = 0x030065E3             # souls.c struct Dk +0xB: the kick allowed (a double jump this flight)
B6 = 0x03006F80                 # boss.c struct B6


def box_parts(t, area):
    pid, part = BOX_IDS[area]
    out = {"box": None}
    for s in B.sprites(t):
        if s["id"] == pid and not s["sec"]:
            out["box"] = s
        elif s["id"] == part and s["sec"] and s["slot0"] in (0, 2, 6):
            s["hb"] = B.hitbox(t, s)
            out[s["slot0"]] = s
    return out


def box_out(t, area, frames=1500):
    """Into the room, down to its floor, until B.O.X. is out and moving with its centre open to hits."""
    from emu_checks.soma_fixes_1119b import door_to, put
    if area == 3:
        t.write(0x03000B87, 8, 39)
        B.warp(t, 3, door_to(3, 23))
        B.hold(t, "LEFT", 4)                 # (out of the warp's facing pose, which Samus's code holds until a key)
        put(t, 1000, 1343)                   # (within 8 blocks to its left: mf BoxWaitingToEmerge, NSLR_LEFT)
    else:
        B.warp(t, 6, BOX_DOORS[6])
        B.hold(t, "RIGHT", 40)
    for i in range(frames):
        full(t)
        t.run(1)
        p = box_parts(t, area)
        if i % 150 == 0 and os.environ.get("BOXDBG"):
            print({"i": i, "hero": hero_line(t), "ride": t.read(SOMA_S + 0x26, 8), "init": t.read(SOMA_S + 1, 8),
                       "box": p["box"] and ("%02X" % p["box"]["pose"], p["box"]["x"]), "sub": t.read(B.F_SUB, 16)})
        if p["box"] and p.get(6) and not p[6]["pr"] & 0x40 and i > 120 and (area != 3 or 0x18 <= p["box"]["pose"] <= 0x1C):
            return i
    return None


def boxkick(t, out, area="3", kicks="10", aim="cover"):
    """B.O.X. (3) or B.O.X. 2 (6) out; then `kicks` dive kicks, each from 24 px over the covers' tops, aimed (aim cover)
    so that its box meets the left cover's top and not the centre's own box, or (aim centre) the centre's. A line a kick:
    the centre's health before and after, its stun timer, struct B6."""
    from emu_checks.soma_fixes_1119b import put
    area = int(area)
    o = box_out(t, area)
    log(out, {"out": o, "parts": box_parts(t, area)})
    t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 0x0C)
    for k in range(int(kicks)):
        for w in range(600):                 # the centre open to hits, no flash
            full(t)
            p = box_parts(t, area)
            c = p.get(6)
            if c and p.get(0) and not c["pr"] & 0x40 and not c["isft"] and p["box"]:
                break
            t.run(1)
        hp0 = c and c["hp"]
        cov = p[0]["hb"]
        x0 = cov[0] - 72 if aim == "cover" else c["hb"][0] - 120
        y0 = min(cov[2], c["hb"][2]) - 96
        put(t, x0, y0)
        t.write(SOMA_S + 2, 8, 0)
        t.write(SOMA_S + 3, 8, 0)
        t.write(SD + 5, 8, 120)              # (Fusion's invincibility: B.O.X.'s touch does not knock him back meanwhile)
        t.write(SD + 0x12, 16, 0x10)
        t.run(1)
        put(t, x0, y0)
        t.write(DK_MAY, 8, 1)
        dbg0 = (list(t.mem(0x030065D8, 12)), t.read(B.SOMA_ABIL, 8), list(t.mem(SOMA_S, 4)), t.read(SOMA_S + 0x25, 8))
        t.keys("RIGHT+DOWN+A")
        t.run(1)
        dbg1 = (list(t.mem(0x030065D8, 12)), t.read(B.SOMA_ABIL, 8), list(t.mem(SOMA_S, 4)), t.read(SOMA_S + 0x25, 8))
        log(out, {"dbg": [dbg0, dbg1]})
        t.keys("RIGHT")
        rows = []
        for f in range(20):
            t.run(1)
            c2 = box_parts(t, area).get(6)
            rows.append((f, B.pos(t), c2 and c2["hp"], c2 and c2["isft"]))
        t.keys("none")
        c2 = box_parts(t, area).get(6)
        log(out, {"kick": k, "from": [x0, y0], "hp": [hp0, c2 and c2["hp"]], "b6": list(t.mem(B6, 0x16)),
                  "rows": rows[:12], "box": p["box"] and p["box"]["pose"]})
        if not c2 or not c2["hp"]:
            break
        t.run(30)
    t.shot(os.path.join(out, "end.png"))


def boxcharge(t, out, area="3", weapon="18", side="left"):
    """B.O.X. out; he stands on the floor beside its left cover facing it, his record holding the charged swing; B held
    70 frames and let go (the charged swing), then the same uncharged. A line each: the centre's health before, after."""
    from emu_checks.soma_fixes_1119b import put
    area = int(area)
    o = box_out(t, area)
    t.write(0x0203E800 + 0x10 + 0x190 + 8, 8, t.read(0x0203E800 + 0x10 + 0x190 + 8, 8) | 1)
    log(out, {"out": o, "parts": box_parts(t, area)})
    for kind in ("charged", "plain", "charged"):
        for w in range(600):
            full(t)
            p = box_parts(t, area)
            c = p.get(6)
            if c and p.get(0) and not c["pr"] & 0x40 and not c["isft"]:
                break
            t.run(1)
        hp0 = c["hp"]
        cov = p[0]["hb"]
        floor = cov[3]
        for f in range(80 if kind == "charged" else 4):
            p = box_parts(t, area)
            cov = p[0]["hb"]
            put(t, cov[0] - 40, 1343 if area == 3 else 1343)
            t.write(SD + 0x12, 16, 0x10)
            t.keys("B" if kind == "charged" or f < 2 else "none")
            t.run(1)
        t.keys("none")
        rows = []
        for f in range(40):
            p = box_parts(t, area)
            if p.get(0):
                put(t, p[0]["hb"][0] - 40, 1343)
            t.run(1)
            c2 = box_parts(t, area).get(6)
            rows.append((f, c2 and c2["hp"]))
        c2 = box_parts(t, area).get(6)
        log(out, {"kind": kind, "hp": [hp0, c2 and c2["hp"]], "b6": list(t.mem(B6, 0x16)), "cov": cov,
                  "at": B.pos(t), "floor": floor, "chg": list(t.mem(0x03006E60, 8))})
        t.run(60)
    t.shot(os.path.join(out, "end.png"))


# ---------------------------------------------------------------- Yakuza's slam

YAKUZA = 0x51


def yak(t):
    y = B.find(t, YAKUZA)
    if not y:
        return None
    top = t.read(SD + 0x24, 16)
    return ("%02X" % y["pose"], y["x"], y["y"], t.read(B.SPRITES + y["i"] * 0x38 + 0x25, 8),
            t.read(B.SPRITES + y["i"] * 0x38 + 0x26, 8), B.hitbox(t, y), top - 0x10000 if top & 0x8000 else top)


def slam(t, out, after="600", mode="none"):
    """Yakuza's grab left alone (m8-soma-bosses.md 9.10): down from door 3 to the floor, under Yakuza with A until it
    grabs; no keys while held (Yakuza lifts, holds high, slams); then `after` frames (mode none: no keys; under: back
    under Yakuza as a player who stays, LEFT/RIGHT toward its x) with a line every frame: the hero's place, Fusion's
    pose and invincibility, his knockback, his HP or her energy, and Yakuza's pose, place, samusCollision and
    ignoreSamusCollisionTimer. Ends at the next grab."""
    B.warp(t, 0, 3)
    B.hold(t, "LEFT", 150)
    full(t)
    held = None
    for i in range(3000):
        y = B.find(t, YAKUZA)
        x = B.pos(t)[0]
        if t.read(SD + 1, 8) == 0x40 or (y and y["pose"] in (0x27, 0x28)):
            held = i
            break
        kk = []
        if y and abs(y["x"] - x) > 8:
            kk.append("RIGHT" if y["x"] > x else "LEFT")
        elif i % 30 < 12:
            kk.append("A")
        t.keys("+".join(kk) or "none")
        t.run(1)
    log(out, {"held_at": held, "yak": yak(t)})
    if held is None:
        return
    t.keys("none")
    rows, rel, hp0 = [], None, None
    for i in range(2000):
        if hp0 is None:
            hp0 = t.read(EQ, 16) if samus else t.read(B.SOMA_HP, 16)
        kk = "none"
        if rel is not None and mode in ("right", "left") and t.read(SOMA_S + 3, 8) == 0 and i > rel + 2:
            kk = mode.upper()
        if rel is not None and mode == "under":
            y = B.find(t, YAKUZA)
            x = B.pos(t)[0]
            if y and abs(y["x"] - x) > 8:
                kk = "RIGHT" if y["x"] > x else "LEFT"
        t.keys(kk)
        t.run(1)
        h = hero_line(t)
        h["yak"] = yak(t)
        h["i"] = i
        rows.append(h)
        if rel is None and h["pose"] != "40":
            rel = i
            log(out, {"released": i, "row": h, "hp_before_hold": hp0})
        if rel is not None and (h["pose"] == "40" or (h["yak"] and h["yak"][0] in ("27", "28"))) and i > rel + 2:
            log(out, {"grabbed_again": i, "after_release": i - rel})
            break
        if rel is not None and i > rel + int(after):
            break
    t.keys("none")
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)


# ---------------------------------------------------------------- Ridley's claw

RIDLEY = 0xCB
SSC_CLAW_GRABBED = 0x1B


def ridley(t, out, mode="plain", frames="3000"):
    """Ridley's claw (m8-soma-bosses.md 10.3): Sector 1 room 27 through door 58, LEFT off the ledge to the floor; then
    no keys (or `mode` flinch: on the first frame its claw holds him, his air knockback begins as if a hit had come the
    frame before: SomaState +3 KNOCK_START, +0x3E KK_AIR_BACK, not grounded; for Samus her hurt pose, 0x11, and 48
    frames of invincibility). A line every frame from the grab on: the hero, Ridley's samusCollision and health."""
    B.warp(t, 1, 58)
    B.hold(t, "LEFT", 70)
    t.run(60)
    rows, grab = [], None
    for i in range(int(frames)):
        if grab is None:
            full(t)
            t.keys("A" if os.environ.get("JUMPY") and i % 45 < 20 else "none")
        else:
            t.keys("none")
        t.run(1)
        rd = B.find(t, RIDLEY)
        ssc = rd and t.read(B.SPRITES + rd["i"] * 0x38 + 0x25, 8)
        if grab is None and ssc == SSC_CLAW_GRABBED:
            grab = i
            log(out, {"grab": i, "hero": hero_line(t)})
            if mode == "flinch":
                if samus:
                    t.write(SD + 1, 8, 0x11)
                    t.write(SD + 5, 8, 48)
                    t.write(SD + 0xF, 8, 0)
                else:
                    t.write(SOMA_S + 3, 8, 0xFF)
                    t.write(SOMA_S + 0x3E, 8, 2)
                    t.write(SOMA_S + 2, 8, 0)
                    t.write(SD + 5, 8, 30)
        if grab is not None:
            h = hero_line(t)
            h["rd"] = rd and ("%02X" % rd["pose"], ssc, rd["hp"])
            rows.append(h)
            if i - grab > 1500:
                break
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    log(out, {"end": i, "grab": grab, "last": rows[-1] if rows else None})
    t.shot(os.path.join(out, "end.png"))


SCEN = {"look": r4.look, "keys": r4.keys, "ledge": ledge, "corex": corex, "box": box, "slam": slam, "ridley": ridley,
        "boxkick": boxkick, "boxcharge": boxcharge, "ledgecut": ledgecut, "clips": clips, "hang": hang}


def main():
    tag, scen, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-bosses"))      # not build/test, where a suite may run
    out = os.path.join(C.out_root(), "r6-" + tag)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    defines = [d for d in os.environ.get("DEFINES", "").split(",") if d]
    os.environ.setdefault("IMAGE", "r6" + ("-" + os.environ["BASE"] if os.environ.get("BASE") else "")
                          + ("-" + "-".join(defines) if defines else ""))
    img, _ = drive.build(tag, defines or None)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=int(os.environ.get("TIMEOUT", "150")))
    P = []
    p = AP.Play(t, P)
    try:
        log(out, {"station": r4.to_station(t, p, P), "at": B.pos(t)})
        SCEN[scen](t, out, *args)
    finally:
        t.close()


if __name__ == "__main__":
    main()
