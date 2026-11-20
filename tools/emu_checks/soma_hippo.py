"""The Hippogryph at a ceiling and its refresh in mid-air (docs/design/m8-soma-mode.md 42; the lead's report of
2026-11-13: "Soma doesn't bonk his head on ceilings correctly, and it appears he doesn't get a Hippogryph refresh in
midair"): src/soma/soma.c (struct Fault +0, the vertical code), soma_gfx.c (animation 37).

soma-hippo           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with every ability soul owned and switched on; a
  hand-over to the Main Deck's docking hall (arrival 0x0002), his feet put on its floor at x 200 px, and a ceiling
  poked into its clipdata RAM (row 6, columns 8-17, SOLID: its underside 32 px above his head). Three trials, each
  from standing there:
  G  UP+L (the Hippogryph from the ground), RIGHT held from the next frame, A and L pressed while he is held:
     his rise stops at the ceiling and he stays there, still (x and y), with no vertical speed, drawing animation 37,
     on the stop's frame and the 20 after it; the next frame he falls (0.227 px/f) drawing 36, then 12. Vanilla
     Aria (tools/spikes/soma-mode/hippo.py in its room of arrival 0x8001, the same keys): state 6, animation 37,
     vertical speed 0 on the stop's frame and 20 more, 0.227 the frame after, A, L, B and RIGHT not taken.
  R  A, then L (rise, stop), nothing until his fall is faster than 1.125 px/f, then L: a second Hippogryph
     (-9.773 px/f on the press frame). Aria: its flag (entity +0x10 bit 4) cleared on the first frame falling faster
     than 0x12000 (cvaos sub_08018B98, read; measured 1.117 kept, 1.281 cleared), and L then starts state 5 again.
  D  A, L (rise, stop), A after the hold (the double jump comes back after a Hippogryph: Aria's mask 0xFFEFFBFB on
     state 5), then L before his fall reaches 1.125 px/f (the double jump gives the Hippogryph back: cvaos
     sub_080190E0 clears bit 4): a second Hippogryph. Aria measured the same (trials hd, hdl of the spike).
  S  Round 4 (the lead, 2026-11-19: "Instead have Hippogryph break those shinespark blocks"; m8-soma-engine-r4.md 5):
     the ceiling taken away again and three Speed Booster blocks (clip 0x58, mf CLIPDATA_SPEEDBOOST_BLOCK_NO_REFORM, as
     soma-panther pokes them) put in its row over him (columns 11-13); UP+L: the block over him is broken (its cell no
     longer 0x58) and his head rises past the row, with no stop at it (struct Fault +1, the stops, unchanged). Fusion
     (mf block.c, block_data.c, read): the speed booster's action breaks these blocks, as Samus's shinespark up does.
soma-hippo-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_HIPPO_MUTATE): old (SOMA_MUT_HIPPO_OLD: the Hippogryph as before) must make the check fail; blocks
(SOMA_MUT_HIPPO_NO_BLOCKS: the rise breaks nothing, as before round 4) must fail S.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y

HALL = 0x0002
SOMA_S = 0x03006000               # soma.c struct SomaState: +2 grounded, +4 x, +8 y, +0x10 vy, +0x25 djUsed
MV = 0x03006140                   # soma.c struct Moves: +2 hippo, +3 hippoUsed
FT = 0x030064D0                   # soma.c struct Fault: +0 bonk, +1 bonks, +2 refreshes
ANIM = 0x03006070                 # soma_gfx.c struct Anim +0
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
SOLID = 0x10
CEIL_ROW, COLS = 6, range(8, 18)
FLOOR_Y = 11 * 64 - 1
HOLD = 21                          # Aria: vertical speed 0 at the ceiling on the stop's frame and 20 more
FIRST_FALL = 232                   # 0.227 px/f in 1/1024 px (Aria 0x3A00 / 64)
HIPPO_PRESS = -10008               # -9.773 px/f: -10 and that frame's gravity (Aria measured)
REFRESH = 1152                     # 1.125 px/f
SPEED_BLOCK = 0x58                 # mf CLIPDATA_SPEEDBOOST_BLOCK_NO_REFORM
S_COLS = (11, 12, 13)
HEIGHT = 28 * 4                    # his standing body (soma.c HEIGHT)
MUTS = {"old": "SOMA_MUT_HIPPO_OLD", "blocks": "SOMA_MUT_HIPPO_NO_BLOCKS"}


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def row(t, k):
    s = t.mem(SOMA_S, 0x28)
    return {"k": k, "x": int.from_bytes(s[4:8], "little", signed=True), "y": int.from_bytes(s[8:12], "little", signed=True),
            "vy": int.from_bytes(s[0x10:0x14], "little", signed=True), "g": s[2], "dj": s[0x25],
            "hippo": t.read(MV + 2, 8), "used": t.read(MV + 3, 8), "bonk": t.read(FT, 8), "anim": t.read(ANIM, 8)}


def play(t, script):
    rows = []
    for k, n in script:
        t.keys(k)
        for _ in range(n):
            t.run(1)
            rows.append(row(t, k))
    t.keys("none")
    return rows


def place(t):
    t.write(F_X, 16, 200 * 4)
    t.write(F_Y, 16, FLOOR_Y)
    t.run(10)
    t.keys("RIGHT")
    t.run(1)
    t.keys("none")
    t.run(30)


def stop_frame(rows, start):
    """The first frame from `start` on whose vertical speed is 0 after rising (the stop at the ceiling)."""
    for i in range(start + 1, len(rows)):
        if rows[i]["vy"] == 0 and rows[i - 1]["vy"] < 0:
            return i
    return None


def started(rows, i):
    """A Hippogryph began on frame i: its flag set there, not the frame before, and he rose (-9.773 px/f) or was
    stopped at once by the ceiling just above him (the hold begun)."""
    q = rows[i]
    return rows[i - 1]["used"] == 0 and q["used"] == 1 and (q["vy"] == HIPPO_PRESS or q["bonk"] == HOLD)


def session(img, out, want):
    p = Play(img, out, "tmp-h")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        for o, v in ((0x136, 0x11), (0x137, 0x11), (0x138, 0x11), (0x13A, 0x3F)):
            block[o] = v
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(HALL)
        want(aid == HALL and p.fusion_lit(), "no arrival in the docking hall (%r)", aid)
        clip, cw = t.read(CLIP[0], 32), t.read(CLIP[1], 16)
        r["cells_before"] = {rr: [t.read(clip + 2 * (rr * cw + c), 16) for c in COLS] for rr in range(5, 11)}
        want(all(v == 0 for rr in range(5, 9) for v in r["cells_before"][rr]),
             "the hall is not open above him: %r", r["cells_before"])
        for c in COLS:
            t.write(clip + 2 * (CEIL_ROW * cw + c), 16, SOLID)

        # G: from the ground, RIGHT, A and L while held
        place(t)
        g = play(t, [("UP", 2), ("UP+L", 2), ("RIGHT", 6), ("RIGHT+A", 2), ("RIGHT", 4), ("RIGHT+L", 2),
                     ("RIGHT", 20), ("none", 40)])
        r["G"] = g
        b = stop_frame(g, 2)
        r["G_stop"] = b
        want(b is not None and g[2]["vy"] == HIPPO_PRESS, "no Hippogryph rise stopped by the ceiling: press %r, stop %r",
             g[2]["vy"], b)
        if b is not None and b + HOLD + 2 < len(g):
            held = g[b:b + HOLD]
            r["G_held"] = [(q["x"], q["y"], q["vy"], q["anim"]) for q in held]
            want(all(q["vy"] == 0 and q["y"] == g[b]["y"] and q["x"] == g[b]["x"] for q in held),
                 "he is not held still at the ceiling for the stop's frame and 20 more (Aria's state 6): %r",
                 r["G_held"])
            want(all(q["anim"] == 37 for q in held), "not drawn with Aria's animation 37 while held: %r",
                 [q["anim"] for q in held])
            nxt = g[b + HOLD]
            want(nxt["vy"] == FIRST_FALL and nxt["anim"] == 36 and g[b + HOLD + 1]["anim"] == 12,
                 "the frame after the hold is not Aria's (falls 0.227 px/f drawing 36, then 12): %r, %r", nxt,
                 g[b + HOLD + 1]["anim"])
            want(g[b + HOLD + 2]["x"] > g[b]["x"], "RIGHT is not taken once the hold is over: %r",
                 [q["x"] for q in g[b + HOLD - 1:b + HOLD + 3]])
            want(not any(q["dj"] for q in held) and not any(q["vy"] < 0 for q in g[b:b + HOLD + 1]),
                 "A or L was taken while he was held")
        t.run(40)

        # R: the refresh by the fall
        place(t)
        rr = play(t, [("A", 4), ("A+L", 2), ("none", 40)])
        k = next((i for i in range(6, len(rr)) if rr[i]["vy"] > REFRESH and not rr[i]["g"]), None)
        r["R_fast"] = k
        want(k is not None and rr[k]["used"] == 0 and rr[k - 1]["used"] == 1,
             "the Hippogryph is not given back on the first frame he falls faster than 1.125 px/f: %r",
             [(q["vy"], q["used"]) for q in rr[k - 2:k + 1]] if k else None)
        if k is not None:
            # replay to that frame and press L there
            t.run(40)
            place(t)
            rr2 = play(t, [("A", 4), ("A+L", 2), ("none", k - 5), ("L", 2), ("none", 40)])
            r["R"] = rr2
            want(started(rr2, k + 1), "no second Hippogryph after the refresh: %r", rr2[k:k + 2])
        t.run(40)

        # D: the double jump after the Hippogryph, and the Hippogryph after the double jump
        place(t)
        d = play(t, [("A", 4), ("A+L", 2), ("none", 24), ("A", 2), ("none", 4), ("L", 2), ("none", 40)])
        r["D"] = d
        want(d[30]["dj"] == 1 and d[29]["dj"] == 0, "the double jump is not taken after the Hippogryph: %r",
             [(q["vy"], q["dj"]) for q in d[28:32]])
        want(all(q["vy"] <= REFRESH for q in d[25:36]) and started(d, 36),
             "no Hippogryph after the double jump (before any refresh by the fall): %r",
             [(q["vy"], q["used"]) for q in d[29:38]])
        r["bonks"], r["refreshes"] = t.read(FT + 1, 8), t.read(FT + 2, 8)
        t.shot(os.path.join(out, "H-end.png"))
        t.run(60)

        # S: Speed Booster blocks over him, broken by the rise
        for c in COLS:
            t.write(clip + 2 * (CEIL_ROW * cw + c), 16, 0)
        for c in S_COLS:
            t.write(clip + 2 * (CEIL_ROW * cw + c), 16, SPEED_BLOCK)
        place(t)
        bonks0 = t.read(FT + 1, 8)
        sv = play(t, [("UP", 2), ("UP+L", 2), ("none", 50)])
        r["S"] = {"cells": [t.read(clip + 2 * (CEIL_ROW * cw + c), 16) for c in S_COLS], "x": sv[0]["x"] >> 8,
                  "top": min(q["y"] for q in sv) >> 8, "bonks": t.read(FT + 1, 8) - bonks0}
        col = (sv[0]["x"] >> 8) >> 6
        want(col in S_COLS, "S: not under the blocks (column %d)", col)
        want(r["S"]["cells"][S_COLS.index(col)] != SPEED_BLOCK if col in S_COLS else False,
             "S: the Speed Booster block over him was not broken by the Hippogryph: %r", r["S"])
        want(r["S"]["top"] - HEIGHT < CEIL_ROW * 64,
             "S: the rise did not go on through the blocks' row (head at %d, the row's top %d)",
             r["S"]["top"] - HEIGHT, CEIL_ROW * 64)       # (the hall's own ceiling, row 4, stops it higher up)
        t.shot(os.path.join(out, "S-end.png"))
    finally:
        t.close()
    return r


def soma_hippo(check="soma-hippo", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_HIPPO_MUTATE", "")
    name = "soma-hippo" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUTS[mut]: 1} if mut in MUTS else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["H"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-hippo": soma_hippo,
          "soma-hippo-mars-demo": lambda: soma_hippo("soma-hippo-mars-demo", "mars-demo")}
