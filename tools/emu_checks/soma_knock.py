"""Soma hit on the station reacts as Aria makes him react (docs/design/m5-station.md; the lead's rule of 2026-11-12:
"If a castle hit doesn't move him, the equivalent station hit shouldn't either").

soma-knock           vanilla base. Two tracer sessions, each under a minute.
  A  Aria itself (a check image cold-booted into the castle corridor 00-00, Soma native, no hero units), the yardstick
     measured in this run: Soma walks RIGHT with A pressed 18 frames in every 24 until a zombie or bat hits him in
     mid-air (00-03 on this route), then RIGHT alone until one hits him on the ground. Per frame: his entity's
     position and velocity (16.16 px) and the animation (index in Aria's list, read from the Aria half).
  S  The station (the soma-life image: front end, hero units, hero-probe): New as SOMA, the hand-over to the save
     room, the walk into Sector 1 room 21; its large sprite is put beside him for one hit at a time and kept away
     otherwise (as soma-life). Before each hit he is put at a set place (Samus's x written: soma.c follows it) with a
     set facing and his HP refilled. B: standing jump, the sprite behind him in mid-air. F: standing jump, the sprite
     in front of him in mid-air. G: walking LEFT, the sprite in front. No key during any reaction (as in A).
  Compared with A:
    G  after the hit frame he moves by the walking speed running out (A's per-frame x steps); no push.
    F  the hit frame keeps the jump's animation; then Aria's air animation (17 in A) for every air frame; the
       sideways speed, frame by frame in the air, is A's (1.5 px/frame away from the enemy, 1/128 px less a frame),
       away from the enemy; the vertical speed of every air frame both have is A's (since 2026-11-12 the station
       falls as Aria does: m3-heroes.md section 5); from the landing frame the sideways speed
       falls by A's step to rest; the landing animations and their lengths are A's (19, then 10), then he stands.
       He keeps his facing.
    B  animation 16 in the air, pushed forwards (away from the enemy), the landing as F; facing kept. A's hit from
       behind is not reproducible on a short route: compared with the recorded measurement (m5-station.md: 16, then
       19 for 28 and 10 for 6), not with this run.
Mutation (SOMA_KNOCK_MUTATE=air-flinch, the build define SOMA_MUT_AIR_FLINCH, never in a shipping build): the old
reaction, the ground flinch everywhere with the speed set to 0 at once: G, F and B fail.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).

soma-water-hurt      Lane PB, batch 14 (m15-playtest-station.md 10.5; the lead, 2026-11-26: "When Soma is hit in water in
  the station, he falls really slowly and doesn't regain movement until he hits the ground. Match his 'taking damage in
  the water on the station' to Samus behavior instead"). The soma-knock S session's start (room 21, its sprite); his
  yellow soul none. Hit F (a standing jump, the sprite in front) twice: dry, then with the room given water 100 px over
  his feet (the room entry's effect and line poked, as soma-water). After each hit no key until his knockback ends,
  then RIGHT 10 frames. Dry (Aria's, unchanged): the knockback lasts to the landing and its 28 + 6 frames. Wet (Samus's
  hurt pose, mf SamusGettingHurtGfx: 12 frames, then the first frame falling): his probe in the water at the hit; the
  knockback ends 12 to 20 frames after the hit, in the air, falling; RIGHT then moves him at least 2 px while he is
  still in the air. Mutation wetknock (SOMA_MUT_WET_KNOCK_ARIA: Aria's knockback in water too): the wet hit fails.
"""
import json
import os

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .soma_life import (ENEMY, F_X, F_Y, INVINC, SAMUS, ROOM21, SAVE_ROOM, TO_ROOM21, ARIA_ANIMS, Play)

import layout  # noqa: E402

MUT_DEFINES = {"air-flinch": "SOMA_MUT_AIR_FLINCH"}
SOMA = 0x03006000                 # src/soma/soma.c struct SomaState
S_GROUNDED, S_KNOCK, S_X, S_VX, S_VY, S_HURTS, S_KK = 2, 3, 4, 0x0C, 0x10, 0x19, 0x3E
ANIM = 0x03006070                 # src/soma/soma_gfx.c struct Anim: +0 animation
DIR = SAMUS + 0x12                # gSamusData.direction
KEY_RIGHT, KEY_LEFT = 0x10, 0x20
PX = 1024.0                       # soma.c units per pixel
A_ENT, A_HP, A_CAM = 0x020004E4, 0x0201327A, (0x0200A09A, 0x0200A09E)
AN_KNOCK_FWD, AN_KNOCK_BACK, AN_LAND, AN_RISE_UP, AN_STAND = 16, 17, 19, 10, 0
RECORDED_FWD = [[16, None], [19, 28], [10, 6]]      # m5-station.md: Aria's hit from behind (00-05), 2026-11-12


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def runs(seq):
    out = []
    for a in seq:
        if out and out[-1][0] == a:
            out[-1][1] += 1
        else:
            out.append([a, 1])
    return out


