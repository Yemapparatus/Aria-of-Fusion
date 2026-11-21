"""Lane O2 of round 4 (docs/design/m8-soma-souls.md 11): yellow souls that give back HP or MP, and Basilisk, on the
station. src/soma/souls.c ("Kind 4") and its hooks (life.c soma_take_damage, combat.c sc_mp_regen, souls.c's own
souls_swing_atk and souls_def).

soma-souls-yellow     vanilla base; the soma-life image (hero units, the test unit hero-probe). Five tracer sessions,
  one per yellow soul equipped (none, Arc Demon, Giant Worm, Wooden Golem, Basilisk), each: New with SOMA, the soul
  owned and equipped, his record, the walk to Sector 1 room 21 (as soma-life), his MP set to 20; then
  M  130 frames standing, the room's sprite parked away: the frames his MP rose on. Aria (tools/spikes/soma-souls/
     o2_hits.py): 1 every 64 frames; with Wooden Golem also 1 every 32 (4 more in 130 frames; its ticks fall on the
     ordinary ones' frames too).
  H  the sprite put on him until it hits once: the HP it cost and his MP across that frame. Aria: Arc Demon gives the
     cost x 2 as MP (7 HP, 14 MP: measured twice), up to his maximum; the others nothing. Basilisk: his DEF + DEF / 4 (Aria's 11 to 13), so
     the cost is the area's rule for that DEF (soma_damage_rule.py) for the same raw damage.
  W  200 frames standing, the sprite parked away: the frames his HP rose on and by how much. Aria: Giant Worm 5 HP on
     the 61st frame of standing hurt (speed 0) and every 61 after, capped at his maximum; the others nothing.
  S  B: the swing's ATK (soma.c WeapState +2) must be Aria's own ATK with the soul (read in the castle before leaving:
     Basilisk ATK - ATK / 2, DEF + DEF / 4, 15 to 8 and 11 to 13), and H's cost the area's rule for Aria's DEF with it.
     Lubicant (section 13): his HP 160 of 320 in both worlds (Aria's ATK 20); Headhunter: 48 souls collected in his
     record (Aria's ATK 19, DEF 13).
  Y  (round 6's playtest batch, m8-soma-souls.md 51.5; none, Lubicant, Headhunter) UP+B: the INT the souls' worth
     used (souls.c's diagnostic) is Aria's INT with the soul (read in the castle: currentStats); START: his menu's
     main page shows STR, CON, INT (rows 5-7) and ATT, DEF (rows 5-6, right) equal to Aria's with the soul.
soma-souls-yellow-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_Y4_MUTATE), each must make the check fail:
  none  SOULS_MUT_Y4_NONE: the four do nothing.
  lub   SOULS_MUT_Y5_NONE: Lubicant and Headhunter do nothing (their S and H fail).
  menu  SOULS_MUT_Y6_MENU: his menu leaves Lubicant and Headhunter out, as before (Y fails).
  int   SOULS_MUT_Y6_INT: the souls' worth without the yellow soul's INT, as before (Y fails).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from . import soma_damage_rule as R
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21, SOMA_HP, SOMA_MP, LIFE
from . import frontend_common as F

YELLOW_INV = 0x112
SOULS = (("none", None), ("Arc Demon", 17), ("Giant Worm", 9), ("Wooden Golem", 10), ("Basilisk", 14),
         ("Lubicant", 12), ("Headhunter", 13))
LUB_HP, HH_SOULS = 160, 48                 # Lubicant at half of his 320 HP; Headhunter with 48 souls (yellow_scaled.py)
A_SOULS = 0x02013264                       # gEwramData totalNbrSoulsCollected (cvaos ewram.h; player block +8)
W_ATK = 0x03006042
A_ATK, A_DEF = 0x020131EE, 0x020131F0      # cvaos ewram.h currentATK, currentDEF
SOULS_INT_LAST = 0x03006EE8                # souls.c (round 6's batch): the INT the souls' worth last used
MAP0 = 0x0600E000                          # his menu's BG0 map (soma_menu.py)
SH_MAXHP, SH_MAXMP = 0x03006128, 0x0300612A
S_VX = 0x0300600C
MUT_DEFINES = {"none": "SOULS_MUT_Y4_NONE", "lub": "SOULS_MUT_Y5_NONE", "menu": "SOULS_MUT_Y6_MENU", "int": "SOULS_MUT_Y6_INT"}


def session(img, out, want, tag, soul):
    p = Play(img, out, "tmp-y4-%s" % tag.replace(" ", "-").lower())
    t = p.t
    r = {"soul": soul}
    try:
        p.new()
        p.wait_aria()
        if soul is not None:
            inv = V.ARIA_PLAYER + YELLOW_INV + soul // 2
            t.write(inv, 8, t.read(inv, 8) | (1 << (4 * (soul & 1))))
            t.write(V.ARIA_PLAYER + 0x0F, 8, soul + 1)
        hp_ref = LUB_HP if tag == "Lubicant" else 300
        if tag == "Lubicant":
            t.write(V.ARIA_PLAYER + 0x1E, 16, LUB_HP)    # Aria's currentHP
        if tag == "Headhunter":
            t.write(A_SOULS, 16, HH_SOULS)
        t.run(30)                                    # Aria's own frame makes the soul's entity (sub_08031F3C)
        r["aria_atk"], r["aria_def"] = t.read(A_ATK, 16), t.read(A_DEF, 16)
        r["aria_st"] = [t.read(A_ATK + 4 + 2 * k, 16) for k in range(3)]   # currentStats STR, CON, INT (0x020131F2)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, hp_ref, 80) is not None, "%s: the probe could not write his record", tag)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "%s: no lit Fusion frame", tag)
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "%s: not in room 21 (room %d)", tag, t.read(F.F_ROOM, 8))
        t.write(ENEMY + 0x14, 16, 2000)

        def park():
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
        for _ in range(20):
            park()
            t.run(1)
        t.write(SOMA_MP, 16, 20)
        mp = []
        for f in range(130):
            park()
            t.run(1)
            mp.append(t.read(SOMA_MP, 16))
        r["m_rise"] = [f for f in range(1, 130) if mp[f] > mp[f - 1]]
        r["m_gain"] = mp[-1] - mp[0]
        # H
        t.write(INVINC, 8, 0)
        hits0, hp0 = t.read(LIFE + 6, 8), t.read(SOMA_HP, 16)
        for _ in range(90):
            p.enemy_onto_hero()
            mp_before = t.read(SOMA_MP, 16)
            t.run(1)
            if t.read(LIFE + 6, 8) != hits0:
                break
        r["raw"] = t.read(LIFE + 2, 16)
        r["cost"] = hp0 - t.read(SOMA_HP, 16)
        r["want_cost"] = R.cost_here(t, r["raw"], r["aria_def"])
        r["mp_gain"] = t.read(SOMA_MP, 16) - mp_before
        r["mp_room"] = (t.read(SH_MAXMP, 16) or 120) - mp_before
        # W
        hp = []
        for f in range(200):
            park()
            t.run(1)
            hp.append((t.read(SOMA_HP, 16), t.read(S_VX, 32)))
        r["w_rise"] = [(f, hp[f][0] - hp[f - 1][0]) for f in range(1, 200) if hp[f][0] > hp[f - 1][0]]
        r["w_still"] = next((f for f in range(200) if hp[f][1] == 0), None)
        r["maxhp"] = t.read(SH_MAXHP, 16)
        r["hp_end"] = hp[-1][0]
        # S
        t.write(SOMA_HP, 16, hp_ref)                 # (Lubicant's ATK reads his HP: Aria's was read at this HP)
        t.keys("B")
        t.run(2)
        t.keys("none")
        park()
        t.run(3)
        r["atk"] = t.read(W_ATK, 8)
        if tag in ("none", "Lubicant", "Headhunter"):
            # Y (round 6's playtest batch, 51.5): the souls' INT (a red soul thrown) and his menu's figures
            for _ in range(40):
                park()
                t.run(1)
            t.write(SOMA_HP, 16, hp_ref)
            t.write(SOMA_MP, 16, 80)
            t.write(SOULS_INT_LAST, 8, 0)
            t.keys("UP+B")
            t.run(2)
            t.keys("none")
            for _ in range(8):
                park()
                t.run(1)
            r["int_used"] = t.read(SOULS_INT_LAST, 8)
            for _ in range(80):
                park()
                t.run(1)
            t.write(SOMA_HP, 16, hp_ref)
            t.keys("START")
            t.run(2)
            t.keys("none")
            t.run(50)
            cells = {(row, c): t.read(MAP0 + 2 * (row * 32 + c), 16) & 0x3FF for row in range(4, 10)
                     for c in (12, 13, 14, 22, 23, 24)}

            def digits(row, cs):
                return int("".join(str(cells[(row, c)] - 0x300) for c in cs if 0x300 <= cells[(row, c)] <= 0x309)
                           or "-1")
            r["menu"] = {row: (digits(row, (12, 13, 14)), digits(row, (22, 23, 24))) for row in range(4, 10)}
            shown = [r["menu"][5][0], r["menu"][6][0], r["menu"][7][0], r["menu"][5][1], r["menu"][6][1]]
            aria = r["aria_st"] + [r["aria_atk"], r["aria_def"]]
            want(shown == aria, "%s Y: his menu shows STR, CON, INT, ATT, DEF %r; Aria's %r", tag, shown, aria)
            want(r["int_used"] == r["aria_st"][2], "%s Y: the souls' worth used INT %d; Aria's %d", tag,
                 r["int_used"], r["aria_st"][2])
            t.shot(os.path.join(out, "Y-%s.png" % tag.replace(" ", "-").lower()))
    finally:
        t.close()
    return r


def soma_souls_yellow(check="soma-souls-yellow", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_Y4_MUTATE", "")
    name = "soma-souls-yellow" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    for tag, soul in SOULS:
        res[tag] = session(img, out, want, tag, soul)
    none = res["none"]
    ordinary = [f for f in none["m_rise"]]
    want(len(ordinary) == 2 and ordinary[1] - ordinary[0] == 64, "none: MP rose on frames %r (every 64 expected)",
         ordinary)
    for tag, soul in SOULS:
        r = res[tag]
        want(r["cost"] > 0, "%s: the hit cost nothing", tag)
        if tag == "Wooden Golem":
            rise = r["m_rise"]
            want(r["m_gain"] == none["m_gain"] + 4 and all(b - a == 32 for a, b in zip(rise, rise[1:])),
                 "Wooden Golem: MP rose %d on %r (none's %d + 4, every 32 frames expected)", r["m_gain"], rise,
                 none["m_gain"])
        else:
            want(r["m_rise"] == ordinary, "%s: MP rose on %r, not none's %r", tag, r["m_rise"], ordinary)
        if tag == "Arc Demon":
            want(r["mp_gain"] == min(2 * r["cost"], r["mp_room"]), "Arc Demon: MP %+d across the hit of %d (2 x the "
                 "cost, up to his maximum: %d)", r["mp_gain"], r["cost"], min(2 * r["cost"], r["mp_room"]))
        else:
            want(r["mp_gain"] <= 0, "%s: MP %+d across the hit", tag, r["mp_gain"])
        if tag == "Giant Worm":
            rise = r["w_rise"]
            want(rise and all(d == 5 or r["hp_end"] == r["maxhp"] for _, d in rise), "Giant Worm: HP rose by %r", rise)
            want(r["w_still"] is not None and rise and rise[0][0] == r["w_still"] + 60,
                 "Giant Worm: first 5 HP on frame %r, speed 0 from %r (61st counted frame expected)",
                 rise[0][0] if rise else None, r["w_still"])
            want(all(b[0] - a[0] == 61 for a, b in zip(rise, rise[1:])), "Giant Worm: heals %r not 61 apart", rise)
        else:
            want(not r["w_rise"], "%s: HP rose standing (%r)", tag, r["w_rise"])
        want(r["atk"] == r["aria_atk"], "%s: swing ATK %d, not Aria's ATK with the soul %d", tag, r["atk"],
             r["aria_atk"])
        want(r["cost"] == r["want_cost"], "%s: a hit of %d cost %d, not the rule for Aria's DEF with the soul %d (%d)",
             tag, r["raw"], r["cost"], r["aria_def"], r["want_cost"])
    lub, hh = res["Lubicant"], res["Headhunter"]
    want(lub["aria_atk"] > none["aria_atk"] and hh["aria_atk"] > none["aria_atk"] and hh["aria_def"] > none["aria_def"],
         "Lubicant, Headhunter: Aria's own ATK %d, %d and DEF %d, %d not above none's %d, %d (yellow_scaled.py: 20 and "
         "19, 11 and 13)", lub["aria_atk"], hh["aria_atk"], lub["aria_def"], hh["aria_def"], none["aria_atk"],
         none["aria_def"])
    b = res["Basilisk"]
    want(b["aria_atk"] == none["aria_atk"] - none["aria_atk"] // 2 and b["aria_def"] == none["aria_def"]
         + none["aria_def"] // 4, "Basilisk: Aria's own ATK %d, DEF %d against none's %d, %d", b["aria_atk"],
         b["aria_def"], none["aria_atk"], none["aria_def"])
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-yellow": soma_souls_yellow,
          "soma-souls-yellow-mars-demo": lambda: soma_souls_yellow("soma-souls-yellow-mars-demo", "mars-demo")}
