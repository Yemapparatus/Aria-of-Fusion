"""Lane R, round 6: his weapons' swings scaled up a little, his souls and the bosses' scale left as they were, and Black
Panther's dash killing a Ripper (the lead, 2026-11-20, 00-lead-directives.md "round 6's questions answered": "Leave the
red soul strength where it is and scale up the weapon a little"; "Panther can kill a Ripper"; docs/design/
m11-soma-elements.md 13, 14; src/soma/soma.c swing_hit, numbers.h SOMA_SWING_NUM / SOMA_SWING_DEN, combat.c
screw_touch, sc_panther_blocks).

What each step wants is computed here: Aria's figure for the hit (the swing's worth as the unit keeps it, soma.c WeapState
+2, which the soma-balance check measures against Aria's own rule), the station's elements by Aria's rule
(soma_elements.table, rule), the scale (soma_elements.swung: numbers.h's figure, the lead's to judge in play) and the
divisor: SOMA_DMG_OUT_K 10 for a sprite that is no boss, BOSS_DMG_OUT_K 2 for a boss's. Fusion's fact the Panther step
stands on was read in mf (ref/mf, not copied): her speed booster, shinespark and screw attack kill on touch a sprite weak
to WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK (SpriteUtilCheckSamusDamagingPose, ProjectileContactDamageHitSprite), and the
Ripper (0x88) is weak to that bit alone among the damage bits (and to freezing; sprite_data.c).

One tracer session (the soma-life image with the hero-probe test unit, as soma-shells): New with SOMA, his record (the
Knife equipped, Durandal owned), a hand-over to Sector 1's save room (weak to Sword: x1.25 for Slash). He is held where
he arrived (HP, place); each sprite is put in Fusion's sprite RAM as its spawn leaves one and held there; each hit's
slot remainder is 0 first, its health 400.

Steps:
  knife      a Hornoad (0x12, no boss) in front of him, his Knife at the record's own ATK (a new Soma's 15): the first
             hit takes swung(rule(worth)) // 10 and leaves swung(rule(worth)) % 10 in the slot's remainder (2 and 7;
             round 5's swing took 1).
  regular    the same with Durandal, his ATK put at 200 (struct Bal): 37 (round 5: 25); a second swing takes the
             remainder with it (38): the remainder stays in K's unit, which his souls' hits share.
  boss       Arachnus (0x3A, a boss), its front toward him, Durandal at ATK 200: rule(worth) // 2, unscaled (125).
  spear      the Winged Skeleton's spear on the Hornoad: the red soul's own figure (combat.c red_worth through the
             rule) // 10, unscaled (the guard that the red souls kept their strength; no mutation of its own:
             soma-redsouls and soma-elements measure the souls' figures too).
  panther    a Ripper on his body while Black Panther's dash runs (R and RIGHT held): it is killed (struct El +0x1B, the
             dash's kills, 1). Round 5 had only the Giant Ghost's body kill it.
  pantherhornoad  a Hornoad on his body while the dash runs: the dash's own touch hurts it (Aria's blue-soul figure) and
             does not kill it; El +0x1B unchanged (only a sprite her speed booster alone hurts dies on touch).
Round 6's playtest batch (the lead, 2026-11-21; m11-soma-elements.md 16-18), the same session:
  geron      Buer's wheels where a Super Missile Geron (0x78: weak to super missiles, power bombs, the speed booster and
             screw attack) stands: its health stays (they meet it: struct El +0x17 counts); where a Missile Geron (0x41:
             weak to missiles too) stands: it is hurt (a missile is one of her ordinary weapons).
  multihit   one swing each of Cutall, the Knife, the Katana, Gungner and Mach Punch on the Hornoad: the hits come on
             the frames Aria's rule gives for the station's own live box (the first frame the box meets it, then once
             the weapon's record +0x17 + 1 frames have passed while it still does; measured in Aria,
             tools/spikes/soma-elements/multihit.py); Cutall hits at least twice, 7 frames apart.
Round 6's second small batch (the lead, 2026-11-21: "Charged multi hits: Only the first hit", "Black Panther: Not
kill Gerons"; m11-soma-elements.md 20), the same session:
  chargedmulti  his charged swing (owned; B held 100 frames, then let go) with Cutall at ATK 200 on the Hornoad: two
             hits, the first charged (Aria's figure after the elements x 3, lane C's, then the scale), the second the
             swing's ordinary worth with the first's remainder.
  chargedpirate  the same charged Cutall on a ground Space Pirate (0x73: Fusion makes it weak to the charged beam and
             missiles, not the plain beam): the first hit lands, charged; the swing meets it again 7 frames on and that
             plain hit takes nothing (it answers as to her plain beam: El +0x17).
  panthergeron  Black Panther's dash into a Super Missile Geron 40 px ahead (solid to him, as to Samus; his place not
             held): he reaches it and it lives, its health kept, and the dash counts no kill.
A second session in Sector 1's west tube room (the Giant Ghost owned and equipped, as soma-ghost):
  ghostwall  a wall of two Screw Attack blocks three cells right of him, walked into with the ghost out from six
             starting places a sub-pixel apart (every phase of his walk against the wall): it breaks every time.
  ghostkill  a Hornoad on his body with the ghost out: killed (El +0x1A); Nettori's plasma beam (weak to nothing) on
             his body: his touch neither hurts nor kills it (since lane PT, m8-soma-souls.md 43.4, the grown ghost
             repels it as a shot: taken away, blues.c struct Gr +1).
  ghostgeron a Super Missile Geron 40 px ahead, walked into with the ghost out: killed (her screw attack's rule).
soma-swingscale-mars-demo: the same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_SWINGSCALE_MUTATE; each a define of the unit and must make its steps fail):
  old      SOMA_MUT_SWING_OLD: round 5's swing, x 1 (knife, regular).
  boss     SOMA_MUT_SWING_BOSS: the scale on bosses' sprites too (boss).
  panther  SOMA_MUT_PANTHER_NO_RIPPER: the dash does not kill a Ripper, as round 5 (panther).
  geron    SOMA_MUT_GERON_ANY: the blue souls hurt what any of her weapons hurts, as before (geron).
  multihit SOMA_MUT_WEAPON_ONCE: one hit a sprite a swing, as before (multihit).
  ghostwall SOMA_MUT_GHOST_SHORT: the ghost's side points 1 px past his edge only, as before (ghostwall).
  ghostkill SOMA_MUT_GHOST_RIPPER_ONLY: the ghost kills only what her screw attack alone hurts, as before (ghostkill,
           ghostgeron).
  chargedmulti SOMA_MUT_CHG_EVERY_HIT: every hit of a charged swing charged (chargedmulti, chargedpirate).
  panthergeron SOMA_MUT_PANTHER_ANY: Black Panther's dash kills what the ghost kills (panthergeron).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from . import soma_elements as E
from .soma_life import Play, SAVE_ROOM
from .soma_shells import Shells, spawn_group, fx, beam_and_hornoad, SWORD_Y, ARACHNUS, SHELL
from .soma_elements import (SPRITES, EL, W_DURANDAL, W_ATK, W_FRAC, BAL, R_RED, R_BLUE, CMB, GUARD, SPEAR0,
                            SOUL_SPEAR, HORNOAD, RIPPER, AREA, K, PIRATE)

W_KNIFE = 0                                         # Aria's weapon 0 (a new Soma's ATK 15 with it: STR 10 + 5)
BLUE_PANTHER = 3                                    # combat.c SOUL_BLACK_PANTHER
BOSS_K = E.NUM["BOSS_DMG_OUT_K"]
MUTS = {"old": "SOMA_MUT_SWING_OLD", "boss": "SOMA_MUT_SWING_BOSS", "panther": "SOMA_MUT_PANTHER_NO_RIPPER",
        "geron": "SOMA_MUT_GERON_ANY", "multihit": "SOMA_MUT_WEAPON_ONCE", "ghostwall": "SOMA_MUT_GHOST_SHORT",
        "ghostkill": "SOMA_MUT_GHOST_RIPPER_ONLY", "chargedmulti": "SOMA_MUT_CHG_EVERY_HIT",
        "panthergeron": "SOMA_MUT_PANTHER_ANY"}
from ._charged import REC_CHG, LEAD_MULT  # noqa: E402  (lane C: his record's charged-swing bit; the lead's x3)
GERON_SUPER, GERON_MISSILE, PLASMA = 0x78, 0x41, 0x53
BLUE_BUER, BLUE_GHOST = 4, 6
GR = 0x03006E48                                     # blues.c struct Gr (lane PT): +1 shots the Giant Ghost repelled
W_CUTALL, W_KATANA, W_GUNGNER, W_MACH = 42, 28, 48, 52
MULTI = (W_CUTALL, W_KNIFE, W_KATANA, W_GUNGNER, W_MACH)
WEAPONS = 0x08505D3C                                # Aria's weapon records, 28 B: +0x17 the re-hit wait
WS = 0x03006588                                     # weapons.c struct Ws: +0 live, +4 l, r, t, b (s16)
W_T = 0x03006043                                    # soma.c WeapState +3: the swing's frame, 0 idle


def first_hit(r, keys, slot, frames=50, hold_keys=3):
    """keys pressed (held hold_keys frames, or every frame if hold_keys is None), then frames run: the first change
    of the slot's health (its frame and what it took), the slot's remainder then, and the swing's worth (W_ATK)."""
    t = r.t
    b = SPRITES + slot * 0x38
    h0 = t.read(b + 0x14, 16)
    hit = None
    t.keys(keys)
    for f in range(frames):
        if hold_keys is not None and f == hold_keys:
            t.keys("none")
        r.tick()
        h = t.read(b + 0x14, 16)
        if hit is None and h != h0:
            hit = {"f": f, "took": h0 - h, "frac": t.read(W_FRAC + slot, 8), "worth": t.read(W_ATK, 8)}
    t.keys("none")
    return hit


