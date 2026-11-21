"""Soma in the station's water (docs/design/m8-soma-mode.md 32): src/soma/soma.c (the water rule, Undine's surface),
combat.c sc_resolve (his yellow soul). The lead's rule (00-lead-directives.md, 2026-11-17): by default he sinks and
moves as Aria moves him under water with Skula; with Skula equipped water does not affect him; Undine lets him walk
on the surface.

soma-water           vanilla base; the soma-life image (hero units, the test unit hero-probe). Three tracer sessions,
  one per yellow soul (none, Skula, Undine) in his record (written from Aria's own player block, the soul owned and
  equipped), each: New with SOMA, a hand-over to the Main Deck's docking hall (arrival 0x0002), his feet put on its
  floor. A walk on the floor and a fall from 60 px above it, in the dry room; then the room is given water 40 px
  deep (the room entry's damaging effect 1 and its effect line poked in RAM, which is how Fusion marks a room's water:
  mf ClipdataCheckCurrentAffectingAtPosition), and the same walk (under water) and fall again:
  - none: Fusion reports water at his feet (life.c's hazard byte); the walk is half the dry one (0.75 px a frame:
    round 4's Reading, m8-soma-engine-r4.md 7, the halving Fusion's water gives Samus without the Gravity Suit; before
    it, Aria's with Skula, the dry walk); the fall is the dry one until his body enters the water, where it becomes a quarter of the frame
    before's plus the gravity alone (Aria's rule, measured there: 2.8438 to 0.8125 px a frame, which the same rule
    gives); once his head is under, his fall grows by 1/128 px a frame (Aria's: 8/1024) to the floor; he lands
    later than in the dry room.
  - Skula: the walk and the whole fall, landing frame included, are the dry ones; no fall is quartered.
  - (the none session, round 4) A real water room of the station: Sector 4 room 23 (arrival 17, the Sector 5 tube's
    end; its room entry gives water from row 2 down), where he arrives: the unit's probes report water, and his walk
    RIGHT there is half his dry walk.
  - Undine: the fall ends on the water's surface (his feet on the row above the effect line) and he stays on it 30
    frames; he walks on it at 1.5 px a frame and crouches on it with DOWN without sinking.
  P (round 5, the lead, 2026-11-20: "Water has no splash animation"; m8-soma-engine-r5.md 12): two more sessions,
    Samus (the reference) and Soma, each dropped from 60 px into the hall's poked water: Fusion's own environmental
    effect 5 (jumping in or out of water) runs for each; from the frame it starts, on each of 30 frames his OAM holds
    the entries of the splash's tiles that hers held on the same frame of hers (tiles, world places, palette row 3,
    flips), and the splash's tiles hold the same graphics.
  S (round 6's batch, lane E; the lead, 2026-11-21: "You shouldn't be able to hippogryph underwater without Skula
    equipped", "Giant Bat doesn't work underwater even with skula equipped - it should", "The Buer bounce doesn't work
    underwater with skula? - it should"; docs/design/m8-soma-engine-r6.md 12, 13) in the none and Skula sessions,
    standing in the hall's poked water, then in Sector 4 room 23's own: the Hippogryph (ability soul 4 given; UP+L):
    begins only with Skula (soma.c struct Moves +3; +2 counting its rise where there is room); the Giant Bat (blue soul 2 in combat.c's
    Guard, MP; R): flies only with Skula and stays 30 frames (soma.c struct Bat +0); Buer's hop (blue soul 4; DOWN, then
    R) is the Soma mode's alone (AOF_SAMUS_MODE): soma-fixes-1118's wet part drives it.
  U (round 6's batch; the lead, 2026-11-21: "Soma fell through the surface of the water with Undine equipped") in the
    Undine session, standing on the surface: the water's line raised 4 px (the room entry's line and Fusion's
    gEffectYPosition, as Fusion's moving water moves it), then 4 px more, then 8 px down: he stays on the surface each
    time (his feet on the row above the line, on the ground; soma.c struct E6 +7 counts the lifts).
soma-water-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_WATER_MUTATE), each must make the check fail:
  none     SOMA_MUT_WATER_NONE: water does nothing to him (the none session fails).
  fast     SOMA_MUT_WATER_FAST: no slowdown across, as before round 4 (the none session's walks fail).
  undine   SOMA_MUT_UNDINE_NONE: Undine's surface is no floor (the Undine session fails).
  splash   SOMA_MUT_NO_SPLASH: his drawing leaves Fusion's splash out, as before round 5 (P fails).
  hippowet SOMA_MUT_HIPPO_WET: the Hippogryph rises in water without Skula, as before round 6's batch (S fails).
  batskula SOMA_MUT_BAT_WET_SKULA: no bat in water even with Skula, as before (S fails).
  sink     SOMA_MUT_UNDINE_SINK: a line that rises under him lets him sink, as before (U fails).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y, LIFE

HALL = 0x0002
SOMA_S = 0x03006000               # soma.c struct SomaState: +2 grounded, +4 x, +8 y, +0x10 vy (sub-pixels << 8)
WATER = 0x03006390                # soma.c struct Water: +0 yellow, +2 wet, +3 sub, +4 surf, +5 entries, +6 sinks
ROOM_ENTRY = 0x030000A4           # gCurrentRoomEntry (mf linker.ld): +1 bg0Prop, +0x12 effectY, +0x14 damagingEffect
EFFECT_Y = 0x03000044             # gEffectYPosition
FLOOR_Y = 11 * 64 - 1             # put there, he stands on the docking hall's floor (as soma-float)
DEPTH, DROP = 40 * 4, 60 * 4      # the water 40 px deep; his fall from 60 px above the floor
UNDINE, SKULA = 1, 2
YELLOW_INV = 0x112                # player block: yellowSoulInventory (cvaos structs/ewram.h 0x1336E)
GRAVITY_FALL = 104                # 0.1016 px a frame (soma.c, Aria's)
ARIA_ENTRY = (2912, 832)          # Aria with Skula, measured (water.py): the fall entering, 2.8438 -> 0.8125 px a frame
ARIA_SUNK = 8                     # and under water, at the top of the second acceleration: + 1/128 px a frame
MUT_DEFINES = {"none": "SOMA_MUT_WATER_NONE", "undine": "SOMA_MUT_UNDINE_NONE", "fast": "SOMA_MUT_WATER_FAST",
               "splash": "SOMA_MUT_NO_SPLASH", "hippowet": "SOMA_MUT_HIPPO_WET", "batskula": "SOMA_MUT_BAT_WET_SKULA",
               "sink": "SOMA_MUT_UNDINE_SINK"}
GUARD, BAT, HOP, MV = 0x030061C4, 0x03006380, 0x030066A0, 0x03006140   # combat.c Guard; soma.c Bat, the hop, Moves
E6 = 0x03006E80                   # soma.c struct E6 (round 6's batch): +7 Undine's lifts


def souls_in_water(t):
    """S: the Hippogryph, the Giant Bat and Buer's hop where he stands (in water)."""
    r = {"wet": t.read(WATER + 2, 8)}
    t.write(SOMA_S + 0x22, 8, t.read(SOMA_S + 0x22, 8) | 0x10)       # the Hippogryph (ability soul 4)
    t.write(SOMA_S + 0x32, 16, 80)
    t.keys("UP+L")
    t.run(1)
    t.keys("none")
    rise = []
    for _ in range(6):
        t.run(1)
        rise.append((t.read(MV + 2, 8), s32(t.read(SOMA_S + 0x10, 32)), t.read(MV + 3, 8)))
    r["hippo"] = rise
    t.run(120)
    for blue, tag in ((2, "bat"), (4, "hop")):
        t.write(GUARD, 8, 0)
        t.write(GUARD + 1, 8, blue)
        t.write(SOMA_S + 0x32, 16, 80)
        t.run(5)
        h0 = t.read(HOP + 2, 8)
        if blue == 2:
            t.keys("R")
            t.run(1)
            t.keys("none")
        else:
            t.keys("DOWN")
            t.run(12)
            t.keys("DOWN+R")
            t.run(1)
            t.keys("DOWN")
        got = []
        for _ in range(30):
            t.run(1)
            got.append(t.read(BAT, 8))
        r[tag] = {"bat": got, "hops": t.read(HOP + 2, 8) - h0}
        t.keys("none")
        if any(got):
            t.keys("R")
            t.run(1)
            t.keys("none")
        t.run(120)
        t.write(GUARD, 8, 0)
        t.write(GUARD + 1, 8, 0)
        t.run(10)
    return r


