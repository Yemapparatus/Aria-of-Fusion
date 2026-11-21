"""Lane C, round 6: Soma's charged swing (docs/design/m13-charged-swing.md; src/soma/charge.c; the lead, 2026-11-20:
"Same charge time as Fusion / Same multiplier as Fusion / No MP cost / Works in air and crouched, as Fusion / Try
Fusion charge glow and sound / Use variant B1 on next playtest"; after round 6: "Let's go with 3x on all").

Every figure Soma is judged by is measured in the same run on Samus (session Y), not taken from the unit, except the
multiplier: the lead set it to 3 (00-lead-directives.md, 2026-11-20, "round 6's questions answered; a quick batch"),
so Y still measures Fusion's (and wants it whole) but his hits are judged against LEAD_MULT, 3:

soma-charge  vanilla base. Two tracer sessions, each under a minute.
  Y  the yardstick, `make demo`'s image (the spike tools/spikes/charged-swing/samus_charge.py made a check): New as
     SAMUS, the ride in, the floor right of 1/41's platform, her beams the Charge Beam alone; a Hornoad held 24 px to
     her left at her crouched shot's height (her shots end a little further on). The uncharged figure is the tap's
     shot or the held step's press's (it fires one too), whichever hits. The charged shot's muzzle flare
     (a projectile of its own, which hurts a sprite at the muzzle: 6 more with the Charge Beam) is taken away after
     the frame it is made, so that each hit is the beam's parts alone. Crouched: B tapped, then B held
     100 frames and let go. Per frame her chargeBeamCounter, Fusion's track group 3 (the sound it plays, named by
     Fusion's sound table read in the image), her palette, the Hornoad's health and her projectiles. Taken from it:
     her counter frame by frame, the frames of the charging sound (0xE1), the charged sound (0xE2) and the charged
     shot's (0xED), the frames her glow starts and steps, and the multiplier: the health a charged part takes over the
     health an uncharged part takes (each hit frame's drop over the parts that hit then).
  S  the soma-life image (hero units, test unit hero-probe): New with SOMA, his record from Aria's player block with the
     weapons used owned, a hand-over and a warp into Sector 1's save room (soma-elements' rig); a Hornoad held at his
     chest, its health 400 and his slot's carried remainder 0 before each strike; his figures large (ATK 200). Steps:
       locked  his record without the charged swing: B held 100 frames and let go: no count, no sound, one swing.
       stand   the charged swing given (his record's status byte +8, bit 0). Durandal: B pressed (the ordinary swing
               hits it now: the rule's figure, as soma-elements), held 100 frames, let go. His count equals Samus's
               counter frame by frame; group 3 plays 0xE1, 0xE2 and 0xED on her frames; on every frame from full his
               body's palette is either the hurt flash (his invincibility is held) or the glow: each colour of his
               uncharged palette blended towards charge.c's colour by the strength of the step her counter gives
               ((count - 64) >> 2: 8, 17, 21, 17), all four steps seen, none before full (pictures glow-<frame>.png); the frame B is let go a
               swing starts (the charged one, standing), and the Hornoad takes the rule's figure times the lead's
               3 (then lane R's scale of his swings), over the scale.
       air     the same held 40 px above the floor (in the air every frame): an air swing, then the charged air swing
               (the attack state's air kind), its figure times the multiplier.
       crouch  the same with DOWN held throughout: the crouched charged swing and its figure.
       early   let go at 40: no second swing, and group 3 stops sounding 0xE1 by the next frame.
       pirate  a Space Pirate (weak to the charged beam alone): Durandal's ordinary swing takes nothing from it; the
               charged swing takes the rule's figure times the multiplier.
       heavy   Claimh Solais (a heavy weapon) charged on the Hornoad: its figure times the multiplier.
       heavyplain  (2026-11-21) Claimh Solais's plain swing on the Space Pirate: nothing (a heavy weapon's swing is no
               charged beam any more: the lead, "Only the charged shot should act as charge damage").
       uphold  (2026-11-21) UP+B held 30 frames: no count; then B alone held: the count from 0 frame by frame (1 on the
               first frame UP is let go), full on its 64th frame; let go, one charged swing (Fusion counts while B is
               held, pressed afresh or not).
soma-charge-mars-demo  The same on the MARS demo base (Y on `make demo-mars`'s image).

soma-charge-pickup  bare MARS base (the playtest image's), --soma-pickups with a copy of seeds/soma-pickups.json whose
  Charge Core-X row gives ["special", "Charged Swing"] (B1; written under the check's folder, so it does not wait for
  lane P's seed). New with SOMA, record, the probe's hand-over to Sector 1's west tube room. Before: B held 80 frames
  counts nothing. The Charge Core-X (sprite 0x56) written into slot 20 at his middle, as soma-pickups-major: its
  absorption, MARS's call (major location 2), the unit gives the thing: his record changes by bit 0 of status byte +8
  only (his HP and MP aside), Samus's kit is unchanged, the box's first line is "Charged Swing", the chip's record
  holds it. After: B held 80 frames is full on Samus's frame (64th held) and the let-go swings once.

soma-charge-keep  `make demo`'s image: New as SOMA in the castle, to 00-04 and down into the station; there his record
  is given the charged swing (as the pickup does: its byte in REC, then his record written to the kernel, here by
  two Doppelganger swaps, each of which writes it); up the elevator into the castle (the station's exit writes it): the
  castle's copy (src/aria/doppel.c struct Dg +0xF) holds it; out by 00-04's door again (the castle's exit writes his
  record): on the station his record still holds it.

Mutations (SOMA_CHARGE_MUTATE), each a build define that must make its step fail:
  time      SOMA_CHG_MUT_TIME       full at 60                        stand, air, crouch (the count, the frames)
  mul       SOMA_CHG_MUT_MUL        the multiplier 1, not 3           stand, air, crouch, pirate, heavy
  noair     SOMA_CHG_MUT_NO_AIR     no count in the air               air
  nocrouch  SOMA_CHG_MUT_NO_CROUCH  no count crouched                 crouch
  noglow    SOMA_CHG_MUT_NO_GLOW    no glow                           stand
  nosound   SOMA_CHG_MUT_NO_SOUND   no sound                          stand, early
  always    SOMA_CHG_MUT_ALWAYS     no item needed                    locked (and soma-charge-pickup's before)
  plain     SOMA_CHG_MUT_PLAIN      the charged swing a plain beam    pirate
  heavy     SOMA_CHG_MUT_HEAVY_CHARGED  heavy swings charged, as before  heavyplain (and soma-sax-monster's mheavy)
  press     SOMA_CHG_MUT_PRESS_ONLY only a fresh press counts         uphold
  nogive    SOMA_CHG_MUT_NO_GIVE    the pickup gives nothing          soma-charge-pickup
  keep      ARIA_MUT_CHG_NO_KEEP    the castle forgets it             soma-charge-keep
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from . import soma_visitor as V
from . import soma_elements as E
from .samus_freeze import spawn, spr
from .soma_elements import Rig, fresh, rule, table, HORNOAD, PIRATE, W_FRAC, W_ATK, K, W_DURANDAL, W_CLAIMH
from .soma_life import Play, SAVE_ROOM

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"time": "SOMA_CHG_MUT_TIME", "mul": "SOMA_CHG_MUT_MUL", "noair": "SOMA_CHG_MUT_NO_AIR",
               "nocrouch": "SOMA_CHG_MUT_NO_CROUCH", "noglow": "SOMA_CHG_MUT_NO_GLOW",
               "nosound": "SOMA_CHG_MUT_NO_SOUND", "always": "SOMA_CHG_MUT_ALWAYS", "plain": "SOMA_CHG_MUT_PLAIN",
               "nogive": "SOMA_CHG_MUT_NO_GIVE", "keep": "ARIA_MUT_CHG_NO_KEEP", "heavy": "SOMA_CHG_MUT_HEAVY_CHARGED",
               "press": "SOMA_CHG_MUT_PRESS_ONLY"}

# Fusion (vanilla addresses; the same on the MARS bases)
SD, EQ = 0x03001244, 0x03001310          # mf gSamusData, gEquipment
CHARGE = SD + 0x0C                       # chargeBeamCounter
F_X, F_Y = 0x0300125A, 0x0300125C
PAL = 0x03004D28                         # gSamusPalette
GROUP3 = 0x03005430                      # mf sMusicTrackDataRom[3].pTrack: +0 flags (bit 1 playing), +0x10 header
SOUNDS = 0x080A8D3C                      # mf sSoundDataEntries, 8 B: header, u16 group, u16
SPRITES, PROJ = 0x03000140, 0x03000960   # gSpriteData; gProjectileData (16 x 0x20: +0 status, +0xF type)
CHARGING, CHARGED, FIRE = 0xE1, 0xE2, 0xED
PT_CHARGE, PT_CHARGED = 1, 6             # PROJ_TYPE_CHARGE_BEAM, PROJ_TYPE_CHARGED_CHARGE_BEAM

# The Soma unit
CH = 0x03006E60                          # charge.c struct Chg
REC = 0x0203E800
REC_CHG = REC + 0x1A8                    # his record's status byte +8
CMB_KIND = 0x03006200                    # combat.c struct Cmb +0: 1 ground swing, 2 air, 3 crouched
SOMA_GROUNDED = 0x03006002
DG_ST8 = 0x0203F2F0 + 0x0F               # src/aria/doppel.c struct Dg +0xF
GLOW_TO, STEPS = (31, 16, 17), (8, 17, 21, 17)   # charge.c GLOW_TO and the steps (the fit, m13 4)
HOLD, EARLY = 100, 40
from ._charged import LEAD_MULT          # the lead, 2026-11-20: "Let's go with 3x on all" (Fusion's, measured in Y: 5)
# Lane R, round 6 (claude/r6-swing-scale-20a0c4): its scale of his swings on a sprite that is no boss, applied in
# swing_hit after the charged swing's x3 and before the remainder; soma_elements.swung on its branch, x1 without it.
swung = getattr(E, "swung", lambda d: d)
Y_DIST = 24                              # px from Samus to the Hornoad (her shots end a little further on)
PT_FLARE = 15                            # PROJ_TYPE_FLARE: the charged shot's muzzle flare


def mutation():
    m = os.environ.get("SOMA_CHARGE_MUTATE", "")
    if m and m not in MUT_DEFINES:
        raise ValueError("SOMA_CHARGE_MUTATE must be one of %s" % ", ".join(MUT_DEFINES))
    return m


def headers(t):
    return {s: t.read(SOUNDS + 8 * s, 32) for s in (CHARGING, CHARGED, FIRE)}


def g3(t, hdr):
    """The sound group 3 plays now: one of ours by id, None (not playing) or "other"; and its first track's place in
    its data (mf TrackVariables +0x24 pRawData), which goes back when the same sound starts again."""
    if not t.read(GROUP3, 8) & 2:
        return None, 0
    h = t.read(GROUP3 + 0x10, 32)
    return next((s for s, v in hdr.items() if v == h), "other"), t.read(t.read(GROUP3 + 0x18, 32) + 0x24, 32)


def snd_row(row, t, hdr, prev):
    row["snd"], row["pos"] = g3(t, hdr)
    row["restart"] = bool(prev and row["snd"] == prev["snd"] and row["pos"] < prev["pos"])
    return row


def starts(rows):
    """[(frame, sound)] each frame a sound of ours begins: it differs from the frame before's, or the same sound
    starts again (the charged sound every 16 frames)."""
    out, prev = [], None
    for r in rows:
        s = r["snd"]
        if s in (CHARGING, CHARGED, FIRE) and (s != prev or r["restart"]):
            out.append((r["f"], s))
        prev = s
    return out


# ---------------------------------------------------------------- Y: Samus, the yardstick

def samus_yardstick(base, out, want):
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    img, _ = C.build_variant("soma-charge-y" + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                             hero_units=True, links=W.LINKS, **opts)
    P = []
    t = T.Tracer(img, os.path.join(out, "tmp-y"), timeout=90)
    p = AP.Play(t, P)
    y = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "Y New as SAMUS")
        W.ride_in(p, P, "Y New")
        p.press("RIGHT", 2, 10)
        W.hold(p, "RIGHT", W.f_x(p, ">=", 900), 120)
        p.run(20)
        p.press("LEFT", 2, 10)
        hdr = headers(t)
        yy, xx = t.read(F_Y, 16), t.read(F_X, 16)
        slot = spawn(t, HORNOAD, yy, xx - Y_DIST * 4)
        t.run(20)
        home = (spr(t, slot, 2, 16), spr(t, slot, 4, 16))
        a = SPRITES + slot * 0x38

        def shots():
            return [t.read(PROJ + 0x20 * k + 0x0F, 8) for k in range(16) if t.read(PROJ + 0x20 * k, 8) & 1]

        def step(held, after=40):
            t.write(EQ + 0x0A, 8, 1)                 # BF_CHARGE_BEAM alone
            t.write(EQ + 0x0B, 8, 0)
            for _ in range(30):
                t.write(a + 2, 16, home[0])
                t.write(a + 4, 16, home[1])
                t.write(a + 0x14, 16, 400)
                t.keys("DOWN")
                t.run(1)
            rows, h0, s0 = [], 400, shots()
            for f in range(held + after):
                t.write(a + 2, 16, home[0])
                t.write(a + 4, 16, home[1])
                t.keys("DOWN+B" if f < held else "DOWN")
                t.run(1)
                for k in range(16):             # the flare goes (it hurts a sprite at the muzzle, a hit of its own)
                    if t.read(PROJ + 0x20 * k, 8) & 1 and t.read(PROJ + 0x20 * k + 0x0F, 8) == PT_FLARE:
                        t.write(PROJ + 0x20 * k, 8, 0)
                h, s1 = t.read(a + 0x14, 16), shots()
                rows.append(snd_row({"f": f, "counter": t.read(CHARGE, 8), "pal": t.read(PAL + 4, 16),
                                     "took": h0 - h, "parts": [s0.count(PT_CHARGE) - s1.count(PT_CHARGE),
                                                               s0.count(PT_CHARGED) - s1.count(PT_CHARGED)]},
                                    t, hdr, rows[-1] if rows else None))
                h0, s0 = h, s1
            return rows
        tap = step(1)
        hold = step(HOLD)
        y["counter"] = [r["counter"] for r in hold[:HOLD]]
        y["sounds"] = [(f, s) for f, s in starts(hold) if s != "other"]
        full = next((r["f"] for r in hold if r["counter"] >= 64), None)
        y["full"] = full
        pals = [(r["f"], r["pal"]) for r in hold if r["f"] >= (full or 0) - 4 and r["f"] < HOLD]
        y["pal"] = pals[:24]
        u = [(r["took"], r["parts"][0]) for r in tap + hold[:HOLD] if r["took"] and r["parts"][0]]   # (the held
        # step's press fires an uncharged shot too)
        c = [(r["took"], r["parts"][1]) for r in hold if r["f"] >= HOLD and r["took"] and r["parts"][1]]
        y["uncharged_hits"], y["charged_hits"] = u, c
        if u and c:
            pu, pc = u[0][0] / u[0][1], c[0][0] / c[0][1]
            y["per_part"] = [pu, pc]
            y["mult"] = pc / pu
        want(full is not None, "Y: her charge never reached 64")
        want(y.get("mult") is not None and float(y["mult"]).is_integer(),
             "Y: no whole multiplier measured (uncharged %r, charged %r)", u, c)
    finally:
        t.close()
    return y


# ---------------------------------------------------------------- S: Soma

def ch(t):
    b = bytes(t.mem(CH, 0x16))
    return {"n": b[0], "pend": b[1], "on": b[2], "full": b[3], "go": b[4], "have": b[5], "swings": b[6],
            "early": b[7], "drops": b[8], "hits": b[10], "gives": b[11], "snd": list(b[0x10:0x13])}


def blend(c, to, k):
    out = 0
    for i, sh in enumerate((0, 5, 10)):
        a, b = (c >> sh) & 31, to[i]
        d = (b - a) * k
        out |= (a + (abs(d) // 32) * (1 if d >= 0 else -1)) << sh      # C's division truncates towards zero
    return out


def strike(r, tag, weapon, keys, held, hdr, here=None, offset=None, shots=()):
    """B (with keys) pressed on frame 0, held `held` frames, let go; per frame the unit's count, group 3, his palette,
    the attack state's kind, the sprite's health. Returns the rows and the hits."""
    t = r.t
    r.t.write(0x03006040 + 0, 8, weapon)          # W.weapon (the record's below)
    t.write(REC + 0x10 + 0x0C, 8, weapon)
    t.write(REC + 0x10 + 0x58 + weapon, 8, 1)
    here0, off0 = r.here, r.offset
    if here:
        r.here = here
    if offset:
        r.offset = offset
    for _ in range(40):
        r.place(400)
        r.figures()
        t.keys(keys or "none")
        t.run(1)
    t.write(W_FRAC + r.slot, 8, 0)
    rows, hits, h0, start = [], [], 400, ch(t)["swings"]
    for f in range(held + 50):
        if f < held:
            t.keys(((keys + "+") if keys else "") + "B")
        else:
            t.keys(keys or "none")
        r.place(400 if f < held else None)
        if f == held - 1:
            t.write(W_FRAC + r.slot, 8, 0)      # the let-go's hit with no remainder carried
        t.run(1)
        if f in shots:
            t.shot(os.path.join(C.out_dir(r.check), "glow-%d.png" % f))
        h = t.read(SPRITES + r.slot * 0x38 + 0x14, 16)
        c = ch(t)
        row = snd_row({"f": f, "n": c["n"], "on": c["on"], "kind": t.read(CMB_KIND, 8),
                       "grounded": t.read(SOMA_GROUNDED, 8), "pal": [t.read(PAL + 2 * i, 16) for i in range(16)],
                       "took": h0 - h, "worth": t.read(W_ATK, 8), "swings": c["swings"] - start},
                      t, hdr, rows[-1] if rows else None)
        rows.append(row)
        if row["took"] > 0:
            hits.append({"f": f, "took": row["took"], "worth": row["worth"], "on": c["on"], "kind": row["kind"]})
        h0 = 400 if f < held else h
    t.keys("none")
    r.here, r.offset = here0, off0
    for _ in range(30):
        r.place(400)
        t.run(1)
    r.res[tag] = {"hits": hits, "sounds": starts(rows), "swings": rows[-1]["swings"],
                  "count": [x["n"] for x in rows[:held + 2]]}
    return rows, hits


def judge_charge(want, tag, rows, hits, y, worth_rule, mult, held, kind):
    """A full charge's step: the count against Samus's, the charged swing at the let-go, its figure."""
    cnt = [x["n"] for x in rows[:held]]
    want(cnt == y["counter"][:held], "%s: his count is not Samus's frame by frame (his %r, hers %r)", tag,
         cnt[:70], y["counter"][:70])
    rel = [x for x in rows if x["f"] >= held]
    began = next((x for x in rel if x["on"]), None)
    want(began is not None and began["f"] == held and began["kind"] == kind,
         "%s: no charged swing (kind %d) on the let-go frame %d: %r", tag, kind, held,
         [(x["f"], x["on"], x["kind"]) for x in rel[:4]])
    ch_hits = [h for h in hits if h["f"] >= held]
    if not ch_hits:
        want(False, "%s: the charged swing hit nothing", tag)
        return
    h = ch_hits[0]
    d = worth_rule(h["worth"])
    exp = swung(d * mult) // K                  # (every sprite here is no boss: lane R's scale applies)
    want(h["took"] == exp and h["on"], "%s: the charged swing took %d, the rule's %d times the lead's %d (and lane "
         "R's scale) over %d is %d (%r)", tag, h["took"], d, mult, K, exp, h)


def soma_session(img, base, out, want, y, res):
    p = Play(img, out, "tmp-s")
    t = p.t
    r = Rig(p, base, want, out)
    r.res = res                                 # (strike() files each step's facts there)
    r.check = os.path.basename(out)
    mult = LEAD_MULT
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        for w in (W_DURANDAL, W_CLAIMH):
            block[0x58 + w] = 1
        want(p.put_record(bytes(block), 300, 400) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        got = r.warp(1)
        want(got == (1, 1), "not in Sector 1's save room: %r", got)
        fresh(r, HORNOAD, "hornoad")
        hdr = headers(t)
        area = 1

        def rl(sid):
            w, rs = table(area, sid)
            el = r.A.weapon_el

            def f(weapon):
                return lambda worth: rule(worth, el(weapon), w, rs)[0]
            return f

        # ---- locked: no charged swing in his record
        t.write(REC_CHG, 8, 0)
        rows, hits = strike(r, "locked", W_DURANDAL, None, HOLD, hdr)
        lk = res["locked"] = {"max_n": max(x["n"] for x in rows), "sounds": starts(rows), "swings": rows[-1]["swings"],
                              "hits": len(hits)}
        want(lk["max_n"] == 0 and not [s for s in lk["sounds"] if s[1] in (CHARGING, CHARGED, FIRE)]
             and lk["swings"] == 0 and lk["hits"] == 1,
             "locked: without the charged swing B held counted or swung again: %r", lk)

        # ---- stand
        t.write(REC_CHG, 8, 1)
        rows, hits = strike(r, "stand", W_DURANDAL, None, HOLD, hdr, shots=(60, 63, 64, 67, 68, 71, 72, 75, 76))
        st = res["stand"]
        first = hits[0] if hits else None
        want(first and first["f"] < 20 and not first["on"]
             and first["took"] == swung(rl(HORNOAD)(W_DURANDAL)(first["worth"])) // K,
             "stand: the press's ordinary swing did not hit at the rule's figure: %r", first)
        judge_charge(want, "stand", rows, hits, y, rl(HORNOAD)(W_DURANDAL), mult, HOLD, 1)
        mine = [(f, s) for f, s in st["sounds"] if s in (CHARGING, CHARGED, FIRE)]
        hers = [(f, s) for f, s in y["sounds"] if s in (CHARGING, CHARGED, FIRE)]
        st["hers"] = hers
        want(mine == hers, "stand: his sounds %r, Samus's %r (frame, Fusion's sound)", mine, hers)
        # the glow: his uncharged palette is the one of the two seen before full whose hurt flash is the other
        pals = []
        for x in rows:
            if 0 < x["n"] < 64 and x["pal"] not in pals:
                pals.append(x["pal"])
        base_pal = next((q for q in pals if [blend(c, (31, 31, 31), 20) for c in q][1:] in [z[1:] for z in pals]
                         or len(pals) == 1), pals[0])
        flash = [blend(c, (31, 31, 31), 20) for c in base_pal]
        st["palettes_before_full"] = len(pals)
        seen, bad = set(), []
        for x in rows:
            if x["f"] >= HOLD:
                break
            if x["n"] < 64:
                if x["pal"][1:] not in (base_pal[1:], flash[1:]):
                    bad.append((x["f"], x["n"], "before full"))
                continue
            k = STEPS[((x["n"] - 64) >> 2) & 3]
            glow = [blend(c, GLOW_TO, k) for c in base_pal]
            if x["pal"][1:] == glow[1:]:
                seen.add((x["n"] - 64) >> 2 & 3)
            elif x["pal"][1:] != flash[1:]:
                bad.append((x["f"], x["n"], [hex(v) for v in x["pal"][1:4]], [hex(v) for v in glow[1:4]]))
        st["glow"] = {"steps_seen": sorted(seen), "bad": bad[:6]}
        want(not bad and seen == {0, 1, 2, 3}, "stand: his glow is not the four steps at Samus's times: %r", st["glow"])
        want(y["full"] is not None and next((x["f"] for x in rows if x["n"] >= 64), None) == y["full"],
             "stand: his charge is full on frame %r, Samus's on %r",
             next((x["f"] for x in rows if x["n"] >= 64), None), y["full"])

        # ---- air: held 40 px up
        hx, hy = r.here
        rows, hits = strike(r, "air", W_DURANDAL, None, HOLD, hdr, here=(hx, hy - 160))
        res["air"]["grounded"] = sorted({x["grounded"] for x in rows})
        want(res["air"]["grounded"] == [0], "air: he was not in the air on every frame: %r", res["air"]["grounded"])
        judge_charge(want, "air", rows, hits, y, rl(HORNOAD)(W_DURANDAL), mult, HOLD, 2)

        # ---- crouch
        rows, hits = strike(r, "crouch", W_DURANDAL, "DOWN", HOLD, hdr, offset=(8, -10))
        judge_charge(want, "crouch", rows, hits, y, rl(HORNOAD)(W_DURANDAL), mult, HOLD, 3)

        # ---- early: let go before full
        rows, hits = strike(r, "early", W_DURANDAL, None, EARLY, hdr)
        e = res["early"]
        after = [x["snd"] for x in rows if EARLY + 1 <= x["f"] <= EARLY + 3]
        e["snd_after"] = after
        want(e["swings"] == 0 and not [h for h in hits if h["f"] >= EARLY], "early: a swing at the early let-go: %r",
             e)
        want(any(x["snd"] == CHARGING for x in rows if x["f"] < EARLY) and CHARGING not in after,
             "early: the charging sound did not sound, or did not stop at the let-go: %r", e["sounds"])

        # ---- pirate: weak to the charged beam alone
        fresh(r, PIRATE, "pirate")
        rows, hits = strike(r, "pirate", W_DURANDAL, None, HOLD, hdr)
        pr = res["pirate"]
        want(not [h for h in hits if h["f"] < HOLD], "pirate: Durandal's ordinary swing hurt the pirate: %r", hits)
        judge_charge(want, "pirate", rows, hits, y, rl(PIRATE)(W_DURANDAL), mult, HOLD, 1)
        pr["ok"] = True

        # ---- heavyplain (2026-11-21; the lead: "No heavy weapon weakness rule for charge beam. Only the charged shot
        # should act as charge damage for charge weak enemies"): Claimh Solais's plain swing takes nothing from it
        t.write(REC + 0x10 + 0x58 + W_CLAIMH, 8, 1)
        rows, hits = strike(r, "heavyplain", W_CLAIMH, None, 3, hdr)
        hp_ = res["heavyplain"]
        hp_["kinds"] = sorted({x["kind"] for x in rows if x["kind"]})
        want(not hits and hp_["kinds"] == [1] and hp_["swings"] == 0,
             "heavyplain: a heavy weapon's plain swing hurt the Space Pirate (or did not swing): %r", hp_)

        # ---- uphold: UP+B held (the throw's keys) counts nothing; UP let go with B still held counts from 0, as
        # Fusion's counter counts while B is held (2026-11-21); full and let go, the charged swing
        fresh(r, HORNOAD, "uphold")
        t.write(0x03006040, 8, W_DURANDAL)
        t.write(REC + 0x10 + 0x0C, 8, W_DURANDAL)
        for _ in range(40):
            r.place(400)
            r.figures()
            t.run(1)
        c0, ns = ch(t)["swings"], []
        for f in range(30 + HOLD + 30):
            t.keys("UP+B" if f < 30 else "B" if f < 30 + HOLD else "none")
            r.place(400)
            t.run(1)
            c = ch(t)
            ns.append((c["n"], c["on"]))
        t.keys("none")
        up = res["uphold"] = {"n_with_up": max(n for n, _ in ns[:30]), "n_after": [n for n, _ in ns[30:36]],
                              "full_at": next((f for f, (n, _) in enumerate(ns) if n >= 64), None),
                              "charged": any(on for _, on in ns[30 + HOLD:]), "swings": ch(t)["swings"] - c0}
        want(up["n_with_up"] == 0 and up["n_after"] == [1, 2, 3, 4, 5, 6] and up["full_at"] == 30 + 63
             and up["charged"] and up["swings"] == 1,
             "uphold: UP+B counted, or B held after it did not count from 0 to full and swing charged: %r", up)

        # ---- heavy
        fresh(r, HORNOAD, "heavy")
        rows, hits = strike(r, "heavy", W_CLAIMH, None, HOLD, hdr)
        judge_charge(want, "heavy", rows, hits, y, rl(HORNOAD)(W_CLAIMH), mult, HOLD, 1)
        res["ch_end"] = ch(t)
        r.drop()
    except Exception as ex:  # noqa: BLE001
        want(False, "S: the session stopped: %r", ex)
    finally:
        t.close()


def soma_charge(check="soma-charge", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = mutation()
    name = check + ("-mut-" + mut if mut else "")
    defines = {"SOMA_EL_TEST": 1}
    if mut:
        defines[MUT_DEFINES[mut]] = 1
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defines, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    y = res["Y"] = samus_yardstick(base, out, want)
    soma_session(img, base, out, want, y, res)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- B1: the pickup

def pickup_seed(out):
    from .soma_pickups import SEED
    import soma_pickups as SP  # noqa: E402
    seed = SP.load(SEED)
    row = next(r for r in seed["spots"] if r.get("spot") == "Charge Core-X")
    row["gets"] = [["special", "Charged Swing"]]
    path = os.path.join(out, "seed-b1.json")
    with open(path, "w") as f:
        json.dump(seed, f, indent=1)
    return path


def soma_charge_pickup(check="soma-charge-pickup", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    from .soma_pickups_major import core_x, box_cycle, chip_record, TUBE_ROOM
    from .soma_life import G_EQ
    import savelayout  # noqa: E402
    out = C.out_dir(check)
    mut = mutation()
    name = check + ("-mut-" + mut if mut else "")
    img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                test_hooks="hero-probe", soma_pickups=pickup_seed(out),
                                defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load()
    p = Play(img, out, "tmp-p")
    t = p.t

    def hold_b(n):
        rows = []
        for f in range(n):
            t.keys("B")
            t.run(1)
            rows.append(ch(t)["n"])
        t.keys("none")
        t.run(1)
        c = ch(t)
        t.run(60)
        return rows, c
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(bytes(block), 300, 100) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in Sector 1's tube room (%r)", aid)
        t.run(30)
        before, c0 = hold_b(80)
        res["before"] = {"max_n": max(before), "swings": c0["swings"], "rec": t.read(REC_CHG, 8)}
        want(max(before) == 0 and c0["swings"] == 0, "before: B held counted without the charged swing: %r",
             res["before"])
        rec0, eq0 = bytes(t.mem(REC, 0x200)), bytes(t.mem(G_EQ, 16))
        core_x(t, 0x56)
        given, seen, closed = box_cycle(t, 2, os.path.join(out, "charge-box.png"), res, "charge")
        t.run(2)
        rec1, eq1 = bytes(t.mem(REC, 0x200)), bytes(t.mem(G_EQ, 16))
        skip = set(range(0x10 + 0x1E, 0x10 + 0x22))
        diff = {"+0x%X" % i: "%02x->%02x" % (rec0[i], rec1[i]) for i in range(0x10, 0x200)
                if rec0[i] != rec1[i] and i not in skip}
        text = (res.get("_text") or {}).get("charge")
        res["give"] = {"given_at": given, "box_at": seen, "closed_at": closed, "record_changed": diff,
                       "text": text, "ch": ch(t)}
        want(given is not None and seen is not None and closed is not None,
             "give: the Charge Core-X's absorption and box did not run: %r", res["give"])
        want(diff == {"+0x1A8": "00->01"}, "give: his record changed %r, wanted only status byte +8 bit 0", diff)
        want(eq0[2:] == eq1[2:], "give: Samus's kit changed")
        want(text and text[0] == "Charged Swing", "give: the box's first line %r", text)
        mrec = chip_record(t, S)
        want(mrec and mrec[0x1A8] & 1, "give: his record on the chip does not hold it")
        t.run(30)
        after, c1 = hold_b(80)
        full = next((f for f, n in enumerate(after) if n >= 64), None)
        res["after"] = {"full_at": full, "swings": c1["swings"]}
        want(full == 63 and c1["swings"] == 1, "after: the charge is not full on its 64th frame held and swung once "
             "at the let-go: %r", res["after"])
    except Exception as ex:  # noqa: BLE001
        want(False, "the session stopped: %r", ex)
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- the castle keeps it

def soma_charge_keep(check="soma-charge-keep", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = mutation()
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = {MUT_DEFINES[mut]: 1}
    img, info = C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    P, res = [], {"mutation": mut or None, "base": base or "vanilla"}
    s = AP.Session(out, "K", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        res["new"] = H.new_game(p, 1, P, "K New as Soma")
        p.aria_ctl()
        res["to_statue"] = W.soma_start_to_statue(p, P, "K")
        res["to_0004"] = W.soma_statue_to_0004(p, P, "K")
        res["x1"] = W.door_to_station(p, P, "K 00-04 -> elevator")
        p.fusion_playing()
        p.run(20)
        res["station1"] = {"on": t.read(0x03006000, 8), "rec": t.read(REC_CHG, 8)}
        t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)          # as the pickup gives it (charge.c soma_chg_give);
        p.run(5)                                            # the pickup then commits his record (pickups.c
        from .doppel import sel                             # give_all): here two Doppelganger swaps do (each one
        sel(p)                                              # writes his record to the kernel, doppel.c), as the
        sel(p)                                              # station's exit reads it back from there
        res["committed"] = {"chip": bool((H.record(t.sram(), 1)[2] or b"\0" * 0x1B0)[0x1A8] & 1)}
        res["boarded"] = W.step_off_and_board(p, 1, P, "K step off and board")
        res["x2"] = W.elevator_to_castle(p, P, "K elevator -> 00-04")
        p.aria_ctl()
        p.run(10)
        res["castle"] = {"st8": t.read(DG_ST8, 8)}
        res["x3"] = W.door_to_station(p, P, "K 00-04 -> elevator again")
        p.fusion_playing()
        p.run(20)
        res["station2"] = {"on": t.read(0x03006000, 8), "rec": t.read(REC_CHG, 8)}
        P2 = P
        if res["station1"]["on"] != 1:
            P2.append("K: Soma is not the hero on the station: %r" % res["station1"])
        if res["castle"]["st8"] & 1 != 1:
            P2.append("K: the castle's copy does not hold the charged swing: %r" % res["castle"])
        if not (res["station2"]["on"] == 1 and res["station2"]["rec"] & 1):
            P2.append("K: back on the station his record lost the charged swing: %r" % res["station2"])
    finally:
        res["session"] = s.close()
    res["session"].pop("events", None)
    res["session"].pop("final", None)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"soma-charge": soma_charge,
          "soma-charge-mars-demo": lambda: soma_charge("soma-charge-mars-demo", "mars-demo"),
          "soma-charge-pickup": soma_charge_pickup,
          "soma-charge-keep": soma_charge_keep}
