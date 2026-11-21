"""Lane O2 of round 5 (docs/design/m8-soma-souls.md 17 on): the blue souls of round 5 on the station. src/soma/souls.c
("round 5: the blue souls"), its hooks in combat.c (guard_step).

soma-souls-blue     vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session per blue
  soul, each New with SOMA, the soul owned and equipped in Aria's player block (+0x0E), his record written from it, the
  walk to Sector 1 room 21 (as soma-life); the room's sprite parked away, Fusion's invincibility timer held.
  GA  Great Armor (blue 8). Aria (yellow_plan.py --blue 8): R held, 1 MP a frame from the press frame; STR 10 to 11 and
      ATK 15 to 16 while held, back when let go. Here: MP 79 on the press frame, one less each frame (the station's own
      MP return may give one back); a swing begun with R held has ATK 16 (soma.c's swing ATK), one begun after R is let
      go 15.
  AU  Alura Une (blue 17). Aria (yellow_plan.py --blue 17): R held with HP 200: 1 MP a frame, HP 210, 220, 230, 240 on
      the 17th, 34th, 51st and 68th frames from the press frame; at full HP nothing (no MP taken). Here: the same HP on
      the same frames, MP taken; then at his maximum HP, R held: no MP taken, the soul not out.
  FG  Final Guard (blue 7). Aria (yellow_plan.py --blue 7, read: SkillFinalGuardUse, the hurt routine's bit 0x2000): R
      held on his feet: state 10, animation 53, 1 MP a frame, he stays where he stood; a hit costs nothing and has no
      flinch. Here: on, 1 MP a frame, no move with LEFT held, animation 53; the room's sprite put on him: no HP lost, no
      knock, a block counted; then R let go, the same touch costs HP (the step's yardstick).
  MH  Medusa Head (blue 15). Aria (yellow_plan.py --blue 15, a jump): R in the air: vertical speed 0 from the press frame,
      sideways 0 from the next, still; 1 MP every 6 frames from the 6th; let go, he falls again (0.320, 0.578, 0.742,
      0.906 px a frame); on the ground nothing. Here: on the ground R takes nothing; in a jump with LEFT held, R held 30
      frames: vertical speed 0 throughout, sideways 0 from the second frame, his place still, MP Aria's (the station's own
      MP return allowed); let go, he falls from his kept fall speed by Aria's steps (+264, then +168 in 1/1024 px: the
      second acceleration 0x2800 and the fall's gravity).
soma-souls-blue-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_BLUE_MUTATE), each must make the check fail:
  b17   SOULS_MUT_B17_NONE: Great Armor and Alura Une do nothing (GA's ATK and AU's HP fail).
  b18   SOULS_MUT_B18_NONE: Final Guard blocks nothing, Medusa Head holds nothing (FG's block and MH's hold fail).
  nosongs  BLUES_MUT_NO_SONGS: the blue souls' songs not played (round 5, m8-soma-souls.md 26: Great Armor's 0x94,
        Alura Une's 0x140, Final Guard's 0x1A7, Medusa Head's 0x8C).
  p1none   SOMA_SND_MUT_PLAYER1_NONE (round 6, lane E, m8-soma-engine-r6.md 5): sound.c gives Aria's player 1 no group,
        as before round 6; blues.c no longer routes 0x94 and 0x140 itself (GA's and AU's songs fail).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, SOMA_HP, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F

BLUE_INV = 0xF8                              # player block: the blue souls' nibbles, byte b at b - 1
S_MP = 0x03006032
W_ATK = 0x03006042                           # soma.c struct WeapState +2: the swing's ATK
G = 0x030061C4                               # combat.c struct Guard: +0 on, +1 blue soul, +9 starts
MAXHP = 0x03006128
MUT_DEFINES = {"b17": "SOULS_MUT_B17_NONE", "b18": "SOULS_MUT_B18_NONE", "nosongs": "BLUES_MUT_NO_SONGS",
               "p1none": "SOMA_SND_MUT_PLAYER1_NONE"}
SND_STARTED, SND_LAST = 0x03006360, 0x03006366   # sound.c: songs started (u16), the last id started (round 5)
SOULS = (("Great Armor", 8), ("Alura Une", 17), ("Final Guard", 7), ("Medusa Head", 15))
SS = 0x03006000                              # soma.c struct SomaState: +2 grounded, +3 knock, +0xC vx, +0x10 vy
ANIM = 0x03006070                            # soma_gfx.c struct Anim +0: the animation drawn
O2 = 0x030065C0                              # souls.c struct O2: +0x14 Medusa Head holds him, +0x15 Final Guard's blocks
MV_AY = 0x03006174                           # soma.c struct Moves +0x34: Aria's second acceleration (s16)
MH_FALL = (328, 592, 760, 928)               # Aria, let go (yellow_plan.py --blue 15): 0.320, 0.578, 0.742, 0.906 px


def park(t, frames, keys="none"):
    t.keys(keys)
    for _ in range(frames):
        t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
        t.write(ENEMY + 2, 16, t.read(F_Y, 16))
        t.write(INVINC, 8, 40)
        t.run(1)
    t.keys("none")


def held(t, frames, keys_at=None):
    """R held for `frames` frames (keys_at: {frame: extra keys}); a row a frame."""
    rows = []
    for f in range(frames):
        k = "R" + ("+" + keys_at[f] if keys_at and f in keys_at else "")
        t.keys(k)
        t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
        t.write(INVINC, 8, 40)
        t.run(1)
        rows.append({"mp": t.read(S_MP, 16), "hp": t.read(SOMA_HP, 16), "on": t.read(G, 8), "atk": t.read(W_ATK, 8),
                     "snd": (t.read(SND_STARTED, 16), t.read(SND_LAST, 16))})
    t.keys("none")
    return rows


def songs(rows, n0):
    """(frame, id) of each song sound.c started, a frame's last one (round 5, m8-soma-souls.md 26)."""
    out, prev = [], n0
    for f, x in enumerate(rows):
        if x["snd"][0] != prev:
            out.append((f, x["snd"][1]))
        prev = x["snd"][0]
    return out