def session_a(out, res, want):
    img, _ = C.build_variant("soma-knock-aria", units="all", cold_boot_arrival="aria:castle-corridor-00-00")
    t = F.tracer(img, out, "tmp-a")
    delta = layout.load().aria_delta
    a = {}
    try:
        t.until(3000, F.A_GS, 8, "==", 4)
        t.run(60)
        lst = bytes(t.mem(ARIA_ANIMS + delta, 4 * 128))
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]

        def row():
            e = bytes(t.mem(A_ENT + 0x40, 0x10))
            v = [s32(int.from_bytes(e[i:i + 4], "little")) / 65536.0 for i in range(0, 16, 4)]
            p = t.read(A_ENT + 0x68, 32)
            return {"hp": t.read(A_HP, 16), "x": v[0] + t.read(A_CAM[0], 16), "y": v[1] + t.read(A_CAM[1], 16),
                    "vx": v[2], "vy": v[3], "anim": ptrs.index(p) if p in ptrs else None}

        def hit(keys_at, want_ground, maxf):
            rows = [row()]
            for k in range(maxf):
                t.keys(keys_at(k))
                t.run(1)
                rows.append(row())
                r0, r1 = rows[-3:-1] if len(rows) >= 3 else (None, None)
                if r1 and rows[-1]["hp"] < r1["hp"] and rows[-1]["hp"] <= 0x7FFF:
                    ground = abs(r0["vy"]) < 1e-6 and abs(r1["vy"]) < 1e-6 and r0["y"] == r1["y"]
                    if ground == want_ground:
                        t.keys("none")
                        track = rows[-2:]
                        for _ in range(72):
                            t.run(1)
                            track.append(row())
                        t.write(A_HP, 16, 320)
                        return track
                    t.write(A_HP, 16, 320)
            return None

        air = hit(lambda k: "RIGHT+A" if k % 24 < 18 else "RIGHT", False, 2400)
        a["air"] = air
        want(air is not None, "A: Aria never hit him in mid-air on the route")
        t.run(60)
        ground = hit(lambda k: "RIGHT", True, 1800)
        a["ground"] = ground
        want(ground is not None, "A: Aria never hit him on the ground on the route")
    finally:
        t.close()
    res["A"] = a
    return a


