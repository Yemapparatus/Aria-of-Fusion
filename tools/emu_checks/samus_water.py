"""Samus in Aria's water (the lead's rule of 2026-11-12: "No water collision or gravity suit interactions - Samus
should float like Soma without gravity suit, with it she should sink like Soma does with Skula"; src/samus/samus.c
float_before / float_after; docs/design/m5-samus-water.md).

samus-water-mars-demo   The demo image of `make demo-mars`. Four tracer sessions, each under a minute, all in the
pool of 00-05 (the demo's route; its water is 48 px deep) entered by Aria's room request.
  N  New as SOMA (Aria's own hero, the yardstick, measured first in this run): he walks off the platform into the
     pool and comes to rest floating; his sink below that rest is recorded beside hers.
  K  The same with Skula equipped before he goes in (yellow soul 1; the slot holds the soul + 1): he rests on the
     pool's floor.
  S  New as SAMUS, her Gravity Suit taken off (gEquipment.suitMiscStatus bit 5): she walks off the same platform,
     rests, walks along her rest, jumps, and falls back in from the jump.
  G  The same with the Gravity Suit kept.
Judged, against Aria's own hero in the same pool in the same run: without the suit her feet rest within 6 px of where
floating Soma's do (both bodies are about the same height, so the same place in the water) and well clear of the floor;
with the suit they rest within 2 px of where Soma with Skula rests (the floor); landing on the water sinks her 3 to
14 px below that rest and she returns to it (Soma's own sink is recorded beside hers); from the rest she walks at her
walking speed with her feet on the water for at least 20 frames and jumps at least 40 px above it; and she is never
below the pool's floor (where the morph ball rode 14 px into it before the line was clamped).
Splash (m5 42, the lead's "Yes", 2026-11-15): Aria's own splash object (cvaos sub_08032FC8) must appear when
Soma walks in (the yardstick), when she falls in, and when she jumps out; the unit counts both kinds.
Mutation SAMUS_WATER_MUTATE=nosplash (SM_MUT_NO_SPLASH): no splash for her; the splash judgments fail.
Fusion's underwater physics (m5 47, the lead's "Fusion's underwater physics", 2026-11-15; m5-samus-water.md 5):
Fusion's own routine sets her physics from the unit's answer to its water question. Judged against the land set
Fusion wrote in 00-04 in the same run: on land not slowed; resting in the pool without the suit slowed, with exactly
Fusion's underwater set of those land figures; walking on the water slowed and at the underwater cap; with the
Gravity Suit never slowed in the pool and faster on its floor; no Fusion water effect (its splash and breathing
bubbles, ids 5, 6, 14) in her effect slots. Mutation noslow (SM_MUT_NO_UNDERWATER, the question answered "nothing"
as before). The effects judgment was shown to fail on a build whose effects code got the water answer too (the first
design gated the routine itself: Fusion's splash, effect 5, in both sessions; m5-samus-water.md 5).
Mutation (SAMUS_WATER_MUTATE=none: the unit's test switch 0x0203F7C0 bit 0 set from the start, so water is air to her
as it was before this piece): she rests on the floor without the suit and never sinks or returns: S fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

SB = 0x02035800
SD = SB + 0x1244                  # her gSamusData in the swap buffer: +0x16 x, +0x18 y, +0x1C yVelocity, +0x20 status
EQ = SB + 0x1310                  # her gEquipment: +0x0C suitMiscStatus (bit 5 Gravity Suit)
WAT = 0x0203F7C0                  # samus.c: +0 test switch, +2 depth, +4 sink (1/256 px), +0xC frames, +0x10 sinks
PHYS = SB + 0x1330                # her gSamusPhysics: u8 slowed, then s16 yAcceleration, yVelocityCap,
                                  # midAirXAcceleration, midAirXVelocityCap, midAirMorphedXVelocityCap, xAcceleration,
                                  # xVelocityCap (mf structs/samus.h)
PHYS_NAMES = ("yAcceleration", "yVelocityCap", "midAirXAcceleration", "midAirXVelocityCap",
              "midAirMorphedXVelocityCap", "xAcceleration", "xVelocityCap")
# Fusion's own underwater set, as SamusUpdatePhysics computes it from its land constants (mf samus.c, read):
# two thirds of the gravity, three eighths of the fall cap, half of each horizontal figure.
PHYS_RATIO = (2 / 3, 0.375, 0.5, 0.5, 0.5, 0.5, 0.5)
ENV = (SB + 0x12F0, SB + 0x1300)  # gSamusEnvironmentalEffects[0], [1]: +0 effect
ENV_WATER = (5, 6, 14)            # mf ENV_EFFECT_JUMPING_IN_OR_OUT_OF_WATER, _WALKING_IN_OR_OUT_OF_WATER, _BREATHING_BUBBLES
UW = 0x0203F690                   # samus.c (m5 47): +0 questions answered water, +4 updates run slowed
A_ENT = 0x020004E4                # Aria's player entity: +0x40 x, +0x44 y, +0x48 vx, +0x4C vy (16.16 px)
A_CAM = (0x0200A09A, 0x0200A09E)
YELLOW = 0x0201326B               # Aria's equipped yellow soul (the slot holds the soul + 1; Skula is soul 1)
ROOM, PLATFORM_X = (0, 5), 215


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def to_pool(p, t, samus):
    aria_room_request(t, ROOM[0], ROOM[1], PLATFORM_X, 300)
    p.run(30)
    for _ in range(300):
        p.run(2)
        if t.read(0x02000064, 8) == 1 and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
            break
    p.run(40)


SPLASH_UPD = 0x08032FC8                 # cvaos sub_08032FC8: Aria's splash object (vanilla)
SPLASHES = 0x0203F7E9                   # the unit's splash counters: +0 going in, +1 coming out (m5 42)


def splash_slots(t):
    """The slots of Aria's effect pool (0x49-0xCF) holding a splash object."""
    want = C.layout.load().to_combined("aria", SPLASH_UPD)
    m = t.mem(0x020004E4 + 0x49 * 0x84, 0x84 * (0xD0 - 0x49))
    return {0x49 + i for i in range(0xD0 - 0x49)
            if int.from_bytes(m[i * 0x84:i * 0x84 + 4], "little") & ~1 == want}