def drained(rows, mp0):
    """1 MP a frame from the first row, the station's MP return allowed to give one back once."""
    d = [mp0 - rows[0]["mp"]] + [rows[i - 1]["mp"] - rows[i]["mp"] for i in range(1, len(rows))]
    return d[0] == 1 and all(x in (0, 1) for x in d) and d.count(0) <= 1 + len(rows) // 64


def test_ga(t, want, r):
    t.write(S_MP, 16, 80)
    park(t, 10)
    n0 = t.read(SND_STARTED, 16)
    rows = held(t, 40, {10: "B"})
    park(t, 60)
    t.keys("B")
    t.run(3)
    t.keys("none")
    after = t.read(W_ATK, 8)
    park(t, 40)
    r["ga"] = {"mp": [x["mp"] for x in rows], "atk_held": rows[14]["atk"], "atk_after": after,
               "on": [x["on"] for x in rows[:3]]}
    want(drained(rows, 80), "GA: MP %r while held (Aria: 79 on the press frame, 1 a frame)", r["ga"]["mp"][:12])
    want(r["ga"]["atk_held"] == 16 and after == 15, "GA: the swing's ATK %d with R held, %d after (Aria: 16, 15)",
         r["ga"]["atk_held"], after)
    r["ga"]["songs"] = songs(rows, n0)
    want((31, 0x94) in r["ga"]["songs"], "GA: no 0x94 on frame 31 (Aria: every 32nd frame of its count): %r",
         r["ga"]["songs"])


