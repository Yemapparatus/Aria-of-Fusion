"""The damage numbers of Samus's hits in the castle (the lead's play report of 2026-11-12: "All damage values read as 1
when attacking enemies"; src/samus/weapons.c hit_enemy; docs/design/m3-heroes.md section 5).

samus-damage-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute.
  S  New as SAMUS, the real ride and crossing into 00-04, then 00-03 by Aria's room request: RIGHT with B taps into the
     zombies until a shot hits one.
  N  New as SOMA in the same image, the same room: RIGHT with B taps (his swing) until he hits one (Aria's own hero,
     the yardstick: his number is the HP his hit takes).
On the first frame an enemy's HP falls: every damage number Aria made that frame (an entity with the update routine
cvaos sub_08042DE8; its digits at +0x18..+0x22, right-aligned, 0x0C blank: read at run time, VERIFIED against the HP)
is read and compared with the HP each enemy lost.
Then (m5, 2026-11-13) the enemy's own defence field (+0x3D) is raised to 100 and its HP topped up, and she hits it
again.
Judged: in N the numbers are the HP taken (Aria's own rule, and the digit reading); in S the same, and more than 1;
and both of her hits took exactly what Aria's own damage step gives for the attack the unit handed over against the
defence it met (((attack - defence / 2) * (256 - defence)) >> 8, at least 1; cvaos sub_08021530, read), the hit
against the raised defence taking less than the first.
Mutations: SAMUS_DAMAGE_MUTATE=one (SM_MUT_DAMAGE_ONE): the old hit (the damage less 1 taken off by the unit, then
Aria's handler with an attack of 0, which deals 1 and shows 1): S fails. SAMUS_DAMAGE_MUTATE=nodef
(SM_MUT_DAMAGE_TABLE): on a MARS base her damage comes from the unit's copy of Fusion's per-type table instead of
MARS's own routines, as it did until 2026-11-13, so her beam pickups move nothing: the three MARS judgments fail.
SAMUS_DAMAGE_MUTATE=nodef (SM_MUT_DAMAGE_NODEF): the attack computed backwards from a wanted damage, as it was until 2026-11-13, so the enemy's
defence cancels out and every enemy takes the same: the defence judgments fail.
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
SHOT_S = 3                        # weapons.c SHOT_S: a hit's attack is the projectile's damage times this
# MARS's own beam rule is 2 + wave + ice + wide (ref/mars-fusion-asm/src/nonlinear/beam-stacking.s, read), with
# bits 1 wide, 3 wave, 4 ice of gEquipment.beamStatus. Charge (bit 0) is left clear: only-charge has its own x1.5.
MARS_BEAM = ((0x00, 2), (0x02, 3), (0x0A, 4), (0x1A, 5))
DEF_POKE = 100                    # the defence the check gives the enemy for its second hit (Aria's own field +0x3D)
NUM_DIGITS = 0x18                 # the number entity's digits, 11 bytes, 0x0C blank


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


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


def session(img, out, tag, hero, fn, P):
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
        def one_hit(first):
            """Fire until an enemy loses HP; the drops, the numbers Aria drew, and (m5) the attack the unit handed
            over with the defence it met."""
            for f in range(700):
                if f % 40 < 30:
                    t.keys("RIGHT+B" if f % 8 < 2 else "RIGHT")
                else:
                    t.keys("B" if f % 8 < 2 else "none")
                h0 = hps()
                before = {e for e in range(0x49, 0xD0) if t.read(P0 + e * SLOT, 32) == fn}
                t.run(1)
                h1 = hps()
                hit = [e for e in h0 if e in h1 and h1[e] < h0[e]]
                if hit:
                    r = {"frame": f, "drops": sorted(h0[e] - h1[e] for e in hit), "slot": hit[0],
                         "numbers": numbers(t, fn, before), "attack": t.read(WPN + 0x3C, 16),
                         "defence": t.read(WPN + 0x3E, 8)}
                    t.keys("none")
                    t.run(2)
                    t.shot(os.path.join(out, "%s-hit%s.png" % (tag, "" if first else "-def")))
                    return r
            return {}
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
            ent = P0 + res["slot"] * SLOT
            res["own_defence"] = t.read(ent + 0x3D, 8)
            t.write(ent + 0x3D, 8, DEF_POKE)
            t.write(ent + 0x34, 16, 0x3000)            # enough HP left to survive the second hit
            t.run(2)
            res["hard"] = one_hit(False)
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
    img, _ = C.build_variant("damage-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    fn = number_fn()
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    s = session(img, out, "S", 0, fn, P)
    n = session(img, out, "N", 1, fn, P)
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
    for name, r in (("S", s), ("S hard", hard)):
        want(r.get("attack") and r.get("drops") and r["drops"][0] == aria_step(r["attack"], r.get("defence", 0)),
             "%s: the hit handed Aria an attack of %r against a defence of %r, so Aria's own step gives %r, and it "
             "took %r", name, r.get("attack"), r.get("defence"),
             aria_step(r.get("attack") or 0, r.get("defence") or 0), r.get("drops"))
    want(hard.get("defence") == DEF_POKE and s.get("defence") is not None and hard.get("drops")
         and s.get("drops") and hard["drops"][0] < s["drops"][0],
         "S: with the defence raised from %r to %r the same weapon took %r, before %r (less wanted: the enemy's "
         "defence must count)", s.get("defence"), hard.get("defence"), hard.get("drops"), s.get("drops"))
    m = s.get("mars") or {}
    want(m.get("cached") == [d for _, d in MARS_BEAM],
         "S: her beam damage read %r as her beam upgrades went %r; MARS's own rule (2 + wave + ice + wide) wants "
         "%r, so the unit is not asking MARS for it", m.get("cached"), ["0x%02X" % b for b, _ in MARS_BEAM],
         [d for _, d in MARS_BEAM])
    want(m.get("beam") and s.get("attack") == SHOT_S * m["beam"],
         "S: the hit handed over an attack of %r; MARS says her beam is worth %r, which at the scale of %d is %r",
         s.get("attack"), m.get("beam"), SHOT_S, SHOT_S * (m.get("beam") or 0))
    want(m.get("missile"), "S: MARS's own missile damage was never read (the block holds %r)", m.get("missile"))
    want(hard.get("numbers") == hard.get("drops"), "S hard: Aria showed %r for a hit that took %r",
         hard.get("numbers"), hard.get("drops"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-damage-mars-demo": samus_damage}
