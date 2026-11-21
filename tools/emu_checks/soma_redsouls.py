"""His red souls' strength against Samus's missile (docs/design/m8-soma-engine-r3.md 4; the lead, 2026-11-18: "The red
soul strength balancing is way too low. Make winged skeleton the strength of a single regular missile and scale the
other red soul strength from there"): combat.c red_worth and attack_box's ON_MISSILE, numbers.h SOMA_RED_*.

The rule: a red soul's hit takes Aria's own figure for it (STR x m / 10 + INT / 4 + 6m, m the soul's multiplier) over
that figure for the Winged Skeleton's spear of a new Soma, times what Samus's normal missile takes. The comparison is
with the vanilla game: the missile's figure is measured from Samus in the same image and room, not taken from our code.

Image: front end with the hero question, both hero units, the test unit hero-probe (as soma-faults). Two tracer
sessions, each under a minute, blank chip:
  Y  (the yardstick) New with SAMUS, the probe's hand-over to Sector 1's save room, a walk through its left hatch into
     room 21, whose ground Zebesian (sprite slot 1) is the enemy of every part. She is given a missile launcher and
     missiles (gEquipment, as Fusion's tank code writes them; the super, ice and diffusion bits cleared, so that the
     missile is the normal one on MARS's demo seed too), R held and B: on every frame the Zebesian's hitbox
     middle is written onto her normal missile's place (gProjectileData, type 10) and its health held at 999, so the
     missile meets it. What the hit took is the missile's figure, M (vanilla Fusion passes 10 to ProjecileDealDamage).
  S  New with SOMA, his record from Aria's own new-game player block with the Winged Skeleton's soul (a new Soma: STR
     10, INT 11, read back from combat.c's struct Bal), the same hand-over and walk; the spear thrown and the Zebesian
     held on its middle: the hit takes M (round 4: each hit, the spear meeting it again every 21 frames, as Aria's).
  R  (the same session) The Slime (his red soul poked to Aria's byte 32), the Zebesian held on it for 60 frames: every
     hit takes M x Aria's figure for the Slime / the spear's (the multipliers read from the image), give or take the
     remainder kept per sprite slot (each hit the figure rounded down or up, the hits' sum within 1 of the count times
     the figure), at least three hits.
  D  (the same session) Mandragora (byte 38; the Zebesian is weak to power bombs), held on its middle: one hit of
     exactly 50, Fusion's power bomb's (the lead, 2026-11-19: "give Mandragora the same damage power as a power bomb";
     m8-soma-mode.md 59; before, M x Aria's figure for Mandragora / the spear's).
soma-redsouls-mars-demo   The same on the MARS demo base (its missile measured there; skipped without the MARS patch).

Mutation (SOMA_REDSOULS_MUTATE, a build define of the unit; it must make the check fail):
  old   SOMA_MUT_RED_OLD: the rule of before (Aria's figure / 16 through the swing's scale K 10, bosses through theirs):
        the spear takes 1 or 2, the Slime about 6; S and R fail (Mandragora's 50 no longer goes through that rule).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import math
import os

from . import _common as C
from . import frontend_common as F
from .soma_life import Play, samus_to_room21, SPRITES, F_X, F_Y, INVINC, G_EQ, TO_ROOM21, SAVE_ROOM, ROOM21
from .soma_faults import record
from . import soma_elements as E

import layout  # noqa: E402

MUTATIONS = {"old": "SOMA_MUT_RED_OLD"}
ENEMY = SPRITES + 0x38                  # Fusion sprite slot 1: room 21's ground Zebesian
ZEBESIAN_GROUND = 0x73                  # mf PSPRITE_ZEBESIAN_GROUND (90 HP; weak to missiles and power bombs)
PROJ = 0x03000960                       # mf gProjectileData[16], 0x20 each: +0 status, +8 y, +0xA x, +0xF type
PROJ_NORMAL_MISSILE = 10                # mf PROJ_TYPE_NORMAL_MISSILE
SOMA_S = 0x03006000
SOMA_HP, SOMA_MP = SOMA_S + 0x30, SOMA_S + 0x32
CMB = 0x03006200                        # combat.c struct Cmb: +5 the red soul, +0xE soulDealt, +0x28 six Spears 0x18
C_SOUL = CMB + 5
BAL = 0x030064D4                        # combat.c struct Bal: +4 STR, +6 INT
RED_SOULS = 0x080E1598                  # vanilla Aria: red soul records, 16 B (+0xA multiplier)
SPEAR, SLIME, MANDRAGORA = 1, 32, 38    # Aria's equipped bytes
K = 10                                  # numbers.h SOMA_DMG_OUT_K


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def hold_on(t, py, px):
    """The Zebesian's hitbox middle written onto (py, px) (Fusion sub-pixels), its health 999, its touch off."""
    top, bot = s16(t.read(ENEMY + 0x0A, 16)), s16(t.read(ENEMY + 0x0C, 16))
    lf, rt = s16(t.read(ENEMY + 0x0E, 16)), s16(t.read(ENEMY + 0x10, 16))
    t.write(ENEMY + 2, 16, (py - (top + bot) // 2) & 0xFFFF)
    t.write(ENEMY + 4, 16, (px - (lf + rt) // 2) & 0xFFFF)
    t.write(ENEMY + 0x14, 16, 999)
    t.write(ENEMY + 0x26, 8, 8)                 # ignoreSamusCollisionTimer: its touch does not reach the hero
    t.write(INVINC, 8, 60)


def missile(t):
    for i in range(16):
        a = PROJ + i * 0x20
        if t.read(a, 8) & 1 and t.read(a + 0x0F, 8) == PROJ_NORMAL_MISSILE:
            return a
    return None


def session_y(img, out, want):
    p = Play(img, out, "tmp-y")
    t = p.t
    r = {}
    try:
        samus_to_room21(p, want, "Y")
        r["enemy_id"] = t.read(ENEMY + 0x1D, 8)
        t.write(G_EQ, 16, 99)
        t.write(G_EQ + 4, 16, 10)               # current and maximum missiles, and the launcher's bit alone (the
        t.write(G_EQ + 6, 16, 10)               # super, ice and diffusion bits cleared: MARS's demo seed has them all,
        t.write(G_EQ + 0x0B, 8, (t.read(G_EQ + 0x0B, 8) & ~0x0E) | 1)  # and its missile is then a diffusion one)
        t.run(2)
        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        for _ in range(30):                     # parked out of the way, over her head, until the missile flies
            hold_on(t, y - 120 * 4, x)
            t.run(1)
        t.keys("R")
        for _ in range(6):
            hold_on(t, y - 120 * 4, x)
            t.run(1)
        t.keys("R+B")
        hit, seen, types = None, 0, set()
        for f in range(60):
            if f == 2:
                t.keys("R")
            if f == 6:
                t.keys("none")
            t.write(G_EQ, 16, 99)
            m = missile(t)
            if m is not None:
                seen += 1
                types.add(t.read(m + 0x0F, 8))
                hold_on(t, t.read(m + 8, 16), t.read(m + 0x0A, 16))
            else:
                hold_on(t, y - 120 * 4, x)
            h = t.read(ENEMY + 0x14, 16)
            t.run(1)
            h2 = t.read(ENEMY + 0x14, 16)
            if h2 < h and hit is None:
                hit = {"f": f, "took": h - h2, "missiles_left": t.read(G_EQ + 4, 16)}
        r.update(hit=hit, missile_frames=seen, types=sorted(types))
        t.shot(os.path.join(out, "Y-missile.png"))
    finally:
        t.close()
    return r


def throw_held(t, soul, frames):
    """His red soul `soul` thrown (UP+B), the Zebesian held on the middle of the first Spear slot that is out
    (combat.c struct Spear: +0 on, +4 x, +8 y in sub-pixels << 8); the hits: (frame, taken)."""
    for k in range(6):
        t.write(CMB + 0x28 + 0x18 * k, 8, 0)
    t.write(C_SOUL, 8, soul)
    t.write(SOMA_MP, 16, 400)
    x, y = t.read(F_X, 16), t.read(F_Y, 16)
    for _ in range(40):                         # the last hit's flash and numbers run out; the Zebesian parked
        hold_on(t, y - 120 * 4, x)
        t.write(SOMA_HP, 16, 300)
        t.run(1)
    t.keys("UP+B")
    hits = []
    for f in range(frames):
        if f == 2:
            t.keys("none")
        t.write(SOMA_HP, 16, 300)
        sp = None
        for k in range(6):
            a = CMB + 0x28 + 0x18 * k
            if t.read(a, 8):
                sp = a
                break
        if sp is not None and f >= 1:
            hold_on(t, t.read(sp + 8, 32) >> 8, t.read(sp + 4, 32) >> 8)
        else:
            hold_on(t, y - 120 * 4, x)
        h = t.read(ENEMY + 0x14, 16)
        t.run(1)
        h2 = t.read(ENEMY + 0x14, 16)
        if h2 < h:
            hits.append((f, h - h2))
    return hits


def session_s(img, out, want):
    p = Play(img, out, "tmp-s")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, SPEAR, 80) is not None, "S: the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "S: no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "S: not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        r["enemy_id"] = t.read(ENEMY + 0x1D, 8)
        r["area"] = t.read(0x0300002C, 8)           # mf gCurrentArea (round 5: the station's elements by area)
        r["bal"] = {"str": t.read(BAL + 4, 16), "int": t.read(BAL + 6, 16)}
        d0 = t.read(CMB + 0x0E, 16)
        r["S"] = throw_held(t, SPEAR, 40)
        r["S_dealt"] = t.read(CMB + 0x0E, 16) - d0
        t.shot(os.path.join(out, "S-spear.png"))
        r["R"] = throw_held(t, SLIME, 60)
        t.shot(os.path.join(out, "R-slime.png"))
        r["D"] = throw_held(t, MANDRAGORA, 110)    # (round 6's batch: hit by its blast from frame 70, not its scream)
        t.shot(os.path.join(out, "D-mandragora.png"))
    finally:
        t.close()
    return r


def judge(res, rd, want):
    y, s = res.get("Y", {}), res.get("S2", {})
    want(y.get("enemy_id") == ZEBESIAN_GROUND and s.get("enemy_id") == ZEBESIAN_GROUND,
         "room 21's slot 1 is not the ground Zebesian (Samus %r, Soma %r)", y.get("enemy_id"), s.get("enemy_id"))
    hit = y.get("hit")
    want(hit and y.get("types") == [PROJ_NORMAL_MISSILE], "Y: Samus's normal missile did not hit the Zebesian: %r", y)
    if not hit:
        return
    m_fig = hit["took"]
    res["missile"] = m_fig
    bal = s.get("bal", {})
    want(bal == {"str": 10, "int": 11}, "S: not a new Soma's STR and INT (the anchor): %r", bal)
    st, it = bal.get("str", 10), bal.get("int", 11)
    mult = {k: rd(RED_SOULS + k * 16 + 0xA) for k in (SPEAR, SLIME, MANDRAGORA)}
    wn = {k: st * m // 10 + (it >> 2) + 6 * m for k, m in mult.items()}
    fig = {k: m_fig * wn[k] / wn[SPEAR] for k in wn}
    res["rule"] = {"multipliers": mult, "aria_x16": wn, "figure": fig}
    sp = s.get("S", [])
    # round 5 (m11-soma-elements.md): each soul's figure then takes the station's elements by Aria's rule (the
    # lead's table for the room's area and the Zebesian, the soul's elements read in Aria's ROM): the spear's Slash on
    # a Space Pirate in Sector 1 meets its Sword weakness (x1.25), the Slime has none, Mandragora's Flame meets nothing
    ea = E.Aria()
    ew, er = E.table(s.get("area", 1), ZEBESIAN_GROUND)
    elx = {k: E.rule(K * 1000, ea.red_el(k), ew, er)[0] / (K * 1000) for k in (SPEAR, SLIME, MANDRAGORA)}
    res["elements"] = {"area": s.get("area"), "weak": ew, "resists": er, "x": elx}
    sp_fig = m_fig * elx[SPEAR]

    def near(v, x):
        return math.floor(x) <= v <= math.ceil(x)

    # round 4 (E15, m8-soma-engine-r4.md 2): the spear held on the sprite meets it again every 21 frames, as Aria's;
    # each hit takes the missile's figure (by the elements: rounded down or up, the remainder kept)
    want(sp and all(near(h[1], sp_fig) for h in sp) and abs(sum(h[1] for h in sp) - len(sp) * sp_fig) < 1
         and all(b[0] - a[0] == 21 for a, b in zip(sp, sp[1:])),
         "S: the spear took %r from the Zebesian; Samus's missile took %d, by the elements %.2f (a hit, again every 21 "
         "frames)", sp, m_fig, sp_fig)

    sl = s.get("R", [])
    sf = fig[SLIME] * elx[SLIME]
    want(len(sl) >= 3 and all(near(v, sf) for _, v in sl)
         and abs(sum(v for _, v in sl) - len(sl) * sf) < 1,
         "R: the Slime's hits %r; each should be %.2f (the missile's %d x %d / %d, by the elements), rounded down or "
         "up", sl, sf, m_fig, wn[SLIME], wn[SPEAR])
    md = s.get("D", [])
    mdw = int(50 * elx[MANDRAGORA])
    want(len(md) == 1 and md[0][1] == mdw,
         "D: Mandragora's hits %r; one of %d (Fusion's power bomb's 50, by the elements) wanted", md, mdw)


def soma_redsouls(check="soma-redsouls", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDSOULS_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SOMA_REDSOULS_MUTATE %r" % mut]}
    name = "soma-redsouls" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                             **C.base_opts(base))
    rom = open(img, "rb").read()
    delta = layout.load().aria_delta
    rd = lambda a: int.from_bytes(rom[a + delta - 0x08000000:a + delta - 0x08000000 + 2], "little")
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["Y"] = session_y(img, out, want)
    res["S2"] = session_s(img, out, want)
    judge(res, rd, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-redsouls": soma_redsouls,
          "soma-redsouls-mars-demo": lambda: soma_redsouls("soma-redsouls-mars-demo", "mars-demo")}