def test_au(t, want, r):
    t.write(S_MP, 16, 80)
    t.write(SOMA_HP, 16, 200)
    park(t, 10)
    n0 = t.read(SND_STARTED, 16)
    rows = held(t, 75)
    hp = [x["hp"] for x in rows]
    r["au_songs"] = songs(rows, n0)
    want([x for x in r["au_songs"] if x[1] == 0x140] == [(16, 0x140), (33, 0x140), (50, 0x140), (67, 0x140)],
         "AU: Aria's 0x140 not at each heal: %r", r["au_songs"])
    r["au"] = {"hp": hp, "mp": [x["mp"] for x in rows][:12]}
    want(drained(rows, 80), "AU: MP %r while held (Aria: 1 a frame)", r["au"]["mp"])
    steps = [f for f in range(1, len(hp)) if hp[f] != hp[f - 1]]
    want(hp[0] == 200 and steps == [16, 33, 50, 67] and hp[-1] == 240,
         "AU: HP rose on frames %r to %d (Aria: 210, 220, 230, 240 on the 17th, 34th, 51st, 68th from the press)",
         [s + 1 for s in steps], hp[-1])
    park(t, 20)
    t.write(SOMA_HP, 16, t.read(MAXHP, 16))
    t.write(S_MP, 16, 80)
    rows = held(t, 12)
    r["au"]["full"] = [(x["mp"], x["on"]) for x in rows]
    want(all(x["mp"] == 80 and not x["on"] for x in rows), "AU: at full HP: %r (Aria: nothing)", r["au"]["full"])


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def test_fg(t, want, r):
    t.write(S_MP, 16, 80)
    park(t, 10)
    x0 = t.read(F_X, 16)
    n0 = t.read(SND_STARTED, 16)
    rows = held(t, 20, {k: "LEFT" for k in range(20)})
    r["fg_songs"] = songs(rows, n0)
    want(r["fg_songs"][:1] == [(0, 0x1A7)], "FG: not Aria's 0x1A7 on the press frame: %r", r["fg_songs"])
    an = t.read(ANIM, 8)
    x1 = t.read(F_X, 16)
    # the room's sprite put on him while he guards, then with R let go
    hp0, b0 = t.read(SOMA_HP, 16), t.read(O2 + 0x15, 8)
    t.write(INVINC, 8, 0)
    g = []
    t.keys("R")
    for f in range(20):
        t.write(ENEMY + 4, 16, t.read(F_X, 16))
        t.write(ENEMY + 2, 16, t.read(F_Y, 16))
        t.run(1)
        g.append((t.read(SOMA_HP, 16), t.read(SS + 3, 8), t.read(G, 8)))
    t.keys("none")
    blocks = t.read(O2 + 0x15, 8) - b0
    park(t, 60)
    t.write(INVINC, 8, 0)
    hp1 = t.read(SOMA_HP, 16)
    n = []
    for f in range(20):
        t.write(ENEMY + 4, 16, t.read(F_X, 16))
        t.write(ENEMY + 2, 16, t.read(F_Y, 16))
        t.run(1)
        n.append(t.read(SOMA_HP, 16))
    park(t, 60)
    r["fg"] = {"mp": [x["mp"] for x in rows], "on": [x["on"] for x in rows[:3]], "x": (x0, x1), "anim": an,
               "guarded": g, "blocks": blocks, "unguarded_hp": (hp1, n[-1])}
    want(drained(rows, 80) and all(x["on"] == 1 for x in rows), "FG: MP %r, on %r while held (Aria: 1 a frame)",
         r["fg"]["mp"][:8], [x["on"] for x in rows[:8]])
    want(x0 == x1 and an == 53, "FG: he moved (%d to %d) with LEFT held or not animation 53 (%d) while it guards", x0, x1,
         an)
    want(all(h == hp0 and k == 0 for h, k, _ in g) and blocks >= 1, "FG: the sprite's touch while guarding: %r, blocks %d "
         "(Aria: no HP lost, no flinch)", g[:6], blocks)
    want(n[-1] < hp1, "FG: the same sprite's touch with R let go cost nothing (%d to %d): the step proves nothing", hp1,
         n[-1])


