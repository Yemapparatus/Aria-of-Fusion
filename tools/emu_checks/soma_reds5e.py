"""Lane O4, round 5 (docs/design/m8-soma-souls.md 40.20 on): the Super Missile souls of part 2 (soma-reds5c's session
and helpers, a session of its own).

soma-reds5e      vanilla base; the soma-life image (hero units, hero-probe); soma-reds5c's session (room 21, he faces left).
  S  Skull Millione (40.20): three skulls left where its spawner was on frames 1, 3, 5 (21, 23, 25 px in front of his
     whole pixel, 20 up: Aria's measured), each shown its animation's 8 frames, the slot gone after frame 12 (Aria's);
     the sprite at the second skull hit once; 0xC9 started the frame after the press (round 6: by sound.c's count and
     group 3's header, cleared before the press; its last id shows the hit's 0xA4 started after it on that frame).
  L  Flame Demon (40.21): three (or, by chance, five) fireballs from 8 px in front and 16 up at headings 0x1000 / n apart,
     2 px a frame and 1/64 more each frame (Aria's arithmetic: its measured places on frame 0 within 1/256 px); the
     sprite on the middle one's path hit, that fireball gone the frame after; 0xD8.
  T  Killer Mantle (40.22): at his whole pixel, frames 0-22 (Aria's), the sprite in its frames' boxes hit once; 0xD1.
  G  Gladiator (40.23), on a whole floor: from 8 px in front and 26 up, 2 px a frame less 1/128 a frame, -2.5 up and
     0.125 down a frame, landing 14 px above the floor with 0x15F; its matrix on frame 1 Aria's measured; gone the frame
     it is 32 px off the screen. A wall before it sends it back at half its speed with 0x15F. Round 6 (lane E,
     m8-soma-engine-r6.md 5): 0x15F, on Aria's player 1, started once as it lands (not while it rolls: Aria's,
     measured) and once at the wall (sound.c gave that player no group before).
  A  Disc Armor (40.24): about the point 24 px above his place, at trunc(60 sin(n 0x4EC)) px along a heading turning
     0x276 a frame from 0x6000 (thrown left): Aria's measured places on frames 1, 13 and 23 within 1/64 px, its matrix
     on frame 1 Aria's within 1%; out frames 0-26 (Aria's); the sprite on its arc hit once; 0xD4.
  K  Killer Doll (40.27), on a whole floor: its flight Aria's arithmetic (its measured places on frames 0 and 1), at rest
     on the floor's top row (Aria's, 1 px below his feet), blinking from 180, gone after 209; the sprite on its path not
     hurt (Aria's doll has no box); 0xE5.
soma-reds5e-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS5E_MUTATE), each must make the check fail:
  fdone       REDS_MUT_FD_ONE: Flame Demon throws one fireball (L fails).
  gladendless REDS_MUT_GLAD_ENDLESS: the Gladiator's wheel never slows (G fails).
  discstill   REDS_MUT_DISC_STILL: the disc stays at its point (A fails).
  milone      REDS_MUT_MIL_ONE: Skull Millione leaves one skull (S fails).
  mantlenobox REDS_MUT_MANTLE_NO_BOX: the Killer Mantle meets nothing (T fails).
  kdfloat     REDS_MUT_KD_FLOAT: the Killer Doll meets no floor (K fails).
  rotclip     REDS_MUT_ROT_CLIPPED: turned halves double size only when scaled up, as before round 6's playtest batch
              (G fails: its halves clipped as it rolls).
  p1none      SOMA_SND_MUT_PLAYER1_NONE: sound.c gives Aria's player 1 no group, as before round 6 (G fails: its 0x15F).
  gladroll    SOMA_SND_MUT_GLAD_ROLL: 0x15F at every floor contact while it rolls (G fails: heard every 2-4 frames).
  redsilent   SOMA_SND_MUT_REDS: the red souls' songs not played (S fails: its 0xC9; and every song checked).
"""
import json
import os

