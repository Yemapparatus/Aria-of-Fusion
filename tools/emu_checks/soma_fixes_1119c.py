"""The lead's playtest notes of 2026-11-19 during the menu work, the five built here (docs/design/m8-soma-mode.md 58).

soma-fixes-1119c  The playtest image (as soma-fixes-1118 builds it). One tracer session on a blank chip: New as SOMA,
  Mina's question, Yes, the station (soma_walker.to_station), then rooms loaded through their doors (soma_walker.warp).
  Main Deck room 8, block 8:
  swing     A shot block put ahead of him at waist height, one standing swing: with Vjaya (Aria's weapon 16) three
            blocks ahead, its edge 160 sub-pixels in front of him (he is put at x 544: past stage 4's points, 156 at
            most, inside Vjaya's blade, 171), and with the Knife (0) one block ahead. Each breaks on the first frame the
            blade's own box (weapons.c struct Ws, live) covers its cell (src/soma/soma.c swing_clip; before: Vjaya's
            never broke).
  damage    A Zebesian (PSPRITE_ZEBESIAN_GROUND, Fusion's figure 94) moved onto him, twice: with his DEF (11) and with
            his DEF poked to 30. Each hit costs what life.c soma_damage_in's rule gives in the Main Deck
            (soma_damage_rule.py: 41 and 22; 2 x 94 - DEF before, 177 and 158).
  drain     A blue X spawned beside him reaches him and drains Fusion's energy as it does Samus's (3 a frame, 23 frames,
            then a hurt request; mf blue_x.c, measured with Samus: she runs on through it and is knocked back at its end).
            Fusion's energy is put back every frame (never more than 3 under where it was, the same at the end); his HP
            falls by the rule's figure for the whole drain (69: 22 at DEF 11; before, 1); one hurt only (SomaState +0x19
            one up, his hit songs started at most twice), and he is held in his flinch after it (SomaState +3).
  stun      A blue X held in front of him, one swing: it is stopped (pose 8, BLUE_X_POSE_STUNNED) and stays where it is
            for 60 frames once let go (Fusion's beam does this through ProjectileSetIsftForSolid; src/soma/boss.c
            boss_not_weak).
  Sector 3 room 23, gEventCounter poked to EVENT_TRIGGERED_BOX_RUMBLE (39): B.O.X. comes out. The Broadsword (18;
  his ATK poked to 100), each swing his charged swing (lane C, 2026-11-21: B.O.X.'s centre is weak to Fusion's
  charged beam, which only his charged swing is now; B held 70 frames and let go), held in the air beside its parts
  frame by frame (the blade's box placed by its offsets measured in a first swing):
  box       side: the blade over B.O.X.'s left front leg cover (immune) and into its centre (SSPRITE_BOX_PART 6, the
            weak point) from the left: the centre takes nothing and boss.c's shield counter (struct Fx +0) goes up
            (since round 6's batch, lane B, m8-soma-bosses.md 12.3, with Vjaya's charged swing, a sword: the charged
            swing of an overhead weapon such as the Broadsword now reaches the centre through the covers);
            above: the blade meets only the centre's top (nothing armoured nearer): the centre takes the hit.
  Sector 6 room 13 (door 25): the Varia Core-X comes when he is near; Mega-X forms. The Knife (a sword: a plain beam to
  Fusion), the swing held on Mega-X, then on one of its shields:
  megax     (lane C, 2026-11-21; the lead: "Yes, charged swing only") the Knife charged while Mega-X forms (B held, the
            item given) and let go on it: Mega-X (its health set to 900) loses health, its stun timer reaches 16 (mf mega_x.c: its hurt sound, 60 frames immune, the knockback)
            and the Varia Core-X's knockback speeds (work2, work3 0x50) are set; the shield the blade meets is
            destroyed (1 health) by the charged swing, as by Samus's charged shot, and another is left by a plain
            swing; once its immunity is over a plain swing takes nothing from Mega-X (its any-weapon rule of
            2026-11-19 ended for swings). Then his red soul (UP+B, held 35 px to its left): Mega-X
            takes nothing and answers as to Samus's missile (its stun timer 2, elements.c's turned count up): since
            2026-11-21 only the charged swing hurts Mega-X (the lead: "Mega X: No, lets go only with charged weapon
            shots actually"; on 2026-11-19 red souls hurt it too).

Mutations (SOMA_FIXES_MUTATE, each a define of the unit; each must make the check fail):
  blade     SOMA_MUT_SWING_BLADE_OFF: stage 4's points only: swing fails.
  dmg       SOMA_MUT_DMG_IN_OLD: 2 x figure - DEF: damage fails.
  drain     SOMA_MUT_DRAIN_OLD: the old measure: drain fails.
  stun      SOMA_MUT_BLUEX_NO_STUN: the blue X goes on: stun fails.
  shield    SOMA_MUT_NO_SHIELD: the blade meets what lies behind: box fails.
  anyswing  SOMA_CHG_MUT_MEGAX_ANY: any swing hurts Mega-X, as before 2026-11-21: megax fails (its plain part).
  souls     SOMA_CHG_MUT_MEGAX_SOULS: his red souls hurt Mega-X, as before 2026-11-21: megax fails (its soul part).
  (SOMA_MUT_MEGAX_HEAVY_ONLY and SOMA_MUT_MEGAX_NO_SOULS, the two breakages of before, are what is built now: gone.)
"""
import json
import os

