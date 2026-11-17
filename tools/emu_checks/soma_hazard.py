"""The room's own damage to Soma on the station, with Galamoth and Skula (docs/design/m8-soma-mode.md 33): src/soma/
life.c hazard_step, combat.c sc_resolve (Galamoth and the yellow soul from his record). The lead (00-lead-directives.md,
2026-11-17, "Yes, Fusion's rates"): Galamoth is the Varia Suit to him and Galamoth with Skula the Gravity Suit, at
Fusion's own rates (mf SamusHazardDamage, read): no protection acid every frame, lava every 3rd, heat and cold every
10th, the knockback cold every 4th; Galamoth: heat and cold nothing, lava every 5th, acid every 2nd; Galamoth with
Skula: lava nothing, acid every 4th.

soma-hazard          vanilla base; the soma-life image (hero units, the test unit hero-probe). Four tracer sessions as
  Soma, one per kit in his record (written from Aria's own player block): nothing; Skula alone; Galamoth (ability soul
  5 owned and switched on); Galamoth with Skula. Each: New with SOMA, a hand-over to the Main Deck's docking hall
  (arrival 0x0002), his feet on its floor; then for each of the five hazards the room entry's damaging effect and
  effect line are poked in RAM (how Fusion marks a room's hazard: mf ClipdataCheckCurrentAffectingAtPosition) for 60
  frames, his HP put back to 300 first, the hazard taken away for 10 frames after. Counted: life.c's hazard ticks and
  his HP lost (3 a tick, numbers.h SOMA_HAZARD_HP).
  Three more sessions as SAMUS in the same image and room, her suit byte poked to none, Varia, Varia and Gravity, her
  energy to 1500: her energy lost in the same 60 frames of each hazard, 1 a tick (what Fusion itself does).
  Must hold: every count of his is the period's (60 // period, 0 for none) of the table above; and on the vanilla base
  hers are too, and his with nothing and with Skula alone equal hers with no suit, with Galamoth hers with Varia, with
  Galamoth and Skula hers with Gravity.
soma-hazard-mars-demo The same on the MARS demo base (skipped without the MARS patch). MARS rewrites Samus's hazard
  damage (its own rates for her suits), so there her figures are recorded, not compared; his are vanilla Fusion's.

Mutations (SOMA_HAZARD_MUTATE), each must make the check fail:
  nogalamoth  SOMA_MUT_HAZARD_NO_GALAMOTH: Galamoth protects nothing.
  noskula     SOMA_MUT_HAZARD_NO_SKULA: Skula adds nothing to Galamoth.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y, LIFE, SOMA_HP, SOMA_ON, G_EQ

HALL = 0x0002
ROOM_ENTRY = 0x030000A4           # gCurrentRoomEntry (mf linker.ld): +1 bg0Prop, +0x12 effectY, +0x14 damagingEffect
EFFECT_Y = 0x03000044             # gEffectYPosition
FLOOR_Y = 11 * 64 - 1
SKULA = 2
YELLOW_INV, ABIL_OWN, ABIL_ON = 0x112, 0x136, 0x13A   # player block (cvaos structs/ewram.h)
GALAMOTH = 5
FRAMES = 60
HP = 300
# name: (damagingEffect, effect line). Effect 3 is heat above its line and lava below: a line far below his feet gives
# heat. Lava 2, acid 4 below the line (0: the whole room); cold 6 and the knockback cold 5 the whole room.
HAZARDS = {"lava": (2, 0), "acid": (4, 0), "heat": (3, 0x7000), "cold": (6, 0), "cold-knockback": (5, 0)}
# Fusion's periods (mf SamusHazardDamage: timer > N, N of CONVERT_SECONDS), 0 = no damage.
PERIODS = {"none": {"lava": 3, "acid": 1, "heat": 10, "cold": 10, "cold-knockback": 4},
           "varia": {"lava": 5, "acid": 2, "heat": 0, "cold": 0, "cold-knockback": 0},
           "gravity": {"lava": 0, "acid": 4, "heat": 0, "cold": 0, "cold-knockback": 0}}
SOMA_KITS = (("nothing", False, False, "none"), ("Skula", False, True, "none"), ("Galamoth", True, False, "varia"),
             ("Galamoth+Skula", True, True, "gravity"))
SAMUS_SUITS = (("none", 0), ("varia", 0x10), ("gravity", 0x30))
MUT_DEFINES = {"nogalamoth": "SOMA_MUT_HAZARD_NO_GALAMOTH", "noskula": "SOMA_MUT_HAZARD_NO_SKULA"}


def set_hazard(t, effect, line):
    bg0 = t.read(ROOM_ENTRY + 1, 8)
    t.write(ROOM_ENTRY + 1, 8, bg0 or 1)
    t.write(ROOM_ENTRY + 0x12, 16, line)
    t.write(ROOM_ENTRY + 0x14, 8, effect)
    t.write(EFFECT_Y, 16, line)


def run_hazards(p, soma):
    """For each hazard: (ticks, life lost) over FRAMES frames; his ticks from life.c, her energy."""
    t = p.t
    out = {}
    t.write(F_X, 16, 200 * 4)
    t.write(F_Y, 16, FLOOR_Y)
    t.run(30)
    for name, (effect, line) in HAZARDS.items():
        if soma:
            t.write(SOMA_HP, 16, HP)
            t0 = t.read(LIFE + 0x10, 16)
        else:
            t.write(G_EQ, 16, 1500)
        before = t.read(SOMA_HP if soma else G_EQ, 16)
        set_hazard(t, effect, line)
        t.run(FRAMES)
        seen = t.read(LIFE + 0x0C, 8) if soma else None
        after = t.read(SOMA_HP if soma else G_EQ, 16)
        set_hazard(t, 0, 0)
        t.run(10)
        out[name] = {"lost": before - after, "ticks": (t.read(LIFE + 0x10, 16) - t0) if soma else before - after,
                     "hazard_seen": seen}
    return out


def soma_session(img, out, want, kit):
    tag, galamoth, skula, _ = kit
    p = Play(img, out, "tmp-h-" + tag)
    t = p.t
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        if skula:
            block[0x0F] = SKULA
            block[YELLOW_INV + SKULA // 2] |= 1 << (4 * (SKULA & 1))
        if galamoth:
            block[ABIL_OWN + GALAMOTH // 2] |= 1 << (4 * (GALAMOTH & 1))
            block[ABIL_ON] |= 1 << GALAMOTH
        want(p.put_record(bytes(block), HP, 80) is not None, "%s: the probe could not write his record", tag)
        aid = p.exit_to(HALL)
        want(aid == HALL and p.fusion_lit() and t.read(SOMA_ON, 8) == 1, "%s: no arrival as Soma in the docking "
             "hall (%r)", tag, aid)
        r = run_hazards(p, True)
        t.shot(os.path.join(out, "H-%s.png" % tag))
    finally:
        t.close()
    return r


def samus_session(img, out, want, suit):
    tag, bits = suit
    p = Play(img, out, "tmp-hs-" + tag)
    t = p.t
    try:
        p.new(soma=False)
        want(p.fusion_lit(), "Samus %s: no lit Fusion frame after New with SAMUS", tag)
        aid = p.exit_to(HALL)
        want(aid == HALL and p.fusion_lit() and t.read(SOMA_ON, 8) == 0, "Samus %s: no arrival as Samus in the "
             "docking hall (%r)", tag, aid)
        t.write(G_EQ + 0x0C, 8, (t.read(G_EQ + 0x0C, 8) & ~0x30) | bits)
        t.write(G_EQ + 2, 16, 1500)
        r = run_hazards(p, False)
    finally:
        t.close()
    return r


def soma_hazard(check="soma-hazard", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_HAZARD_MUTATE", "")
    name = "soma-hazard" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla", "soma": {}, "samus": {}}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    for suit in SAMUS_SUITS:
        res["samus"][suit[0]] = samus_session(img, out, want, suit)
    for kit in SOMA_KITS:
        res["soma"][kit[0]] = soma_session(img, out, want, kit)
    # The yardstick is vanilla Fusion's Samus. MARS rewrites SamusHazardDamage (ref/mars-fusion-asm src/nonlinear/
    # split-suits.s: damage a second from a table, the Varia Suit's 0.4 of it, acid under the Gravity Suit as under the
    # Varia), so on the MARS bases her figures are recorded only; his are vanilla Fusion's (the lead: "Fusion's rates").
    vanilla = base in (None, "vanilla")
    res["samus_is_yardstick"] = vanilla
    for suit, periods in PERIODS.items():
        her = res["samus"][suit]
        for h, per in periods.items():
            want(not vanilla or her[h]["ticks"] == (FRAMES // per if per else 0), "Samus (%s): %s took %d energy in "
                 "%d frames, not Fusion's every %d", suit, h, her[h]["ticks"], FRAMES, per)
    for tag, _, _, suit in SOMA_KITS:
        his, her = res["soma"][tag], res["samus"][suit]
        for h in HAZARDS:
            per = PERIODS[suit][h]
            want(his[h]["ticks"] == (FRAMES // per if per else 0), "Soma (%s): %s ticked %d times in %d frames, not "
                 "Fusion's every %d", tag, h, his[h]["ticks"], FRAMES, per)
            want(not vanilla or his[h]["ticks"] == her[h]["ticks"], "Soma (%s): %s ticked %d times in %d frames, "
                 "Samus (%s) %d", tag, h, his[h]["ticks"], FRAMES, suit, her[h]["ticks"])
            want(his[h]["lost"] == 3 * his[h]["ticks"], "Soma (%s): %s cost %d HP for %d ticks", tag, h,
                 his[h]["lost"], his[h]["ticks"])
            want(his[h]["hazard_seen"] not in (0, None), "Soma (%s): life.c saw no hazard in %s", tag, h)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-hazard": soma_hazard,
          "soma-hazard-mars-demo": lambda: soma_hazard("soma-hazard-mars-demo", "mars-demo")}
