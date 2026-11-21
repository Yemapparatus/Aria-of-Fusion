"""Round 6, lane O2 (docs/design/m8-soma-souls.md 50.4): Devil, Manticore and Curly, his body as the demon and its rush,
on the station. src/soma/blues.c ("Devil, Manticore and Curly"), souls.c (struct Dk +4 = 4), soma_gfx.c (the pose hook).

Aria (Skill_Devil_Manticore_Curly_Use 0x0802EFB0 and his state 9 at 0x0801A9A4, read; tools/spikes/soma-souls/
blue_soul.py 18|19|20 --plan "R:90,none:40" --tag E, the castle's 00-00 facing left, build/soma-combat/blue-18E/,
19E/, 20E/): animation 25 on the press frame, 32 for 46 frames, the second (33 / 43 / 76) for 12; on frame 59 the
rush (34 / 42 / 75) with its box (-24, -64, 48, 68), base (60 / 70 / 50), song (0x1B1 / 0x1B2 / 0x1B0); his speed
0 to frame 59, then (f - 59) / 16 px; let go on frame 90: the box gone, the speed's last step on 91 with the return
(35 / 44 / 77) to frame 103, then 3/8 px less a frame to rest (1.625 ... 0.125, 0 on 97); animation 0 on 104; MP
one every 2 frames from frame 1.

soma-souls-dv  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Devil (blue soul 18) owned and equipped, his record written from it, a hand-over to s1-west-tube (Sector 1
  room 49, a long room: room 21 has a wall 4 px to his right and a pit on his left), RIGHT 8 frames; a Hornoad spawned
  (a sprite every blue soul hurts). For each of Devil, Manticore and Curly (combat.c's G.blue set to 19 and 20 for the
  last two) the Hornoad held in its box (30 px over his feet) from frame 60 (its hits apart from the song on 59),
  Fusion's invincibility timer held:
  V  R held 90 frames, then let go 20: his pose (SOUL_POSE) and the animation soma_gfx.c draws Aria's on every frame to
     103, struct Dk +4 = 4 to 102, his move each frame Aria's (mirrored: facing right), the song on frame 59 only,
     its box's hits on frames 60 and 77 (a sprite once every 16 frames, Aria's wait 15, and the Hornoad's 17-frame
     flash after a hit, Fusion's), the first for the variant's
     guardian worth by lane R's rule through the unit's scale, MP on the odd frames to 89 (a regeneration tick
     allowed). Then a walk back left and a turn right.
soma-souls-dv-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_DV_MUTATE), each must make the check fail:
  none      BLUES_MUT_NONE: the companions not built, R calls nothing.
  still     BLUES_MUT_DV_STILL: the demon does not rush (its moves fail).
  harmless  BLUES_MUT_DV_HARMLESS: its box hurts nothing (its hits fail).
  nopose    SOMA_GFX_MUT_NO_SOUL_POSE: soma_gfx.c draws no soul's pose (the drawn animations fail).
  nosongs   BLUES_MUT_NO_SONGS: the blue souls' songs not played.
  colours   SOMA_GFX_MUT_DEMON_COLOURS: his own colours in the demon's pose (51.2).
  flash     SC_MUT_BLUE_FLASH: Fusion's hit flash holds a blue soul's hit back, as before (V's 76 becomes 77; 51.4).
  panther   SC_MUT_PANTHER_25: Black Panther with Buer's wait 25, as before (P fails; 51.4).
P (round 6's playtest batch, 51.4) after the three: Black Panther worn (G.blue 3), RIGHT+R 80 frames with the Hornoad
  held 26 px in front of him and 12 px over his feet (51.7: inside Aria's 48 x 48 box, clear of his body): its hits 61
  frames apart (Aria's wait 60, the audit's measured 1 and 62).
  pbody     SC_MUT_PANTHER_BODY: Black Panther's box his body, as before (P fails: no hit; 51.7).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from . import soma_elements as E
from .soma_life import Play, F_X, F_Y, INVINC, ANIM, SPRITES
from .soma_exp import C_spawn, TUBE_ROOM, HORNOAD
from . import frontend_common as F
from .soma_souls_sk import snd, songs, SND_STARTED, BLUE_INV, BLUE, G_BLUE, S_MP, BAL, W_FRAC, K
import layout  # noqa: E402

DEVIL = 18
S_X = 0x03006004
SOUL_POSE, DK_ON = 0x03006EE0, 0x030065DC
DV = 0x03006C16                   # blues.c struct Dv: +0 state, +1 t, +2 back, +3 right, +4 s16 speed, +6 variant
VARIANTS = ((18, (32, 33, 34, 35), 60, 0x01, 0x1B1), (19, (32, 43, 42, 44), 70, 0x00, 0x1B2),
            (20, (32, 76, 75, 77), 50, 0x01, 0x1B0))     # soul, animations, base, elements (lane R's BLUE_EL), song
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "still": "BLUES_MUT_DV_STILL", "harmless": "BLUES_MUT_DV_HARMLESS",
               "nopose": "SOMA_GFX_MUT_NO_SOUL_POSE", "nosongs": "BLUES_MUT_NO_SONGS",
               "colours": "SOMA_GFX_MUT_DEMON_COLOURS", "flash": "SC_MUT_BLUE_FLASH", "panther": "SC_MUT_PANTHER_25",
               "pbody": "SC_MUT_PANTHER_BODY"}


def aria_moves():
    """His move each frame from the press, in 1/1024 px, facing right (Aria's measured, mirrored)."""
    out, v = [], 0
    for f in range(110):
        if 60 <= f <= 91:
            v = (f - 59) * 64
        elif f >= 92:
            v = max(0, v - 384)
        out.append(v)
    return out


def aria_poses(a):
    return [25] + [a[0]] * 46 + [a[1]] * 12 + [a[2]] * 32 + [a[3]] * 13


SET = 0x082097D8                  # vanilla Aria: Soma's palettes, 0x20 each (symbols.txt sa_aria_soma_palette)


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    p = Play(img_path, out, "tmp-dv")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (DEVIL - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((DEVIL - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, DEVIL)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(10)
        want(t.read(G_BLUE, 8) == DEVIL, "the unit read blue soul %d", t.read(G_BLUE, 8))
        slot = C_spawn(t, HORNOAD, t.read(F_Y, 16) - 24 * 4, t.read(F_X, 16) - 200 * 4)
        want(slot is not None, "no free sprite slot for the Hornoad")
        ENEMY_SLOT = slot if slot is not None else 23
        ENEMY = SPRITES + ENEMY_SLOT * 0x38
        hold = {"in": False, "body": False, "fwd": 0}

        def place():
            if hold["in"]:
                top, bot = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0A, 4)))
                left, right = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0E, 4)))
                t.write(ENEMY + 4, 16, (t.read(F_X, 16) + hold["fwd"] * 4 - (left + right) // 2) & 0xFFFF)
                t.write(ENEMY + 2, 16, (t.read(F_Y, 16) - (12 if hold["body"] else 30) * 4 - (top + bot) // 2) & 0xFFFF)
            else:
                t.write(ENEMY + 4, 16, t.read(F_X, 16) - 200 * 4)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(ENEMY + 0x26, 8, 8)                 # (its touch does not reach him)
            t.write(INVINC, 8, 0)                       # (no blink on his row: the Hornoad's touch is held off)

        def frame(key):
            place()
            mp0 = t.read(S_MP, 16)
            t.keys(key)
            t.run(1)
            dv = bytes(t.mem(DV, 8))
            return {"state": dv[0], "pose": t.read(SOUL_POSE, 8), "drawn": t.read(ANIM, 8), "dk": t.read(DK_ON, 8),
                    "x": t.read(S_X, 32), "mp_before": mp0, "mp": t.read(S_MP, 16), "snd": snd(t),
                    "hits": t.read(BAL + 0x0A, 8), "dealt": t.read(BAL + 8, 16), "dv": list(dv),
                    "row0": bytes(t.mem(0x05000200, 32)),
                    "vx": t.read(0x0300600C, 32), "knock": t.read(0x03006003, 8), "gr": t.read(0x03006002, 8)}

        def idle(n, key=None):
            for _ in range(n):
                frame(key)
        idle(40)
        t.write(ENEMY + 0x14, 16, 2000)
        moves = aria_moves()
        for soul, anims, base, el, song in VARIANTS:
            tag = str(soul)
            t.write(G_BLUE, 8, soul)
            idle(8)
            intl = t.read(BAL + 6, 16)
            n0, x0 = t.read(SND_STARTED, 16), t.read(S_X, 32)
            rows = [frame("R") for _ in range(60)]
            frac0 = t.read(W_FRAC + ENEMY_SLOT, 8)
            hold["in"] = True                           # (from frame 60: its hits apart from the song on 59)
            rows += [frame("R") for _ in range(20)]
            if soul == DEVIL:
                t.shot(os.path.join(out, "V.png"))      # (the rush's frame 80)
            rows += [frame("R") for _ in range(10)] + [frame(None) for _ in range(20)]
            hold["in"] = False
            res = r[tag] = {}
            poses = [x["pose"] - 1 for x in rows[:104]]
            want(poses == aria_poses(anims), "%s: his poses %r (Aria's %r)", tag, poses, aria_poses(anims))
            want(rows[104]["pose"] == 0, "%s: his pose not let go on frame 104 (%d)", tag, rows[104]["pose"] - 1)
            bad = [(i, x["drawn"], x["pose"] - 1) for i, x in enumerate(rows[:104]) if x["drawn"] != x["pose"] - 1]
            res["drawn_bad"] = bad[:3]
            want(not bad, "%s: soma_gfx.c drew %d other animations (first %r)", tag, len(bad), bad[:2])
            dks = [x["dk"] for x in rows[:105]]
            want(dks == [4] * 103 + [0] * 2, "%s: struct Dk +4 %r (4 to frame 102)", tag, dks)
            got = [(x["x"] - (rows[i - 1]["x"] if i else x0)) for i, x in enumerate(rows)]
            res["moves"] = got
            want(got == moves, "%s: his moves %r (Aria's %r)", tag, got, moves)
            res["songs"] = songs(rows, n0)
            want(res["songs"][:1] == [(59, song)] and [q for q in res["songs"] if q[1] in (0x1B0, 0x1B1, 0x1B2)]
                 == [(59, song)], "%s: songs %r (0x%X on frame 59 only; the hits' own after)", tag, res["songs"], song)
            hit_at = [i for i in range(1, len(rows)) if rows[i]["hits"] != rows[i - 1]["hits"]]
            res["hit_at"] = hit_at
            # (a sprite once every 16 frames, Aria's wait 15; the Hornoad's 17-frame flash after a hit, Fusion's, holds
            # a blue soul's next hit back to 17: combat.c attack_box, the station's rule for every soul)
            want(hit_at == [60, 76], "%s: its box hurt on frames %r (60 and 76: Aria's wait 15, the Hornoad's flash "
                 "holding it back no longer, 51.4)", tag, hit_at)
            if hit_at:
                worth = base + (base >> 3) * (intl >> 1)
                ew, er = E.table(t.read(0x0300002C, 8), t.read(ENEMY + 0x1D, 8))
                worth = E.rule(worth, el, ew, er)[0]
                res["first"] = (rows[hit_at[0]]["dealt"] - rows[hit_at[0] - 1]["dealt"], (worth + frac0) // K)
                want(res["first"][0] == res["first"][1], "%s: its first hit dealt %d, not the guardian worth %d (INT "
                     "%d) / %d = %d", tag, res["first"][0], worth, intl, K, res["first"][1])
            # his colours (51.2): Aria's palette k of his set (0x082097D8 + 0x20 k) on each frame, as measured
            k, first = {18: (2, 48), 19: (3, 48), 20: (5, 60)}[soul]
            pals = [img[SET + delta - 0x08000000 + 0x20 * j:SET + delta - 0x08000000 + 0x20 * j + 32] for j in (0, k)]
            got_k = [0 if x["row0"] == pals[0] else k if x["row0"] == pals[1] else -1 for x in rows]
            res["pal"] = [(i, g) for i, g in enumerate(got_k) if not i or g != got_k[i - 1]]
            exp_k = [k if first <= i <= 91 else 0 for i in range(len(rows))]
            want(got_k == exp_k, "%s: his row 0 by frame %r (Aria's: palette %d on frames %d to 91)", tag, res["pal"],
                 k, first)
            drops = [i for i, x in enumerate(rows[:90]) if x["mp"] < x["mp_before"]]
            res["mp_drops"] = drops[:6]
            odd = [i for i in range(1, 90, 2)]
            want(set(drops) <= set(odd) and len(drops) >= len(odd) - 2, "%s: MP fell on frames %r (the odd ones)",
                 tag, drops[:8])
            idle(26, "LEFT")                            # back, and right again
            idle(2, "RIGHT")
            idle(30)
            t.write(ENEMY + 0x14, 16, 2000)
            t.write(S_MP, 16, 80)
        # P (51.4): Black Panther's dash, the Hornoad held in his body: a hit every 61 frames (Aria's wait 60)
        t.write(G_BLUE, 8, 3)
        t.write(S_MP, 16, 200)
        idle(4)
        t.write(ENEMY + 0x14, 16, 2000)
        hold["in"], hold["body"], hold["fwd"] = True, True, 26   # (51.7: inside Aria's box, clear of his body)
        p_rows = [frame("RIGHT+R") for _ in range(80)]
        hold["in"], hold["body"], hold["fwd"] = False, False, 0
        p_hits = [i for i in range(1, len(p_rows)) if p_rows[i]["hits"] != p_rows[i - 1]["hits"]]
        r["panther"] = {"hits": p_hits, "moved": (p_rows[-1]["x"] - p_rows[0]["x"]) >> 10}
        want(len(p_hits) >= 2 and all(b - a == 61 for a, b in zip(p_hits, p_hits[1:])),
             "P: Black Panther's dash hurt the Hornoad on frames %r (61 apart: Aria's wait 60)", p_hits)
        idle(10)
    finally:
        t.close()
    return r


def soma_souls_dv(check="soma-souls-dv", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_DV_MUTATE", "")
    name = "soma-souls-dv" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["run"] = session(img, out, want, layout.load().aria_delta)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-dv": soma_souls_dv,
          "soma-souls-dv-mars-demo": lambda: soma_souls_dv("soma-souls-dv-mars-demo", "mars-demo")}
