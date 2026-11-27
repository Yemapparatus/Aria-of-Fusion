"""The damage numbers of Samus's hits in the castle (the lead's play report of 2026-11-12: "All damage values read as 1
when attacking enemies"; src/samus/weapons.c hit_enemy; docs/design/m3-heroes.md section 5).

samus-damage-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute.
  S  New as SAMUS, the real ride and crossing into 00-04, then 00-03 by Aria's room request: RIGHT with B taps into the
     zombies until a shot hits one.
  P  the same ride and room, twice over: her beams set to Wide alone and to Wide with Plasma, firing into the
     zombies for 260 frames each, counting the frames on which an enemy lost HP and, of those, the ones on which
     no projectile slot of hers was emptied -- a shot that hurt something and stayed alive, which is what going
     through means.
  N  New as SOMA in the same image, the same room: RIGHT with B taps (his swing) until he hits one (Aria's own hero,
     the yardstick: his number is the HP his hit takes).
On the first frame an enemy's HP falls: every damage number Aria made that frame (an entity with the update routine
cvaos sub_08042DE8; its digits at +0x18..+0x22, right-aligned, 0x0C blank: read at run time, VERIFIED against the HP)
is read and compared with the HP each enemy lost.
Then (m5, 2026-11-13) the enemy's own defence field (+0x3D) is raised and its HP topped up, and she hits it again;
then (2026-11-16) she is given missiles and hits with one (R held), the defence still raised. The raised defence is
120 since 2026-11-16: Chaos's core with all its eyes down (cvaos sub_080A4C0C, read; 120 measured), the yardstick of
the lead's figures ("a fully upgraded beam does 20 damage to Chaos core with all eyes down ... a fully upgraded
missile does 50"; the demo's kit is fully upgraded).
Judged: in N the numbers are the HP taken (Aria's own rule, and the digit reading); in S the same, and more than 1;
and all three of her hits took exactly what Aria's own damage step gives for the attack the unit handed over against
the defence it met (((attack - defence / 2) * (256 - defence)) >> 8, at least 1; cvaos sub_08021530, read), the hit
against the raised defence taking less than the first; the attacks are MARS's figures x 98/5 (beams) and x 31/9
(missiles); against 120 her beam takes 20 and her missile 50. Last (the lead, later on 2026-11-16: "the starting
beam does 10dmg to a Merman, but the full beam remains what it currently is"), her beams are taken away (MARS's plain
shot is then worth 2) and every live enemy given the Merman's defence, 3 (enemy 3 in the ROM's table): one beam hit,
whose attack is weapons.c beam_attack's, 12, and which takes 10.
Mutations: SAMUS_DAMAGE_MUTATE=one (SM_MUT_DAMAGE_ONE): the old hit (the damage less 1 taken off by the unit, then
Aria's handler with an attack of 0, which deals 1 and shows 1): S fails. SAMUS_DAMAGE_MUTATE=table
(SM_MUT_DAMAGE_TABLE): on a MARS base her damage comes from the unit's copy of Fusion's per-type table instead of
MARS's own routines, as it did until 2026-11-13, so her beam pickups move nothing: the attack judgment fails.
SAMUS_DAMAGE_MUTATE=nopierce (SM_MUT_NO_PIERCE): no shot of hers goes through what it hits, so P's Plasma
judgment fails. SAMUS_DAMAGE_MUTATE=scale (SM_MUT_DAMAGE_SCALE_ONE): one scale (x 3) for every weapon, as before the
lead's sixth play report (2026-11-16: beams x 2, missiles x 1/2): the beam and missile scale judgments fail.
SAMUS_DAMAGE_MUTATE=nodef (SM_MUT_DAMAGE_NODEF): the attack computed backwards from a wanted damage, as it was until 2026-11-13, so the enemy's
defence cancels out and every enemy takes the same: the defence judgments fail. SAMUS_DAMAGE_MUTATE=flat
(SM_MUT_BEAM_FLAT): every beam x 98/5, as before the lead's later word that day: the starting beam judgment fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import re
import subprocess
import sys

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
WPN = 0x0203DD00                  # weapons.c: +0x39 MARS's beam damage, +0x3A its charged beam, +0x3B its missile,
                                  # +0x3C the attack of the last hit, +0x3E the defence it met
SB_EQ = 0x02035800 + (0x03001310 - 0x03000000)   # her swap buffer's gEquipment (MARS's SamusUpgrades)
PROJ_BUF = 0x02035800 + 0x960     # her projectile table in the swap buffer, 16 x 0x20 (status byte first)
SHOT_BEAM = (98, 5)               # weapons.c shot_attack (the lead, 2026-11-16): a beam hit's attack is its damage x 98/5
                                  # with every beam; with fewer, beam_attack below (the lead, later that day)
SHOT_MISS = (31, 9)               # and a missile's x 31/9 (x 6 and x 3/2 earlier that day, x 3 before)
LEAD_BEAM, LEAD_MISSILE = 20, 50  # the lead: a fully upgraded beam does 20 to Chaos's core with all eyes down, a missile 50
LEAD_START, MERMAN_DEF = 10, 3    # and the starting beam 10 to a Merman (enemy 3: its defence, ROM 0x080E9644 + 3 x 0x24 + 0x14)


def beam_attack(d, r):
    """weapons.c beam_attack: a beam hit of figure d when MARS's plain shot is worth r: d x (86 r - 136) / 3 r."""
    return d * (86 * r - 136) // (3 * r)
