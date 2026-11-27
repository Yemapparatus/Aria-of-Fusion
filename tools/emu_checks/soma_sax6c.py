"""The SA-X's Soma, round 6's third batch (docs/design/m12-sax-soma.md 16; lane S; src/soma/mirror.c): the lead's notes
of 2026-11-21 on the mirror, one check each. The start is tools/emu_checks/soma_sax.py's (the Soma mode's image on the
MARS base, New as SOMA with the Broadsword, go mode, the Operations Deck, the ledge, the floor; the mirror comes).

soma-sax-knock    (16.1) "Mimic Soma's sword attacks don't seem to knock back correctly".
  flinch    He stands; the mirror's swing (the Broadsword: 49 of his 320 HP, under a quarter) is Aria's flinch on the
            ground: he stays on the ground (soma.c struct SomaState +2) for 10 frames, the hit kind KK_FLINCH (+0x3E 0),
            not thrown (struct Mx +0xC unchanged).
  big       His most HP set to four times the flinch's cost less 4 (its quarter just under the swing's cost; 160 for the
            Broadsword's 49 before the mimic's hits became 3 / 4 of its figure, lane SX's batch 14, m14-sox.md 13.1):
            its next swing throws him as Aria throws Soma for
            a hit of more than a quarter of his most HP (measured, tools/spikes/sax-soma/aria_bighit.py: state 13):
            off the ground the frame after; pushed away from the mirror (away from its x, Aria's rule: the hitting
            entity's x); his stored speeds the frame after as Aria's measured (vx 1.4922 px a frame, 1528 / 1024, then
            8 / 1024 less each frame in the air; vy -1.7734, -1816 / 1024); drawn in Aria's 17 (facing it) in the air,
            then 19 for 28 frames and 10 for 6 on landing (Aria's measured); struct Mx +0xC counts it.
soma-sax-swap     (16.2) "If the player swaps weapons or Souls, Mimic Soma should as well". Mid-fight, the
            Doppelganger's other set (Durandal, the Skeleton, Black Panther: owned in his record) and SELECT, his swap:
  take      Within two frames the mirror wears it (struct Mir +4 weapon 12, red 3, blue 3, its class 0), its figures
            his new ones (combat.c struct Bal), its reach Durandal's, struct Mx +0xD counts it; by the next V-blank its
            sheet in OBJ 0x280 is Durandal's (Aria's weapon graphics by record +0x12, read in the image).
  swing     Its next swing is Durandal's: it hurts him by its new ATK (2 x ATK - DEF).
  dash      Far from it, it dashes with Black Panther (its dash count rises).
  back      SELECT again: the mirror wears the Broadsword, the spear and no blue soul again.
soma-sax-weapons  (16.3) "The Mimic's weapon didn't work when I used the handgun". For a weapon of each class (Durandal 0,
            the Broadsword 1, a spear 2, a fist 3, the Handgun 4, Valmanway 5), taken by the Doppelganger's swap:
  <class>   his own swing (the mirror frozen by its freeze timer) gives his attack box row by row (weapons.c struct Ws,
            against his place, facing normalized); the mirror's swing gives its box row by row (struct Mir +0x68 against
            its place); every row both have is the same box, at least 2 rows, and the mirror's attack hurts him.
            (lane W, 2026-11-21, m8-soma-weapons.md 20) The whip (Valmanway): the mirror's weapon entries (its sheet's
            tiles 0x280-0x2EF, row 10) are in OAM on at least 10 frames of its attack (it was not drawn before).
soma-sax-time     (16.4, 16.5)
  cockatrice  His red soul Cockatrice (22; the mirror's follows): held 28 px before it, its beam (a slot of lane O's kind
            0x13) hurts him by Aria's figure for the soul's multiplier and petrifies him (struct Stone: on, count 15;
            struct Mx +0xF).
  cockatrice_far  (16.10, the lead: "More reach") held 103 px before it: it throws from there, the beam turned at him
            (its slot's vy), and petrifies him.
  chrono_neg  (16.10) while its clock is out sight.c's negative is on (struct Sight +6) and the BG colours shown are
            the negative of those it kept; after the clock goes, off and back.
  chrono    His red soul Chronomage (55), the mirror's MP filled, he held 120 px away: it throws Chronomage (a slot of
            reds.c's kind 0x33) and his time runs at half (struct Mx +0): over 40 frames of RIGHT held his x moves on
            20 (half of the frames), and his animation's frame steps only on the frames his update runs; a tap of A
            on a frame his time skips makes him jump on the next; after its 300 frames his walk moves every frame again.
soma-sax-morph    (16.6) "The transition from Mimic Soma to Monster second phase could be smoother". The mirror's health 0,
            he held beside it: it kneels crouched; over the kneel's last 12 frames its colours whiten (struct Mx +0x13 to
            32, OBJ row 8 white); on the frame Fusion's transformation begins (gSaXData.pose 12) Fusion's own SA-X
            picture takes its place (Mx +0x12; OAM entries in OBJ 0x200-0x23F, row 8, none of the mirror's; its tiles the
            frames gSaXData names), white at first and its own colours back within 17 frames; every frame from the kneel
            to the monster shows one of the two pictures; the monster (0xC1) comes.
soma-sax-omega    (16.7) "The SAX graphic is broken in the Omega cutscene". soma-boss-omega's start (event 0x68, Main Deck
            room 63, the husk, his swings until the Omega's swipe holds him): while the SA-X (omega, 0xC9) is on the
            screen (gSaXData.screenFlag 2), OBJ tiles 0x200 and 0x220 hold the frames gSaXData names (its pointers and
            lengths, this frame's or the frame before's: the V-blank copies the frame chosen before it) and OBJ row 8
            gSaXPalette, as Fusion's TransferSamusGraphics has them for Samus (measured with Samus:
            tools/spikes/sax-soma/omega_sax.py). Since lane SX (round R2, m14-sox.md 5.3) the SO-X takes the SA-X's
            place there while he is the hero: this check's image is built with SOX_OMEGA_OFF (Fusion's SA-X as before),
            so that 16.7's path stays checked; the SO-X is sox-omega's.
Mutations (SOMA_SAX_MUTATE): knock (SOMA_MUT_MIRROR_KNOCK_OLD) fails big; fixed (SOMA_MUT_MIRROR_SET_FIXED) fails take;
gun (SOMA_MUT_MIRROR_GUN_OLD) fails gun and whip; cock (SOMA_MUT_MIRROR_COCK_OLD) fails cockatrice; chrono
(SOMA_MUT_MIRROR_CHRONO_OLD) fails chrono; cocknear (SOMA_MUT_MIRROR_COCK_NEAR) fails cockatrice_far; noneg
(SOMA_MUT_MIRROR_CHRONO_NO_NEG) fails chrono_neg; morph (SOMA_MUT_MIRROR_MORPH_OLD) fails morph; omega
(SOMA_MUT_SAX_OMEGA_OLD) fails omega; whiphidden (SOMA_MUT_MIRROR_WHIP_HIDDEN: the whip not drawn) fails whip.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import soma_boss as B
from . import soma_sax as X

import sram_trace as T  # noqa: E402

MUT = {"cocknear": "SOMA_MUT_MIRROR_COCK_NEAR", "noneg": "SOMA_MUT_MIRROR_CHRONO_NO_NEG",
       "knock": "SOMA_MUT_MIRROR_KNOCK_OLD", "fixed": "SOMA_MUT_MIRROR_SET_FIXED", "gun": "SOMA_MUT_MIRROR_GUN_OLD",
       "cock": "SOMA_MUT_MIRROR_COCK_OLD", "chrono": "SOMA_MUT_MIRROR_CHRONO_OLD",
       "morph": "SOMA_MUT_MIRROR_MORPH_OLD", "omega": "SOMA_MUT_SAX_OMEGA_OLD",
       "whiphidden": "SOMA_MUT_MIRROR_WHIP_HIDDEN"}
S = 0x03006000                          # soma.c struct SomaState: +2 grounded, +3 knock, +0xC vx, +0x10 vy, +0x3E kk
ANIM = 0x03006070                       # soma_gfx.c struct Anim: +0 anim, +1 entry, +2 timer, +3 frame
SH_MAXHP = 0x03006128                   # hero.c: his most HP
REC = 0x0203E800                        # hero.c: his record; +0x10 Aria's player block
PB = REC + 0x10
ST = PB + 0x190                         # doppel.c: the other set (+0 0xD6, +1 the set he wears, +2..+7 the other's)
DG = 0x03006798                         # doppel.c struct Dg: +0 swaps
WS = 0x03006588                         # weapons.c struct Ws: +0 act, +1 row, +4 l, +6 r, +8 t, +0xA b, +0x10 ox, +0x12 oy
SAX_DATA, SAX_PAL = 0x03001458, 0x03004D90   # mf gSaXData, gSaXPalette
VRAM_OBJ, PAL_OBJ = 0x06010000, 0x05000200
SAX_OMEGA = 0xC9
DURANDAL, BROADSWORD, SPEAR, FIST, HANDGUN, VALMANWAY = 12, 18, 40, 50, 55, 58
DRAWN = 0                               # mirror_rows: frames of its attack its weapon's entries were in OAM (lane W)
CLASSES = [("sword", DURANDAL, 0), ("heavy", BROADSWORD, 1), ("spear", SPEAR, 2), ("fist", FIST, 3),
           ("gun", HANDGUN, 4), ("whip", VALMANWAY, 5)]
SKELETON, PANTHER, COCKATRICE, CHRONOMAGE = 3, 3, 22, 55
SO_COCK, K_CHRONO = 0x13, 0x33
COCK_FAR = 103                          # px: his middle 96 px from its beam's start (8 px before it, 26 up), point 3
SG = 0x03006EA0                         # sight.c struct Sight: +6 neg
PAL_BG, BG_PAL3 = 0x05000000, 0x02035800   # the BG palette; mf gBackgroundPalette3 (sight.c keeps the colours there)
KK_FLINCH, KK_AIR_BACK, KK_AIR_FWD = 0, 2, 3
# Aria's own, measured (tools/spikes/sax-soma/aria_bighit.py, m12 16.1): the frame after a big hit on the ground
ARIA_VX1, ARIA_VY1, ARIA_VX_DEC = 1528, -1816, 8      # 1.4922 and -1.7734 px a frame (x 1024), 1/128 a frame
ARIA_LAND, ARIA_RISE = 28, 6                          # animation 19, then 10


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def mx(t):
    m = bytes(t.mem(X.MX, 0x20))
    u16 = lambda o: m[o] | m[o + 1] << 8
    return {"slowOn": m[0], "skip": m[1], "slowLeft": u16(2), "slowRuns": u16(6), "slowSkips": u16(8),
            "slowStarts": m[0xA], "phase": m[0xB], "bigKnocks": m[0xC], "retakes": m[0xD], "gun": m[0xE],
            "cockStones": m[0xF], "handed": m[0x12], "white": m[0x13], "saxCopies": u16(0x14), "knockDir": m[0x16],
            "gunHits": m[0x17]}


def him(t):
    d = bytes(t.mem(S, 0x40))
    return {"grounded": d[2], "knock": d[3], "vx": struct.unpack_from("<i", d, 0xC)[0],
            "vy": struct.unpack_from("<i", d, 0x10)[0], "kk": d[0x3E], "x": t.read(B.F_X, 16), "y": t.read(B.F_Y, 16),
            "anim": t.read(ANIM, 8), "frame": t.read(ANIM + 3, 8), "entry": t.read(ANIM + 1, 8),
            "timer": t.read(ANIM + 2, 8)}


def mbox(t):
    """The mirror's live box this frame against its feet (sub-pixels), facing normalized to right; None when none."""
    m = bytes(t.mem(X.MIR, 0x80))
    if not m[0x70]:
        return None
    x, y = struct.unpack_from("<i", m, 0xC)[0] >> 8, struct.unpack_from("<i", m, 0x10)[0] >> 8
    l, r, tt, b = struct.unpack_from("<4h", m, 0x68)
    if m[0x1F]:
        return (l - x, r - x, tt - y, b - y)
    return (-(r - x) + 3, -(l - x) + 3, tt - y, b - y)