def session_s(img, out, res, want):
    p = Play(img, out, "tmp-s")
    t = p.t
    s = {}
    SOMA_HP = SOMA + 0x30

    def park():
        t.write(ENEMY + 4, 16, (t.read(F_X, 16) + 400) & 0xFFFF)

    def row():
        m = bytes(t.mem(SOMA, 0x40))
        return {"x": s32(int.from_bytes(m[S_X:S_X + 4], "little")) / PX,
                "vx": s32(int.from_bytes(m[S_VX:S_VX + 4], "little")) / PX,
                "vy": s32(int.from_bytes(m[S_VY:S_VY + 4], "little")) / PX,
                "grounded": m[S_GROUNDED], "knock": m[S_KNOCK], "kk": m[S_KK], "hurts": m[S_HURTS],
                "anim": t.read(ANIM, 8), "dir": t.read(DIR, 16), "fy": t.read(F_Y, 16)}

    def settle():
        for _ in range(200):
            park()
            t.run(1)
            if t.read(INVINC, 8) == 0 and t.read(SOMA + S_KNOCK, 8) == 0:
                break
        for _ in range(10):
            park()
            t.run(1)

    def hit(tag, x0, face, keys_before, side, jump):
        """He is put at x0 (Fusion units, 4 per px; soma.c takes his place from Samus's when it changes) facing
        `face`, his HP refilled; keys_before [(keys, frames)] with the sprite kept away; then (jump: A held, 1 frame
        rising) the sprite is put `side` units beside him until it hits; then 75 frames with no key."""
        settle()
        t.write(SOMA_HP, 16, 300)
        t.write(F_X, 16, x0)
        t.write(DIR, 16, face)
        for _ in range(4):
            park()
            t.run(1)
        for k, n in keys_before:
            t.keys(k)
            for _ in range(n):
                park()
                t.run(1)
        rows = [row()]
        h0 = rows[0]["hurts"]
        if jump:
            t.keys("A")
            for _ in range(1):
                park()
                t.run(1)
                rows.append(row())
        for _ in range(30):
            t.write(ENEMY + 4, 16, (t.read(F_X, 16) + side) & 0xFFFF)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16) + 1)
            t.run(1)
            rows.append(row())
            if rows[-1]["hurts"] != h0:
                break
        at = len(rows) - 1
        t.keys("none")
        for f in range(75):
            park()
            t.run(1)
            rows.append(row())
            if f in (8, 30, 40):
                t.shot(os.path.join(out, "S-%s-%02d.png" % (tag, f + 1)))
        s[tag] = {"rows": rows[max(0, at - 3):], "hit_index": min(3, at), "dir_before": face,
                  "dir_after": sorted(set(r["dir"] for r in rows[at:]))}
        want(rows[at]["hurts"] != h0, "S %s: the sprite never hit him", tag)
        return rows[at - 1:]

    try:
        p.new()
        p.wait_aria()
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 20) is not None, "S: the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "S: no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA, 8) == 1, "S: not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        # Room 21 is narrow where he stands: the closed hatch stops him at x 931, and the soma-life walk ends at 760
        # because the floor ends near 745 (MARS). Aria's knockback from the height of the measured hits is 38 to 43 px
        # with its landing, more than the 42 px between; so he is hit 1 frame into a standing jump (lower, so a
        # shorter flight with the same speeds), both air hits start at 770 and push him right (2026-11-12: with
        # Aria's fall the flight is longer, 26 frames from 2 frames up, and reached the hatch).
        # B: facing right, a standing jump, the sprite 8 px behind (left of) him: pushed forwards (right)
        hit("B", 770, KEY_RIGHT, [], -32, True)
        # F: facing left, a standing jump, the sprite 8 px in front of (left of) him: pushed backwards (right)
        hit("F", 770, KEY_LEFT, [], -32, True)
        # G: walking left, the sprite 8 px ahead
        trk = hit("G", 925, KEY_LEFT, [("LEFT", 12)], -32, False)
        s["G_dx"] = [round(trk[i + 1]["x"] - trk[i]["x"], 4) for i in range(1, min(7, len(trk) - 1))]
    finally:
        t.close()
    res["S"] = s
    return s


def knock_shape(trk, vx_key="vx", anim_key="anim", ground=None):
    """From a track whose element 0 is the frame before the hit and element 1 the hit frame: the animation runs from
    the hit frame on, the air frames' sideways speeds, their vertical speeds, and the speeds from the landing on."""
    an = runs([r[anim_key] for r in trk[1:]])
    knock_anim = an[1][0] if len(an) > 1 else None
    air, land = [], []
    for r in trk[2:]:
        if r[anim_key] == knock_anim:
            air.append(r)
        elif r[anim_key] == AN_LAND or land:
            land.append(r)
    return {"runs": an, "knock_anim": knock_anim, "air_vx": [r[vx_key] for r in air],
            "air_vy": [r["vy"] for r in air], "land_vx": [r[vx_key] for r in land if r[anim_key] in (AN_LAND, 10)]}


