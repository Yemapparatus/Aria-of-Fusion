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
soma-souls-blue-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_BLUE_MUTATE), each must make the check fail:
  b17   SOULS_MUT_B17_NONE: Great Armor and Alura Une do nothing (GA's ATK and AU's HP fail).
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
MUT_DEFINES = {"b17": "SOULS_MUT_B17_NONE"}
SOULS = (("Great Armor", 8), ("Alura Une", 17))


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
        rows.append({"mp": t.read(S_MP, 16), "hp": t.read(SOMA_HP, 16), "on": t.read(G, 8), "atk": t.read(W_ATK, 8)})
    t.keys("none")
    return rows


def drained(rows, mp0):
    """1 MP a frame from the first row, the station's MP return allowed to give one back once."""
    d = [mp0 - rows[0]["mp"]] + [rows[i - 1]["mp"] - rows[i]["mp"] for i in range(1, len(rows))]
    return d[0] == 1 and all(x in (0, 1) for x in d) and d.count(0) <= 1 + len(rows) // 64


def test_ga(t, want, r):
    t.write(S_MP, 16, 80)
    park(t, 10)
    rows = held(t, 30, {10: "B"})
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


def test_au(t, want, r):
    t.write(S_MP, 16, 80)
    t.write(SOMA_HP, 16, 200)
    park(t, 10)
    rows = held(t, 75)
    hp = [x["hp"] for x in rows]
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
        {"Great Armor": test_ga, "Alura Une": test_au}[tag](t, want, r)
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