def wsbox(t):
    """His live box this frame (weapons.c struct Ws) against his place, facing normalized to right; (row, box) or None."""
    w = bytes(t.mem(WS, 0x14))
    if not w[0]:
        return None
    l, r, tt, b = struct.unpack_from("<4h", w, 4)
    ox, oy = struct.unpack_from("<HH", w, 0x10)
    right = bool(t.read(B.F_DIR, 16) & 0x10)
    if right:
        return w[1], (l - ox, r - ox, tt - oy, b - oy)
    return w[1], (-(r - ox) + 3, -(l - ox) + 3, tt - oy, b - oy)


def soul_own(t, kind, v):
    """His record owns soul v of kind (0 red, 1 blue, 2 yellow): its nibble at least 1 (doppel.c soul_count)."""
    if v in (0, 0xFF):
        return
    own0 = (0xC0, 0xF8, 0x112)[kind]
    i = v - 1
    a = PB + own0 + i // 2
    b = t.read(a, 8)
    sh = 4 if i & 1 else 0
    if not (b >> sh) & 0xF:
        t.write(a, 8, b | (1 << sh))


def dg_swap(t, weapon=None, red=None, blue=None, yellow=None):
    """The Doppelganger's other set made (his record owning it), then SELECT: his swap (doppel.c), as in play. With no
    set given, SELECT alone (back to the set he wore before)."""
    if weapon is None and red is None and blue is None and yellow is None:
        n0 = t.read(DG, 8)
        t.keys("SELECT")
        t.run(1)
        t.keys("none")
        t.run(1)
        return t.read(DG, 8) != n0
    cur = list(bytes(t.mem(PB + 0x0C, 6)))
    new = list(cur)
    for i, v in ((0, weapon), (1, red), (2, blue), (3, yellow)):
        if v is not None:
            new[i] = v
    if new[0] < 59 and not t.read(PB + 0x58 + new[0], 8):
        t.write(PB + 0x58 + new[0], 8, 1)
    for k in range(3):
        soul_own(t, k, new[1 + k])
    wear = t.read(ST + 1, 8) & 1 if t.read(ST, 8) == 0xD6 else 0
    t.write(ST, 8, 0xD6)
    t.write(ST + 1, 8, wear)
    for i in range(6):
        t.write(ST + 2 + i, 8, new[i])
    n0 = t.read(DG, 8)
    t.keys("SELECT")
    t.run(1)
    t.keys("none")
    t.run(1)
    return t.read(DG, 8) != n0