def soma_knock(check="soma-knock"):
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_KNOCK_MUTATE", "")
    name = "soma-knock" + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    a = session_a(out, res, want)
    s = session_s(img, out, res, want)
    eps = 1.0 / 512

    def close(p_, q, e=eps):
        return len(p_) == len(q) and all(abs(x - y) <= e for x, y in zip(p_, q))

    # G: the ground
    if a.get("ground") and "G_dx" in s:
        g = a["ground"]
        adx = [round(g[i + 1]["x"] - g[i]["x"], 4) for i in range(1, 7)]
        sdx = [-v for v in s["G_dx"]]              # he walks RIGHT in A, LEFT on the station
        res["G"] = {"aria_dx": adx, "station_dx_forwards": sdx}
        want(adx[0] > 1.4 and close(adx[:len(sdx)], sdx), "G: after a hit on the ground Aria moves him %r px a frame "
             "forwards, the station %r", adx, sdx)
    # F: in mid-air, the enemy in front
    if a.get("air") and "F" in s:
        ar = knock_shape(a["air"])
        st = knock_shape(s["F"]["rows"][s["F"]["hit_index"] - 1:])
        res["F"] = {"aria": ar, "station": st}
        n = min(len(ar["air_vx"]), len(st["air_vx"]))
        want(n >= 8, "F: %d air frames to compare (Aria %d, station %d)", n, len(ar["air_vx"]), len(st["air_vx"]))
        want(st["knock_anim"] == ar["knock_anim"] == AN_KNOCK_BACK, "F: the air animation is %r on the station, %r in "
             "Aria", st["knock_anim"], ar["knock_anim"])
        aw = -1 if ar["air_vx"] and ar["air_vx"][0] < 0 else 1      # Aria: the enemy was ahead (he walked RIGHT)
        sw = -1 if (s["F"]["dir_before"] & KEY_RIGHT) else 1        # station: the enemy is ahead of his facing
        want(close([aw * v for v in ar["air_vx"][:n]], [sw * v for v in st["air_vx"][:n]]) and n > 0
             and ar["air_vx"][0] * aw > 1.4, "F: sideways speed in the air: Aria %r, station %r", ar["air_vx"][:n],
             st["air_vx"][:n])
        m = min(len(ar["air_vy"]), len(st["air_vy"]))
        want(m >= 8 and close(ar["air_vy"][:m], st["air_vy"][:m]), "F: vertical speed of the %d air frames both "
             "have: Aria %r, station %r", m, ar["air_vy"][:m], st["air_vy"][:m])
        want(ar["runs"][0][1] == 1 and st["runs"][0][1] == 1 and st["runs"][0][0] != AN_KNOCK_BACK,
             "F: the hit frame's animation: Aria %r, station %r", ar["runs"][:1], st["runs"][:1])
        want(ar["runs"][2:4] == st["runs"][2:4] and [x[0] for x in ar["runs"][2:5]] == [AN_LAND, AN_RISE_UP, AN_STAND]
             and [x[0] for x in st["runs"][2:5]] == [AN_LAND, AN_RISE_UP, AN_STAND],
             "F: the landing: Aria %r, station %r", ar["runs"][2:5], st["runs"][2:5])

        def steps(v):
            return [round(abs(v[i]) - abs(v[i + 1]), 4) for i in range(len(v) - 1) if abs(v[i]) > 0]

        a_steps = steps([ar["air_vx"][-1]] + ar["land_vx"])
        s_steps = steps([st["air_vx"][-1]] + st["land_vx"]) if st["air_vx"] else []
        res["F"]["land_steps"] = {"aria": a_steps, "station": s_steps}
        want(a_steps and s_steps and set(a_steps[:-1]) == set(s_steps[:-1]) == {0.1875} and s_steps[-1] <= 0.1875
             and st["land_vx"][-1] == 0, "F: the sideways speed from the landing falls by %r (Aria), %r (station)",
             a_steps, s_steps)
        want(s["F"]["dir_after"] == [s["F"]["dir_before"]], "F: his facing changed (%r before, %r after)",
             s["F"]["dir_before"], s["F"]["dir_after"])
    # B: in mid-air, the enemy behind; against the recorded measurement
    if "B" in s:
        st = knock_shape(s["B"]["rows"][s["B"]["hit_index"] - 1:])
        res["B"] = {"station": st}
        fw = 1 if (s["B"]["dir_before"] & KEY_RIGHT) else -1
        want(st["knock_anim"] == AN_KNOCK_FWD and [list(x) for x in st["runs"][2:4]] == [r for r in RECORDED_FWD[1:]],
             "B: animations %r, recorded in Aria %r", st["runs"][:5], RECORDED_FWD)
        want(st["air_vx"] and st["air_vx"][0] * fw > 1.4, "B: not pushed forwards, away from the enemy behind him "
             "(speeds %r, facing %r)", st["air_vx"][:4], s["B"]["dir_before"])
        want(s["B"]["dir_after"] == [s["B"]["dir_before"]], "B: his facing changed (%r before, %r after)",
             s["B"]["dir_before"], s["B"]["dir_after"])
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