def test_mh(t, want, r):
    t.write(S_MP, 16, 80)
    park(t, 10)
    rows = held(t, 12)
    r["mh"] = {"ground": [(x["mp"], x["on"]) for x in rows]}
    want(all(x["mp"] == 80 and not x["on"] for x in rows), "MH: on the ground R took %r (Aria: nothing)",
         r["mh"]["ground"])
    park(t, 30)
    for f in range(16):                          # a jump, then falling
        t.keys("LEFT+A" if f < 6 else "LEFT")
        t.write(INVINC, 8, 40)
        t.run(1)
    rows = []
    n0 = t.read(SND_STARTED, 16)
    for f in range(30):
        t.keys("LEFT+R")
        t.write(INVINC, 8, 40)
        t.run(1)
        rows.append({"mp": t.read(S_MP, 16), "vy": s32(t.read(SS + 0x10, 32)), "vx": s32(t.read(SS + 0xC, 32)),
                     "y": t.read(F_Y, 16), "hov": t.read(O2 + 0x14, 8), "on": t.read(G, 8),
                     "snd": (t.read(SND_STARTED, 16), t.read(SND_LAST, 16))})
    r["mh_songs"] = songs(rows, n0)
    want(r["mh_songs"][:1] == [(0, 0x8C)], "MH: not Aria's 0x8C on the press frame: %r", r["mh_songs"])
    kept = s32(t.read(O2 + 0x3E, 16) | (0xFFFF0000 if t.read(O2 + 0x3F, 8) & 0x80 else 0))
    fall = []
    for f in range(8):
        t.keys("LEFT")
        t.run(1)
        fall.append(s32(t.read(SS + 0x10, 32)))
    t.keys("none")
    park(t, 60)
    r["mh"].update({"held": [(x["mp"], x["vy"], x["vx"], x["y"]) for x in rows], "fall": fall})
    mp = [80] + [x["mp"] for x in rows]
    down = [k - 1 for k in range(1, len(mp)) if mp[k] < mp[k - 1]]
    want(down == [5, 11, 17, 23, 29] and all(mp[k] - mp[k - 1] <= 1 for k in range(1, len(mp))),
         "MH: MP fell on frames %r while held (Aria: one every 6 frames from the 6th; %r)", down, mp)
    want(all(x["vy"] == 0 for x in rows) and all(x["vx"] == 0 for x in rows[1:]) and len({x["y"] for x in rows}) == 1,
         "MH: held in the air: vy %r, vx %r, y %r (Aria: 0, sideways 0 from the next frame, still)",
         [x["vy"] for x in rows[:4]], [x["vx"] for x in rows[:4]], sorted({x["y"] for x in rows}))
    r["mh"]["kept"] = kept
    moving = [v for v in fall if v]
    steps = [b - a for a, b in zip(moving, moving[1:])]
    want(len(moving) >= 5 and moving[0] == kept + 264 and steps[:4] == [168] * 4, "MH: let go: speeds %r from the kept "
         "%d (Aria: the kept fall speed back with second acceleration 0x2800: +264 on its first frame here, then Aria's "
         "+0.164 a frame, 168 in 1/1024 px)", fall, kept)


def session(img, out, want, tag, blue):
    p = Play(img, out, "tmp-blue-" + tag.replace(" ", ""))
    t = p.t
    r = {"soul": tag}
    try:
        p.new()
        p.wait_aria()
        b = blue - 1
        inv = V.ARIA_PLAYER + BLUE_INV + b // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * (b & 1))))
        t.write(V.ARIA_PLAYER + 0x0E, 8, blue)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "%s: the probe could not write his record", tag)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "%s: no lit Fusion frame", tag)
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "%s: not in room 21 (room %d)", tag, t.read(F.F_ROOM, 8))
        want(t.read(G + 1, 8) == blue, "%s: the unit did not read blue soul %d from his record (%d)", tag, blue,
             t.read(G + 1, 8))
        park(t, 20)
        {"Great Armor": test_ga, "Alura Une": test_au, "Final Guard": test_fg, "Medusa Head": test_mh}[tag](t, want, r)
        t.shot(os.path.join(out, "B-%s.png" % tag.replace(" ", "")))
    finally:
        t.close()
    return r


def soma_souls_blue(check="soma-souls-blue", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BLUE_MUTATE", "")
    name = "soma-souls-blue" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUT_DEFINES[mut]: 1} if mut else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    only = os.environ.get("SOMA_BLUE_ONLY", "")
    for tag, blue in SOULS:
        if not only or tag in only.split(","):
            res[tag] = session(img, out, want, tag, blue)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-blue": soma_souls_blue,
          "soma-souls-blue-mars-demo": lambda: soma_souls_blue("soma-souls-blue-mars-demo", "mars-demo")}