def clear_enemies(t):
    """00-05's pool has mermen: they knock either hero about and the frames stop being about water. The check empties
    the room's entity slots (its own poke, not the image's doing) before each phase; they come back on their own."""
    for e in range(0x1B, 0x49):
        if t.read(0x020004E4 + e * 0x84, 32):
            t.write(0x020004E4 + e * 0x84, 32, 0)


def rest_of(ys, tail=20):
    """The y she settled at: the last run of frames that do not move."""
    last = ys[-1]
    n = 0
    for v in reversed(ys):
        if abs(v - last) > 0.01:
            break
        n += 1
    return (last, n) if n >= tail else (None, n)


def session_n(img, out, P, skula):
    """Aria's own Soma in the pool: floating, or with Skula on its floor (the soul equipped before he goes in)."""
    t = T.Tracer(img, os.path.join(out, "tmp-n" + ("k" if skula else "")), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "N: New as SOMA")
        p.run(90)

        def y():
            return s32(t.read(A_ENT + 0x44, 32)) / 65536.0 + t.read(A_CAM[1], 16)

        def walk_in(frames=150):
            ys = []
            clear_enemies(t)
            seen, new = splash_slots(t), 0
            t.keys("LEFT")
            for k in range(frames):
                t.run(1)
                ys.append(y())
                now = splash_slots(t)
                new += len(now - seen)
                seen = now
                if k == 45:
                    t.keys("none")
            t.keys("none")
            res["splashes"] = new
            return ys
        if skula:
            t.write(YELLOW, 8, 2)                               # Skula (yellow soul 1; the slot holds soul + 1)
            t.run(4)
        to_pool(p, t, False)
        ys = walk_in()
        res.update({"rest": rest_of(ys)[0], "deepest": max(ys), "soul": t.read(YELLOW, 8),
                    "ys": [round(v, 2) for v in ys[-40:]]})
        t.shot(os.path.join(out, ("N-skula" if skula else "N-float") + ".png"))
    finally:
        t.close()
    return res


def physics(t):
    """Her gSamusPhysics as Fusion's SamusUpdatePhysics last set it."""
    m = t.mem(PHYS, 16)
    return {"slowed": m[0], **{n: int.from_bytes(m[2 + 2 * i:4 + 2 * i], "little", signed=True)
                              for i, n in enumerate(PHYS_NAMES)}}