from ._charged import CH, REC_CHG

EL_TURNED = 0x03006D57              # elements.c struct El +0x17: sprites his attacks met and could not hurt

from . import _common as C
from . import adventure_play as AP
from . import soma_damage_rule as R
from . import soma_walker as SW
from .soma_quarantine_bay import build_image
from .soma_fixes_1118 import press, walk_to, clip_addr, REC, SOMA_S, SPRITES, SHOT_BLOCK
from .soma_fixes_1119b import door_to, put, INV, WEAPON, WEAPON_INV, W_WEAPON
from .samus_freeze import spawn

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"blade": "SOMA_MUT_SWING_BLADE_OFF", "dmg": "SOMA_MUT_DMG_IN_OLD", "drain": "SOMA_MUT_DRAIN_OLD",
               "stun": "SOMA_MUT_BLUEX_NO_STUN", "shield": "SOMA_MUT_NO_SHIELD",
               "anyswing": "SOMA_CHG_MUT_MEGAX_ANY",
               "souls": "SOMA_CHG_MUT_MEGAX_SOULS"}
EN = 0x03001310                         # gEquipment.currentEnergy
WS = 0x03006588                         # weapons.c struct Ws: +0 live, +1 row, +4 l, r, t, b, +0x10 his x, y
FX = 0x030066B4                         # boss.c struct Fx: +0 shielded, +2 any-weapon hits, +4 stuns, +6 blade calls
DR = 0x030066A4                         # life.c struct Drain: +0 raw, +2 charged, +0xA the last drain's cost
LIFE = 0x03006180                       # life.c struct Life: +2 lastRaw, +4 lastCost, +6 hits
BAL_ATK, BAL_DEF = 0x030064D4, 0x030064D6
SND_STARTED = 0x03006360                # sound.c: songs started
HURTS, KNOCK, SOMA_HP, SOMA_MP = SOMA_S + 0x19, SOMA_S + 3, 0x03006030, 0x03006032
EVENT = 0x03000B87                      # gEventCounter
BOX_RUMBLE = 39                         # mf EVENT_TRIGGERED_BOX_RUMBLE
BLUE_X, ZEBESIAN = 0x74, 0x73
BOX, BOX_PART = 0x62, 0x31
VARIA, MEGA_X, MEGA_SHIELD = 0x46, 0x78, 0x4A
VJAYA, KNIFE, BROADSWORD = 16, 0, 18


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def spr(t, i):
    s = bytes(t.mem(SPRITES + 0x38 * i, 0x38))
    hb = [s16(s[k] | s[k + 1] << 8) for k in (0xA, 0xC, 0xE, 0x10)]
    return {"slot": i, "st": s[0] | s[1] << 8, "y": s[2] | s[3] << 8, "x": s[4] | s[5] << 8, "top": hb[0],
            "bottom": hb[1], "left": hb[2], "right": hb[3], "hp": s[0x14] | s[0x15] << 8, "id": s[0x1D],
            "rs": s[0x1E], "prim": s[0x23], "pose": s[0x24], "isft": s[0x2C], "work2": s[0x2F], "work3": s[0x30],
            "props": s[0x34], "sec": bool(s[0x34] & 0x80)}