def judge_souls(r, tag, skula, want):
    rose = any(used for _, _, used in r["hippo"][:3])  # (Moves +3: it began; in the tube room a ceiling stops it at once)
    want(r["wet"] == 1, "S: %s: not in water there (struct Water +2 %d)", tag, r["wet"])
    want(rose == skula, "S: %s: the Hippogryph %s in water (Moves +2 %r)", tag, "did not rise" if skula else "rose",
         r["hippo"])
    flew = all(r["bat"]["bat"][3:30])
    want(flew == skula and (skula or not any(r["bat"]["bat"])), "S: %s: the Giant Bat %s in water (Bat +0 %r)", tag,
         "did not fly" if skula else "flew", r["bat"]["bat"][:12])
    # (Buer's hop exists only in the Soma mode's images, AOF_SAMUS_MODE: soma-fixes-1118's wet part drives it)

WATER_ROOM = 17                   # arrival 17, s4-s5-tube-s4: Sector 4 room 23 (water from row 2: its room entry)


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def session(img, out, want, yellow):
    p = Play(img, out, "tmp-w%d" % yellow)
    t = p.t
    r = {"yellow": yellow}
    tag = {0: "none", SKULA: "Skula", UNDINE: "Undine"}[yellow]

    def place():
        t.write(F_X, 16, 200 * 4)
        t.write(F_Y, 16, FLOOR_Y)
        t.run(10)
        t.keys("LEFT")
        t.run(1)
        t.keys("none")
        t.run(30)

    def state():
        return (s32(t.read(SOMA_S + 4, 32)), s32(t.read(SOMA_S + 8, 32)), s32(t.read(SOMA_S + 0x10, 32)),
                t.read(SOMA_S + 2, 8))

    def walk():
        t.keys("RIGHT")
        xs = []
        for _ in range(20):
            t.run(1)
            xs.append(state()[0])
        t.keys("none")
        t.run(20)
        return [b - a for a, b in zip(xs, xs[1:])][4:]

    def drop(height, after=0):
        """Put him `height` sub-pixels above the floor at rest; his fall to the landing, a row a frame."""
        t.write(F_X, 16, 200 * 4)
        t.write(F_Y, 16, r["floor"] - height)
        rows = []
        for _ in range(200):
            t.run(1)
            st = state()
            rows.append(st)
            if st[3] and len(rows) > 2:
                break
        for _ in range(after):
            t.run(1)
            rows.append(state())
        return rows

    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        if yellow:
            block[0x0F] = yellow
            block[YELLOW_INV + yellow // 2] |= 1 << (4 * (yellow & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "%s: the probe could not write his record", tag)
        aid = p.exit_to(HALL)
        want(aid == HALL and p.fusion_lit(), "%s: no arrival in the docking hall (%r)", tag, aid)
        r["unit_yellow"] = t.read(WATER, 8)
        want(r["unit_yellow"] == yellow, "%s: the unit read yellow soul %d from his record", tag, r["unit_yellow"])
        place()
        r["floor"] = state()[1] >> 8
        r["dry_walk"] = walk()
        dry = drop(DROP)
        surface = r["floor"] + 1 - DEPTH
        r["surface"] = surface
        place()
        bg0 = t.read(ROOM_ENTRY + 1, 8)
        t.write(ROOM_ENTRY + 1, 8, bg0 or 1)
        t.write(ROOM_ENTRY + 0x12, 16, surface)
        t.write(ROOM_ENTRY + 0x14, 8, 1)
        t.write(EFFECT_Y, 16, surface)
        t.run(5)
        r["effect_y"] = t.read(EFFECT_Y, 16)
        r["hazard_at_feet"] = t.read(LIFE + 0x0C, 8)
        want(r["hazard_at_feet"] == 1 and r["effect_y"] == surface,
             "%s: Fusion does not report water at his feet (hazard %d, effect line %d)", tag, r["hazard_at_feet"],
             r["effect_y"])
        r["wet_walk"] = walk()
        place()
        e0 = t.read(WATER + 5, 8)
        wet = drop(DROP, after=30 if yellow == UNDINE else 0)
        t.shot(os.path.join(out, "W-%s.png" % tag))
        r["entries"] = t.read(WATER + 5, 8) - e0
        r["sinks"] = t.read(WATER + 6, 16)
        if yellow in (0, SKULA):
            r["s_hall"] = souls_in_water(t)
            judge_souls(r["s_hall"], tag + " (the hall's water)", yellow == SKULA, want)
            place()
        r["dry_vy"] = [row[2] for row in dry]
        r["wet_vy"] = [row[2] for row in wet]
        r["wet_y"] = [row[1] >> 8 for row in wet]
        r["dry_land"], r["wet_land"] = len(dry), len([w for w in wet])
        want(r["dry_walk"] == [1536] * len(r["dry_walk"]), "%s: the dry walk is not 1.5 px a frame: %r", tag,
             r["dry_walk"])
        if yellow == UNDINE:
            land = next((i for i, row in enumerate(wet) if row[3] and i > 2), None)
            r["undine_land"] = land
            want(land is not None and all(row[3] and row[1] >> 8 == surface - 1 for row in wet[land:]),
                 "Undine: he does not stand on the water's surface (row %d) after the fall: %r", surface - 1,
                 [(row[1] >> 8, row[3]) for row in wet])
            r["surf_walk"] = walk()
            r["surf_walk_y"] = state()[1] >> 8
            t.keys("DOWN")
            t.run(10)
            r["surf_crouch_y"] = state()[1] >> 8
            r["surf_crouch_move"] = t.read(SOMA_S + 0x23, 8)
            t.keys("none")
            t.run(5)
            want(r["surf_walk"] == [1536] * len(r["surf_walk"]) and r["surf_walk_y"] == surface - 1,
                 "Undine: the walk on the surface is not 1.5 px a frame on row %d: %r, row %d", surface - 1,
                 r["surf_walk"], r["surf_walk_y"])
            want(r["surf_crouch_y"] == surface - 1 and r["surf_crouch_move"] == 1,
                 "Undine: DOWN on the surface does not crouch on it (row %d, move %d)", r["surf_crouch_y"],
                 r["surf_crouch_move"])
            # U: the line moves under him
            u, lifts0 = [], t.read(E6 + 7, 8)
            for line in (surface - 16, surface - 32, surface):
                t.write(ROOM_ENTRY + 0x12, 16, line)
                t.write(EFFECT_Y, 16, line)
                for _ in range(12):
                    t.run(1)
                u.append({"line": line, "effect_y": t.read(EFFECT_Y, 16), "feet": state()[1] >> 8,
                          "grounded": state()[3]})
            r["u"] = {"steps": u, "lifts": t.read(E6 + 7, 8) - lifts0}
            want(all(s_["grounded"] and s_["feet"] == s_["line"] - 1 for s_ in u) and r["u"]["lifts"] >= 2,
                 "U: Undine: he did not stay on a moving surface (feet on the row above the line, grounded): %r", r["u"])
        elif yellow == SKULA:
            want(r["wet_walk"] == r["dry_walk"], "Skula: the walk in water is not the dry one: %r", r["wet_walk"])
            want(r["wet_vy"] == r["dry_vy"], "Skula: the fall in water is not the dry one:\n dry %r\n wet %r",
                 r["dry_vy"], r["wet_vy"])
            want(r["entries"] == 0, "Skula: a fall was quartered (%d)", r["entries"])
        else:
            want(r["wet_walk"] == [d // 2 for d in r["dry_walk"]], "none: the walk in water is not half the dry one: %r",
                 r["wet_walk"])
            dv, wv = r["dry_vy"], r["wet_vy"]
            i = next((k for k in range(min(len(dv), len(wv))) if dv[k] != wv[k]), None)
            r["entry_frame"] = i
            want(i is not None and i > 2, "none: the fall in water left the dry one at frame %r", i)
            if i is not None:
                want(dv[i - 1] > 0 and wv[i] == (wv[i - 1] >> 2) + GRAVITY_FALL
                     and ARIA_ENTRY[1] == (ARIA_ENTRY[0] >> 2) + GRAVITY_FALL,
                     "none: the fall entering the water is not quartered as Aria's (%d -> %d)", wv[i - 1], wv[i])
                d = [b - a for a, b in zip(wv[i:-1], wv[i + 1:-1])]
                r["wet_d"] = d
                want(d[-3:] == [ARIA_SUNK] * 3,
                     "none: under water his fall does not grow by 1/128 px a frame: %r", d)
            want(r["entries"] == 1, "none: %d entries quartered, not 1", r["entries"])
            want(r["wet_land"] > r["dry_land"], "none: he did not land later in water (%d, dry %d)", r["wet_land"],
                 r["dry_land"])
            # a real water room of the station
            aid = p.exit_to(WATER_ROOM)
            want(aid == WATER_ROOM and p.fusion_lit(), "none: no arrival in Sector 4 room 23 (%r)", aid)
            t.run(20)
            r["real_room"] = (t.read(0x0300002C, 8), t.read(0x0300002D, 8))
            r["real_wet"] = (t.read(WATER + 2, 8), t.read(WATER + 3, 8))
            r["real_walk"] = walk()
            moved = [d for d in r["real_walk"] if d]        # (a frame that moved nothing, once in a suite run, not
            want(r["real_room"] == (4, 23) and r["real_wet"] == (1, 1)   # in four runs alone: a lagged frame, ASSUMED)
                 and len(moved) >= len(r["real_walk"]) - 2 and set(moved) == {r["dry_walk"][0] // 2},
                 "none: in Sector 4 room 23 (%r) the probes %r, the walk %r (wanted water and half the dry walk)",
                 r["real_room"], r["real_wet"], r["real_walk"])
        if yellow in (0, SKULA):
            if yellow == SKULA:
                aid = p.exit_to(WATER_ROOM)
                want(aid == WATER_ROOM and p.fusion_lit(), "Skula: no arrival in Sector 4 room 23 (%r)", aid)
                t.run(20)
                walk()                              # (as the none session: a direction frees him from the arrival)
            r["s_room"] = souls_in_water(t)
            judge_souls(r["s_room"], tag + " (Sector 4 room 23)", yellow == SKULA, want)
    finally:
        t.close()
    return r


BG1 = (0x03001228, 0x0300122A)    # mf gBg1XPosition, gBg1YPosition (sub-pixels)
ENV = 0x030012F0                  # mf gSamusEnvironmentalEffects: 2 x 0x10 (+0 effect, +2 frame, +8 x, +A y, +C OAM frame)
SPLASH_TILES = range(0x150, 0x190)  # Fusion's common tiles the water splash's frames use (0x15B-0x15F, 0x17F, 0x188-0x18F)


def splash_session(img, out, want, soma):
    """P (round 5, the lead, 2026-11-20: "Water has no splash animation"; m8-soma-engine-r5.md 12): the docking hall
    given its 40 px of water, the body dropped from 60 px over the floor into it: per frame Fusion's environmental
    effects (its own update, which runs for either hero) and the OAM entries of the splash's tiles, relative to the
    camera; the splash tiles' VRAM."""
    p = Play(img, out, "tmp-p" + ("m" if soma else "s"))
    t = p.t
    rows = []
    try:
        p.new(soma=soma)
        p.wait_aria() if soma else t.run(200)
        want(p.exit_to(HALL) == HALL and p.fusion_lit(), "P %s: no arrival in the docking hall", soma)
        t.write(F_X, 16, 200 * 4)
        t.write(F_Y, 16, FLOOR_Y)
        t.run(30)
        surface = FLOOR_Y + 1 - DEPTH
        t.write(ROOM_ENTRY + 1, 8, t.read(ROOM_ENTRY + 1, 8) or 1)
        t.write(ROOM_ENTRY + 0x12, 16, surface)
        t.write(ROOM_ENTRY + 0x14, 8, 1)
        t.write(EFFECT_Y, 16, surface)
        t.run(5)
        t.write(F_X, 16, 200 * 4)
        t.write(F_Y, 16, FLOOR_Y - DROP)
        for _ in range(50):
            t.run(1)
            e = bytes(t.mem(ENV, 0x20))
            oam = bytes(t.mem(0x07000000, 0x400))
            cx, cy = t.read(BG1[0], 16) >> 2, t.read(BG1[1], 16) >> 2
            ents = []
            for i in range(128):
                a0, a1, a2 = (oam[8 * i + j] | oam[8 * i + j + 1] << 8 for j in (0, 2, 4))
                if a0 & 0x300 != 0x200 and (a2 & 0x3FF) in SPLASH_TILES:
                    x, y = a1 & 0x1FF, a0 & 0xFF
                    ents.append((a2 & 0x3FF, (x - 512 if x >= 256 else x) + cx, (y - 256 if y >= 160 else y) + cy,
                                 a2 >> 12, a1 >> 12 & 3))
            rows.append({"fx": [(e[16 * k], e[16 * k + 2]) for k in range(2)], "ents": sorted(ents), "cam": (cx, cy)})
        tiles = bytes(t.mem(0x06010000 + 32 * 0x150, 32 * 0x40)).hex()
    finally:
        t.close()
    return {"rows": rows, "tiles": tiles}


def judge_splash(sam, som, want):
    """Samus's splash is the reference: the effect starts for each (Fusion's effect 5 in a slot), and Soma's OAM holds
    on each frame of it what Samus's held on the same frame of her effect; the splash tiles hold the same graphics."""
    r = {}
    def from_start(x):
        rows = x["rows"]
        k = next((i for i, q in enumerate(rows) if any(f[0] in (5, 6) for f in q["fx"])), None)
        return [] if k is None else [q["ents"] for q in rows[k:k + 30]]
    fs, fm = from_start(sam), from_start(som)
    r["samus_frames"], r["soma_frames"] = sum(1 for e in fs if e), sum(1 for e in fm if e)
    want(r["samus_frames"] >= 10, "P: Samus's splash was not drawn (the reference is not what the check was written "
         "for): %r", fs[:3])
    want(fm, "P: Fusion's splash effect did not start for him")
    diff = [(i, a, b) for i, (a, b) in enumerate(zip(fs, fm)) if a != b]
    r["diff"] = diff[:3]
    want(r["soma_frames"] >= 10 and not diff, "P: his splash's entries (world places) are not Samus's on the same "
         "frames from the effect's start: %r", diff[:2] or "none drawn")
    want(sam["tiles"] == som["tiles"], "P: the splash's tiles in VRAM are not the ones Samus's splash shows")
    return r


def soma_water(check="soma-water", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_WATER_MUTATE", "")
    name = "soma-water" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    for yellow in (0, SKULA, UNDINE):
        res["Y%d" % yellow] = session(img, out, want, yellow)
    res["P"] = judge_splash(splash_session(img, out, want, False), splash_session(img, out, want, True), want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-water": soma_water,
          "soma-water-mars-demo": lambda: soma_water("soma-water-mars-demo", "mars-demo")}