def after(t, n, each=None):
    rows = []
    for i in range(n):
        t.run(1)
        rows.append(him(t))
        if each:
            each(t)
    return rows


def floor_beside(t, dist):
    """He on the arena's floor dist px before the mirror (on the arena's middle side), facing it."""
    m = X.mir(t)
    hx = m["x"] + dist * 4 if m["x"] < X.MIDDLE else m["x"] - dist * 4
    t.write(B.F_X, 16, hx)
    t.write(B.F_Y, 16, X.FLOOR[1])
    return hx


def wait_grounded(t, frames=600):
    for i in range(frames):
        m = X.mir(t)
        if m["grounded"] and m["state"] == 0:
            return i
        t.write(X.HERO_INV, 8, 30)
        t.run(1)
    return None


# ---- soma-sax-knock (16.1) ----
def knock(t, want, r):
    t.write(X.SOMA_HP, 16, 9999)
    maxhp = t.read(SH_MAXHP, 16)
    k0 = mx(t)["bigKnocks"]
    res = X.stand_until(t, want, r, "swingHits", 1500)
    rows = after(t, 10)
    r["flinch"] = {"hit": res and res["life1"], "maxhp": maxhp, "rows": [(q["grounded"], q["kk"], q["y"])
                                                                         for q in rows], "big": mx(t)["bigKnocks"] - k0}
    want(res is not None and res["life1"]["cost"] <= maxhp >> 2 and all(q["grounded"] for q in rows)
         and all(q["kk"] == KK_FLINCH for q in rows) and len({q["y"] for q in rows}) == 1 and mx(t)["bigKnocks"] == k0,
         "flinch: a swing under a quarter of his most HP was not Aria's flinch on the ground: %r", r["flinch"])
    # big: his most HP so that the swing's cost is more than its quarter (160 for the Broadsword's 49 before lane SX's
    # batch 14; the mirror's hits now 3 / 4 of its figure, numbers.h MIMIC_STR_*: four times the cost less 4)
    most = 4 * res["life1"]["cost"] - 4 if res is not None else 160
    r["big_most"] = most
    t.write(SH_MAXHP, 16, most)
    t.write(X.SOMA_HP, 16, 9999)
    k0 = mx(t)["bigKnocks"]
    res = X.stand_until(t, want, r, "swingHits", 1500)
    big = mx(t)["bigKnocks"] - k0
    m = X.mir(t)
    x0 = t.read(B.F_X, 16)
    rows = after(t, 70, each=lambda t: t.write(X.HERO_INV, 8, 30))     # (no second hit in the window)
    t.write(SH_MAXHP, 16, maxhp)
    air = [q for q in rows[:30] if not q["grounded"]]
    first = air[0] if air else None
    i_land = next((i for i, q in enumerate(rows) if i and q["grounded"] and not rows[i - 1]["grounded"]), None)
    anims = [q["anim"] for q in rows]
    land = anims[i_land:i_land + ARIA_LAND + ARIA_RISE + 2] if i_land is not None else []
    away = (x0 - m["x"]) * (rows[-1]["x"] - x0)
    vxs = [abs(q["vx"]) for q in air[:6]]
    r["big"] = {"hit": res and res["life1"], "big": big, "knockDir": mx(t)["knockDir"],
                "mirror_x": m["x"], "x0": x0, "x_end": rows[-1]["x"], "first": first, "vxs": vxs,
                "air_frames": len([q for q in rows if not q["grounded"]]), "i_land": i_land, "anims": anims[:60]}
    want(res is not None and res["life1"]["cost"] > most >> 2 and big == 1,
         "big: a swing over a quarter of his most HP was not counted a big hit: %r", r["big"])
    want(first is not None and rows[0]["kk"] in (KK_AIR_BACK, KK_AIR_FWD) and away > 0,
         "big: he was not thrown off the ground away from the mirror: %r", r["big"])
    want(first is not None and first["vy"] == ARIA_VY1 and len(vxs) >= 6
         and vxs == [ARIA_VX1 - ARIA_VX_DEC * i for i in range(6)],
         "big: his speeds the frames after are not Aria's (vx %d less %d a frame, vy %d): %r", ARIA_VX1, ARIA_VX_DEC,
         ARIA_VY1, r["big"])
    want(first is not None and all(a == (17 if rows[0]["kk"] == KK_AIR_BACK else 16) for a in anims[1:5])
         and land[:ARIA_LAND] == [19] * ARIA_LAND and land[ARIA_LAND:ARIA_LAND + ARIA_RISE] == [10] * ARIA_RISE,
         "big: not drawn in Aria's 17 (16) in the air, then 19 for %d frames and 10 for %d: %r", ARIA_LAND, ARIA_RISE,
         r["big"])