EQ_WEAPONS, EQ_MISSILES = 0x0B, 4 # her gEquipment: weaponsStatus (bit 0 missiles), current missiles
# MARS's own beam rule is 2 + wave + ice + wide (ref/mars-fusion-asm/src/nonlinear/beam-stacking.s, read), with
# bits 1 wide, 3 wave, 4 ice of gEquipment.beamStatus. Charge (bit 0) is left clear: only-charge has its own x1.5.
MARS_BEAM = ((0x00, 2), (0x02, 3), (0x0A, 4), (0x1A, 5))
DEF_POKE = 120                    # the defence the check gives the enemy for its second and third hits (Aria's own field
                                  # +0x3D): Chaos's core with all eyes down (cvaos sub_080A4C0C, read; 120 measured)
NUM_DIGITS = 0x18                 # the number entity's digits, 11 bytes, 0x0C blank


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def live_enemies(t):
    return [e for e in range(0x1B, 0x49) if t.read(P0 + e * SLOT, 32)]


def number_fn():
    out = subprocess.check_output([sys.executable, os.path.join(C.projconfig.ROOT, "tools", "layout.py"), "aria",
                                   "0x08042DE8"], text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16) | 1


def numbers(t, fn, before):
    out = []
    for e in range(0x49, 0xD0):
        if e in before or t.read(P0 + e * SLOT, 32) != fn:
            continue
        d = bytes(t.mem(P0 + e * SLOT + NUM_DIGITS, 11))
        digits = "".join(str(b) for b in d if b <= 9)
        if digits:
            out.append(int(digits))
    return sorted(out)


