"""The lead's second playtest notes of 2026-11-18, the batch built in one piece (docs/design/m8-soma-mode.md 55).

soma-fixes-1118  The playtest image (as soma-ledge builds it). One tracer session on a blank chip:
  journey   New as SOMA, Mina's question, Yes, the station (soma_walker.to_station); Main Deck room 8 (a recharge
            room, 12 x 8 blocks of air) loaded through its door. Every step is in that room (the ship's room is no
            place for it: a hop there boards the ship).
  recharge  First (the pokes below are near its pad): HP 100, MP 20; he walks to the energy-and-ammunition pad (block
            11) and stops; its box (banner type 16, Samus without missiles) reads "HP and MP refilled" (src/soma/
            pickups.c soma_pk_render), and his HP and MP are his maxima. Then he walks back to block 8.
  swing     src/soma/soma.c swing_clip sets Fusion's action before each of its three points when he is crouched
            (ClipdataProcess clears it each call, so before only the top point acted): a shot block (clip 0x50) put
            one block ahead at floor
            level, and one two blocks ahead, are broken by one crouched swing (DOWN, then B); a shot block at head
            height by a standing swing (its top point, which alone acts standing, as before).
  hop       The Buer hop (soma.c hop_begin): Buer (blue soul 4) put in his record and in combat.c's Guard, MP 80.
            DOWN, then R: he rises in the slide's one-block body, the rise 40-46 px (Samus's bomb bounce, 42.75 px by
            mf SamusBombBounce), the wheels on after it (Guard +0 1), Aria's two Buer songs started (sound.c: the last
            id 0x92, two started). Then a lidded pocket built in RAM beside him (the station's kind, m8-soma-mode.md 16):
            a ceiling over him three blocks above the floor, a one-block hole on his right one block under it, a wall
            under the hole: DOWN, R with RIGHT held: he lands in the hole, crouched under its lid. An A jump with RIGHT
            from the same place does not get in (the control: his upright body meets the ceiling first).

Mutations (SOMA_FIXES_MUTATE, each a define of the unit; each must make the check fail):
  caa       SOMA_MUT_SWING_CAA_ONCE: the action set once a frame, as before: swing fails.
  hop       SOMA_MUT_NO_HOP: no hop: hop fails.
  sound     SOMA_SND_MUT_BUER: Buer silent: hop fails (its songs).
  recharge  SOMA_MUT_RECHARGE_TEXT: Fusion's own text: recharge fails.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import soma_walker as SW
from .soma_quarantine_bay import build_image

import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"caa": "SOMA_MUT_SWING_CAA_ONCE", "hop": "SOMA_MUT_NO_HOP", "sound": "SOMA_SND_MUT_BUER",
               "recharge": "SOMA_MUT_RECHARGE_TEXT"}
CLIP = (0x0300009C, 0x030000A0)          # gBackgroundsData.pClipDecomp, .clipdataWidth
SHOT_BLOCK = 0x50
REC = 0x0203E800
BLUE = REC + 0x10 + 0x0E                 # Aria's player block +0x0E: the blue soul equipped
BLUE_OWN = REC + 0x10 + 0xF8             # the blue souls' owned nibbles
BUER = 4
GUARD = 0x030061C4                       # combat.c struct Guard: +0 on, +1 blue soul
HOP = 0x030066A0                         # soma.c: +0 on, +1 off the ground, +2 hops
MOVE = 0x03006023                        # SomaState +0x23: 0 standing, 1 crouched, 2 slide (the hop's body)
SND_STARTED, SND_LAST = 0x03006360, 0x03006366
SONG_BUER2 = 0x92


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def pos(t):
    return t.read(SW.F_X, 16), t.read(SW.F_Y, 16)


def press(t, held, extra, frames):
    t.keys(held + "+" + extra if held else extra)
    t.run(1)
    t.keys(held or "none")
    t.run(frames)


def swing(t, want):
    r = {}
    x, y = pos(t)
    c = (x // 4 + 6) // 16 + 1                   # the first block ahead of his front (he faces right)
    row = (y - 4) // 64                          # floor level: the row over his feet
    cells = {"floor1": (c, row), "floor2": (c + 1, row), "head": (c, row - 2)}
    before = {k: t.read(clip_addr(t, *v), 16) for k, v in cells.items()}
    want(all(v == 0 for v in before.values()), "swing: the cells ahead are not air: %r", before)
    for k in ("floor1", "floor2"):
        t.write(clip_addr(t, *cells[k]), 16, SHOT_BLOCK)
    t.keys("DOWN")
    t.run(12)
    press(t, "DOWN", "B", 44)
    t.keys("none")
    t.run(20)
    r["crouched"] = {k: t.read(clip_addr(t, *cells[k]), 16) for k in ("floor1", "floor2")}
    t.write(clip_addr(t, *cells["head"]), 16, SHOT_BLOCK)
    press(t, "", "B", 44)
    t.run(10)
    r["standing_head"] = t.read(clip_addr(t, *cells["head"]), 16)
    for v in cells.values():
        t.write(clip_addr(t, *v), 16, 0)
    r["cells"] = cells
    want(r["crouched"] == {"floor1": 0, "floor2": 0}, "swing: a crouched swing left blocks at floor level: %r", r)
    want(r["standing_head"] == 0, "swing: a standing swing left the block at head height (its top point, as always): %r", r)
    return r


def give_buer(t):
    t.write(BLUE_OWN + BUER // 2, 8, t.read(BLUE_OWN + BUER // 2, 8) | (1 << (4 * (BUER & 1))))
    t.write(BLUE, 8, BUER)
    t.write(GUARD + 1, 8, BUER)
    t.write(SW.SOMA_MP, 16, 80)


def hop_free(t, out, want):
    r = {}
    t.keys("DOWN")
    t.run(12)
    s0, y0 = t.read(SND_STARTED, 16), t.read(SW.F_Y, 16)
    t.keys("DOWN+R")
    ys, moves, songs = [], set(), None
    for f in range(90):
        if f == 1:
            t.keys("DOWN")
        t.run(1)
        ys.append(t.read(SW.F_Y, 16))
        moves.add(t.read(MOVE, 8))
        if f == 2:
            songs = {"started": t.read(SND_STARTED, 16) - s0, "last": t.read(SND_LAST, 16)}
        if f == 12:
            t.shot(os.path.join(out, "H-1-hop.png"))
    t.keys("none")
    r["rise_px"] = (y0 - min(ys)) / 4
    r["landed"] = ys[-1] == y0
    r["moves_in_air"] = sorted(moves)
    r["hops"] = t.read(HOP + 2, 8)
    r["wheels_on"] = t.read(GUARD, 8)
    r["songs"] = songs
    want(r["hops"] == 1 and 40 <= r["rise_px"] <= 46 and r["landed"], "hop: DOWN, R did not rise 40-46 px and land: %r",
         r)
    want(2 in moves, "hop: not in the slide's body: %r", r)
    want(r["wheels_on"] == 1, "hop: Buer's wheels did not stay on: %r", r)
    want(r["songs"]["started"] >= 2 and r["songs"]["last"] == SONG_BUER2, "hop: Buer's songs not started: %r", r)
    # R again standing turns the wheels off (Buer's own rule, unchanged)
    t.run(20)
    press(t, "", "R", 30)
    r["wheels_after_standing_R"] = t.read(GUARD, 8)
    want(r["wheels_after_standing_R"] != 1, "hop: R standing did not put Buer's wheels away: %r", r)
    return r


def pocket(t, out, want, use_hop):
    """A lidded pocket built beside him: returns where he ends."""
    x, y = pos(t)
    c, fr = x // 64, (y - 4) // 64                   # his column, the row over the floor
    lid, mouth = fr - 3, fr - 2
    solid = t.read(clip_addr(t, c, fr + 1), 16)      # the floor's own clip value under him
    put = [(cx, lid) for cx in range(c - 2, c + 4)] + [(c + 1, fr), (c + 1, fr - 1), (c + 2, fr), (c + 2, fr - 1),
                                                       (c + 4, mouth)]
    old = {xy: t.read(clip_addr(t, *xy), 16) for xy in put + [(c + 1, mouth), (c + 2, mouth), (c + 3, mouth)]}
    for xy in put:
        t.write(clip_addr(t, *xy), 16, solid)
    for xy in ((c + 1, mouth), (c + 2, mouth), (c + 3, mouth)):
        t.write(clip_addr(t, *xy), 16, 0)
    t.write(SW.SOMA_MP, 16, 80)
    if use_hop:
        t.keys("DOWN")
        t.run(12)
        t.keys("DOWN+RIGHT+R")
        t.run(1)
        t.keys("RIGHT")
    else:
        t.keys("RIGHT+A")
    for f in range(90):
        t.run(1)
    t.keys("none")
    t.run(20)
    ex, ey = pos(t)
    r = {"him": [x, y], "built": {"solid_clip": solid, "lid_row": lid, "mouth_row": mouth, "hole_cols": [c + 1, c + 3]},
         "end": [ex, ey], "end_cell": [ex // 64, (ey - 4) // 64], "move": t.read(MOVE, 8), "grounded": t.read(SW.S_GROUND, 8)}
    t.shot(os.path.join(out, "H-%s-pocket.png" % ("2-hop" if use_hop else "3-jump")))
    for xy, v in old.items():
        t.write(clip_addr(t, *xy), 16, v)
    t.run(30)                                        # (he falls back to the floor)
    return r


def recharge(t, out, want):
    r = {}
    rom = fusion_base.rom("mars")
    door = next(d for d in fusion_doors.doors(rom, 0) if d["room"] == 8)
    SW.warp(t, 0, door["index"])
    r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
    t.write(SW.SOMA_HP, 16, 100)
    t.write(SW.SOMA_MP, 16, 20)
    walk_to(t, 11)                               # its pad, block 11 (the room's sprite list, read)
    r["at"] = pos(t)
    seen = None
    for f in range(1200):
        t.run(1)
        for i in range(24):
            s = bytes(t.mem(0x03000140 + 0x38 * i, 0x38))
            if seen is None and s[0] & 1 and s[0x1D] == 0x21 and 15 <= s[0x1E] <= 17:
                seen = {"frame": f, "type": s[0x1E]}
        if seen and f == seen["frame"] + 150:
            break
    t.shot(os.path.join(out, "R-recharge-box.png"))
    r["banner"], r["text"] = seen, SW.box_text(t)
    r["hp_mp"] = [t.read(SW.SOMA_HP, 16), t.read(SW.SOMA_MP, 16)]
    r["maxima"] = [t.read(0x03006128, 16), t.read(0x0300612A, 16)]     # hero.c SomaHero +8 maxHp, +0xA maxMp
    want(r["hp_mp"] == r["maxima"], "recharge: the pad did not fill his HP and MP: %r", r)
    want(r["room"] == "0/8" and seen is not None, "recharge: no recharge box in 0/8: %r", r)
    want(r["text"] == ["HP and MP refilled"], "recharge: the box does not read 'HP and MP refilled': %r", r)
    return r


def walk_to(t, bx):
    x = bx * 64 + 32
    t.keys("RIGHT" if t.read(SW.F_X, 16) < x else "LEFT")
    for _ in range(300):
        t.run(1)
        if abs(t.read(SW.F_X, 16) - x) <= 6:
            break
    t.keys("none")
    t.run(20)


def to_room(t, want):
    for _ in range(12):                              # the pad lets him go (A closes the box)
        if t.read(0x03001348, 8) == 0:
            break
        t.keys("A")
        t.run(4)
        t.keys("none")
        t.run(30)
    walk_to(t, 8)
    t.keys("RIGHT")                                  # facing right
    t.run(1)
    t.keys("none")
    t.run(10)
    r = {"room": "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8)), "at": pos(t)}
    want(r["room"] == "0/8" and 8 <= r["at"][0] // 64 <= 9 and (r["at"][1] - 4) // 64 == 10, "not at block 8 or 9 of 0/8: %r",
         r)
    return r


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        r["recharge"] = recharge(t, out, want)
        r["room"] = to_room(t, want)
        r["swing"] = swing(t, want)
        give_buer(t)
        r["hop"] = hop_free(t, out, want)
        r["pocket_jump"] = pocket(t, out, want, False)
        r["pocket_hop"] = pocket(t, out, want, True)
        h, j = r["pocket_hop"], r["pocket_jump"]
        cols = h["built"]["hole_cols"]
        want(cols[0] <= h["end_cell"][0] <= cols[1] and h["end_cell"][1] == h["built"]["mouth_row"] and h["grounded"]
             and h["move"] == 1, "hop: he did not end crouched in the lidded hole: %r", h)
        want(not (cols[0] <= j["end_cell"][0] <= cols[1] and j["end_cell"][1] == j["built"]["mouth_row"]),
             "hop: a plain jump got into the lidded hole (the control): %r", j)
    finally:
        t.close()
    return r


def soma_fixes_1118(check="soma-fixes-1118", base="mars"):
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


CHECKS = {"soma-fixes-1118": soma_fixes_1118}