def session_s(img, out, P, suit, mut):
    """Samus in the same pool, with or without her Gravity Suit."""
    tag = "G" if suit else "S"
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, tag + ": New as SAMUS")
        W.ride_in(p, P, tag + ": New")
        W.step_off_and_board(p, 0, P, tag + ": board")
        W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
        if mut:
            t.write(WAT, 8, 1)
        eq = t.read(EQ + 0x0C, 8)
        if not suit:
            t.write(EQ + 0x0C, 8, eq & ~0x20)
        res["suit_bits"] = [eq, t.read(EQ + 0x0C, 8)]
        t.run(4)
        res["land physics"] = physics(t)                 # 00-04, on its floor: Fusion's land set (m5 47)
        to_pool(p, t, True)

        def row():
            return {"x": t.read(SD + 0x16, 16) / 4.0 - 64, "y": t.read(SD + 0x18, 16) / 4.0,
                    "vy": s16(t.read(SD + 0x1C, 16)) / 32.0, "st": t.read(SD + 0x20, 8),
                    "vx": s16(t.read(SD + 0x1A, 16)), "slowed": t.read(PHYS, 8),
                    "env": [t.read(a, 8) for a in ENV]}

        splashes = {"objects": 0}

        def play(seq):
            rows = []
            clear_enemies(t)
            seen = splash_slots(t)
            for keys, n in seq:
                t.keys(keys)
                for _ in range(n):
                    t.run(1)
                    rows.append(row())
                    now = splash_slots(t)
                    splashes["objects"] += len(now - seen)
                    seen = now
            t.keys("none")
            return rows
        fall = play((("LEFT", 45), ("none", 85)))
        res["splash going in"] = {"objects": splashes["objects"], "counted": t.read(SPLASHES, 8)}
        splashes["objects"] = 0
        ys = [r["y"] for r in fall]
        rest, held = rest_of(ys)
        res["fall"] = {"rest": rest, "held": held, "deepest": max(ys),
                       "sink": round(max(ys) - rest, 2) if rest is not None else None,
                       "frames_on_water": t.read(WAT + 0xC, 32), "sinks": t.read(WAT + 0x10, 32)}
        res["water physics"] = physics(t)                # at her rest in the pool (m5 47)
        t.shot(os.path.join(out, tag + "-rest.png"))
        # The jump first, where she fell in (x about 153): from about x 190 the one-way platform of 00-05 is overhead
        # and her jump stops under it (recorded in m5-samus-water.md as found, not repaired).
        o0 = t.read(SPLASHES + 1, 8)
        jump = play((("A", 30), ("none", 70)))
        res["splash coming out"] = {"objects": splashes["objects"], "counted": t.read(SPLASHES + 1, 8) - o0}
        jys = [r["y"] for r in jump]
        res["jump"] = {"highest": min(jys), "back": rest_of(jys)[0], "deepest": max(jys),
                       "sinks": t.read(WAT + 0x10, 32), "x": round(jump[0]["x"], 2)}
        t.shot(os.path.join(out, tag + "-jump.png"))
        play((("none", 30),))                     # let the landing's bob die away first (it slows her walk)
        walk = play((("RIGHT", 40), ("none", 20)))
        res["walk"] = {"x": [round(walk[0]["x"], 2), round(walk[-1]["x"], 2)],
                       "grounded_frames": sum(1 for r in walk if r["st"] == 0),
                       "rest": rest_of([r["y"] for r in walk])[0]}
        res["walk"].update({"fastest": max(abs(r["vx"]) for r in walk),
                            "slowed_frames": sum(1 for r in walk if r["slowed"] == 1)})
        res["deepest_all"] = max(max(ys), max(r["y"] for r in walk), max(jys))
        every = fall + jump + walk
        res["pool frames slowed"] = [sum(1 for r in every if r["slowed"] == 1), len(every)]
        res["fusion water effects"] = sorted({e for r in every for e in r["env"] if e in ENV_WATER})
        res["unit"] = {"water answers": t.read(UW, 32), "updates slowed": t.read(UW + 4, 32)}
    finally:
        t.close()
    return res