from . import _common as C
from .soma_souls_red import rehits_ok, keep_on, hold_him, him, s16, s32, SOMA_S, ENEMY, BG1X
from .soma_reds5 import throw, SINE, slots, songs_started, SND_SRC
from .soma_reds import sine16
from .soma_reds5c import track, keep_at, floor_value, Cells, common, wait_still, session as session_c, GFX, SONG

SND_MIL, SND_GLAD_HIT = 0xC9, 0x15F              # (src/soma/reds.c: Skull Millione's song; the Gladiator's landing)
MUTS = {"p1none": "SOMA_SND_MUT_PLAYER1_NONE", "gladroll": "SOMA_SND_MUT_GLAD_ROLL",
        "redsilent": "SOMA_SND_MUT_REDS", "fdone": "REDS_MUT_FD_ONE", "gladendless": "REDS_MUT_GLAD_ENDLESS", "discstill": "REDS_MUT_DISC_STILL",
        "milone": "REDS_MUT_MIL_ONE", "mantlenobox": "REDS_MUT_MANTLE_NO_BOX", "kdfloat": "REDS_MUT_KD_FLOAT",
        "rotclip": "REDS_MUT_ROT_CLIPPED"}
MILLIONE, FLAMED, MANTLE, GLAD, DISC = 40, 44, 53, 42, 30
K_MILLIONE, K_FLAMED, K_MANTLE, K_GLAD, K_DISC = 0x34, 0x35, 0x36, 0x37, 0x38
GFX.update({MILLIONE: 7, FLAMED: 17, MANTLE: 26, GLAD: 24, DISC: 7})
SONG.update({MILLIONE: None, FLAMED: 0xD8, MANTLE: 0xD1, GLAD: 0xC5, DISC: 0xD4})
SIDE_TRAIL = 0x03006600
# Aria, measured (red_soul.py, thrown left), relative to his whole pixel unless said
MIL_X, MIL_LAST = [-21, -23, -25], 12
FD_ARIA0 = [(-10.014, -16.264), (-10.031, -16.0), (-10.014, -15.736)]     # frame 0 (exact - 0.25 in x)
MANTLE_LAST = 22
GLAD_ARIA = {0: (-10.0, -28.375), 1: (-11.992, -30.625), 3: (-15.953, -34.75)}
GLAD_MTX1 = [251, -49, 49, 251]
DISC_ARIA = {1: (-5.512, -19.685), 13: (-59.892, -27.587), 23: (-16.535, -36.945)}   # relative to his exact place
DISC_MTX1, DISC_LAST = [-1714, 1339, 1339, 1714], 26