def find(t, sid, sec=None, rs=None):
    out = []
    for i in range(24):
        s = spr(t, i)
        if s["st"] & 1 and s["id"] == sid and (sec is None or s["sec"] == sec) and (rs is None or s["rs"] == rs):
            out.append(s)
    return out


def pos(t):
    return t.read(SW.F_X, 16), t.read(SW.F_Y, 16)


def equip(t, w):
    t.write(WEAPON_INV + w, 8, 1)
    t.write(WEAPON, 8, w)
    t.write(W_WEAPON, 8, w)


def face(t, key):
    t.keys(key)
    t.run(1)
    t.keys("none")
    t.run(10)


def ws(t):
    b = bytes(t.mem(WS, 0x14))
    return {"live": b[0], "row": b[1], "l": s16(b[4] | b[5] << 8), "r": s16(b[6] | b[7] << 8),
            "t": s16(b[8] | b[9] << 8), "b": s16(b[10] | b[11] << 8), "ox": b[0x10] | b[0x11] << 8,
            "oy": b[0x12] | b[0x13] << 8}


# ---------------------------------------------------------------- Main Deck room 8

def swing(t, out, want):
    r = {}
    for w, dx in ((VJAYA, 3), (KNIFE, 1)):
        equip(t, w)
        walk_to(t, 8)
        face(t, "RIGHT")
        x, y = pos(t)
        if w == VJAYA:                      # x 544: the cell three ahead begins 160 sub-pixels in front of him, past
            put(t, 544, y)                  # stage 4's reach (156) and inside Vjaya's blade (171, measured)
            t.run(5)
            x, y = pos(t)
        cell = (x // 64 + dx, (y - 4) // 64 - 1)
        a = clip_addr(t, *cell)
        want(t.read(a, 16) == 0, "swing: the cell %r is not air", cell)
        t.write(a, 16, SHOT_BLOCK)
        t.keys("B")
        t.run(1)
        t.keys("none")
        first = broke = None
        for f in range(40):
            b = ws(t)
            over = b["live"] and b["l"] <= cell[0] * 64 + 63 and b["r"] >= cell[0] * 64 \
                and b["t"] <= cell[1] * 64 + 63 and b["b"] >= cell[1] * 64
            if over and first is None:
                first = f
            if broke is None and t.read(a, 16) != SHOT_BLOCK:
                broke = f
            t.run(1)
        t.write(a, 16, 0)
        t.run(20)
        r[w] = {"cell": cell, "blade_first": first, "broke": broke}
    equip(t, KNIFE)
    r["blade_calls"] = t.read(FX + 6, 16)
    for w, name in ((VJAYA, "Vjaya three blocks ahead"), (KNIFE, "the Knife one block ahead")):
        e = r[w]
        want(e["blade_first"] is not None and e["broke"] is not None and e["broke"] <= e["blade_first"],
             "swing: %s: the block did not break on the blade's first frame over it: %r", name, e)
    return r


def damage(t, out, want):
    r = {}
    walk_to(t, 8)
    def0 = t.read(BAL_DEF, 16)
    x, y = pos(t)
    slot = spawn(t, ZEBESIAN, y - 4, x)
    want(slot is not None, "damage: no free sprite slot")
    if slot is None:
        return r
    a = SPRITES + 0x38 * slot
    for dfn in (def0, 30):
        t.write(BAL_DEF, 16, dfn)
        t.write(SOMA_HP, 16, 300)
        t.write(INV, 8, 0)
        n0 = t.read(LIFE + 6, 8)
        for f in range(90):
            x, y = pos(t)
            t.write(a + 4, 16, x)
            t.write(a + 2, 16, y - 4)
            t.write(a + 0x26, 8, 0)
            t.run(1)
            if t.read(LIFE + 6, 8) != n0:
                break
        raw, cost = t.read(LIFE + 2, 16), t.read(LIFE + 4, 16)
        r[dfn] = {"raw": raw, "cost": cost, "hp": t.read(SOMA_HP, 16), "want": R.cost_here(t, raw, dfn),
                  "old_rule": max(1, 2 * raw - dfn), "hit": t.read(LIFE + 6, 8) != n0}
        for f in range(80):                     # out of touch while his flinch and invincibility run out
            t.write(a + 4, 16, pos(t)[0] + 400)
            t.write(a + 0x26, 8, 8)
            t.run(1)
    t.write(a, 16, 0)
    t.write(BAL_DEF, 16, def0)
    t.write(SOMA_HP, 16, 300)
    t.run(20)
    r["def"] = def0
    for dfn in (def0, 30):
        e = r[dfn]
        want(e["hit"] and e["raw"] == 94 and e["cost"] == e["want"] and e["hp"] == 300 - e["want"],
             "damage: the Zebesian's touch at DEF %d: %r (the rule's %r)", dfn, e, e.get("want"))
    want(r[def0]["cost"] > r[30]["cost"], "damage: a higher DEF did not lower the hit: %r", r)
    return r


def drain(t, out, want):
    r = {}
    walk_to(t, 8)
    face(t, "LEFT")
    t.write(SOMA_HP, 16, 300)
    t.write(INV, 8, 0)
    x, y = pos(t)
    en0, hurts0, songs0 = t.read(EN, 16), t.read(HURTS, 8), t.read(SND_STARTED, 16)
    slot = spawn(t, BLUE_X, y - 80, x - 120)
    want(slot is not None, "drain: no free sprite slot")
    if slot is None:
        return r
    rows, began, ended = [], None, None
    for f in range(300):
        t.run(1)
        s = spr(t, slot)
        e = t.read(EN, 16)
        rows.append((f, s["pose"], s["st"] & 1, e, t.read(SOMA_HP, 16), t.read(KNOCK, 8)))
        if began is None and e < en0:
            began = f
        if began is not None and not s["st"] & 1:
            ended = f
            break
    t.run(2)
    r.update({"en0": en0, "began": began, "ended": ended, "en_min": min(x[3] for x in rows), "en_end": t.read(EN, 16),
              "hp_lost": 300 - t.read(SOMA_HP, 16), "hurts": t.read(HURTS, 8) - hurts0,
              "songs": t.read(SND_STARTED, 16) - songs0, "knock_after": t.read(KNOCK, 8),
              "drain_raw": t.read(DR, 16), "want": R.cost_here(t, 69, t.read(BAL_DEF, 16)),
              "rows": rows[::4]})
    t.write(SPRITES + 0x38 * slot, 16, 0)
    t.shot(os.path.join(out, "D-drain.png"))
    t.run(60)
    t.write(SOMA_HP, 16, 300)
    want(began is not None and ended is not None, "drain: the blue X did not drain him: %r", r)
    want(r["en_min"] >= en0 - 3 and r["en_end"] == en0,
         "drain: Fusion's energy was not put back every frame (lowest %d, at the end %d, before %d)", r["en_min"],
         r["en_end"], en0)
    want(r["drain_raw"] == 69 and r["hp_lost"] == r["want"],
         "drain: his HP fell by %d for a drain of %d (the rule's figure for 69: %d)", r["hp_lost"], r["drain_raw"],
         r["want"])
    want(r["hurts"] == 1 and r["songs"] <= 2, "drain: %d hurts and %d hit songs (one hurt wanted)", r["hurts"],
         r["songs"])
    want(r["knock_after"] > 0, "drain: he was not held in a flinch after it: %r", r["knock_after"])
    return r


def stun(t, out, want):
    r = {}
    walk_to(t, 8)
    face(t, "RIGHT")
    x, y = pos(t)
    slot = spawn(t, BLUE_X, y - 112, x + 100)
    want(slot is not None, "stun: no free sprite slot")
    if slot is None:
        return r
    a = SPRITES + 0x38 * slot

    def hold():
        t.write(a + 4, 16, x + 92)            # in the Knife's box (x + 12..107, y - 128..-97), clear of his body
        t.write(a + 2, 16, y - 112)
        t.write(a + 0x26, 8, 8)
    for f in range(40):
        hold()
        t.run(1)
    r["pose_before"] = spr(t, slot)["pose"]
    stuns0 = t.read(FX + 4, 16)
    t.keys("B")
    poses = []
    for f in range(30):
        hold()
        t.run(1)
        if f == 1:
            t.keys("none")
        poses.append(spr(t, slot)["pose"])
    s0 = spr(t, slot)
    trail = []
    for f in range(60):
        t.write(a + 0x26, 8, 8)
        t.run(1)
        s = spr(t, slot)
        trail.append((s["x"], s["y"], s["pose"]))
    t.write(a, 16, 0)
    t.run(10)
    r.update({"poses": sorted(set(poses)), "stuns": t.read(FX + 4, 16) - stuns0, "after_swing": (s0["x"], s0["y"]),
              "moved": sorted(set((p[0], p[1]) for p in trail)), "poses_after": sorted(set(p[2] for p in trail))})
    want(8 in r["poses"] and r["stuns"] >= 1, "stun: his swing did not stop the blue X (pose 8): %r", r)
    want(r["moved"] == [r["after_swing"]] and r["poses_after"] == [8],
         "stun: the blue X moved or woke within 60 frames of the swing: %r", r)
    return r


# ---------------------------------------------------------------- Sector 3 room 23: B.O.X.

def blade_offsets(t, want):
    """One Broadsword swing held in the air where he stands: the live box's offsets from his place, by row."""
    x, y = pos(t)
    y -= 200
    off = {}
    t.keys("B")
    for f in range(50):
        put(t, x, y)
        t.write(INV, 8, 50)
        t.run(1)
        if f == 1:
            t.keys("none")
        b = ws(t)
        if b["live"]:
            off[b["row"]] = (b["l"] - b["ox"], b["r"] - b["ox"], b["t"] - b["oy"], b["b"] - b["oy"])
    t.run(30)
    want(off, "box: the Broadsword's box was never live")
    return off


def held_swing(t, off, aim, frames=46, charged=False):
    """A swing held in the air: each frame he is put so that the box of the next row lies where aim(offsets) says
    (aim returns his x, y, or None to leave him). Returns the rows the box was live on and the centre's health and
    immunity seen. charged (lane C, 2026-11-21): his charged swing (the item given, B held 70 frames where the first
    row's aim puts him, let go: the swing starts then), which alone hurts B.O.X.'s centre (weak to Fusion's charged
    beam)."""
    seen = []
    row = min(off)
    if charged:
        t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)
        t.keys("B")
        for f in range(70):
            p = aim(off[row])
            if p:
                put(t, *p)
            t.write(INV, 8, 50)
            t.run(1)
    t.keys("none" if charged else "B")
    for f in range(frames):
        o = off.get(row) or off[min(off, key=lambda k: abs(k - row))]
        p = aim(o)
        if p:
            put(t, *p)
        t.write(INV, 8, 50)
        t.run(1)
        if f == 1:
            t.keys("none")
        b = ws(t)
        c = find(t, BOX_PART, True, 6)
        c = c[0] if c else None
        seen.append((b["live"], b["row"], c and c["hp"], c and c["props"]))
        row = (b["row"] + 1) if b["live"] or b["row"] else row
    return seen