def session(img, out, tag, hero, fn, P, mode="hits"):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        if hero == 0:
            H.new_game(p, 0, P, tag + ": New as SAMUS")
            W.ride_in(p, P, tag + ": New")
            W.step_off_and_board(p, 0, P, tag + ": board")
            W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
        else:
            H.new_game(p, 1, P, tag + ": New as SOMA")
            p.run(120)
        aria_room_request(t, 0, 3, 300, 159)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and (hero == 1 or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
                break
        p.run(40)

        def hps():
            return {e: s16(t.read(P0 + e * SLOT + 0x34, 16)) for e in range(0x1B, 0x49) if t.read(P0 + e * SLOT, 32)}
        def one_hit(first, raise_def=False, arm="", name=None, defence=DEF_POKE):
            """Fire until an enemy loses HP; the drops, the numbers Aria drew, and (m5) the attack the unit handed
            over with the defence it met. With raise_def, every live enemy is given DEF_POKE and the HP to
            survive on every frame of the pass, so whatever her shot reaches meets the raised defence. arm "R+"
            holds R throughout, which arms her missiles (Fusion's own key)."""
            for f in range(700):
                # Since the lead's sixth play report (2026-11-16) doubled her beams the zombies of 00-03 die to these
                # hits and drop souls, and the steps after the first found none to hit (measured: the second and
                # third steps hit nothing in 700 frames, and differently from run to run). The check is about the
                # figures of a hit, not kills: every live enemy keeps HP enough to live (raise_def also gives it
                # the raised defence).
                for e in live_enemies(t):
                    a = P0 + e * SLOT
                    if raise_def:
                        t.write(a + 0x3D, 8, defence)
                    if 0 < s16(t.read(a + 0x34, 16)) < 0x2000:
                        t.write(a + 0x34, 16, 0x3000)
                if f % 40 < 30:
                    t.keys("RIGHT+" + arm + "B" if f % 8 < 2 else "RIGHT" + ("+" + arm[:-1] if arm else ""))
                else:
                    t.keys(arm + "B" if f % 8 < 2 else (arm[:-1] or "none"))
                h0 = hps()
                before = {e for e in range(0x49, 0xD0) if t.read(P0 + e * SLOT, 32) == fn}
                t.run(1)
                h1 = hps()
                hit = [e for e in h0 if e in h1 and h1[e] < h0[e]]
                if hit and arm and not 10 <= t.read(WPN + 0x30, 16) <= 14:
                    continue                           # a beam shot still flying: only a missile's hit counts here
                if hit and not arm and (10 <= t.read(WPN + 0x30, 16) <= 14 or t.read(WPN + 0x30, 16) == 18):
                    continue                           # (lane GA, batch 14) a missile still flying from the step
                                                       # before: only a beam's hit counts here (since her shots hit
                                                       # with their own box, weapons.c, one of them reached the
                                                       # starting beam's step: "attack 155")
                if hit:
                    r = {"frame": f, "drops": sorted(h0[e] - h1[e] for e in hit), "slot": hit[0],
                         "numbers": numbers(t, fn, before), "attack": t.read(WPN + 0x3C, 16),
                         "defence": t.read(WPN + 0x3E, 8), "type": t.read(WPN + 0x30, 16)}
                    t.keys("none")
                    t.run(2)
                    t.shot(os.path.join(out, "%s-hit%s.png" % (tag, name or ("" if first else "-def"))))
                    return r
            return {}
        if mode == "pierce":
            # m5 (2026-11-13, the lead: "Plasma beam does phase through enemies, but it then does per-frame
            # damage, so larger enemies take more damage"). MARS makes a beam shot go through what it hits when
            # the Plasma Beam is owned, and the shot then hurts what it is inside again on the next frame. Her
            # mechanism: a shot that does not go through is cleared in the same pass as its hit, so on the frame
            # it hurts something its slot stops being live. A frame on which an enemy loses HP and no projectile
            # slot of hers was emptied is therefore a shot that went through what it hit.
            res = {"pierce": {}}
            for name, bits in (("plasma", 0x06), ("plain", 0x02)):
                t.write(SB_EQ + 0x0A, 8, bits)
                for e in live_enemies(t):
                    t.write(P0 + e * SLOT + 0x34, 16, 0x3000)
                t.run(6)
                hp = {e: s16(t.read(P0 + e * SLOT + 0x34, 16)) for e in live_enemies(t)}
                was = set()
                hits = through = 0
                shots = t.read(WPN + 0x1C, 32)         # weapons.c: hits her **shots** have landed
                for f in range(260):
                    t.keys("RIGHT+B" if f % 10 < 2 else "RIGHT")
                    t.run(1)
                    blk = bytes(t.mem(PROJ_BUF, 16 * 0x20))
                    now = {k for k in range(16) if blk[k * 0x20] & 1}
                    for e in list(hp):
                        if t.read(P0 + e * SLOT, 32):
                            hp[e] = s16(t.read(P0 + e * SLOT + 0x34, 16))
                    # m5 36: only a hit her **shot** made counts here. Running right for 260 frames she boosts,
                    # and the contact of a damaging pose takes an enemy's HP without ending any shot, which this
                    # probe would read as a shot that went through (it did, once, with each enemy's own box:
                    # the contact box reaches what the one 16 x 32 box did not).
                    now_shots = t.read(WPN + 0x1C, 32)
                    took = now_shots > shots
                    shots = now_shots
                    if took:
                        hits += 1
                        if not (was - now):            # nothing of hers ended this frame: the shot went through
                            through += 1
                    was = now
                t.keys("none")
                t.run(10)
                res["pierce"][name] = {"hits": hits, "through": through}
                t.shot(os.path.join(out, "P-%s.png" % name))
            return res
        res = one_hit(True)
        if hero == 0:
            # m5 (2026-11-13): her damage must follow MARS's own rules on a MARS base, not Fusion's per-type
            # constants, or her beam and missile pickups would not move it. The unit asks MARS's own routines
            # inside the swap and keeps what they say in its block; poking her beam upgrades and reading the
            # block back is what shows the figure is MARS's and not a table of ours.
            kept = t.read(SB_EQ + 0x0A, 8)
            res["mars"] = {"kept": "0x%02X" % kept, "cached": [], "beam": t.read(WPN + 0x39, 8),
                           "charged": t.read(WPN + 0x3A, 8), "missile": t.read(WPN + 0x3B, 8)}
            for bits, _ in MARS_BEAM:
                t.write(SB_EQ + 0x0A, 8, bits)
                t.run(8)
                res["mars"]["cached"].append(t.read(WPN + 0x39, 8))
            t.write(SB_EQ + 0x0A, 8, kept)
            t.run(8)
        if hero == 0 and res.get("slot"):
            # m5: the same weapon against a higher defence must take less, as Aria's own step does for Soma. The
            # defence is Aria's own field (+0x3D of the entity); the check pokes it, nothing of the image does.
            # The enemy of the first hit cannot be used for it: that hit can be the end of it, and a hit leaves
            # it flashing (+0x2D) and out of the player's reach (+0x72 bit 2) besides, both of which her pass
            # reads as Aria's own step does (m5 30), so by the time it can be hit again its slot may hold
            # another enemy. Every live enemy is given the raised defence on every frame of the second pass
            # instead, so whatever her next shot reaches meets it.
            res["own_defence"] = t.read(P0 + res["slot"] * SLOT + 0x3D, 8)
            res["hard"] = one_hit(False, raise_def=True)
            # The lead's sixth play report (2026-11-16): her missiles hit at half their strength of before, her beams
            # at twice. A missile hit, with her missiles given and armed (R held) and every live enemy's defence put
            # back to the room's own (the zombies of 00-03 share one), so that its drop is a real figure.
            # (2026-11-16, the lead's figures) against the raised defence too: Chaos's core with all eyes down.
            t.write(SB_EQ + EQ_WEAPONS, 8, t.read(SB_EQ + EQ_WEAPONS, 8) | 1)
            t.write(SB_EQ + EQ_MISSILES, 16, 50)
            t.run(4)
            res["missile_hit"] = one_hit(False, raise_def=True, arm="R+", name="-missile")
            res["missile_hit"]["missiles_left"] = t.read(SB_EQ + EQ_MISSILES, 16)
            # The lead, later on 2026-11-16: "the starting beam does 10dmg to a Merman, but the full beam remains
            # what it currently is". Her beams taken away (MARS's plain shot is then worth 2) and every live enemy
            # given the Merman's defence: one beam hit.
            kept = t.read(SB_EQ + 0x0A, 8)
            t.write(SB_EQ + 0x0A, 8, 0)
            t.run(8)
            res["start_beam"] = one_hit(False, raise_def=True, name="-start", defence=MERMAN_DEF)
            res["start_beam"]["mars_beam"] = t.read(WPN + 0x39, 8)
            t.write(SB_EQ + 0x0A, 8, kept)
    finally:
        t.close()
    return res


def samus_damage(check="samus-damage-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_DAMAGE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "one":
        opts["defines"] = {"SM_MUT_DAMAGE_ONE": 1}
    if mut == "nodef":
        opts["defines"] = {"SM_MUT_DAMAGE_NODEF": 1}
    elif mut == "table":
        opts["defines"] = {"SM_MUT_DAMAGE_TABLE": 1}
    elif mut == "nopierce":
        opts["defines"] = {"SM_MUT_NO_PIERCE": 1}
    elif mut == "scale":
        opts["defines"] = {"SM_MUT_DAMAGE_SCALE_ONE": 1}
    elif mut == "flat":
        opts["defines"] = {"SM_MUT_BEAM_FLAT": 1}
    img, _ = C.build_variant("damage-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    fn = number_fn()
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    s = session(img, out, "S", 0, fn, P)
    n = session(img, out, "N", 1, fn, P)
    pr = session(img, out, "P", 0, fn, P, mode="pierce")
    res["P"] = pr
    res.update({"S": s, "N": n})
    want(n.get("drops") and n.get("numbers") == n.get("drops"), "N: Soma's hit took %r HP and Aria showed %r",
         n.get("drops"), n.get("numbers"))
    want(s.get("drops") and s.get("numbers") == s.get("drops") and min(s.get("numbers") or [0]) > 1,
         "S: her hit took %r HP and Aria showed %r (it must show what the hit took, more than 1)", s.get("drops"),
         s.get("numbers"))

    def aria_step(a, d):
        """Aria's own damage step (cvaos sub_08021530, read): ((attack - defence / 2) * (256 - defence)) >> 8."""
        return max(1, ((a - d // 2) * (256 - d)) >> 8)
    hard = s.get("hard") or {}
    mh = s.get("missile_hit") or {}
    for name, r, key in (("S", s, "drops"), ("S hard", hard, "drops"), ("S missile", mh, "numbers")):
        # A missile's hit can be more than the zombie has left (measured: 66 against 17 HP), so its judgment is on
        # the number Aria drew, which the other two judge equal to the HP taken.
        want(r.get("attack") and r.get(key) and r[key][0] == aria_step(r["attack"], r.get("defence", 0)),
             "%s: the hit handed Aria an attack of %r against a defence of %r, so Aria's own step gives %r, and it "
             "took %r (%s)", name, r.get("attack"), r.get("defence"),
             aria_step(r.get("attack") or 0, r.get("defence") or 0), r.get(key), key)
    want(hard.get("defence") == DEF_POKE and s.get("defence") is not None and hard.get("drops")
         and s.get("drops") and hard["drops"][0] < s["drops"][0],
         "S: with the defence raised from %r to %r the same weapon took %r, before %r (less wanted: the enemy's "
         "defence must count)", s.get("defence"), hard.get("defence"), hard.get("drops"), s.get("drops"))
    m = s.get("mars") or {}
    want(m.get("cached") == [d for _, d in MARS_BEAM],
         "S: her beam damage read %r as her beam upgrades went %r; MARS's own rule (2 + wave + ice + wide) wants "
         "%r, so the unit is not asking MARS for it", m.get("cached"), ["0x%02X" % b for b, _ in MARS_BEAM],
         [d for _, d in MARS_BEAM])
    sb = s.get("start_beam") or {}
    want(sb.get("mars_beam") == 2 and sb.get("defence") == MERMAN_DEF and sb.get("type") is not None
         and sb.get("type") < 10 and (sb.get("drops") or [None])[0] == LEAD_START
         and sb.get("attack") == beam_attack(2, 2),
         "S start: her starting beam (MARS %r, attack %r) took %r against the Merman's defence %r; the lead wants %d",
         sb.get("mars_beam"), sb.get("attack"), sb.get("drops"), sb.get("defence"), LEAD_START)
    want(m.get("beam") and s.get("attack") == m["beam"] * SHOT_BEAM[0] // SHOT_BEAM[1],
         "S: the hit handed over an attack of %r; MARS says her beam is worth %r, which at the beam scale of %d/%d is %r",
         s.get("attack"), m.get("beam"), SHOT_BEAM[0], SHOT_BEAM[1], (m.get("beam") or 0) * SHOT_BEAM[0] // SHOT_BEAM[1])
    # The lead's figures, measured on Aria's own step against the core's defence (the demo's kit is fully upgraded:
    # MARS's beam 5, missile 45).
    want(m.get("beam") == 5 and hard.get("defence") == DEF_POKE and (hard.get("drops") or [None])[0] == LEAD_BEAM,
         "S hard: her fully upgraded beam (MARS %r) took %r against Chaos's core's defence %r; the lead wants %d",
         m.get("beam"), hard.get("drops"), hard.get("defence"), LEAD_BEAM)
    want(m.get("missile") == 45 and mh.get("defence") == DEF_POKE and (mh.get("numbers") or [None])[0] == LEAD_MISSILE,
         "S missile: her fully upgraded missile (MARS %r) took %r against Chaos's core's defence %r; the lead wants %d",
         m.get("missile"), mh.get("numbers"), mh.get("defence"), LEAD_MISSILE)
    want(m.get("missile"), "S: MARS's own missile damage was never read (the block holds %r)", m.get("missile"))
    want(m.get("missile") and mh.get("attack") == m["missile"] * SHOT_MISS[0] // SHOT_MISS[1]
         and mh.get("missiles_left", 50) < 50,
         "S missile: the hit handed over an attack of %r (missiles left %r of 50); MARS says her missile is worth %r, "
         "which at the missile scale of 31/9 is %r", mh.get("attack"), mh.get("missiles_left"), m.get("missile"),
         (m.get("missile") or 0) * SHOT_MISS[0] // SHOT_MISS[1])
    pc = pr.get("pierce") or {}
    want((pc.get("plasma") or {}).get("through", 0) > 0,
         "P: with the Plasma Beam owned every hit ended the shot that made it (%r), so her shots are not going "
         "through what they hit", pc.get("plasma"))
    want((pc.get("plain") or {}).get("hits", 0) > 0 and (pc.get("plain") or {}).get("through", 1) == 0,
         "P: without the Plasma Beam a hit left the shot alive (%r); only a shot that goes through does that",
         pc.get("plain"))
    want(hard.get("numbers") == hard.get("drops"), "S hard: Aria showed %r for a hit that took %r",
         hard.get("numbers"), hard.get("drops"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-damage-mars-demo": samus_damage}