# ---- soma-sax-swap (16.2) ----
def sheet_word(t, weapon):
    """Aria's weapon sheet for weapon (record +0x12 into sa_aria_weapon_gfx, + 4: 4 rows of 16 tiles), in the image,
    as a hash of its bytes."""
    import hashlib
    rec = X.addr("aria", X.A_WEAPONS) + 28 * weapon
    gfx = t.read(rec + 0x12, 8)
    p = t.read(X.addr("aria", 0x084F10C0) + 4 * gfx, 32)
    return hashlib.sha1(bytes(t.mem(p + 4, 0x800))).hexdigest()[:12]


def sheet_vram(t):
    """OBJ tiles 0x280 on, rows 20-23 columns 0-15 (the mirror's weapon sheet), hashed as sheet_word."""
    import hashlib
    b = b"".join(bytes(t.mem(VRAM_OBJ + (0x280 + 32 * k) * 32, 0x200)) for k in range(4))
    return hashlib.sha1(b).hexdigest()[:12]


def swap(t, want, r):
    m0 = X.mir(t)
    ok = dg_swap(t, weapon=DURANDAL, red=SKELETON, blue=PANTHER)
    m1 = X.mir(t)
    a, d, s_, i_ = X.bal(t)
    t.run(2)
    sheet = sheet_vram(t)
    r["take"] = {"swapped": ok, "before": {k: m0[k] for k in ("weapon", "red", "blue", "atk", "reach")},
                 "after": {k: m1[k] for k in ("weapon", "red", "blue", "atk", "def", "str", "intl", "reach")},
                 "cls": t.read(X.MIR + 8, 8), "bal": [a, d, s_, i_], "retakes": mx(t)["retakes"],
                 "sheet": [sheet, sheet_word(t, DURANDAL), sheet_word(t, BROADSWORD)]}
    want(ok, "take: SELECT did not swap his sets (doppel.c): %r", r["take"])
    want(m1["weapon"] == DURANDAL and m1["red"] == SKELETON and m1["blue"] == PANTHER
         and t.read(X.MIR + 8, 8) == 0 and mx(t)["retakes"] >= 1,
         "take: the mirror did not take his new set at once: %r", r["take"])
    want(m1["atk"] >= a and m1["atk"] != m0["atk"] and (m1["def"], m1["str"], m1["intl"]) == (d, s_, i_)
         and m1["reach"] != m0["reach"],
         "take: the mirror's figures or reach are not his new set's: %r", r["take"])
    want(sheet == sheet_word(t, DURANDAL) and sheet != sheet_word(t, BROADSWORD),
         "take: OBJ 0x280 does not hold Durandal's sheet after the V-blank: %r", r["take"]["sheet"])
    # swing: its next swing is Durandal's, worth its new ATK
    t.write(X.SOMA_HP, 16, 9999)
    floor_beside(t, 60)
    m = X.mir(t)
    X.hit_ok(want, r, "swing", X.stand_until(t, want, r, "swingHits", 1500), m["atk"], m["def"])
    # dash: far from it, Black Panther
    d0 = t.read(X.MIR + 0xC0, 16)
    seen = None
    for i in range(900):
        if i % 60 == 0:
            floor_beside(t, 120)
        t.write(X.HERO_INV, 8, 30)
        t.run(1)
        if t.read(X.MIR + 0xC0, 16) > d0:
            seen = i
            break
    r["dash"] = {"after": seen, "blue": X.mir(t)["blue"]}
    want(seen is not None, "dash: far from him the mirror did not dash with his new Black Panther: %r", r["dash"])
    # back
    ok = dg_swap(t)
    m2 = X.mir(t)
    r["back"] = {"swapped": ok, "after": {k: m2[k] for k in ("weapon", "red", "blue")}}
    want(ok and m2["weapon"] == BROADSWORD and m2["red"] == 1 and m2["blue"] == 0,
         "back: the mirror did not take his first set again: %r", r["back"])


# ---- soma-sax-weapons (16.3) ----
def freeze(t, on):
    s = X.sax(t)
    if s:
        t.write(B.SPRITES + 0x38 * s["i"] + 0x32, 8, 0xF0 if on else 0)


def his_rows(t):
    """He swings once on the floor (the mirror frozen, he facing away from it): his box by row."""
    m = X.mir(t)
    hx = X.MIDDLE
    t.write(B.F_X, 16, hx)
    t.write(B.F_Y, 16, X.FLOOR[1])
    away = "LEFT" if m["x"] > hx else "RIGHT"
    for i in range(240):
        freeze(t, True)
        t.write(X.HERO_INV, 8, 30)
        t.keys(away if i < 2 else "none")
        t.run(1)
        if i >= 30 and t.read(S + 2, 8) and not t.read(S + 3, 8) and not t.read(0x0300601A, 8):
            break                       # (on the ground, no hit reaction, no swing: B swings now)
    rows = {}
    for i in range(70):
        freeze(t, True)
        t.write(X.HERO_INV, 8, 30)
        t.keys("B" if i == 0 else "none")
        t.run(1)
        w = wsbox(t)
        if w:
            rows.setdefault(w[0], w[1])
    t.keys("none")
    return rows