def box(t, out, want):
    r = {}
    t.write(EVENT, 8, BOX_RUMBLE)
    SW.warp(t, 3, door_to(3, 23))
    r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
    want(r["room"] == "3/23", "box: not in Sector 3 room 23: %r", r["room"])
    equip(t, BROADSWORD)
    atk0 = t.read(BAL_ATK, 16)
    t.write(BAL_ATK, 16, 100)
    t.write(SOMA_HP, 16, 9999)
    face(t, "RIGHT")
    off = blade_offsets(t, want)
    r["offsets"] = {k: off[k] for k in sorted(off)[:3]}
    # Lane B, round 6's batch (m8-soma-bosses.md 12.3; the lead, 2026-11-21: "BOX and XBOX should be hittable with a
    # charged weapon swing (if it's an overhead swing weapon ...)"): the Broadsword's charged swing (Aria's class 1,
    # overhead) now meets the centre through the covers (soma-boss-box), so the shield from the side is tried with a
    # sword's (Vjaya, class 0), whose box offsets are its own
    equip(t, VJAYA)
    offs = {"side": blade_offsets(t, want), "above": off}
    equip(t, BROADSWORD)

    def parts():
        c, cov = find(t, BOX_PART, True, 6), find(t, BOX_PART, True, 0)
        return (c[0] if c else None), (cov[0] if cov else None)

    for f in range(900):                    # out, and crawling (not jumping: the centre open to hits)
        t.write(INV, 8, 50)
        t.run(1)
        c, cov = parts()
        b = find(t, BOX, False)
        if c and cov and b and 0x18 <= b[0]["pose"] <= 0x1C and not c["props"] & 0x40:
            break
    r["out_at"] = f
    want(c is not None and cov is not None, "box: B.O.X. did not come out")
    if c is None or cov is None:
        return r

    def side(o):
        c, cov = parts()
        if not c:
            return None
        # the box's right edge 6 px into the centre, its bottom 10 px under the centre's top (both covers reach higher)
        return (c["x"] + c["left"] + 24 - o[1], c["y"] + c["top"] + 40 - o[3])

    def above(o):
        c, cov = parts()
        if not c:
            return None
        # the box's left edge 2 px inside the centre's left half, its bottom 3 px into the centre's top only
        return (c["x"] - 24 - o[0], c["y"] + c["top"] + 12 - o[3])

    for name, aim in (("side", side), ("above", above)):
        tries = []
        equip(t, VJAYA if name == "side" else BROADSWORD)
        for k in range(4):
            sh0 = t.read(FX, 16)
            seen = held_swing(t, offs[name], aim, charged=True)
            hps = [s[2] for s in seen if s[2] is not None]
            immune = any(s[3] is not None and s[3] & 0x40 for s in seen)
            e = {"took": (hps[0] - hps[-1]) if hps else None, "immune_seen": immune,
                 "shielded": t.read(FX, 16) - sh0, "live_rows": [s[1] for s in seen if s[0]]}
            tries.append(e)
            t.run(20)
            if not immune:
                break
        r[name] = tries
    t.shot(os.path.join(out, "B-box.png"))
    t.write(BAL_ATK, 16, atk0)
    equip(t, KNIFE)
    s, a = r["side"][-1], r["above"][-1]
    want(not s["immune_seen"] and s["took"] == 0 and s["shielded"] > 0,
         "box: from the side, through its leg cover, the centre took %r (shielded %r frames; immune seen %r)",
         s["took"], s["shielded"], s["immune_seen"])
    want(not a["immune_seen"] and a["took"] and a["took"] > 0,
         "box: from above the centre took nothing: %r", a)
    return r


