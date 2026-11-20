"""His speed through a vertical room change, as Fusion keeps Samus's (docs/design/m8-soma-engine-r4.md 4; the lead,
2026-11-19: "Soma's position seems to reset when going through vertical room transitions, this is making it hard to
make some jumps").

Fusion's door (mf RoomReset, read) puts the body at the destination door's own arrival point and writes nothing of its
speed; a body at rest in a vertical door's row is sent straight back through it (BgClipCheckTouchingTransitionOrTank
tests the rows every other frame). Before round 4 the Soma unit's re-seed zeroed his speed at every room change, so a
jump up through a vertical door fell back through it and a fall restarted from rest.

Two tracer sessions on the hero checks' image (front end, hero question, both hero units, hero-probe):
  D  The reference, then the station: New as SAMUS (then as SOMA), a hand-over to Sector 1's save room, soma-life's walk
     into room 21, its pit's cover (clip cells of rows 39-40, x 10-11) opened in RAM, LEFT until over the pit, then
     nothing held: the body falls through the NO_HATCH door 110 into room 51. Her speed (gSamusData.yVelocity) on the
     first frame she moves in room 51 against her last in room 21: the same speed, give or take the gravity of the
     frames between (it must not be under three quarters of it: the reference must be what the check was written for).
     His (struct SomaState +0x10) the same.
  U  (Soma's session) The Main Deck: room 24 loaded through its left hatch (door 57), he is put on the floor of its
     shaft (x 1568, the row 11 top), given the Hippogryph (struct SomaState +0x22 bit 4); UP+L rises through the shaft's
     top door 50 into room 34. Wanted: on his first update in room 34 he still rises, at his speed of the frame before
     less a frame's gravity; his feet go 64 px or more above the door's arrival point there; when he falls back through
     door 76 into room 24 he goes on down the shaft (his feet below row 6 within 30 frames) and is not sent back up.

soma-vdoor (vanilla Fusion base), soma-vdoor-mars-demo (the MARS demo base; skipped without it).
Mutation (SOMA_VDOOR_MUTATE): reset (SOMA_MUT_VDOOR_RESET: a room change stops him, as before round 4) fails D and U.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from .soma_life import Play, SAVE_ROOM, TO_ROOM21, F_X, F_Y, SAMUS
from .soma_boss import warp

SOMA = 0x03006000
S_VY, S_ABIL = SOMA + 0x10, SOMA + 0x22
F_VY = SAMUS + 0x1C               # gSamusData.yVelocity (s16, 1/8 sub-pixel a frame, up positive)
SUB = 0x03000BE0                  # gSubGameMode1: 2 playing
ROOM = 0x0300002D
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
PIT = ((10, 39), (11, 39), (10, 40), (11, 40))   # room 21's pit cover (its transition row 41 below is left)
SHAFT_X, SHAFT_FLOOR = 1568, 703  # Main Deck room 24: the shaft's middle, the top of its row-11 floor
ARRIVE_34 = 767                   # door 76's arrival point in room 34 (tools/fusion_doors.py room 0 34)
MUTATIONS = {"reset": "SOMA_MUT_VDOOR_RESET"}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    return v - 0x100000000 if v & 0x80000000 else v


def drop(p, soma, want, tag):
    """D: room 21's pit; the speed on the last frame he moved in room 21 and the first he moved in room 51."""
    t = p.t
    res = {}
    want(p.exit_to(SAVE_ROOM) == SAVE_ROOM and p.fusion_lit(), "%s: no arrival in the save room", tag)
    p.keys(TO_ROOM21[:-2])                  # to the hatch; then on into room 21 to short of its pit (the MARS bases
    t.keys("LEFT")                          # leave the pit open: soma-life's 118 frames would drop the body in)
    for _ in range(240):
        t.run(1)
        if t.read(ROOM, 8) == 21 and t.read(F_X, 16) <= 900:
            break
    t.keys("none")
    t.run(40)
    want(t.read(ROOM, 8) == 21, "%s: not in room 21 (room %d)", tag, t.read(ROOM, 8))
    base, w = t.read(CLIP[0], 32), t.read(CLIP[1], 16)
    for bx, by in PIT:
        t.write(base + 2 * (by * w + bx), 16, 0)
    rows = []
    t.keys("LEFT")
    for f in range(400):
        if t.read(F_X, 16) <= 740:
            t.keys("none")
        t.run(1)
        v = s32(t.read(S_VY, 32)) if soma else -s16(t.read(F_VY, 16)) * 32    # his units: sub-pixels << 8, down +
        rows.append((f, t.read(ROOM, 8), s16(t.read(SUB, 16)), t.read(F_Y, 16), v))
        if rows[-1][1] == 51 and rows[-1][2] == 2 and len([r for r in rows if r[1] == 51]) > 20:
            break
    t.keys("none")
    in21 = [r for r in rows if r[1] == 21 and r[2] == 2]
    moved51 = [r for i, r in enumerate(rows) if r[1] == 51 and i and r[3] != rows[i - 1][3] and rows[i - 1][1] == 51]
    res["rows"] = rows
    want(in21 and moved51, "%s: did not fall from room 21 into room 51", tag)
    if in21 and moved51:
        res["before"], res["after"] = in21[-1], moved51[0]
    return res