def mirror_rows(t, cls, frames=900):
    """The mirror's next attack with this weapon: its box by row (until its blow meets him); whether it hurt him."""
    m0 = X.mir(t)
    dist = 90 if cls == 4 else 26
    rows, hit, t0 = {}, None, None
    global DRAWN
    DRAWN = 0
    for i in range(frames):
        freeze(t, False)
        if i % 40 == 0 and X.mir(t)["state"] != 2:
            floor_beside(t, dist)
        t.write(X.HERO_INV, 8, 0)
        t.write(X.SOMA_HP, 16, 9999)
        t.run(1)
        m = X.mir(t)
        if m["state"] == 2 and m["kind"] == 1 and any(0x280 <= e["tile"] < 0x2F0 and e["pal"] == 10 for e in X.oam(t)):
            DRAWN += 1                  # (lane W: its weapon's entries in OAM, frames of its attack)
        if m["swingHits"] > m0["swingHits"] and hit is None:
            hit = i
            t0 = m["t"] - 2
            b = mbox(t)
            if b:
                rows.setdefault(t0, b)
        elif m["state"] == 2 and m["kind"] == 1 and (hit is None or cls != 4):
            b = mbox(t)
            if b:
                rows.setdefault(m["t"] - 2, b)
        if hit is not None and (m["state"] != 2 or m["kind"] != 1):
            break
        if hit is None and m["state"] != 2 and rows:
            rows = {}                   # (an attack that missed him: the next one's rows)
    return rows, hit, t0


def weapons(t, want, r):
    for name, w, cls in CLASSES:
        ok = dg_swap(t, weapon=w)
        m = X.mir(t)
        hr = his_rows(t)
        mr, hit, t_hit = mirror_rows(t, cls)
        common = sorted(set(hr) & set(mr))
        same = [k for k in common if hr[k] == mr[k]]
        # (its gun's shot stops at him: rows after its hit are not compared; his own flies on)
        r[name] = {"weapon": w, "swapped": ok, "mirror_weapon": m["weapon"], "cls": t.read(X.MIR + 8, 8),
                   "his": {k: hr[k] for k in sorted(hr)[:12]}, "mirror": {k: mr[k] for k in sorted(mr)[:12]},
                   "common": common, "same": len(same), "hit_after": hit, "hit_row": t_hit, "mx": mx(t)}
        want(ok and m["weapon"] == w and t.read(X.MIR + 8, 8) == cls,
             "%s: the mirror did not take weapon %d (class %d): %r", name, w, cls, r[name])
        want(len(common) >= 2 and len(same) == len(common) and set(mr) <= set(hr),
             "%s: the mirror's attack box is not his, row by row: %r", name, r[name])
        want(hit is not None, "%s: the mirror's attack with weapon %d did not hurt him: %r", name, w, r[name])
        r[name]["drawn_frames"] = DRAWN
        if cls == 5:                    # lane W, 2026-11-21 (m8-soma-weapons.md 20): its whip is drawn
            want(DRAWN >= 10, "%s: the mirror's whip was drawn on %d frames of its attack, not 10 or more", name, DRAWN)


# ---- soma-sax-time (16.4, 16.5) ----
STN = X.STN if hasattr(X, "STN") else 0x03006C58