ROOM_ENTRY, EFFECT_Y = 0x030000A4, 0x03000044      # as soma-water: the room's water (its entry +1, +0x12, +0x14)
WATER = 0x03006390                                  # soma.c struct Water: +2 wet


def water_hurt_session(img, out, want):
    p = Play(img, out, "tmp-w")
    t = p.t
    res = {}

    def park():
        t.write(ENEMY + 4, 16, (t.read(F_X, 16) + 400) & 0xFFFF)

    def st():
        m = bytes(t.mem(SOMA, 0x40))
        return {"x": s32(int.from_bytes(m[S_X:S_X + 4], "little")) / PX,
                "vy": s32(int.from_bytes(m[S_VY:S_VY + 4], "little")) / PX, "grounded": m[S_GROUNDED],
                "knock": m[S_KNOCK], "hurts": m[S_HURTS], "wet": t.read(WATER + 2, 8)}

    def settle():
        for _ in range(300):
            park()
            t.run(1)
            if t.read(INVINC, 8) == 0 and t.read(SOMA + S_KNOCK, 8) == 0 and t.read(SOMA + S_GROUNDED, 8):
                break
        for _ in range(10):
            park()
            t.run(1)

    def hit(tag):
        settle()
        t.write(SOMA + 0x30, 16, 300)
        t.write(F_X, 16, 770)
        t.write(DIR, 16, KEY_LEFT)
        for _ in range(4):
            park()
            t.run(1)
        h0 = st()["hurts"]
        t.keys("A")
        park()
        t.run(1)
        at = None
        for _ in range(30):
            t.write(ENEMY + 4, 16, (t.read(F_X, 16) - 32) & 0xFFFF)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16) + 1)
            t.run(1)
            if st()["hurts"] != h0:
                at = st()
                break
        t.keys("none")
        r = res[tag] = {"hit": at, "end": None}
        want(at is not None, "%s: the sprite never hit him", tag)
        if at is None:
            return r
        for f in range(1, 400):
            park()
            t.run(1)
            s = st()
            if not s["knock"]:
                r["end"] = dict(s, f=f)
                break
        if r["end"] is not None:
            x0 = st()["x"]
            t.keys("RIGHT")
            for _ in range(10):
                park()
                t.run(1)
            t.keys("none")
            r["right"] = {"dx": round(st()["x"] - x0, 3), "grounded": st()["grounded"]}
        t.shot(os.path.join(out, "W-%s.png" % tag))
        return r

    try:
        p.new()
        p.wait_aria()
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 20) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA, 8) == 1, "not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        dry = hit("dry")
        want(dry.get("end") is not None and dry["end"]["grounded"] and dry["end"]["f"] > 34,
             "dry: the knockback did not last to the landing and its 28 + 6 frames (Aria's): %r", dry.get("end"))
        settle()
        surface = (t.read(F_Y, 16) - 100 * 4) & 0xFFFF
        t.write(ROOM_ENTRY + 1, 8, t.read(ROOM_ENTRY + 1, 8) or 1)
        t.write(ROOM_ENTRY + 0x12, 16, surface)
        t.write(ROOM_ENTRY + 0x14, 8, 1)
        t.write(EFFECT_Y, 16, surface)
        t.run(5)
        res["surface"] = surface
        wet = hit("wet")
        e = wet.get("end")
        want(wet.get("hit") is not None and wet["hit"]["wet"] == 1, "wet: his probe was not in the water at the hit: %r",
             wet.get("hit"))
        want(e is not None and 12 <= e["f"] <= 20 and not e["grounded"] and e["vy"] > 0,
             "wet: the knockback did not end as Samus's hurt (12 to 20 frames after the hit, in the air, falling): %r", e)
        want(wet.get("right") is not None and wet["right"]["dx"] >= 2 and not wet["right"]["grounded"],
             "wet: RIGHT after the knockback did not move him in the air: %r", wet.get("right"))
    finally:
        t.close()
    return res


def soma_water_hurt(check="soma-water-hurt"):
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_WATER_HURT_MUTATE", "")
    defines = {"wetknock": {"SOMA_MUT_WET_KNOCK_ARIA": 1}}.get(mut)
    img, _ = C.build_variant("soma-knock" + ("-mut-" + mut if defines else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, test_hooks="hero-probe", defines=defines)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["W"] = water_hurt_session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-knock": soma_knock, "soma-water-hurt": soma_water_hurt}