def part_s(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {6: None}
    # round 6 (m8-soma-engine-r6.md 5): sound.c's record of the header group 3 last got is cleared before the press
    # (nothing of his plays then), so that 0xC9 started there is seen even where it is the header the group last had
    # (his Knife's swing sound is 0xC9 too)
    _, _, mp0, rows = throw(p, MILLIONE, 120, 16, keep_at(t, -23, -20), tiles_at=tiles,
                            before=lambda x, y: t.write(SND_SRC + 4 * 3, 32, 0))
    common(p, img, want, "S", MILLIONE, mp0, rows, tiles, K_MILLIONE)
    got = track(rows, K_MILLIONE)
    k = next(iter(got), None)
    got = got.get(k, {})
    offs = [o - 256 if o > 127 else o for o in t.mem(SIDE_TRAIL + 8 * (k or 0), 6)]
    r["S"] = {"offs": offs, "last": max(got, default=None), "dealt": [(q["f"], q["hit"]) for q in rows if q["hit"]],
              "oam": [len(q["oam"]) for q in rows[1:14]], "songs": songs_started(img, p.delta, rows)}
    want(offs == [MIL_X[0], 0, MIL_X[1], 0, MIL_X[2], 0] and max(got, default=None) == MIL_LAST,
         "S: its skulls not where Aria's were (21, 23, 25 px in front, 20 up), or not gone after %d: %r", MIL_LAST, r["S"])
    want(len(r["S"]["dealt"]) == 1, "S: the sprite at its second skull not hit once: %r", r["S"]["dealt"])
    want(SND_MIL in r["S"]["songs"].get(1, []), "S: its 0x%X not started the frame after the press (as Aria's entity's "
         "first update): %r", SND_MIL, r["S"]["songs"])
    want(all(r["S"]["oam"][f] for f in range(1, 13)), "S: its skulls not drawn on frames 1-12: %r", r["S"]["oam"])
    wait_still(t, 20)
    return r


def fd_off(v0, m):
    a = int(v0 / 64)
    return (m + 1) * v0 + a * (m + 1) * (m + 2) // 2


def part_l(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {4: None}
    _, _, mp0, rows = throw(p, FLAMED, 120, 40, keep_at(t, -40, -16), tiles_at=tiles)
    common(p, img, want, "L", FLAMED, mp0, rows, tiles, K_FLAMED)
    tr = track(rows, K_FLAMED)
    n = len(tr)
    tab = SINE + p.delta - 0x08000000
    sine = lambda a: sine16(lambda i: int.from_bytes(img[tab + 2 * i:tab + 2 * i + 2], "little"), a)  # noqa: E731
    want(n in (3, 5), "L: not three or five fireballs: %d", n)
    h0 = -(0x1000 // n) * (n >> 1) if n else 0
    x0, y0 = (hx - 8) * 1024, (hy - 16) * 1024
    bad, made = [], []
    for k, g in tr.items():
        s0 = g[min(g)]
        # (its heading from its first move: the nearest of the n)
        best = None
        for i in range(n):
            h = h0 + i * (0x1000 // n)
            vx, vy = -((sine(h + 0x4000) * 2) >> 6), (sine(h) * 2) >> 6
            if (s0["x"], s0["y"]) == (x0 + fd_off(vx, 0), y0 + fd_off(vy, 0)):
                best = (i, vx, vy)
        if best is None:
            bad.append(("first", k))
            continue
        made.append(best[0])
        bad += [(k, f) for f, s in g.items() if (s["x"], s["y"]) != (x0 + fd_off(best[1], f), y0 + fd_off(best[2], f))]
    r["L"] = {"n": n, "made": sorted(made), "bad": bad[:3]}
    want(not bad and sorted(made) == list(range(n)), "L: its fireballs are not Aria's arithmetic: %r", r["L"])
    if n == 3:
        for i, (ax, ay) in enumerate(FD_ARIA0):
            h = h0 + i * (0x1000 // n)
            vx, vy = -((sine(h + 0x4000) * 2) >> 6), (sine(h) * 2) >> 6
            want(abs(fd_off(vx, 0) / 1024 - 8 - ax) < 1 / 256 + 1e-9 and abs(fd_off(vy, 0) / 1024 - 16 - ay) < 1 / 256 + 1e-9,
                 "L: fireball %d's first place not Aria's measured: %r", i, (fd_off(vx, 0) / 1024, ax))
    hit = next((q["f"] for q in rows if q["hit"]), None)
    mid = [g for g in tr.values() if (g[min(g)]["y"] - y0) == fd_off(0, 0)]
    r["L"]["hit"] = (hit, [max(g) for g in mid])
    want(hit is not None and any(max(g) == hit for g in tr.values()), "L: no fireball went the frame after its hit: %r",
         r["L"]["hit"])
    wait_still(t, 20)
    return r


def part_t(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {8: None}
    _, _, mp0, rows = throw(p, MANTLE, 120, 26, keep_at(t, -28, -26), tiles_at=tiles)
    common(p, img, want, "T", MANTLE, mp0, rows, tiles, K_MANTLE)
    got = track(rows, K_MANTLE)
    got = got.get(next(iter(got), None), {})
    bad = [f for f, s in got.items() if (s["x"], s["y"]) != (hx * 1024, hy * 1024)]
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["T"] = {"bad": bad[:3], "last": max(got, default=None), "dealt": dealt}
    want(not bad and max(got, default=None) == MANTLE_LAST and len(dealt) == 1,
         "T: not at his whole pixel frames 0-%d with the sprite hit once: %r", MANTLE_LAST, r["T"])
    wait_still(t, 20)
    return r


def glad_rule(hx, hy, frow, frames, cam):
    x, y, v, vy, out, land = (hx - 8) * 1024, (hy - 26) * 1024, 2048, -2560, {}, None
    for f in range(frames):
        vy = min(vy + 128, 8192)
        x -= v
        y += vy
        if vy >= 0 and (y >> 10) + 14 >= frow * 16:
            y += (frow * 16 - 1 - ((y >> 10) + 14)) * 1024
            land = f if land is None and vy > 0 else land
            vy = 0
        v = max(v - 8, 0)
        if (x >> 10) - cam < -32:
            break
        out[f] = (x, y)
    return out, land


def part_g(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 240) // 16, hx // 16 + 2)], fv)
    cells.put([(c, frow - j) for c in range((hx - 240) // 16, (hx - 16) // 16) for j in (1, 2, 3)], 0)
    tiles = {6: None}
    _, _, mp0, rows = throw(p, GLAD, 120, 140, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "G", GLAD, mp0, rows, tiles, K_GLAD)
    got = track(rows, K_GLAD)
    k = next(iter(got), None)
    got = got.get(k, {})
    rule, land = glad_rule(hx, hy, frow, 140, rows[0]["cam"][0])
    bad = [f for f in rule if f not in got or (got[f]["x"], got[f]["y"]) != rule[f]]
    r["G"] = {"bad": bad[:3], "land": land, "last": max(got, default=None), "rule_last": max(rule),
              "snd": hex(rows[land]["snd"]) if land is not None else None,
              "mtx1": rows[1]["mtx"].get(31 - (k or 0)), "songs": songs_started(img, p.delta, rows)}
    want(not bad and max(got, default=None) == max(rule), "G: its roll is not Aria's arithmetic to the frame it is 32 px "
         "off the screen: %r", r["G"])
    want(all(abs(rule[f][0] / 1024 - hx - ax) < 1 / 512 and abs(rule[f][1] / 1024 - hy - ay) < 1e-9
             for f, (ax, ay) in GLAD_ARIA.items()), "G: the rule is not Aria's measured places")
    # round 6 (m8-soma-engine-r6.md 5): its 0x15F, at the landing and at a wall, is on Aria's player 1, which sound.c
    # gave no station group before (refused, not heard; m8-soma-souls.md 40.23); now player 2's group
    want(land is not None, "G: it did not land: %r", r["G"])
    hits = [int(f) for f, v in r["G"]["songs"].items() if SND_GLAD_HIT in v]
    want(land is not None and hits == [land], "G: its 0x%X not started once, as it lands (frame %r; Aria's: once, not "
         "while it rolls): frames %r", SND_GLAD_HIT, land, hits)
    want(r["G"]["mtx1"] == GLAD_MTX1, "G: its matrix on frame 1 is not Aria's measured: %r", r["G"]["mtx1"])
    wait_still(t, 20)
    # round 6's playtest batch (the lead: "Gladiator seems to have slightly broken behavior and graphics"; m8-soma-
    # souls.md 42.6): compared with Aria frame by frame, its places and matrices were Aria's on every frame; its two
    # 32 x 16 halves turned in their own 32 x 16 boxes and lost what turned out of them. Each is double size now: every
    # affine entry of row 2 it draws on frames 5-40 has OAM attr0 bit 9
    from .soma_souls_red import clear_slots, CMB, SOMA_MP
    clear_slots(t)
    t.write(CMB + 5, 8, GLAD)
    t.write(SOMA_MP, 16, 120)
    for _ in range(4):
        hold_him(t)
        t.run(1)
    t.keys("UP+B")
    dbl = []
    for f in range(44):
        if f == 2:
            t.keys("none")
        hold_him(t)
        keep_at(t, 100, -100)()
        t.run(1)
        if f >= 5:
            oam = bytes(t.mem(0x07000000, 1024))
            for i in range(128):
                a0, a2 = int.from_bytes(oam[8 * i:8 * i + 2], "little"), int.from_bytes(oam[8 * i + 4:8 * i + 6], "little")
                if (a0 >> 8) & 1 and (a2 >> 12) == 2:
                    dbl.append((f, bool(a0 & 0x200)))
    r["G"]["double"] = (len(dbl), sum(1 for _, d in dbl if d))
    want(dbl and all(d for _, d in dbl), "G: its turned halves not drawn double size (clipped as they turn): %r",
         r["G"]["double"])
    for _ in range(200):
        if not any(s["on"] == K_GLAD for s in slots(t)):
            break
        hold_him(t)
        t.run(1)
    wait_still(t, 20)
    wc = ((hx - 130) // 16, frow - 1)
    cells.put([wc], fv)
    _, _, _, rows = throw(p, GLAD, 120, 100, keep_at(t, 100, -100))
    cells.back()
    r["G"]["wall_songs"] = songs_started(img, p.delta, rows)
    got = track(rows, K_GLAD)
    got = got.get(next(iter(got), None), {})
    xs = [(f, s["x"]) for f, s in sorted(got.items())]
    back = next((f for (f0, a), (f, b) in zip(xs, xs[1:]) if b > a), None)
    sp = [(got[f]["x"] - got[f - 1]["x"]) for f in (back - 2, back) if f in got and f - 1 in got] if back else []
    r["G"]["wall"] = {"back": back, "speeds": sp}
    want(back is not None and len(sp) == 2 and sp[0] < 0 < sp[1] and abs(abs(sp[1]) - abs(sp[0]) // 2) <= 8,
         "G: a wall did not send it back at half its speed: %r", r["G"]["wall"])
    hits = [int(f) for f, v in r["G"]["wall_songs"].items() if SND_GLAD_HIT in v]
    want(back is not None and len(hits) == 2 and hits[1] in (back - 1, back), "G: its 0x%X not started once as it lands "
         "and once as the wall sends it back (frame %r): frames %r", SND_GLAD_HIT, back, hits)
    wait_still(t, 30)
    return r


def part_a(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    ex, ey = s32(t.read(SOMA_S + 4, 32)), s32(t.read(SOMA_S + 8, 32))     # his exact place (1/1024 px)
    tiles = {10: None}
    _, _, mp0, rows = throw(p, DISC, 120, 32, keep_at(t, -50, -24), tiles_at=tiles)
    common(p, img, want, "A", DISC, mp0, rows, tiles, K_DISC)
    got = track(rows, K_DISC)
    k = next(iter(got), None)
    got = got.get(k, {})
    tab = SINE + p.delta - 0x08000000
    sine = lambda a: sine16(lambda i: int.from_bytes(img[tab + 2 * i:tab + 2 * i + 2], "little"), a)  # noqa: E731
    a, bad, rule = 0x6000, [], {}
    for f in range(DISC_LAST + 1):
        d = 26 - f
        rr = (60 * sine(d * 0x4EC)) >> 16
        a = (a + 0x276) & 0xFFFF
        rule[f] = (ex + ((rr * sine(a + 0x4000)) >> 6), ey - 24 * 1024 + ((rr * sine(a)) >> 6))
        if f not in got or (got[f]["x"], got[f]["y"]) != rule[f]:
            bad.append(f)
    r["A"] = {"bad": bad[:3], "last": max(got, default=None), "mtx1": rows[1]["mtx"].get(31 - (k or 0)),
              "dealt": [(q["f"], q["hit"]) for q in rows if q["hit"]]}
    want(not bad and max(got, default=None) == DISC_LAST, "A: its arc is not Aria's rule, frames 0-%d: %r", DISC_LAST,
         r["A"])
    want(all(abs((rule[f][0] - ex) / 1024 - x) < 1 / 64 and abs((rule[f][1] - ey) / 1024 - y) < 1 / 64
             for f, (x, y) in DISC_ARIA.items()), "A: the rule is not Aria's measured places: %r",
         {f: ((rule[f][0] - ex) / 1024, (rule[f][1] - ey) / 1024) for f in DISC_ARIA})
    m = r["A"]["mtx1"] or [0, 0, 0, 0]
    want(all(abs(a_ - b_) <= abs(b_) / 100 + 1 for a_, b_ in zip(m, DISC_MTX1)),
         "A: its matrix on frame 1 is not Aria's measured (1%%): %r", m)
    want(rehits_ok(r["A"]["dealt"], DISC), "A: the sprite on its arc not hit, again every 11 frames (Aria's rule, round "
         "6's batch): %r", r["A"]["dealt"])
    wait_still(t, 20)
    return r


KDOLL, K_KDOLL = 51, 0x39
GFX[KDOLL], SONG[KDOLL] = 6, 0xE5
KD_ARIA = {0: (-9.5, -18.5), 1: (-10.996, -20.875)}       # relative to his whole pixel (Aria's exact + 0.25 in x)
KD_BLINK, KD_LAST = 180, 209


def part_k(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 160) // 16, hx // 16 + 2)], floor_value(t))
    cells.put([(c, frow - j) for c in range((hx - 160) // 16, (hx - 16) // 16) for j in (1, 2, 3)], 0)
    tiles = {12: None}
    _, _, mp0, rows = throw(p, KDOLL, 120, 214, keep_at(t, -30, -30), tiles_at=tiles)
    cells.back()
    common(p, img, want, "K", KDOLL, mp0, rows, tiles, K_KDOLL)
    got = track(rows, K_KDOLL)
    got = got.get(next(iter(got), None), {})
    x, y, v, vy, bad = (hx - 8) * 1024, (hy - 16) * 1024, -0x18000, -2560, []
    for f in range(30):
        x += v >> 6
        y += vy
        vy = min(vy + 128, 8192)
        v = min(v + 0x100, 0)
        if f in got and (got[f]["x"], got[f]["y"]) != (x, y):
            bad.append(f)
        if f in KD_ARIA:
            want(abs(x / 1024 - hx - KD_ARIA[f][0]) < 1 / 256 and abs(y / 1024 - hy - KD_ARIA[f][1]) < 1e-9,
                 "K: the rule is not Aria's measured place on frame %d", f)
    rest = got.get(KD_BLINK - 1)
    blink = next((f for f, s in sorted(got.items()) if (s["vy"] >> 24 & 15) == 2), None)
    r["K"] = {"bad": bad[:3], "rest_y": (rest["y"] >> 10) - frow * 16 if rest else None, "blink": blink,
              "last": max(got, default=None), "dealt": [q["f"] for q in rows if q["hit"]]}
    want(not bad, "K: its flight is not Aria's arithmetic: %r", bad[:3])
    want(rest is not None and r["K"]["rest_y"] == 0, "K: not at rest on the floor's top row (Aria's): %r", r["K"])
    want(blink == KD_BLINK and r["K"]["last"] == KD_LAST, "K: not blinking from %d and gone after %d: %r", KD_BLINK,
         KD_LAST, r["K"])
    want(not r["K"]["dealt"], "K: it hurt the sprite (Aria's doll has no box): %r", r["K"]["dealt"])
    wait_still(t, 20)
    return r


PARTS = [("S", part_s), ("L", part_l), ("T", part_t), ("G", part_g), ("A", part_a), ("K", part_k)]


def soma_reds5e(check="soma-reds5e", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS5E_MUTATE", "")
    name = "soma-reds5e" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    parts = os.environ.get("SOMA_REDS5E_PARTS", "")
    res.update(session_c(img, out, want, parts.split(",") if parts else None, PARTS))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds5e": soma_reds5e,
          "soma-reds5e-mars-demo": lambda: soma_reds5e("soma-reds5e-mars-demo", "mars-demo")}