def cockatrice(t, want, r):
    m = X.mir(t)
    mult = X.mult_of(t, COCKATRICE)
    fig = (m["str"] * mult // 10 + m["intl"] // 4 + mult * 6) // 16
    t.write(X.SOMA_HP, 16, 9999)
    kinds, res = set(), None
    for i in range(1800):
        q = X.mir(t)
        if q["grounded"]:
            floor_beside(t, 28)
        t.write(X.HERO_INV, 8, 0)
        t.write(X.MIR + 0x40, 16, q["mpMax"])
        l0 = X.life(t)
        t.keys("none")
        t.run(1)
        kinds.update(sp["on"] for sp in X.mir(t)["sp"] if sp["on"])
        if t.read(STN, 8):
            res = {"after": i, "life0": l0, "life1": X.life(t), "stone": list(t.mem(STN, 8)), "mx": mx(t)}
            break
    r["cockatrice"] = dict(res or {}, fig=fig, mult=mult, kinds=sorted(kinds), def_=m["def"],
                           red=[X.mir(t)["red"], t.read(X.CMB + 5, 8)])
    want(res is not None and res["stone"][1] == 15 and res["mx"]["cockStones"] >= 1 and SO_COCK in kinds,
         "cockatrice: its Cockatrice beam did not petrify him (count 15): %r", r["cockatrice"])
    if res is not None:
        fig = X.mimic_fig(fig)          # (lane SX, batch 14: the mirror's hits a little less than his figure)
        want(res["life1"]["raw"] == fig and res["life1"]["cost"] == max(1, 2 * fig - m["def"]),
             "cockatrice: the beam's hit was not Aria's figure %d for multiplier %d: %r", fig, mult, res)
    free_stone(t)


def free_stone(t):
    """Free him from the stone: Aria's presses (the stone's own check, soma-sax-blues, measures them)."""
    for i in range(40):
        if not t.read(STN, 8):
            break
        t.write(X.HERO_INV, 8, 30)
        t.keys("A")
        t.run(1)
        t.keys("none")
        t.run(1)
    for i in range(60):                 # (his hurt passes)
        t.write(X.HERO_INV, 8, 30)
        t.run(1)


def cockatrice_far(t, want, r):
    """m12 16.10 (the lead: "More reach"): he held 103 px before the mirror on the floor (his middle 96 px from the beam's
    start: its fourth point's distance), his invincibility at 0: it throws Cockatrice at that range, its beam turned to
    him (the slot's vy, read by souls.c cock_angle), and the beam petrifies him there."""
    m = X.mir(t)
    t.write(X.SOMA_HP, 16, 9999)
    s0 = mx(t)["cockStones"]
    res, aims, thrown_at = None, set(), []
    for i in range(1800):
        q = X.mir(t)
        if q["grounded"]:
            floor_beside(t, COCK_FAR)
        t.write(X.HERO_INV, 8, 0)
        t.write(X.MIR + 0x40, 16, q["mpMax"])
        t0 = q["throws"]
        t.keys("none")
        t.run(1)
        q = X.mir(t)
        for k in (4, 5):
            if q["sp"][k - 4]["on"] == SO_COCK:
                aims.add(s32(t.read(X.MIR + 0x100 + 0x18 * k + 0xC, 32)))
        if q["throws"] > t0:
            thrown_at.append(abs(q["x"] - t.read(B.F_X, 16)) // 4)
        if t.read(STN, 8):
            res = {"after": i, "life1": X.life(t), "stone": list(t.mem(STN, 8)), "mx": mx(t),
                   "dist_px": abs(X.mir(t)["x"] - t.read(B.F_X, 16)) // 4}
            break
    r["cockatrice_far"] = dict(res or {}, aims=sorted(aims), thrown_at=thrown_at[:6], def_=m["def"])
    want(res is not None and res["stone"][1] == 15 and res["mx"]["cockStones"] > s0 and res["dist_px"] >= 90
         and any(a for a in aims),
         "cockatrice_far: its Cockatrice did not petrify him from %d px with its beam aimed at him: %r", COCK_FAR,
         r["cockatrice_far"])
    free_stone(t)


def bg_negatives(t):
    """BG colours shown that are the negative of the ones sight.c kept (gBackgroundPalette3)."""
    hw = struct.unpack("<256H", bytes(t.mem(PAL_BG, 512)))
    keep = struct.unpack("<256H", bytes(t.mem(BG_PAL3, 512)))
    return len([1 for a, b in zip(hw, keep) if a == b ^ 0x7FFF])


def bg_restored(t):
    hw = struct.unpack("<256H", bytes(t.mem(PAL_BG, 512)))
    keep = struct.unpack("<256H", bytes(t.mem(BG_PAL3, 512)))
    return len([1 for a, b in zip(hw, keep) if a == b])


def walk_place(t):
    """He on the arena's floor 100 px from the mirror, on its side with the room to walk 60 px on away from it (the floor
    runs from about x 400 to past 1750, Fusion sub-pixels); the key that walks him away."""
    m = X.mir(t)
    right = m["x"] < X.MIDDLE
    t.write(B.F_X, 16, m["x"] + 400 if right else m["x"] - 400)
    t.write(B.F_Y, 16, X.FLOOR[1])
    return "RIGHT" if right else "LEFT"


def settle(t, frames=150):
    """He on the ground with no hit reaction left (a knockback earlier would eat the walk's first frames), the mirror
    held still, his invincibility held."""
    for i in range(frames):
        freeze(t, True)
        t.write(X.HERO_INV, 8, 30)
        t.keys("none")
        t.run(1)
        if i >= 4 and t.read(S + 2, 8) and not t.read(S + 3, 8):
            return i
    return None


def walk_moves(t, frames, key="RIGHT"):
    """He walks `frames` frames, the mirror held still by its freeze timer (it chases him otherwise, and its body in his
    way stops his walk); the frames his x changed (Fusion's frames only) and the steps."""
    moved, steps, frames_seen, anim_steps, skips = 0, [], 0, [], []
    for i in range(frames):
        t.write(X.HERO_INV, 8, 30)
        freeze(t, True)
        x0, fc, a0 = t.read(B.F_X, 16), t.read(X.F_FRAME8, 8), bytes(t.mem(ANIM, 4))
        t.keys(key)
        t.run(1)
        if t.read(X.F_FRAME8, 8) == fc:
            continue
        frames_seen += 1
        d = t.read(B.F_X, 16) - x0
        sk = mx(t)["skip"]
        skips.append(sk)
        a1 = bytes(t.mem(ANIM, 4))
        anim_steps.append((sk, a0[1:3] != a1[1:3]))
        if d:
            moved += 1
            steps.append(d)
    t.keys("none")
    return {"frames": frames_seen, "moved": moved, "steps": steps[:12], "skips": sum(skips),
            "anim_on_skip": len([1 for sk, ch in anim_steps if sk and ch])}


def chrono(t, want, r):
    t.write(X.CMB + 5, 8, CHRONOMAGE)          # (his red soul; the mirror's follows, m12 16.2)
    t.write(X.HERO_INV, 8, 30)
    t.run(2)
    kinds, slow = set(), None
    for i in range(1500):
        q = X.mir(t)
        if q["grounded"] and i % 30 == 0:
            floor_beside(t, 120)
        t.write(X.MIR + 0x40, 16, 150)    # (Chronomage costs 96 MP, its record; a new Soma's most is 80: a test
                                           # shortcut, as the lead's level-30 save holds 300)
        t.write(X.HERO_INV, 8, 30)
        t.write(X.SOMA_HP, 16, 9999)
        t.keys("none")
        t.run(1)
        kinds.update(sp["on"] for sp in X.mir(t)["sp"] if sp["on"])
        if mx(t)["slowOn"]:
            slow = i
            break
    r["chrono_throw"] = {"after": slow, "kinds": sorted(kinds), "red": X.mir(t)["red"], "mx": mx(t)}
    want(slow is not None and K_CHRONO in kinds,
         "chrono: its Chronomage (reds.c kind 0x33) did not slow him: %r", r["chrono_throw"])
    if slow is None:
        return
    for i in range(3):                  # (the V-blank's faded-palette copy)
        t.write(X.HERO_INV, 8, 30)
        t.run(1)
    neg_on = {"neg": t.read(SG + 6, 8), "negatives": bg_negatives(t)}
    key = walk_place(t)
    settle(t)
    w = walk_moves(t, 40, key)
    freeze(t, False)
    # a tap of A on a frame his time skips (struct Mx +0xB phase 0 before it: the frame skips)
    for i in range(8):
        t.write(X.HERO_INV, 8, 30)
        if mx(t)["phase"] == 0 and t.read(S + 2, 8):
            break
        t.run(1)
    t.keys("A")
    t.run(1)
    sk = mx(t)["skip"]
    t.keys("none")
    g1 = t.read(S + 2, 8)
    t.run(1)
    vy = s32(t.read(S + 0x10, 32))
    jumped = not t.read(S + 2, 8) and vy < 0
    left = mx(t)["slowLeft"]
    for i in range(left + 10):
        t.write(X.HERO_INV, 8, 30)
        t.run(1)
        if not mx(t)["slowOn"]:
            break
    key = walk_place(t)
    settle(t)
    w2 = walk_moves(t, 40, key)
    freeze(t, False)
    for i in range(120):                # (its clock shrinks 32 frames after the count, then goes)
        t.write(X.HERO_INV, 8, 30)
        t.run(1)
        if not any(sp["on"] == K_CHRONO for sp in X.mir(t)["sp"]) and i > 4:
            break
    for i in range(4):
        t.write(X.HERO_INV, 8, 30)
        t.run(1)
    neg_off = {"neg": t.read(SG + 6, 8), "restored": bg_restored(t)}
    r["chrono_neg"] = {"on": neg_on, "off": neg_off}
    want(neg_on["neg"] == 1 and neg_on["negatives"] >= 240 and neg_off["neg"] == 0 and neg_off["restored"] >= 240,
         "chrono_neg: its Chronomage's clock did not show Aria's negative palettes (sight.c), or they did not go: %r",
         r["chrono_neg"])
    r["chrono"] = {"slowed": w, "tap": {"skipped_frame": sk, "grounded_then": g1, "jumped_next": jumped, "vy": vy},
                   "after": w2, "mx": mx(t)}
    want(w["frames"] >= 36 and abs(w["moved"] * 2 - w["frames"]) <= 2 and w["anim_on_skip"] == 0,
         "chrono: slowed, his walk did not move on half the frames, or his animation stepped on a skipped frame: %r",
         r["chrono"])
    want(sk == 1 and g1 and jumped, "chrono: a tap of A on a skipped frame did not make him jump on the next: %r",
         r["chrono"])
    want(not mx(t)["slowOn"] and w2["frames"] >= 36 and w2["moved"] >= w2["frames"] - 2,
         "chrono: after its 300 frames his walk did not move every frame again: %r", r["chrono"])


# ---- soma-sax-morph (16.6) ----
def oam_sax(t):
    """OAM entries naming OBJ tiles 0x200-0x23F with row 8 (the mirror's body or Fusion's SA-X picture)."""
    return len([e for e in X.oam(t) if 0x200 <= e["tile"] < 0x240 and e["pal"] == 8])


def sax_tiles_ok(t, prev):
    """OBJ tile 0x200 on holds the SA-X's top frame gSaXData names, this frame's or the frame before's."""
    d = bytes(t.mem(SAX_DATA, 0x24))
    cur = (struct.unpack_from("<I", d, 0x14)[0], struct.unpack_from("<H", d, 0x1C)[0])
    ok = False
    for p, n in [cur] + ([prev] if prev else []):
        if p and n and bytes(t.mem(p, n)) == bytes(t.mem(VRAM_OBJ + 0x200 * 32, n)):
            ok = True
    return ok, cur


def morph(t, want, r, out):
    wait_grounded(t)
    s = X.sax(t)
    t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
    hold = (s["x"] - 48 * 4, s["y"])
    rows, prev, mon, shots = [], None, None, 0
    for i in range(700):
        t.write(B.F_X, 16, hold[0])
        t.write(B.F_Y, 16, hold[1])
        t.write(X.HERO_INV, 8, 30)
        t.write(X.SOMA_HP, 16, 9999)
        t.run(1)
        q = X.sax(t)
        h = X.mh(t)
        x = mx(t)
        ok, prev = sax_tiles_ok(t, prev)
        row8 = list(struct.unpack("<16H", bytes(t.mem(PAL_OBJ + 8 * 32, 32))))
        rows.append({"i": i, "pose": q and q["pose"], "w1": q and t.read(B.SPRITES + 0x38 * q["i"] + 0x2E, 8),
                     "sdpose": t.read(SAX_DATA + 1, 8), "flag": t.read(SAX_DATA, 8), "on": h["on"],
                     "drawn": h["drawn"], "white": x["white"], "handed": x["handed"], "oam": oam_sax(t),
                     "tiles": ok, "c1": row8[1], "mon": bool(B.find(t, X.SAX_MONSTER))})
        if (i % 16 == 0 or (q and q["pose"] == 0x52 and rows[-1]["w1"] in (1, 6))) and shots < 40:
            t.shot(os.path.join(out, "morph-%03d.png" % i))
            shots += 1
        if rows[-1]["mon"] and mon is None:
            mon = i
        if mon is not None and i > mon + 4:
            break
    kneel = [q for q in rows if q["pose"] == 0x52 and q["sdpose"] != 12]
    last12 = [q for q in kneel if q["w1"] and q["w1"] <= 12]
    trans = [q for q in rows if q["sdpose"] == 12 and q["pose"] is not None and q["pose"] >= 0x52 and not q["mon"]]
    hand = next((q for q in rows if q["handed"]), None)
    fade = [q["white"] for q in rows if q["handed"]][:18]
    before_mon = [q for q in rows if q["pose"] is not None and not q["mon"]]
    gaps = [q["i"] for q in before_mon if q["oam"] == 0]
    r["morph"] = {"kneel": len(kneel), "last12_white": [q["white"] for q in last12], "last_c1": kneel and kneel[-1]["c1"],
                  "hand": hand, "trans": len(trans), "trans_mirror_drawn": len([q for q in trans if q["drawn"]]),
                  "trans_oam": len([q for q in trans if q["oam"]]), "trans_tiles": len([q for q in trans if q["tiles"]]),
                  "fade": fade, "gaps": gaps[:20], "monster_after": mon,
                  "rows": [rows[k] for k in range(0, len(rows), 20)]}
    want(len(kneel) >= 100 and all(q["drawn"] >= 8 and q["flag"] == 0 for q in kneel[1:]),
         "morph: the mirror did not kneel, drawn, through the kneel: %r", r["morph"])
    want(len(last12) == 12 and [q["white"] for q in last12] == sorted(q["white"] for q in last12)
         and last12[-1]["white"] == 32 and hand is not None and hand["c1"] == 0x7FFF,
         "morph: the mirror did not whiten over the kneel's last 12 frames: %r", r["morph"])
    want(hand is not None and hand["sdpose"] == 12 and len(trans) >= 100 and r["morph"]["trans_mirror_drawn"] == 0
         and r["morph"]["trans_oam"] >= len(trans) - 2 and r["morph"]["trans_tiles"] >= len(trans) - 2,
         "morph: Fusion's own transformation picture did not take the mirror's place: %r", r["morph"])
    want(fade and fade[0] >= 30 and fade[-1] == 0 and fade == sorted(fade, reverse=True),
         "morph: the SA-X's picture did not come back from white: %r", r["morph"]["fade"])
    want(not gaps and mon is not None, "morph: a frame showed neither picture, or no monster: %r", r["morph"])


# ---- soma-sax-omega (16.7) ----
def omega(t, want, r, out):
    t.write(B.EVENT, 8, 0x68)
    r["room"] = B.warp(t, 0, 145)
    want(r["room"] == [0, 63], "omega: the warp did not reach Main Deck room 63: %r", r["room"])
    t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    for i in range(600):
        husk = B.find(t, B.OMEGA_HUSK)
        if husk is None or husk["pose"] != 1 or husk["x"] - B.pos(t)[0] <= 200:
            break
        B.hold(t, "RIGHT", 1)
    for i in range(600):
        om = B.find(t, B.OMEGA)
        if om and om["pose"] != 0x37:
            break
        B.hold(t, "LEFT", 1)
    B.omega_bot(t, lambda: None if t.read(B.POSE_LOCK, 8) & 0x80 else B.find(t, B.OMEGA), 1500)
    held = bool(t.read(B.POSE_LOCK, 8) & 0x80)
    want(held, "omega: the Omega's swipe did not hold him")
    seen, rows, prev, prevp, shots = None, [], [], None, 0
    for i in range(1400):
        t.run(1)
        s = B.find(t, SAX_OMEGA)
        if s is None:
            if seen is not None and i - seen > 600:
                break
            continue
        seen = i if seen is None else seen
        d = bytes(t.mem(SAX_DATA, 0x24))
        if d[0] != 2:
            continue
        ptop, pbot = struct.unpack_from("<II", d, 0x14)
        ltop, lbot = struct.unpack_from("<HH", d, 0x1C)
        vt = bytes(t.mem(VRAM_OBJ + 0x200 * 32, 0x400))     # (rows 16 and 17 whole: a frame before may be longer)
        vb = bytes(t.mem(VRAM_OBJ + 0x220 * 32, 0x400))
        cand = [(ptop, ltop, pbot, lbot)] + prev
        ok = any((not lt or bytes(t.mem(pt, lt)) == vt[:lt]) and (not lb or bytes(t.mem(pb, lb)) == vb[:lb])
                 for pt, lt, pb, lb in cand)
        pal = bytes(t.mem(SAX_PAL + 2, 30))
        row8 = bytes(t.mem(PAL_OBJ + 8 * 32 + 2, 30))
        pok = row8 == pal or (prevp is not None and row8 == prevp)
        rows.append((i, ok, pok, ltop, lbot))
        prev, prevp = ([(ptop, ltop, pbot, lbot)] + prev)[:2], pal
        if len(rows) % 64 == 1 and shots < 6:
            t.shot(os.path.join(out, "omega-sax-%04d.png" % i))
            shots += 1
    bad = [q for q in rows[2:] if not (q[1] and q[2])]
    r["omega"] = {"held": held, "first": seen, "frames": len(rows), "bad": len(bad), "bad_rows": bad[:8],
                  "tiles_ok": len([q for q in rows if q[1]]), "pal_ok": len([q for q in rows if q[2]]),
                  "mx": mx(t)}
    want(len(rows) >= 100 and not bad,
         "omega: the SA-X's tiles or colours were not its frames on every frame it was on the screen: %r", r["omega"])


def run(check, kind):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SAX_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {MUT[mut]: 1} if mut in MUT else None
    if kind == "omega":
        # lane SX, round R2 (m14-sox.md 5.3): with Soma the SO-X takes the SA-X's place at the Omega; this check keeps
        # 16.7's path (Fusion's own SA-X drawn while he is the hero) in an image built without it
        defines = dict(defines or {}, SOX_OMEGA_OFF=1)
    img, _ = C.build_variant(check + ("-mut-" + mut if mut in MUT else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defines, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        if kind == "omega":
            B.to_station(t, p, P, want, weapon=BROADSWORD)
            omega(t, want, res, out)
        else:
            red = COCKATRICE if kind == "time" else None
            X.to_fight(t, p, P, want, res, red=red)
            if not problems and X.appear(t, want, res):
                if kind == "knock":
                    knock(t, want, res)
                elif kind == "swap":
                    swap(t, want, res)
                elif kind == "weapons":
                    weapons(t, want, res)
                elif kind == "time":
                    cockatrice(t, want, res)
                    cockatrice_far(t, want, res)
                    chrono(t, want, res)
                elif kind == "morph":
                    morph(t, want, res, out)
        res["problems_play"] = P + p.violations
        res["mx_end"] = mx(t)
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def soma_sax_knock(check="soma-sax-knock"):
    return run(check, "knock")


def soma_sax_swap(check="soma-sax-swap"):
    return run(check, "swap")


def soma_sax_weapons(check="soma-sax-weapons"):
    return run(check, "weapons")


def soma_sax_time(check="soma-sax-time"):
    return run(check, "time")


def soma_sax_morph(check="soma-sax-morph"):
    return run(check, "morph")


def soma_sax_omega(check="soma-sax-omega"):
    return run(check, "omega")


CHECKS = {"soma-sax-knock": soma_sax_knock, "soma-sax-swap": soma_sax_swap, "soma-sax-weapons": soma_sax_weapons,
          "soma-sax-time": soma_sax_time, "soma-sax-morph": soma_sax_morph, "soma-sax-omega": soma_sax_omega}