def rise(p, want):
    """U: room 24's shaft, the Hippogryph up through door 50 into room 34, and the fall back."""
    t = p.t
    res = {}
    res["warp"] = warp(t, 0, 57)
    want(res["warp"] == [0, 24], "U: not in Main Deck room 24 (%r)", res["warp"])
    t.write(F_X, 16, SHAFT_X)
    t.write(F_Y, 16, SHAFT_FLOOR)
    t.run(20)
    t.write(S_ABIL, 8, t.read(S_ABIL, 8) | 0x10)
    res["start"] = (t.read(F_X, 16), t.read(F_Y, 16), t.read(SOMA + 2, 8))
    rows = []
    t.keys("UP+L")
    for f in range(240):
        if f == 2:
            t.keys("none")
        t.run(1)
        rows.append((f, t.read(ROOM, 8), s16(t.read(SUB, 16)), t.read(F_Y, 16), s32(t.read(S_VY, 32))))
    res["rows"] = rows
    in24 = [r for r in rows if r[1] == 24 and r[2] == 2]
    i34 = [i for i, r in enumerate(rows) if r[1] == 34]
    want(i34, "U: never reached room 34 (highest feet %r)", min((r[3] for r in rows), default=None))
    if not i34:
        return res
    before = [r for r in rows[:i34[0]] if r[1] == 24 and r[2] == 2][-1:]
    moved = [rows[i] for i in i34 if i and rows[i][1] == 34 and rows[i - 1][1] == 34 and rows[i][3] != rows[i - 1][3]]
    res["before"], res["after"] = (before[0] if before else None), (moved[0] if moved else None)
    top = min((rows[i][3] for i in i34), default=None)
    res["top_34"] = top
    back = [i for i in range(i34[0], len(rows)) if rows[i][1] == 24]
    res["back_at"] = back[0] if back else None
    if back:
        after = rows[back[0]:back[0] + 40]
        res["fall_24"] = [(r[0], r[1], r[2], r[3]) for r in after]
    return res


def session(img, out, want, soma):
    p = Play(img, out, "tmp-v" + ("m" if soma else "s"))
    t = p.t
    res = {}
    try:
        p.new(soma=soma)
        if soma:
            p.wait_aria()
        else:
            t.run(200)
        res["D"] = drop(p, soma, want, "D " + ("soma" if soma else "samus"))
        if soma:
            res["U"] = rise(p, want)
    finally:
        t.close()
    return res


def judge(res, want):
    for who in ("samus", "soma"):
        d = res.get(who, {}).get("D", {})
        b, a = d.get("before"), d.get("after")
        if not (b and a):
            continue
        res.setdefault("D_speeds", {})[who] = (b[4], a[4])
        want(b[4] > 0 and a[4] >= b[4] * 3 // 4,
             "D %s: falling at %d on the last frame in room 21, %d on the first moved in room 51 (wanted the speed "
             "kept)%s", who, b[4], a[4], "" if who == "soma" else ": the reference is not what the check was written for")
    u = res.get("soma", {}).get("U", {})
    b, a = u.get("before"), u.get("after")
    want(b and a and b[4] < 0 and a[4] < 0 and a[4] - b[4] <= 600,
         "U: rising at %r on his last frame in room 24, %r on his first moved in room 34 (wanted the rise kept, less "
         "a frame's gravity)", b and b[4], a and a[4])
    top = u.get("top_34")
    want(top is not None and top <= ARRIVE_34 - 64 * 4, "U: his feet rose only to %r in room 34 (arrival %d)", top,
         ARRIVE_34)
    fb = u.get("fall_24") or []
    deep = [r for r in fb if r[1] == 24 and r[3] > 6 * 64]
    want(fb and deep and deep[0][0] - fb[0][0] <= 30 and all(r[1] == 24 for r in fb),
         "U: back in room 24 he did not go on down its shaft (%r)", fb[:12])


def soma_vdoor(check="soma-vdoor", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_VDOOR_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SOMA_VDOOR_MUTATE %r" % mut]}
    name = "soma-vdoor" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["samus"] = session(img, out, want, False)
    res["soma"] = session(img, out, want, True)
    judge(res, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-vdoor": soma_vdoor,
          "soma-vdoor-mars-demo": lambda: soma_vdoor("soma-vdoor-mars-demo", "mars-demo")}
