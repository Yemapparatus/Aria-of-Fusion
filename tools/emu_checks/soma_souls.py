"""Lane O, the other souls (docs/design/m8-soma-souls.md 4): the yellow souls that raise a stat, on the station.
src/soma/souls.c and its two hooks (soma.c swing_start, life.c soma_damage_in).

soma-souls-stats     vanilla base; the soma-life image (hero units, the test unit hero-probe). Four tracer sessions, one
  per yellow soul equipped (none; Triton, STR + 16; Dead Crusader, CON + 16; Red Crow, INT + 4), each:
  A  New with SOMA, in the castle: Aria's own ATK and DEF (gEwramData + 0x131EE, 0x131F0) with no yellow soul; the
     soul owned and equipped in Aria's player block, 30 frames (Aria's own frame makes the soul's entity when it is
     missing, sub_08031F3C), then Aria's ATK and DEF again. This is the yardstick: what vanilla Aria does with the
     soul. (Not through a hand-over: that restores Aria's player block from the kernel's copy and undoes the poke.)
  S  His record written from that player block, a hand-over to s1-save-room and the walk to Sector 1 room 21 (as
     soma-life). The unit reads the soul from his record. The room's large sprite is put on him: the HP he loses is
     Aria's rule 2 x raw - DEF (on the area's scale since m8-soma-mode.md 58: soma_damage_rule.py) with DEF = Aria's own DEF after the soul in A (since round 2's integration his DEF is
     Aria's figure for his record, lane E's combat.c sc_bal, and souls.c adds the soul's part). Then the sprite is put
     in front of him and he swings (B) the record's Broadsword (a heavy swing: the sprite takes only what counts as a
     charged beam), Fusion's invincibility timer held so that nothing hurts him from here on: the swing's ATK is
     Aria's ATK after the soul in A with the Broadsword's ATK in place of the weapon Aria wore there, and the sprite
     loses (ATK) / 10 of its health on that first hit (numbers.h SOMA_DMG_OUT_K; nothing carried yet).
  The sessions must also differ as Aria's figures say: Triton's swing ATK 16 over none's, Dead Crusader's hit 8 HP
  less than none's for the same raw damage, Red Crow's both equal to none's; and Aria's own figures must be Triton
  ATK + 16, Dead Crusader DEF + 8, Red Crow nothing (yellow_stats.py measured all fourteen).
soma-souls-stats-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutation (SOMA_SOULS_MUTATE), must make the check fail:
  none     SOULS_MUT_STATS_NONE: souls.c adds nothing (the Triton and Dead Crusader sessions fail).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from . import soma_damage_rule as R
from .soma_life import Play, SOMA_HP, LIFE, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F
from . import soma_elements as E

A_ATK, A_DEF = 0x020131EE, 0x020131F0   # cvaos ewram.h currentATK, currentDEF
YELLOW_INV = 0x112                # player block: yellowSoulInventory, a nibble per soul
WTR = 0x03006390                  # soma.c struct Water: +0 the yellow soul equipped (combat.c sc_resolve)
W_WEAPON, W_ATK, W_DEALT = 0x03006040, 0x03006042, 0x03006066   # soma.c struct WeapState +0, +2, +0x26 dealt
ARIA_WEAPONS = 0x08505D3C         # vanilla: Aria's weapon records, 28 B each, +0xA ATK (symbols.txt sa_aria_weapons)
DEF, K, HP0 = 11, 10, 300         # numbers.h SOMA_DEF, SOMA_DMG_OUT_K; the record's HP
SOULS = (("none", None), ("Triton", 24), ("Dead Crusader", 28), ("Red Crow", 29))
SAMUS_DIR = 0x03001244 + 0x12     # gSamusData direction (combat.c DIR)
BROADSWORD = 18                   # Aria's weapon 18, class 1 (heavy): the room's sprite takes only a charged beam,
                                  # since round 6's playtest batch his charged swing alone (soma.c swing_hit, lane C);
                                  # ATK 20 (read from the image)
from ._charged import CH, REC_CHG as CH_REC, LEAD_MULT   # lane C's charge state, record bit and multiplier
MUT_DEFINES = {"none": "SOULS_MUT_STATS_NONE"}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def session(img, out, want, tag, soul, delta):
    p = Play(img, out, "tmp-%s" % tag.replace(" ", "-").lower())
    t = p.t
    r = {"soul": soul}
    try:
        p.new()
        p.wait_aria()
        r["aria_before"] = (s16(t.read(A_ATK, 16)), s16(t.read(A_DEF, 16)))
        if soul is not None:
            inv = V.ARIA_PLAYER + YELLOW_INV + soul // 2
            t.write(inv, 8, t.read(inv, 8) | (1 << (4 * (soul & 1))))
            t.write(V.ARIA_PLAYER + 0x0F, 8, soul + 1)
        t.run(30)                                    # Aria's own frame makes the soul's entity (sub_08031F3C)
        r["aria_after"] = (s16(t.read(A_ATK, 16)), s16(t.read(A_DEF, 16)))
        r["aria_d_atk"] = r["aria_after"][0] - r["aria_before"][0]
        r["aria_d_def"] = r["aria_after"][1] - r["aria_before"][1]
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        r["aria_weapon"] = block[0x0C]               # the weapon Aria's figures above were computed with
        block[0x0C] = BROADSWORD                     # his record's weapon (Aria's own measure above is unchanged)
        block[0x58 + BROADSWORD] = max(1, block[0x58 + BROADSWORD])
        block = bytes(block)
        want(block[0x0F] == (soul + 1 if soul is not None else 0), "%s: Aria's player block lost the soul", tag)
        want(p.put_record(block, HP0, 20) is not None, "%s: the probe could not write his record", tag)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "%s: no lit Fusion frame", tag)
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "%s: not in room 21 (room %d)", tag, t.read(F.F_ROOM, 8))
        r["unit_yellow"] = t.read(WTR, 8)
        want(r["unit_yellow"] == (soul + 1 if soul is not None else 0), "%s: the unit read yellow byte %d", tag,
             r["unit_yellow"])
        # S, DEF: the sprite on him until it has hit once.
        hp0 = t.read(SOMA_HP, 16)
        for _ in range(90):
            p.enemy_onto_hero()
            t.run(1)
            if t.read(LIFE + 6, 8):
                break
        r["raw"] = t.read(LIFE + 2, 16)
        r["cost"] = hp0 - t.read(SOMA_HP, 16)
        # integration of round 2 (lane E's E7, combat.c sc_bal): his DEF is Aria's own figure for the record, so with
        # the soul it is Aria's DEF after the soul (the record's armour is Aria's)
        want_def = r["aria_after"][1]
        r["want_cost"] = R.cost_here(t, r["raw"], want_def)
        want(t.read(LIFE + 6, 8) == 1, "%s: the sprite did not hit him once (%d)", tag, t.read(LIFE + 6, 8))
        want(r["cost"] == r["want_cost"], "%s: a hit of %d cost %d HP, not 2 x %d - DEF %d = %d (Aria's DEF + %d)",
             tag, r["raw"], r["cost"], r["raw"], want_def, r["want_cost"], r["aria_d_def"])
        # S, ATK: the sprite parked in front of him, out of touch, and one swing.
        t.write(ENEMY + 0x14, 16, 2000)              # its health, so the hit cannot kill it
        for _ in range(100):                         # past his flinch, the sprite kept 80 px away from him and
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 80 * 4)    # Fusion's invincibility timer held (from here on
            t.write(ENEMY + 2, 16, t.read(F_Y, 16))             # nothing may hurt him: the room's other sprites
            t.write(INVINC, 8, 40)                              # reached him in 100 frames otherwise)
            t.run(1)
        r["hits_before_swing"] = t.read(LIFE + 6, 8)
        weapon = t.read(W_WEAPON, 8)
        r["weapon"] = weapon
        r["weapon_atk"] = t.read(ARIA_WEAPONS + delta + weapon * 28 + 0x0A, 16)
        face = 1 if t.read(SAMUS_DIR, 16) & 0x10 else -1             # combat.c DIR: KEY_RIGHT when facing right
        # round 6's playtest batch (lane C, m13-charged-swing.md 12; integrated by lane I): the room's sprite takes only a
        # charged beam, which since 2026-11-21 is his charged swing alone (no longer a heavy weapon's swing): his record
        # is given it, and B is held 70 frames with the sprite kept 80 px away (the press's plain swing meets nothing),
        # then let go in the loop below with the sprite in the blade's reach: the charged swing.
        t.write(CH_REC, 8, t.read(CH_REC, 8) | 1)
        t.keys("B")
        for _ in range(70):
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 80 * 4)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
            t.run(1)
        r["charge"] = t.read(CH, 8)
        dealt0, h0 = t.read(W_DEALT, 16), None
        t.keys("B")
        for f in range(30):
            # its near edge 12 px from his middle (its own hit box extents, +0x0E left and +0x10 right): out of his body,
            # inside the blade's reach
            ext = s16(t.read(ENEMY + (0x0E if face > 0 else 0x10), 16))
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + face * 12 * 4 - ext)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16) - 8 * 4)
            t.write(INVINC, 8, 40)
            if h0 is None:
                h0 = t.read(ENEMY + 0x14, 16)
            t.run(1)
            if f == 2:
                t.keys("none")
        t.run(10)
        r["swing_atk"] = t.read(W_ATK, 8)
        # round 6's batch (m11-soma-elements.md 16): a slot leaves the mask when Aria's re-hit wait runs out; soma.c
        # WMET (0x03006FB8) keeps the slots whose wait ran out this swing, so "met" is either
        r["hit_mask"] = t.read(W_WEAPON + 4, 32) | t.read(0x03006FB8, 32)
        r["blocked"] = t.read(W_WEAPON + 0x22, 8)
        r["hits_on_him"] = t.read(LIFE + 6, 8)
        r["dealt"] = t.read(W_DEALT, 16) - dealt0
        r["health_drop"] = h0 - t.read(ENEMY + 0x14, 16)
        # integration of round 2 (lane E's E7): the swing's ATK is Aria's ATK (STR + equipment) x the weapon kind's
        # 16ths (16): Aria's ATK after the soul, with the record's Broadsword in place of the weapon Aria wore
        r["aria_weapon_atk"] = t.read(ARIA_WEAPONS + delta + r["aria_weapon"] * 28 + 0x0A, 8) if r["aria_weapon"] < 59 else 0
        r["want_atk"] = r["aria_after"][0] - r["aria_weapon_atk"] + r["weapon_atk"]
        t.shot(os.path.join(out, "S-%s.png" % tag.replace(" ", "-").lower()))
        want(r["hits_before_swing"] == 1 and r["hits_on_him"] == 1, "%s: the sprite hit him again (%d, %d)", tag,
             r["hits_before_swing"], r["hits_on_him"])
        want(r["swing_atk"] == r["want_atk"], "%s: the swing's ATK is %d, not Aria's %d with the weapon's %d for %d",
             tag, r["swing_atk"], r["aria_after"][0], r["weapon_atk"], r["aria_weapon_atk"])
        want(r["hit_mask"] == 1 << 1 and r["blocked"] == 0, "%s: the swing did not meet the sprite (mask %#x, %d "
             "refused)", tag, r["hit_mask"], r["blocked"])
        want(r["weapon"] == BROADSWORD, "%s: his weapon is %d, not the record's", tag, r["weapon"])
        # round 5 (m11-soma-elements.md): the swing's worth then takes the station's elements by Aria's rule (the
        # lead's table for the room's area and the sprite, the Broadsword's elements read in Aria's ROM)
        ew, er = E.table(t.read(0x0300002C, 8), t.read(ENEMY + 0x1D, 8))
        # round 6 (m11-soma-elements.md 13): and his weapon's scale (the sprite is no boss)
        # round 6's playtest batch: the charged swing's x LEAD_MULT before the weapon's scale (lane C's order)
        want(r["charge"] >= 64, "%s: the charge was not full before the swing (%d)", tag, r["charge"])
        r["want_dealt"] = E.swung(E.rule(r["want_atk"], E.Aria().weapon_el(BROADSWORD), ew, er)[0] * LEAD_MULT) // K
        want(r["dealt"] == r["want_dealt"] and r["health_drop"] == r["want_dealt"],
             "%s: the swing took %d health (dealt %d), not ATK %d by the elements / %d = %d", tag, r["health_drop"],
             r["dealt"], r["want_atk"], K, r["want_dealt"])
    finally:
        t.close()
    return r


def soma_souls_stats(check="soma-souls-stats", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SOULS_MUTATE", "")
    name = "soma-souls" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    import layout
    delta = layout.load().aria_delta
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    for tag, soul in SOULS:
        res[tag] = session(img, out, want, tag, soul, delta)
    none, tri, dc, rc = (res[t] for t, _ in SOULS)
    want(none["aria_d_atk"] == 0 and none["aria_d_def"] == 0, "none: Aria's ATK or DEF moved with no soul: %r %r",
         none["aria_before"], none["aria_after"])
    want(tri["aria_d_atk"] == 16 and tri["aria_d_def"] == 0, "Triton: Aria added ATK %d, DEF %d (16, 0 expected)",
         tri["aria_d_atk"], tri["aria_d_def"])
    want(dc["aria_d_atk"] == 0 and dc["aria_d_def"] == 8, "Dead Crusader: Aria added ATK %d, DEF %d (0, 8 expected)",
         dc["aria_d_atk"], dc["aria_d_def"])
    want(rc["aria_d_atk"] == 0 and rc["aria_d_def"] == 0, "Red Crow: Aria added ATK %d, DEF %d (0, 0 expected)",
         rc["aria_d_atk"], rc["aria_d_def"])
    want(tri["swing_atk"] == none["swing_atk"] + 16, "Triton's swing ATK %d is not none's %d + 16", tri["swing_atk"],
         none["swing_atk"])
    want(dc["raw"] == none["raw"] and dc["cost"] == none["cost"] - 8,
         "Dead Crusader's hit (%d for raw %d) is not none's (%d for raw %d) less 8", dc["cost"], dc["raw"],
         none["cost"], none["raw"])
    want(rc["swing_atk"] == none["swing_atk"] and rc["cost"] == none["cost"],
         "Red Crow changed the station's figures (ATK %d, cost %d; none %d, %d)", rc["swing_atk"], rc["cost"],
         none["swing_atk"], none["cost"])
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-stats": soma_souls_stats,
          "soma-souls-stats-mars-demo": lambda: soma_souls_stats("soma-souls-stats-mars-demo", "mars-demo")}
