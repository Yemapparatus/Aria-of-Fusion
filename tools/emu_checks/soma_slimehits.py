"""How often the Slime hits the same enemy, as Aria's (docs/design/m8-soma-engine-r3.md 3; the lead, 2026-11-18: "Slime
only seems to deal damage once, it should be able to hit again on a ricochet").

Aria's rule (cvaos, read): an enemy that a red soul (attack kind 5) meets puts the kind in its own hit list with a wait
of EwramData +0x1307D + 1 frames (sub_08041864), which the Slime's throw sets to 15 (SkillSlimeUse:
sub_08042A54(1, 0xF)); while the kind is in the list nothing of that kind hits the enemy again (sub_08042088), and the
wait counts down after the enemy's every update (sub_080426B0). A bounce changes nothing; the time does.

One tracer session on one image (front end with the hero question, both hero units, the test unit hero-probe):
  A  The castle (the reference): a room request to 00-03 (zombies), the Slime given and equipped, MP 400, the nearest
     zombie on the screen faced, UP+B; on every frame the Slime's place is written onto the zombie's and the zombie's HP
     held at 999 (so that the Slime stays on it and it never dies). The frames on which its HP fell: at least 6 hits,
     every one 16 frames after the one before (as tools/spikes/soma-mode/soul_door.py measured).
  H  The station, held: Sector 1's tube room, a Hornoad made beside him and held in place (health 999, its touch kept
     off him), the Slime thrown and its place written onto the Hornoad's middle on every frame. The frames on which its
     health fell: as many hits as the castle's in the same number of frames from the first, every gap the castle's.
  R  The station, a ricochet, nothing written to the Slime: a wall of solid blocks put in the tube's clipdata in RAM
     7 blocks ahead of him (so that the far hatch, which a Slime opens, is not reached and both throws meet the same
     room); the Slime's flight recorded once with no sprite near (R0, the unit's frame counter set before the throw so
     that its random angle is the same); two of its places at least 20 frames apart, within 5 px of each other, with
     the Slime 30 px or more away in between (it turned back at the wall); the same throw again (R1) with the
     Hornoad's middle held between those two places: it is hit on both passes, no two hits under 16 frames apart.

soma-slimehits (vanilla Fusion base), soma-slimehits-mars-demo (the MARS demo base; skipped without it).
Mutations (SOMA_SLIMEHITS_MUTATE, a build define of the unit; each must make the check fail):
  once   SC_MUT_SLIME_ONCE: one hit a sprite a throw, as before.
  flash  SC_MUT_SLIME_FLASH: the sprite's hit flash (Fusion's 17 frames after a hit of more than 3) holds the Slime back
         as it holds his other attacks: a hit every 17 frames, not Aria's 16.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import math
import os

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .soma_life import Play, SPRITES, SOMA_HP, F_X, F_Y
from .soma_exp import C_spawn, TUBE_ROOM, HORNOAD
from .crossing_progress import aria_room_request
import layout

ENT, SLOT, NSLOT = 0x020004E4, 0x84, 0xE0
A_MODE = 0x02000064
PB = V.ARIA_PLAYER
A_MP = PB + 0x20
SLIME, SLIME_BYTE = 31, 32
SKILL_SLIME = 0x0802CFC4          # vanilla (cvaos asm code_080211F0.s)
CMB = 0x03006200                  # combat.c struct Cmb: +0x28 the six thrown souls (0x18 each: +0 on, +4 x, +8 y)
S_MP, S_FRAMES = 0x03006032, 0x0300601C
TRAIL = 0x03006398
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth (as soma-slime)
SOLID_CLIP = 0x10                 # mf include/constants/clipdata.h CLIPDATA_SOLID
SL_ON = 3
FRAMES = 130
MUTATIONS = {"once": "SC_MUT_SLIME_ONCE", "flash": "SC_MUT_SLIME_FLASH"}


def s32(b, o):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def castle(p, want):
    t = p.t
    r = {}
    aria_room_request(t, 0, 3, 300, 159)
    t.run(30)
    for _ in range(300):
        t.run(2)
        if t.read(A_MODE, 8) == 1:
            break
    t.run(40)
    t.write(PB + 0xC0 + SLIME_BYTE - 1, 8, 1)
    t.write(PB + 0x0D, 8, SLIME_BYTE)
    t.write(A_MP + 4, 16, 400)
    t.write(A_MP, 16, 400)
    t.run(3)
    me = bytes(t.mem(ENT, SLOT))
    mx, my, left = s32(me, 0x40) >> 16, s32(me, 0x44) >> 16, bool(me[0x58] & 0x40)
    m = bytes(t.mem(ENT, NSLOT * SLOT))
    cands = []
    for i in range(1, 0x49):
        b = m[i * SLOT:(i + 1) * SLOT]
        hp = int.from_bytes(b[0x34:0x36], "little", signed=True)
        x, y = s32(b, 0x40) >> 16, s32(b, 0x44) >> 16
        if int.from_bytes(b[0:4], "little") and hp > 0 and b[0x70] not in (3, 5, 6, 9) and b[0x72] & 1 \
                and abs(y - my) < 64 and 0 <= x < 240:
            cands.append((abs(x - mx), i, x))
    want(cands, "A: no zombie on the screen in 00-03")
    if not cands:
        return r
    _, tg, tx = min(cands)
    r["target"] = tg
    if (tx < mx) != left:
        t.keys("RIGHT" if left else "LEFT")
        t.run(1)
        t.keys("none")
        t.run(6)
    before = {i for i in range(1, NSLOT) if t.read(ENT + i * SLOT, 32)}
    fn = layout.load().to_combined("aria", SKILL_SLIME) | 1
    slime, hits = None, []
    t.keys("UP+B")
    for f in range(1, FRAMES + 1):
        if f == 4:
            t.keys("none")
        tb = bytes(t.mem(ENT + tg * SLOT, SLOT))
        if slime is not None:
            t.write(ENT + slime * SLOT + 0x40, 32, s32(tb, 0x40) & 0xFFFFFFFF)
            t.write(ENT + slime * SLOT + 0x44, 32, (s32(tb, 0x44) - (12 << 16)) & 0xFFFFFFFF)
        t.write(ENT + tg * SLOT + 0x34, 16, 999)
        t.run(1)
        if slime is None:
            slime = next((i for i in range(1, 0x49) if i not in before and t.read(ENT + i * SLOT, 32) == fn), None)
        hp = t.read(ENT + tg * SLOT + 0x34, 16)
        if hp < 999:
            hits.append((f, 999 - hp))
    t.keys("none")
    r.update(slime=slime, hits=hits)
    return r


def station(p, block, want):
    t = p.t
    r = {}
    b = bytearray(block)
    b[0x0D] = SLIME_BYTE
    b[0xC0 + SLIME // 2] |= 1 << (4 * (SLIME & 1))
    want(p.put_record(bytes(b), 300, 400) is not None, "the probe could not write his record")
    aid = p.exit_to(TUBE_ROOM)
    want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
    t.keys("RIGHT")
    t.run(8)
    t.keys("none")
    t.run(20)
    x, y = t.read(F_X, 16), t.read(F_Y, 16)

    def clear():
        for k in range(6):
            t.write(CMB + 0x28 + 0x18 * k, 8, 0)
        t.write(TRAIL, 16, 0)
        t.run(30)

    def hornoad(px, py):
        """A Hornoad whose hitbox middle is held at (px, py), Fusion units; returns its slot or None."""
        s = C_spawn(t, HORNOAD, py, px)
        if s is None:
            return None
        a = SPRITES + s * 0x38
        for _ in range(4):
            t.write(a + 0x26, 8, 8)
            t.run(1)
        return s

    def hold(s, px, py):
        a = SPRITES + s * 0x38
        hb = bytes(t.mem(a, 0x38))
        top, bot, lft, rgt = (int.from_bytes(hb[o:o + 2], "little", signed=True) for o in (0x0A, 0x0C, 0x0E, 0x10))
        t.write(a + 4, 16, (px - (lft + rgt) // 2) & 0xFFFF)
        t.write(a + 2, 16, (py - (top + bot) // 2) & 0xFFFF)
        t.write(a + 0x14, 16, 999)
        t.write(a + 0x26, 8, 8)
        t.write(SOMA_HP, 16, 300)

    def slime_slot():
        c = bytes(t.mem(CMB + 0x28, 6 * 0x18))
        return next((k for k in range(6) if c[k * 0x18] == SL_ON), None)

    def throw(pin):
        t.write(S_MP, 16, 400)
        t.write(S_FRAMES, 16, pin)
        t.keys("UP+B")
        t.run(1)
        t.keys("none")

    # ---- H: held on the Hornoad
    hx, hy = x + 40 * 4, y - 20 * 4
    s = hornoad(hx, hy)
    want(s is not None, "H: no free sprite slot for the Hornoad")
    if s is None:
        return r
    a = SPRITES + s * 0x38
    hits = []
    throw(0x1234)
    for f in range(1, FRAMES + 1):
        hold(s, hx, hy)
        k = slime_slot()
        if k is not None:
            o = CMB + 0x28 + 0x18 * k
            t.write(o + 4, 32, (hx << 8) & 0xFFFFFFFF)
            t.write(o + 8, 32, (hy << 8) & 0xFFFFFFFF)
        t.run(1)
        h = t.read(a + 0x14, 16)
        if h < 999:
            hits.append((f, 999 - h))
    r["H"] = {"hits": hits, "slot": s}
    t.shot(os.path.join(p.out, "H-held.png"))
    t.write(a, 16, 0)                       # the Hornoad gone
    clear()

    # ---- R0: the flight alone, between him and a wall of solid blocks put in the room's clipdata in RAM 7 blocks ahead
    #      (clip value 0x10, mf CLIPDATA_SOLID), so that the tube's far hatch, which a Slime opens, is never reached and
    #      both throws meet the same room
    bx, by = (x // 4) // 16 + 7, (y // 4 - 1) // 16
    for yy in range(by - 5, by + 1):
        t.write(clip_addr(t, bx, yy), 16, SOLID_CLIP)
    r["wall"] = (bx, by - 5, by)
    track = []
    throw(0x2345)
    for f in range(1, 200):
        t.run(1)
        k = slime_slot()
        if k is None:
            break
        c = bytes(t.mem(CMB + 0x28 + 0x18 * k, 0x18))
        track.append((s32(c, 4) >> 8, s32(c, 8) >> 8))       # Fusion units
    clear()
    pick = None
    for i in range(10, len(track)):
        for j in range(i + 20, len(track)):
            if abs(track[i][0] - track[j][0]) <= 5 * 4 and abs(track[i][1] - track[j][1]) <= 5 * 4 and max(
                    math.dist(track[i], track[q]) for q in range(i, j)) >= 30 * 4:
                pick = (i, j)
                break
        if pick:
            break
    steps = [(i, track[i][0] - track[i - 1][0]) for i in range(1, len(track)) if track[i][0] != track[i - 1][0]]
    turned = [i for (_, a), (i, b) in zip(steps, steps[1:]) if a * b < 0]
    r["R0"] = {"frames": len(track), "pick": pick, "turned_at": turned[:4], "track": track,
               "him": (t.read(F_X, 16), t.read(F_Y, 16))}
    want(turned, "R: the Slime never turned back at the wall (its flight %d frames)", len(track))
    want(pick, "R: no place the Slime passes twice (its flight %d frames)", len(track))
    if not pick:
        return r
    # ---- R1: the same flight, the Hornoad's middle between the two passes
    px, py = (track[pick[0]][0] + track[pick[1]][0]) // 2, (track[pick[0]][1] + track[pick[1]][1]) // 2
    s = hornoad(px, py)
    want(s is not None, "R: no free sprite slot for the Hornoad")
    if s is None:
        return r
    a = SPRITES + s * 0x38
    hits, track1 = [], []
    hold(s, px, py)
    throw(0x2345)
    for f in range(1, len(track) + 1):
        hold(s, px, py)
        t.run(1)
        k = slime_slot()
        if k is not None:
            c = bytes(t.mem(CMB + 0x28 + 0x18 * k, 0x18))
            track1.append((s32(c, 4) >> 8, s32(c, 8) >> 8))
        h = t.read(a + 0x14, 16)
        if h < 999:
            hits.append((f, 999 - h))
    r["R1"] = {"hits": hits, "same_flight": track1[:len(track)] == track[:len(track1)], "track": track1,
               "him": (t.read(F_X, 16), t.read(F_Y, 16))}
    t.write(a, 16, 0)
    clear()
    return r


def session(img, out, want):
    p = Play(img, out, "tmp-h")
    p.out = out
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        block = bytes(t.mem(PB, 0x190))
        res["A"] = castle(p, want)
        res.update(station(p, block, want))
    finally:
        t.close()
    return res


def judge(res, want):
    a = res.get("A", {}).get("hits", [])
    ga = [h2[0] - h1[0] for h1, h2 in zip(a, a[1:])]
    res["A_gaps"] = ga
    want(len(a) >= 6 and set(ga) == {16}, "A: the castle's zombie was hit on frames %r, not every 16 frames (the "
         "reference is not what the check was written for)", [h[0] for h in a])
    h = res.get("H", {}).get("hits", [])
    gh = [h2[0] - h1[0] for h1, h2 in zip(h, h[1:])]
    res["H_gaps"] = gh
    if a and h:
        na = len([f for f, _ in a if f - a[0][0] <= FRAMES - h[0][0]])
        want(len(h) == na and set(gh) <= set(ga or [16]), "H: the station's Hornoad was hit on frames %r (gaps %r), "
             "the castle's zombie every %r frames (%d hits in the same span)", [x[0] for x in h], gh, ga[:1], na)
    else:
        want(False, "H: no hit in one world or the other (castle %r, station %r)", a, h)
    r1 = res.get("R1", {})
    hits = r1.get("hits", [])
    want(r1.get("same_flight"), "R: the second throw did not fly as the first (the angle's pin)")
    pick = res.get("R0", {}).get("pick")
    if pick:
        near = lambda f0: [f for f, _ in hits if abs(f - (f0 + 1)) <= 6]     # (track index i is frame i + 1)
        want(near(pick[0]) and near(pick[1]), "R: the Hornoad was hit on frames %r; the Slime passed it on frames %d "
             "and %d (a hit on each pass wanted)", [x[0] for x in hits], pick[0] + 1, pick[1] + 1)
        gaps = [h2[0] - h1[0] for h1, h2 in zip(hits, hits[1:])]
        want(all(g >= 16 for g in gaps), "R: hits closer than 16 frames: %r", hits)


def soma_slimehits(check="soma-slimehits", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SLIMEHITS_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SOMA_SLIMEHITS_MUTATE %r" % mut]}
    name = "soma-slimehits" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    judge(res, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-slimehits": soma_slimehits,
          "soma-slimehits-mars-demo": lambda: soma_slimehits("soma-slimehits-mars-demo", "mars-demo")}