def samus_water(check="samus-water-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_WATER_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "nosplash":
        opts["defines"] = {"SM_MUT_NO_SPLASH": 1}
    elif mut == "noslow":
        opts["defines"] = {"SM_MUT_NO_UNDERWATER": 1}
    img, _ = C.build_variant("water-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session_n(img, out, P, False)
    k = session_n(img, out, P, True)
    s = session_s(img, out, P, False, mut == "none")
    g = session_s(img, out, P, True, mut == "none")
    res.update({"N": n, "K": k, "S": s, "G": g})
    nf, nk = n.get("rest"), k.get("rest")
    sf, gf = (s.get("fall") or {}), (g.get("fall") or {})
    want(nf is not None and nk is not None and nk > nf + 15, "N: Aria's own Soma rests at %r floating and %r with "
         "Skula (the floor, more than 15 px lower, is the yardstick)", nf, nk)
    want(sf.get("rest") is not None and nf is not None and abs(sf["rest"] - nf) <= 6, "S: without the Gravity Suit "
         "her feet rest at %r, floating Soma's at %r (within 6 px wanted)", sf.get("rest"), nf)
    want(sf.get("rest") is not None and nk is not None and nk - sf["rest"] > 15, "S: her rest %r is not clear of the "
         "pool's floor (Soma with Skula rests at %r)", sf.get("rest"), nk)
    want(gf.get("rest") is not None and nk is not None and abs(gf["rest"] - nk) <= 2, "G: with the Gravity Suit her "
         "feet rest at %r, Soma with Skula at %r (the floor, within 2 px wanted)", gf.get("rest"), nk)
    want(sf.get("sink") is not None and 3 <= sf["sink"] <= 14 and sf.get("sinks", 0) >= 1, "S: landing on the water "
         "sank her %r px (3 to 14 wanted; Soma's own sink is %r) and the unit counted %r sinks", sf.get("sink"),
         round(n.get("deepest", 0) - (nf or 0), 2), sf.get("sinks"))
    sw = s.get("walk") or {}
    want(sw.get("grounded_frames", 0) >= 20 and sw.get("x") and sw["x"][1] - sw["x"][0] > 20, "S: she walked %r with "
         "her feet on the water for %r frames (at least 20 frames and 20 px wanted)", sw.get("x"),
         sw.get("grounded_frames"))
    sj = s.get("jump") or {}
    want(sj.get("highest") is not None and sf.get("rest") is not None and sf["rest"] - sj["highest"] >= 40,
         "S: her jump from the water reached %r, her rest %r (at least 40 px wanted)", sj.get("highest"),
         sf.get("rest"))
    want(sj.get("back") is not None and sf.get("rest") is not None and abs(sj["back"] - sf["rest"]) <= 2,
         "S: after the jump she settled at %r, not back on the water at %r", sj.get("back"), sf.get("rest"))
    want(s.get("deepest_all") is not None and nk is not None and s["deepest_all"] <= nk + 1, "S: she reached %r, "
         "below the pool's floor at %r", s.get("deepest_all"), nk)
    # m5 42: Aria's own splash, going in (Soma the yardstick) and, for her, coming out of a jump
    want((n.get("splashes") or 0) >= 1, "N: Aria's own Soma made no splash walking into the pool, so the room proves "
         "nothing about hers (%r)", n.get("splashes"))
    si, so = s.get("splash going in") or {}, s.get("splash coming out") or {}
    want(si.get("objects", 0) >= 1 and si.get("counted", 0) >= 1,
         "S: falling into the pool made %r splash objects (the unit counted %r), Aria's own Soma %r",
         si.get("objects"), si.get("counted"), n.get("splashes"))
    want(so.get("objects", 0) >= 1 and so.get("counted", 0) >= 1,
         "S: jumping out of the pool made %r splash objects (the unit counted %r)", so.get("objects"),
         so.get("counted"))
    # m5 47 (the lead, 2026-11-15: "Fusion's underwater physics"): Fusion's own physics slow her in Aria's water,
    # judged against the land set Fusion's own routine wrote in 00-04 in this run, not against figures of ours.
    lp, wp = s.get("land physics") or {}, s.get("water physics") or {}
    want(lp.get("slowed") == 0, "S: on 00-04's floor Fusion's physics ran slowed (%r): land is not water", lp)
    want(wp.get("slowed") == 1, "S: resting in the pool without the Gravity Suit Fusion's physics did not run slowed "
         "(%r)", wp.get("slowed"))
    off = [n for n, r in zip(PHYS_NAMES, PHYS_RATIO)
           if lp.get(n) is None or wp.get(n) is None or abs(wp[n] - int(lp[n] * r)) > 1]
    want(not off, "S: in the water her %s are not Fusion's underwater set of her land figures (land %r, water %r)",
         off, lp, wp)
    want(sw.get("slowed_frames", 0) >= 20, "S: walking on the water Fusion's physics ran slowed on %r frames (at least "
         "20 wanted)", sw.get("slowed_frames"))
    want(sw.get("fastest") is not None and wp.get("xVelocityCap") is not None and lp.get("xVelocityCap") is not None
         and wp["xVelocityCap"] - 1 <= sw["fastest"] <= wp["xVelocityCap"] < lp["xVelocityCap"],
         "S: on the water her fastest was %r, Fusion's underwater cap %r, its land cap %r (the underwater cap wanted)",
         sw.get("fastest"), wp.get("xVelocityCap"), lp.get("xVelocityCap"))
    gp, gw = g.get("pool frames slowed") or [None, 0], g.get("walk") or {}
    want(gp[0] == 0 and gp[1] > 100, "G: with the Gravity Suit Fusion's physics ran slowed on %r of %r frames in the "
         "pool (none wanted: Fusion's own rule)", gp[0], gp[1])
    want(gw.get("fastest") is not None and sw.get("fastest") is not None and gw["fastest"] > sw["fastest"],
         "G: with the suit her fastest on the pool's floor was %r, without it on the water %r (faster wanted)",
         gw.get("fastest"), sw.get("fastest"))
    for tag, r in (("S", s), ("G", g)):
        want(r.get("fusion water effects") == [], "%s: Fusion's own water effects %r appeared in her effect slots "
             "(drawn from tiles that are Aria's in the castle; Aria's splash is hers)", tag, r.get("fusion water effects"))
    want((s.get("unit") or {}).get("water answers", 0) > 0, "S: the unit never answered Fusion's question with water "
         "(%r)", s.get("unit"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-water-mars-demo": samus_water}
