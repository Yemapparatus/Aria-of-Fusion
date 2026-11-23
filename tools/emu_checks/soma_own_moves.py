"""Lane PB, the playtest batch after R2 (docs/design/m15-playtest-station.md 1 and 2): Soma's moves and start in the
randomizer's images (the one item pool, AOF_ONE_POOL). The lead (2026-11-22): "Soma should not have slide on the
station by default, and air slide should be linked to it" and "Soma shouldn't have a starting red soul anymore".

soma-own-moves   MARS base; an image of the randomizer's kind (the one item pool with both pickup tables, the hero
  units, the front end with the hero question, New as Soma at the castle's start as the randomizer's: its opening
  plays) with the test unit hero-probe. One tracer session:
  start   New as SOMA; through the opening (A, START, as soma-mode): his player block owns no red soul (Aria's 55
          nibbles at +0xC0 all 0) and wears none (+0x0D 0): the opening's first red soul is not his. Then the Winged
          Skeleton put in his block as a pickup gives it (owned once, worn), while the opening's scene still runs:
          60 frames later it is still his (since the lead's answer of 2026-11-22 it is a seed's item).
  plain   His record from that block with Buer (blue soul 4) owned and equipped, MP 80; the probe's hand-over to
          Sector 1's save room, the walk to room 21 (soma-life's): his abilities on the station are those from New
          (Grave Keeper's back-dash, Kicker Skeleton: 0x09), no slide (bit 1); DOWN+A never slides (move 2); a jump and
          DOWN+A before a one-tile opening laid two blocks ahead (soma-mode's air_slide) begins no slide in the air.
  soul    The record again with Skeleton Blaze (ability soul 1) owned and switched on; the hand-over and walk again:
          bit 1 is set (0x0B), DOWN+A slides; the jump and DOWN+A before the opening begins one slide in the air
          (its count +1, three or more frames of slide's body off the ground); DOWN, then R with Buer: one Buer hop
          (the slide's body, soma.c hop_begin), as in the Soma playtest mode.
Mutations (SOMA_OWN_MOVES_MUTATE): slide (SOMA_MUT_MODE_SLIDE: the visitor's slide given, as before) fails plain;
noairslide (SOMA_MUT_NO_AIR_SLIDE) and nohop (SOMA_MUT_NO_HOP) fail soul; opening (ARIA_MUT_OPENING_SOUL: the opening's
soul kept) fails start; dropall (ARIA_MUT_OPENING_DROP_ALL: soul 0 dropped after every step of the opening, whoever gave
it, as before the lead's answer) fails start.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .foreign_items import BASE, CASTLE_SEED, STATION_SEED
from .samus_mode import SOMA_ABIL, SOMA_MOVE, air_slide, walk_to
from .soma_life import Play, SAVE_ROOM, TO_ROOM21, ROOM21, F_X

MUTS = {"slide": "SOMA_MUT_MODE_SLIDE", "noairslide": "SOMA_MUT_NO_AIR_SLIDE", "nohop": "SOMA_MUT_NO_HOP",
        "opening": "ARIA_MUT_OPENING_SOUL", "dropall": "ARIA_MUT_OPENING_DROP_ALL"}
CASTLE_START = "aria:castle-start-00-00"        # the randomizer's start for Soma (build_combined.py RANDO_OPTIONS)
RED_OWN, RED_WORN, RED_BYTES = 0xC0, 0x0D, 28   # Aria's player block: red souls a nibble each (55), the one worn
BLUE_OWN, BLUE_WORN, BUER = 0xF8, 0x0E, 4       # blue souls (as soma-buer writes Buer), the one worn
ABIL_OWN, ABIL_ON = 0x136, 0x13A                # ability souls a nibble each; switched on, a bit each
SOMA_ON = 0x03006000                            # soma.c SomaState +0: the unit is the hero
HOP_COUNT = 0x030066A2                          # soma.c: Buer hops begun
FROM_NEW = 0x09                                 # Grave Keeper and Kicker Skeleton (seeds/soma-pickups.json start)


class _P:
    """The slice of adventure_play.Play that samus_mode.air_slide uses."""

    def __init__(self, t):
        self.t = t

    def run(self, n):
        self.t.run(n)


def to_room21(p, block, mp):
    t = p.t
    rec = p.put_record(bytes(block), 300, mp)
    p.exit_to(SAVE_ROOM)
    lit = p.fusion_lit()
    p.keys(TO_ROOM21)
    return {"record": rec is not None, "lit": lit, "room": t.read(F.F_ROOM, 8), "soma": t.read(SOMA_ON, 8)}


def face_right(t):
    t.keys("RIGHT")
    t.run(1)
    t.keys("none")
    t.run(20)


def moves(p):
    """His abilities, then DOWN+A on the ground (a slide?), then the jump and DOWN+A before a laid opening, each
    facing right from where the walk to room 21 ended (the pit is on his left: a slide that way falls into room 51)."""
    t = p.t
    t.run(20)
    x0 = t.read(F_X, 16)
    r = {"abil": t.read(SOMA_ABIL, 8), "x0": x0}
    face_right(t)
    seen = set()
    for k, n in (("DOWN", 3), ("DOWN+A", 3), ("DOWN", 3), ("none", 40)):
        t.keys(k)
        for _ in range(n):
            t.run(1)
            seen.add(t.read(SOMA_MOVE, 8))
    r["slide"] = 2 in seen
    t.run(20)
    r["back_at"] = walk_to(t, x0)
    face_right(t)
    r["air"] = air_slide(_P(t), opening=True)
    r["room_after"] = t.read(F.F_ROOM, 8)
    return r


def hop(t):
    h0 = t.read(HOP_COUNT, 8)
    t.keys("DOWN")
    t.run(12)
    t.keys("DOWN+R")
    t.run(1)
    t.keys("DOWN")
    t.run(60)
    t.keys("none")
    t.run(30)
    return t.read(HOP_COUNT, 8) - h0


def session(img, out, want):
    p = Play(img, out, "tmp")
    t = p.t
    res = {}
    try:
        p.new(soma=True)
        p.wait_aria()
        for _ in range(30):                     # through the opening (soma-mode's way)
            p.keys((("A", 4), ("none", 12)))
        p.keys((("START", 4), ("none", 20)))
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        s = res["start"] = {"game_state": t.read(C.A_GS, 8),
                            "red_owned": block[RED_OWN:RED_OWN + RED_BYTES].hex(), "red_worn": block[RED_WORN]}
        want(not any(block[RED_OWN:RED_OWN + RED_BYTES]) and block[RED_WORN] == 0,
             "start: a red soul is his from New (owned %s, worn %d)", s["red_owned"], s["red_worn"])
        # the Winged Skeleton is a seed's item since the lead's answer (2026-11-22): one given him in 00-00 while the
        # opening's scene still runs (as a pickup gives it: its nibble and the wearing) is his 60 frames later
        t.write(V.ARIA_PLAYER + RED_OWN, 8, block[RED_OWN] | 1)
        t.write(V.ARIA_PLAYER + RED_WORN, 8, 1)
        t.run(60)
        s["given_kept"] = [t.read(V.ARIA_PLAYER + RED_OWN, 8) & 0x0F, t.read(V.ARIA_PLAYER + RED_WORN, 8)]
        want(s["given_kept"] == [1, 1], "start: the Winged Skeleton given in 00-00 after the opening was taken away "
             "(%r)", s["given_kept"])
        t.write(V.ARIA_PLAYER + RED_OWN, 8, block[RED_OWN])
        t.write(V.ARIA_PLAYER + RED_WORN, 8, block[RED_WORN])
        block[BLUE_WORN] = BUER
        block[BLUE_OWN + BUER // 2] |= 1 << (4 * (BUER & 1))
        a = res["plain"] = to_room21(p, block, 80)
        want(a["record"] and a["lit"] and a["room"] == ROOM21 and a["soma"] == 1, "plain: not Soma in room 21: %r", a)
        a.update(moves(p))
        want(a["abil"] == FROM_NEW and not a["slide"], "plain: his abilities on the station 0x%02X (want 0x%02X, no "
             "slide) or DOWN+A slid (%r) without Skeleton Blaze", a["abil"], FROM_NEW, a["slide"])
        want(not a["air"].get("not_laid") and a["air"].get("started") == 0,
             "plain: a slide in the air without Skeleton Blaze, or no opening laid: %r", a["air"])
        block[ABIL_OWN] |= 0x10                 # Skeleton Blaze (ability soul 1) owned
        block[ABIL_ON] |= 0x02                  # and switched on
        b = res["soul"] = to_room21(p, block, 80)
        want(b["record"] and b["lit"] and b["room"] == ROOM21 and b["soma"] == 1, "soul: not Soma in room 21: %r", b)
        b.update(moves(p))
        want(b["abil"] == FROM_NEW | 2 and b["slide"], "soul: with Skeleton Blaze his abilities 0x%02X (want 0x%02X) "
             "or DOWN+A did not slide (%r)", b["abil"], FROM_NEW | 2, b["slide"])
        want(not b["air"].get("not_laid") and b["air"].get("started") == 1
             and b["air"].get("airborne_slide_frames", 0) >= 3,
             "soul: DOWN+A in the air before a one-tile opening did not slide in the air: %r", b["air"])
        walk_to(t, b["x0"])
        b["hops"] = hop(t)
        want(b["hops"] == 1, "soul: DOWN, R with Buer did not hop (%r hops)", b["hops"])
        t.shot(os.path.join(out, "end.png"))
    finally:
        t.close()
    return res


def soma_own_moves(check="soma-own-moves"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_OWN_MOVES_MUTATE", "")
    o = dict(C.base_opts(BASE))
    o.update(units="all", front_end=True, hero_screen=True, hero_units=True, samus_pickups=CASTLE_SEED,
             soma_pickups=STATION_SEED, one_pool=True, test_hooks="hero-probe", start_arrival_soma=CASTLE_START,
             ship_depart=True,           # as the randomizer's (its scene hook, AOF_WAY_BACK, drops the opening's soul)
             defines={MUTS[mut]: 1} if mut in MUTS else None)
    img, _ = C.build_variant(check + ("-mut-" + mut if mut in MUTS else ""), **o)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-own-moves": soma_own_moves}