def want_swing(r, tag, hit, weapon, owner, k, scaled, frac0=0):
    """The want of a weapon's hit: (swung if scaled) rule(worth) + the remainder before, // k; the remainder after."""
    w, rs = E.table(r.t.read(AREA, 8), owner)
    d = E.rule(hit["worth"], r.A.weapon_el(weapon), w, rs)[0]
    if scaled:
        d = E.swung(d)
    d += frac0
    want = {"took": d // k, "frac": d % k, "aria": hit["worth"], "elements": [w, rs]}
    r.want(hit["took"] == want["took"], "%s: took %d, want %d (worth %d, %s, k %d)", tag, hit["took"], want["took"],
           hit["worth"], "scaled" if scaled else "unscaled", k)
    r.want(hit["frac"] == want["frac"], "%s: the slot's remainder %d, want %d", tag, hit["frac"], want["frac"])
    return want


def hornoad(r):
    h, _ = beam_and_hornoad(r, 40, beam=False)
    r.t.write(W_FRAC + h, 8, 0)
    return h


def step_knife(r, res):
    r.weapon(W_KNIFE)
    r.turn(True)
    h = hornoad(r)
    hit = first_hit(r, "B", h)
    res["knife"] = {"hit": hit, "bal": r.t.read(BAL, 16)}
    r.want(hit is not None, "knife: the Knife did not hit the Hornoad")
    if hit:
        res["knife"]["want"] = want_swing(r, "knife", hit, W_KNIFE, HORNOAD, K, True)
        r.want(hit["worth"] == 15, "knife: the swing's worth %d, a new Soma's Knife is 15 (STR 10 + 5)", hit["worth"])
    r.tick(30)


def step_regular(r, res):
    r.weapon(W_DURANDAL)
    r.turn(True)
    h = hornoad(r)
    r.t.write(BAL, 16, 200)
    hit = first_hit(r, "B", h)
    res["regular"] = {"hit": hit}
    r.want(hit is not None and hit["worth"] == 200, "regular: no hit at worth 200: %r", hit)
    if not hit:
        return
    w1 = want_swing(r, "regular", hit, W_DURANDAL, HORNOAD, K, True)
    res["regular"]["want"] = w1
    r.tick(30)
    r.health(h, 400)
    hit2 = first_hit(r, "B", h)
    res["regular"]["second"] = hit2
    r.want(hit2 is not None, "regular: the second swing did not hit")
    if hit2:
        res["regular"]["want2"] = want_swing(r, "regular (second)", hit2, W_DURANDAL, HORNOAD, K, True,
                                             frac0=hit["frac"])
    r.tick(30)


def step_boss(r, res):
    r.clear()
    r.weapon(W_DURANDAL)
    r.turn(True)
    y0 = r.here[1]
    s = spawn_group(r, ARACHNUS)
    g = r.group(s)
    r.want(any(q["id"] == SHELL for q in g), "boss: Arachnus made no shell: %r", g)
    # its front toward him (as soma-shells' arachnus step): he faces left, Arachnus to his left facing right
    body = r.spr(s)
    reach = body["box"][1] - body["x"]
    r.turn(False)
    r.hold_group(s, fx(r, 32 + reach), y0 + SWORD_Y + 64, flip=True)
    r.health(s, 400)
    r.tick(3)
    r.t.write(W_FRAC + s, 8, 0)
    r.t.write(BAL, 16, 200)
    hit = first_hit(r, "B", s, 40)
    res["boss"] = {"hit": hit, "sprite": r.spr(s)}
    r.want(hit is not None and hit["worth"] == 200, "boss: no hit on Arachnus at worth 200: %r", hit)
    if hit:
        res["boss"]["want"] = want_swing(r, "boss", hit, W_DURANDAL, ARACHNUS, BOSS_K, False)
    r.tick(30)
    r.turn(True)
    r.clear()


def step_spear(r, res):
    t = r.t
    r.turn(True)
    t.write(R_RED, 8, SOUL_SPEAR)
    t.write(CMB + 5, 8, SOUL_SPEAR)
    h = hornoad(r)
    worth = r.red_worth(SOUL_SPEAR)
    hit = first_hit(r, "UP+B", h, 50)
    res["spear"] = {"hit": hit, "worth": worth}
    r.want(hit is not None, "spear: the spear did not hit the Hornoad")
    if hit:
        w, rs = E.table(t.read(AREA, 8), HORNOAD)
        d = E.rule(worth, r.A.red_el(SOUL_SPEAR), w, rs)[0]
        res["spear"]["want"] = d // K
        r.want(hit["took"] == d // K, "spear: took %d, the red soul's own figure is %d (worth %d)", hit["took"],
               d // K, worth)
    for k in range(6):
        t.write(SPEAR0 + 0x18 * k, 8, 0)
    r.tick(30)


def panther_on(r, on):
    t = r.t
    t.write(R_BLUE, 8, BLUE_PANTHER if on else 0)
    t.write(GUARD + 1, 8, BLUE_PANTHER if on else 0)
    t.write(GUARD, 8, 0)
    r.tick(2)


def dash_into(r, slot, frames=24):
    """R and RIGHT held (Black Panther on, the dash each frame; his place held): the slot's lowest health, whether it
    ended, and the dash's kills (El +0x1B) and the Screw Attack's (+0x1A) over the run."""
    t = r.t
    b = SPRITES + slot * 0x38
    d0, s0 = t.read(EL + 0x1B, 8), t.read(EL + 0x1A, 8)
    h0 = t.read(b + 0x14, 16)
    low, gone, dying = h0, False, False
    log = []
    t.keys("R+RIGHT")
    for _ in range(frames):
        r.tick()
        log.append((t.read(0x0300125A, 16), t.read(0x0300638C, 8), t.read(b + 0x14, 16), t.read(0x03006000 + 3, 8)))
        if not t.read(b, 16) & 1:
            gone = True
        else:
            low = min(low, t.read(b + 0x14, 16))
            dying = dying or bool(t.read(b + 0x34, 8) & 0x10)       # SP_DESTROYED
    t.keys("none")
    r.tick(10)
    return {"h0": h0, "lowest": low, "gone": gone, "destroyed": dying,
            "dashed": (t.read(EL + 0x1B, 8) - d0) & 0xFF, "screws": (t.read(EL + 0x1A, 8) - s0) & 0xFF,
            "panther_dash": t.read(0x0300638C, 8), "log": log[:12]}


def run_into(r, slot, keys, frames=60):
    """keys held (his place NOT held: he runs into the sprite, which stays where it is held): the slot's lowest health,
    whether it ended, the dash's and the Screw Attack's kills, his x per frame."""
    t = r.t
    b = SPRITES + slot * 0x38
    d0, s0 = t.read(EL + 0x1B, 8), t.read(EL + 0x1A, 8)
    h0 = t.read(b + 0x14, 16)
    low, gone, dying, xs = h0, False, False, []
    t.keys(keys)
    for _ in range(frames):
        for i, (x, y, flip, draw) in r.held.items():
            if t.read(SPRITES + i * 0x38, 16) & 1:
                t.write(SPRITES + i * 0x38 + 4, 16, x & 0xFFFF)
                t.write(SPRITES + i * 0x38 + 2, 16, y & 0xFFFF)
        r.hold_him(False)
        t.run(1)
        xs.append(t.read(0x0300125A, 16))
        if not t.read(b, 16) & 1:
            gone = True
        else:
            low = min(low, t.read(b + 0x14, 16))
            dying = dying or bool(t.read(b + 0x34, 8) & 0x10)
    t.keys("none")
    return {"h0": h0, "lowest": low, "gone": gone, "destroyed": dying, "dashed": (t.read(EL + 0x1B, 8) - d0) & 0xFF,
            "screws": (t.read(EL + 0x1A, 8) - s0) & 0xFF, "x": xs[::6], "box": r.spr(slot)["box"]}


def step_panther(r, res):
    r.turn(True)
    r.clear()
    x, y = r.here
    panther_on(r, True)
    rp = spawn_group(r, RIPPER, 10)
    r.hold(rp, fx(r, 4 * 4), y - 12 * 4)
    r.health(rp, 1)
    r.tick(3)
    a = dash_into(r, rp)
    res["panther"] = a
    r.want(a["lowest"] == 0 or a["gone"] or a["destroyed"], "panther: the dash did not kill the Ripper: %r", a)
    r.want(a["dashed"] == 1 and a["screws"] == 0, "panther: the dash counted %d kills (the Screw Attack %d)",
           a["dashed"], a["screws"])
    r.clear()
    r.tick(10)
    # a Hornoad on his body: the dash's own touch hurts it and does not kill it
    h = spawn_group(r, HORNOAD, 12)
    r.hold(h, fx(r, 4 * 4), y - 12 * 4)
    r.health(h, 400)
    r.tick(3)
    a = dash_into(r, h)
    res["pantherhornoad"] = a
    r.want(not a["gone"] and not a["destroyed"] and 0 < a["lowest"] < 400, "pantherhornoad: the dash's touch did not "
           "hurt the Hornoad, or killed it: %r", a)
    r.want(a["dashed"] == 0, "pantherhornoad: the dash counted %d kills", a["dashed"])
    panther_on(r, False)
    r.clear()


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def step_geron(r, res):
    t = r.t
    r.turn(True)
    for sid, tag, hurt in ((GERON_SUPER, "geron-super", False), (GERON_MISSILE, "geron-missile", True)):
        r.clear()
        x, y = r.here
        g = spawn_group(r, sid, 10)
        hp0 = r.spr(g)["hp"]
        r.hold(g, fx(r, 28 * 4), y - 20 * 4)
        r.tick(3)
        t.write(R_BLUE, 8, BLUE_BUER)
        t.write(GUARD + 1, 8, BLUE_BUER)
        t.write(GUARD, 8, 0)
        r.tick(1)
        a = r.act("R", 160, (g,))
        a["hp0"] = hp0
        res[tag] = a
        if hurt:
            r.want(a["took"][g] > 0 or a["lowest"][g] < hp0, "%s: Buer's wheels did not hurt it: %r", tag, a)
        else:
            r.want(a["took"][g] == 0 and a["lowest"][g] == hp0 and a["alive"][g], "%s: Buer's wheels hurt it: %r",
                   tag, a)
            r.want(a["el"]["turned"] >= 1, "%s: the wheels never met it: %r", tag, a)
        t.keys("R")
        r.tick(3)
        t.keys("none")
        r.tick(10)
        t.write(R_BLUE, 8, 0)
        t.write(GUARD + 1, 8, 0)
        t.write(GUARD, 8, 0)
    r.clear()


def step_multihit(r, res):
    """Each weapon's hits against Aria's rule run over the station's own live box, frame by frame."""
    t = r.t
    rom = open(C.rom("aria"), "rb").read()
    r.turn(True)
    for w in MULTI:
        wait = rom[WEAPONS - 0x08000000 + 28 * w + 0x17] + 1
        r.weapon(w)
        h = hornoad(r)
        hp = 400
        r.health(h, hp)
        rows = []
        t.keys("B")
        for f in range(60):
            if f == 3:
                t.keys("none")
            r.tick()
            sp = r.spr(h)
            ws = t.mem(WS, 12)
            rows.append({"f": f, "hp": sp["hp"], "box": sp["box"], "wt": t.read(W_T, 8), "live": ws[0],
                         "wsbox": [s16(int.from_bytes(ws[4 + 2 * k:6 + 2 * k], "little")) for k in range(4)]})
        t.keys("none")
        hits = [x["f"] for x, y in zip(rows, [{"hp": hp}] + rows) if x["hp"] < y["hp"]]
        # Aria's rule over the same frames (soma.c swing_step's count, then swing_hit's test)
        want, met, left = [], False, 0
        for x in rows:
            if x["wt"] and met:
                left -= 1
                if left == 0:
                    met = False
            if x["wt"] and x["live"] and not met:
                (sl, sr, st, sb), (bl, br, bt, bb) = x["box"], x["wsbox"]
                if not (sl > br or sr < bl or st > bb or sb < bt):
                    want.append(x["f"])
                    met, left = True, wait
        res["multihit-%d" % w] = {"wait": wait, "hits": hits, "want": want,
                                  "live": [x["f"] for x in rows if x["live"]]}
        r.want(hits == want and hits, "multihit %d: hits on frames %r, Aria's rule (wait %d) over the live box gives %r",
               w, hits, wait, want)
        if w == W_CUTALL:
            r.want(len(hits) >= 2 and all(b - a == 7 for a, b in zip(hits, hits[1:])), "multihit: Cutall hit %r, "
                   "Aria's twice 7 frames apart", hits)
        r.tick(30)
    r.clear()


def session(img, out, want, base):
    p = Play(img, out, "tmp-swingscale")
    t = p.t
    r = Shells(p, base, want, out)
    res = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0C] = W_KNIFE                       # the weapon he holds: his ATK is computed from it on arrival
        for w in (W_KNIFE, W_DURANDAL) + MULTI:
            block[0x58 + w] = 1
        want(p.put_record(bytes(block), 300, 400) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        for _ in range(60):
            r.hold_him()
            t.run(1)
        r.here = (t.read(0x0300125A, 16), t.read(0x0300125C, 16))
        r.right = bool(t.read(0x03001256, 16) & 0x10)
        res["here"] = r.here
        res["right"] = r.right
        res["scale"] = [E.NUM["SOMA_SWING_NUM"], E.NUM["SOMA_SWING_DEN"]]
        want(E.NUM["SOMA_SWING_NUM"] > E.NUM["SOMA_SWING_DEN"], "numbers.h's swing scale %r is not a raise",
             res["scale"])
        for st in (step_knife, step_regular, step_boss, step_spear, step_panther, step_geron, step_multihit,
                   step_chargedmulti, step_chargedpirate, step_panthergeron):
            try:
                st(r, res)
            except Exception as ex:  # noqa: BLE001
                want(False, "%s stopped: %r", st.__name__, ex)
        r.clear()
    except Exception as ex:  # noqa: BLE001
        want(False, "the session stopped: %r", ex)
    finally:
        t.close()
    return res


def step_chargedmulti(r, res):
    """A charged swing of Cutall (two hits, Aria's re-hit wait): the first hit charged, the second the ordinary worth."""
    t = r.t
    r.turn(True)
    r.weapon(W_CUTALL)
    h = hornoad(r)
    t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)
    t.write(BAL, 16, 200)
    held = 100
    rows = []
    t.keys("B")
    for f in range(held + 40):
        if f == held:
            t.keys("none")
        if f < held:
            r.health(h, 400)
            t.write(W_FRAC + h, 8, 0)
        r.tick()
        rows.append({"f": f, "hp": r.spr(h)["hp"], "worth": t.read(W_ATK, 8), "frac": t.read(W_FRAC + h, 8)})
    t.keys("none")
    t.write(REC_CHG, 8, t.read(REC_CHG, 8) & ~1)
    after = rows[held - 1:]
    hits = [{"f": x["f"], "took": p["hp"] - x["hp"], "frac": x["frac"], "worth": x["worth"]}
            for p, x in zip(after, after[1:]) if x["hp"] < p["hp"]]
    res["chargedmulti"] = {"hits": hits}
    r.want(len(hits) == 2, "chargedmulti: the charged Cutall hit %d times, Aria's swing twice: %r", len(hits), hits)
    if len(hits) != 2:
        return
    w, rs = E.table(t.read(AREA, 8), HORNOAD)
    d = E.rule(hits[0]["worth"], r.A.weapon_el(W_CUTALL), w, rs)[0]
    first = E.swung(d * LEAD_MULT)
    second = E.swung(d) + first % K
    want = [first // K, second // K]
    res["chargedmulti"]["want"] = want
    r.want([x["took"] for x in hits] == want, "chargedmulti: the hits took %r, the first charged and the second "
           "ordinary give %r (Aria's figure %d after the elements)", [x["took"] for x in hits], want, d)
    r.tick(30)
    r.clear()


def step_chargedpirate(r, res):
    """A charged Cutall on a sprite only the charged beam (of her beams) hurts: the first hit, charged, lands; the
    re-hit is a plain beam to Fusion and takes nothing (lane C asked for it, 2026-11-21)."""
    t = r.t
    r.turn(True)
    r.clear()
    r.weapon(W_CUTALL)
    x0, y0 = r.here
    p = spawn_group(r, PIRATE, 12)
    q = r.spr(p)
    near, bottom = q["box"][0] - q["x"], q["box"][3] - q["y"]
    r.hold(p, fx(r, 72 - near), y0 - bottom)       # its near edge 18 px ahead, its feet on his floor
    r.health(p, 400)
    r.tick(3)
    t.write(W_FRAC + p, 8, 0)
    t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)
    t.write(BAL, 16, 200)
    held = 100
    rows = []
    t.keys("B")
    for f in range(held + 40):
        if f == held:
            t.keys("none")
            turned0 = t.read(EL + 0x17, 8)
        if f < held:
            r.health(p, 400)
            t.write(W_FRAC + p, 8, 0)
        r.tick()
        rows.append({"f": f, "hp": r.spr(p)["hp"], "worth": t.read(W_ATK, 8), "met": t.read(0x03006044, 32) & (1 << p),
                     "again": t.read(0x03006FB8, 32) & (1 << p)})
    t.keys("none")
    t.write(REC_CHG, 8, t.read(REC_CHG, 8) & ~1)
    after = rows[held - 1:]
    hits = [{"f": x["f"], "took": a["hp"] - x["hp"], "worth": x["worth"]} for a, x in zip(after, after[1:])
            if x["hp"] < a["hp"]]
    turned = (t.read(EL + 0x17, 8) - turned0) & 0xFF
    again = [x["f"] for x in after if x["again"] and x["f"] > held]     # (the charged swing's own: after the let-go)
    res["chargedpirate"] = {"hits": hits, "turned": turned, "again_from": again[:1], "sprite": r.spr(p)}
    w, rs = E.table(t.read(AREA, 8), PIRATE)
    want1 = None
    if hits:
        d, _, m, cursed = E.rule(hits[0]["worth"], r.A.weapon_el(W_CUTALL), w, rs)
        want1 = E.swung(d * LEAD_MULT) // K + (E.mult(400 >> 2, m) if cursed else 0)
    res["chargedpirate"]["want_first"] = want1
    r.want(len(hits) == 1 and hits[0]["took"] == want1, "chargedpirate: the charged Cutall's hits on the Space Pirate "
           "%r, want the first alone, charged (%r)", hits, want1)
    r.want(again and turned >= 1, "chargedpirate: the swing did not meet the pirate again (met again from %r, turned %d)",
           again[:1], turned)
    r.tick(30)
    r.clear()


def step_panthergeron(r, res):
    """Black Panther's dash into a Super Missile Geron: it lives (the lead: "Black Panther: Not kill Gerons")."""
    r.turn(True)
    r.clear()
    x, y = r.here
    panther_on(r, True)
    g = spawn_group(r, GERON_SUPER, 10)
    hp0 = r.spr(g)["hp"]
    # 40 px ahead, its 24 px tall box standing on his floor: he dashes into it (it is solid to him, as to Samus)
    r.hold(g, fx(r, 40 * 4), y - 12 * 4)
    r.tick(3)
    a = run_into(r, g, "R+RIGHT")
    a["hp0"] = hp0
    res["panthergeron"] = a
    r.want(max(a["x"]) > x + 16 * 4, "panthergeron: he did not dash up to the Geron: %r", a)
    r.want(not a["gone"] and not a["destroyed"] and a["lowest"] == hp0 and a["dashed"] == 0,
           "panthergeron: the dash hurt or killed the Super Missile Geron: %r", a)
    panther_on(r, False)
    r.clear()
    r.tick(10)                                      # (his place back, held)


def ghost_session(img, out, want, base):
    """Sector 1's west tube room (soma-ghost's), the Giant Ghost owned, equipped and out."""
    from .soma_ghost import TUBE_ROOM, clip_addr, SCREW_BLOCK
    from .soma_life import F_X, F_Y
    p = Play(img, out, "tmp-swingscale-g")
    t = p.t
    r = Shells(p, base, want, out)
    res = {}

    def put(x, y):
        t.write(F_X, 16, x)
        t.write(F_Y, 16, y)
        t.write(0x03006004, 32, x << 8)
        t.write(0x03006008, 32, y << 8)
        t.write(0x03006010, 32, 0)
        t.write(0x03006014, 32, 0)
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = BLUE_GHOST
        block[0xF8 + BLUE_GHOST // 2] |= 1 << (4 * (BLUE_GHOST & 1))
        want(p.put_record(bytes(block), 300, 400) is not None, "ghost: the probe could not write his record")
        p.exit_to(TUBE_ROOM)
        want(p.fusion_lit(), "ghost: no lit Fusion frame")
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(30)
        x0, y0 = t.read(F_X, 16), t.read(F_Y, 16)
        r.here, r.right = (x0, y0), True
        t.keys("R")
        t.run(3)
        t.keys("none")
        t.run(10)
        res["on"] = t.read(GUARD, 8)
        want(res["on"] == 1, "ghost: the Giant Ghost is not out: %r", res["on"])
        hx, hy = x0 // 4, y0 // 4
        col = hx // 16 + 3
        cells = [(col, (hy - 4) // 16), (col, (hy - 20) // 16)]
        res["ghostwall"] = []
        for k in range(6):
            put(x0 - k, y0)
            for _ in range(4):
                t.write(0x03006032, 16, 400)
                t.run(1)
            for cx, cy in cells:
                t.write(clip_addr(t, cx, cy), 16, SCREW_BLOCK)
            broke = None
            t.keys("RIGHT")
            for f in range(70):
                t.write(0x03006032, 16, 400)
                t.write(0x03006030, 16, 300)
                t.run(1)
                if broke is None and all(t.read(clip_addr(t, cx, cy), 16) != SCREW_BLOCK for cx, cy in cells):
                    broke = f
            t.keys("none")
            row = {"start": x0 - k, "broke": broke, "x": t.read(F_X, 16),
                   "left": [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]}
            res["ghostwall"].append(row)
            for cx, cy in cells:
                t.write(clip_addr(t, cx, cy), 16, 0)
            t.run(5)
        bad = [x for x in res["ghostwall"] if x["broke"] is None]
        want(not bad, "ghostwall: the wall stood against his walk from %d of 6 places: %r", len(bad), bad)
        # ghostkill: a Hornoad on his body; Nettori's plasma beam on his body
        put(x0, y0)
        r.tick(5)
        r.clear()
        h = spawn_group(r, HORNOAD, 12)
        r.hold(h, x0, y0 - 12 * 4)
        r.health(h, 400)
        s0 = t.read(EL + 0x1A, 8)
        a = r.act("none", 20, (h,))
        a["screws"] = (t.read(EL + 0x1A, 8) - s0) & 0xFF
        res["ghostkill-hornoad"] = a
        want(a["lowest"][h] == 0 or a["destroyed"][h] or not a["alive"][h], "ghostkill: the Hornoad on his body "
             "lived: %r", a)
        want(a["screws"] == 1, "ghostkill: his Screw Attack counted %d kills", a["screws"])
        r.clear()
        r.tick(5)
        b = r.put(PLASMA, y0 - 12 * 4, x0, secondary=True)
        r.hold(b, x0, y0 - 12 * 4)
        rep0 = t.read(GR + 1, 8)
        s0 = t.read(EL + 0x1A, 8)
        r.tick(3)
        a = r.act("none", 20, (b,))
        a["repelled"] = (t.read(GR + 1, 8) - rep0) & 0xFF
        a["screws"] = (t.read(EL + 0x1A, 8) - s0) & 0xFF
        res["ghostkill-plasma"] = a
        # Lane PT (m8-soma-souls.md 43.4; the lead, 2026-11-21: "Giant Ghost doesn't seem to reflect projectiles"): a
        # shot (the Witch's list, Nettori's plasma beam on it) meeting the grown ghost is repelled (taken away, a bolt
        # sent back: blues.c struct Gr +1); his touch still neither hurts nor kills it (weak to nothing)
        want(not a["destroyed"][b] and a["took"][b] == 0 and not a["screws"] and (a["alive"][b] or a["repelled"] == 1),
             "ghostkill: the plasma beam (weak to nothing) was hurt or killed by his touch: %r", a)
        r.clear()
        # ghostgeron: a Super Missile Geron 40 px ahead (solid to him, as to Samus), walked into with the ghost out:
        # her screw attack kills it on touch (the lead: "Giant ghost kills: Correct")
        put(x0, y0)
        r.tick(5)
        g = spawn_group(r, GERON_SUPER, 10)
        r.hold(g, x0 + 40 * 4, y0 - 12 * 4)
        r.tick(3)
        a = run_into(r, g, "RIGHT")
        res["ghostgeron"] = a
        want(a["lowest"] == 0 or a["destroyed"] or a["gone"], "ghostgeron: walked into with the ghost out, the Super "
             "Missile Geron lived: %r", a)
        want(a["screws"] == 1, "ghostgeron: his Screw Attack counted %d kills", a["screws"])
        r.clear()
        t.keys("R")
        t.run(3)
        t.keys("none")
    except Exception as ex:  # noqa: BLE001
        want(False, "the ghost session stopped: %r", ex)
    finally:
        t.close()
    return res


def soma_swingscale(check="soma-swingscale", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SWINGSCALE_MUTATE", "")
    name = check + ("-mut-" + mut if mut else "")
    defines = {"SOMA_EL_TEST": 1}
    if mut in MUTS:
        defines[MUTS[mut]] = 1
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defines, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want, base))
    res.update(ghost_session(img, out, want, base))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-swingscale": soma_swingscale,
          "soma-swingscale-mars-demo": lambda: soma_swingscale("soma-swingscale-mars-demo", "mars-demo")}