# ---------------------------------------------------------------- Sector 6 room 13: Mega-X

def megax(t, out, want):
    r = {}
    SW.warp(t, 6, 25)
    r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
    want(r["room"] == "6/13", "megax: not in Sector 6 room 13: %r", r["room"])
    equip(t, KNIFE)
    t.write(SOMA_HP, 16, 9999)
    v = find(t, VARIA, False)
    want(v, "megax: no Varia Core-X in the room")
    if not v:
        return r
    v = v[0]
    m = None
    # Lane C, 2026-11-21 (the lead: "Yes, charged swing only"): his charged swing alone hurts Mega-X and its shields.
    # He charges while Mega-X forms (B held, the item given), so the first swing on it is charged, as the old step's
    # first swing hit it at once (held near Mega-X for long, his keys are withheld some frames and it moves on: measured)
    t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)
    t.keys("B")
    for f in range(600):                    # beside it it comes (within 4 blocks), Mega-X grows and turns hittable
        put(t, v["x"] - 128, v["y"] + 64)
        t.write(INV, 8, 50)
        t.run(1)
        mm = find(t, MEGA_X, True)
        if mm and not mm[0]["st"] & 0x8000 and find(t, VARIA, False)[0]["pose"] in (0x39, 0x3A):
            m = mm[0]
            break
    r["formed_at"] = f
    want(m is not None, "megax: Mega-X did not form: %r", find(t, VARIA, False))
    if m is None:
        t.keys("none")
        return r
    t.keys("RIGHT+B")                       # he faces it, B still held
    t.run(1)
    t.keys("B")
    for f in range(80):                     # (until full)
        if t.read(CH, 8) >= 64:
            break
        t.write(INV, 8, 50)
        t.run(1)

    def on(target_id, rs=None):
        def aim():
            s = find(t, target_id, True, rs)
            if not s:
                return None
            s = s[0]
            return s["x"] - 60, s["y"] + 112         # the Knife's box (x + 12..107, y - 128..-97) on its middle
        return aim

    def swing_on(aim, charged, frames=40, until=None):
        """One Knife swing held on aim(): plain (B pressed afresh), or charged (a full charge already held: B let go
        on the spot). Returns Mega-X's stun timers and the Varia Core-X's speeds seen; until(f) ends it."""
        isfts, works = [], []
        if charged:
            r.setdefault("counts", []).append(t.read(CH, 8))
        t.keys("none" if charged else "B")
        for f in range(frames):
            p = aim()
            if p:
                put(t, *p)
            t.write(INV, 8, 50)
            t.run(1)
            if f == 1:
                t.keys("none")
            mm = find(t, MEGA_X, True)
            vv = find(t, VARIA, False)
            if mm:
                isfts.append(mm[0]["isft"] & 0x7F)
            if vv:
                works.append((vv[0]["work2"], vv[0]["work3"]))
            if until and until(f):
                break
        t.keys("none")
        return isfts, works

    def wait(n, charge):
        """n frames where he is (Mega-X's immunity out of the way), B held if charge (the next swing charged)."""
        t.keys("B" if charge else "none")
        for f in range(n):
            t.write(INV, 8, 50)
            t.run(1)
        if not charge:
            t.keys("none")

    aim = on(MEGA_X)
    # charged: his charged swing hurts it, with the charged shot's reaction (its health raised first: a charged hit is
    # worth three plain ones and could end it, leaving nothing for the steps below)
    t.write(SPRITES + m["slot"] * 0x38 + 0x14, 16, 900)
    hp0, any0 = 900, t.read(FX + 2, 16)
    isfts, works = swing_on(aim, True)
    mm = find(t, MEGA_X, True)
    r["mega"] = {"hp0": hp0, "hp": mm[0]["hp"] if mm else None, "isft": sorted(set(isfts)),
                 "knock": (0x50, 0x50) in works, "any_weapon": t.read(FX + 2, 16) - any0}
    # a shield: the charged swing put on it destroys it; another shield: a plain swing put on it leaves it
    shields0 = [s for s in find(t, MEGA_SHIELD, True) if s["hp"]]
    killed, kept = None, None
    if shields0:
        wait(70, True)                      # Mega-X's 60 frames of immunity out of the way; charged again meanwhile

        def on_slot(k):
            def aim_k():
                s = spr(t, k)
                return (s["x"] - 60, s["y"] + 112) if s["st"] & 1 and s["id"] == MEGA_SHIELD else None
            return aim_k

        def alive(k):
            s = spr(t, k)
            return bool(s["st"] & 1 and s["id"] == MEGA_SHIELD and s["hp"])
        target = shields0[0]["slot"]
        hits = []
        swing_on(on_slot(target), True, until=lambda f: not alive(target) and not hits.append(f))
        killed = hits[0] if hits else None
    wait(30, False)                         # the charged swing's own frames over (its blade would meet more)
    # plain: his plain swing on Mega-X, its immunity over, takes nothing (the any-weapon rule ended for swings)
    mm = find(t, MEGA_X, True)
    hp0, any0 = (mm[0]["hp"] if mm else None), t.read(FX + 2, 16)
    isfts, works = swing_on(aim, False)
    mm = find(t, MEGA_X, True)
    r["plain"] = {"hp0": hp0, "hp": mm[0]["hp"] if mm else None, "isft": sorted(set(isfts)),
                  "knock": (0x50, 0x50) in works, "any_weapon": t.read(FX + 2, 16) - any0}
    # his red soul from beside it: since 2026-11-21 it takes nothing (the lead: "Mega X: No, lets go only with charged
    # weapon shots actually"; on 2026-11-19 "Allow red souls to damage Mega Core X as well"); it meets Mega-X, which
    # answers as to Samus's missile it cannot hurt (boss.c boss_turned: its stun timer 2, elements.c's turned count)
    t.write(SOMA_MP, 16, 80)
    for f in range(12):                     # (its 60 frames of immunity after the charged hit are long over; Mega-X
                                            # does not stay long: the steps above are kept short)
        p = aim()
        if p:
            put(t, p[0] - 140, p[1])
        t.write(INV, 8, 50)
        t.run(1)
    mm = find(t, MEGA_X, True)
    hp1, isfts2, throws = mm[0]["hp"] if mm else None, [], 0
    turned0 = t.read(EL_TURNED, 8)
    for k in range(3):                      # a throw refused (his state left by the steps before) is pressed again
        mp0 = t.read(SOMA_MP, 16)
        t.keys("none")
        t.run(2)
        t.keys("UP+B")
        for f in range(40):
            p = aim()
            if p and f < 3:
                put(t, p[0] - 140, p[1])    # the spear leaves from 12 px in front of him, 27 px up (combat.c)
            t.write(INV, 8, 50)
            t.run(1)
            if f == 2:
                t.keys("none")
            mm = find(t, MEGA_X, True)
            if mm:
                isfts2.append(mm[0]["isft"] & 0x7F)
        if t.read(SOMA_MP, 16) < mp0:
            throws = k + 1
            break
    mm = find(t, MEGA_X, True)
    r["soul"] = {"hp_before": hp1, "hp": mm[0]["hp"] if mm else None, "isft": sorted(set(isfts2)),
                 "mp": t.read(SOMA_MP, 16), "thrown_on_try": throws,
                 "turned": (t.read(EL_TURNED, 8) - turned0) & 0xFF}
    # plain on a shield (after the soul: a shield left whole may lie in the soul's way): another shield, a plain swing
    # put on it: it is left (1 health)
    if shields0:
        wait(30, False)
        rest = [q["slot"] for q in find(t, MEGA_SHIELD, True) if q["hp"]]
        if rest:
            swing_on(on_slot(rest[0]), False)
            kept = alive(rest[0])
    r["shield"] = {"before": len(shields0), "killed_at": killed, "plain_kept": kept,
                   "after": len([q for q in find(t, MEGA_SHIELD, True) if q["hp"]])}
    t.shot(os.path.join(out, "M-megax.png"))
    pl = r["plain"]
    want(pl["hp"] is not None and pl["hp0"] is not None and pl["hp"] == pl["hp0"] and pl["any_weapon"] == 0,
         "megax: the Knife's plain swing hurt Mega-X (only the charged swing may, since 2026-11-21): %r", pl)
    g = r["mega"]
    want(g["hp"] is not None and g["hp0"] is not None and g["hp"] < g["hp0"],
         "megax: the Knife's charged swing did not hurt Mega-X: %r", g)
    want(16 in g["isft"] and g["knock"], "megax: no charged-shot reaction (stun 16, the knockback 0x50): %r", g)
    want(r["shield"]["killed_at"] is not None and r["shield"]["plain_kept"],
         "megax: the charged swing did not destroy the shield it met, or a plain swing destroyed another: %r",
         r["shield"])
    so = r["soul"]
    want(so["thrown_on_try"], "megax: his red soul was not thrown (MP unchanged): %r", so)
    want(so["hp_before"] is not None and so["hp"] == so["hp_before"] and so["turned"] >= 1
         and so["isft"] and 1 <= max(so["isft"]) < 16,
         "megax: his red soul hurt Mega-X, or never met it (only the charged swing may, since 2026-11-21): %r", so)
    return r


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(30)
        walk_to(t, 8)
        r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        want(r["room"] == "0/8", "not in Main Deck room 8: %r", r["room"])
        for name, step in (("swing", swing), ("damage", damage), ("drain", drain), ("stun", stun), ("box", box),
                           ("megax", megax)):
            r[name] = step(t, out, want)
    finally:
        t.close()
    return r


def soma_fixes_1119c(check="soma-fixes-1119c", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FIXES_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["F"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-fixes-1119c": soma_fixes_1119c}
