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

  B  Round 5 (the lead, 2026-11-20: "Hippogryph is missing the head bonk animation and sound"; m8-soma-engine-r5.md
     11), in G: on the stop's frame Aria's song 184 starts and Fusion's vertical screen shake runs; the five pieces are
     drawn (8 x 8, the slot's row) where Aria's figures put them, one frame late, their tile the common sheet's cell
     (6, 1).
Mutations (SOMA_HIPPO_MUTATE): old (SOMA_MUT_HIPPO_OLD: the Hippogryph as before) must make the check fail; blocks
(SOMA_MUT_HIPPO_NO_BLOCKS: the rise breaks nothing, as before round 4) must fail S; bonk (SOMA_MUT_BONK_NONE: the stop
alone, as before round 5) must fail B.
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
# Round 5 (m8-soma-engine-r5.md 11; bonk.c): the bonk's sound, shake and pieces
BK = 0x03006D80                    # bonk.c struct Bonk: +0 on, +3 gslot, +4 x, +6 y (world px), +C made, +D entries
BK_COL = 5                         # the pieces' tile: column 5 of the slot's first tile row
SND = 0x030062C0                   # sound.c: +0xA0 sounds started, +0xA6 the last id
SONG_BONK = 184                    # Aria's 0xB8 (cvaos sub_08017CC8, read; hippo_bonk.py, measured)
SHAKE_Y = 0x030000F0               # mf gScreenShakeY: +0 timer
BG1 = (0x03001228, 0x0300122A)     # mf gBg1XPosition, gBg1YPosition (sub-pixels)
SHEET_CELL = 0x081C15F8 + 6 * 0x200 + 1 * 32    # vanilla Aria: the common sheet's cell (6, 1), the pieces' tile
ROW6 = 0x08209A40                  # vanilla Aria: its OBJ row 6 (bonk.c, elemfx.c)
MUTS = {"old": "SOMA_MUT_HIPPO_OLD", "blocks": "SOMA_MUT_HIPPO_NO_BLOCKS", "bonk": "SOMA_MUT_BONK_NONE"}


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def row(t, k):
    s = t.mem(SOMA_S, 0x28)
    bk = bytes(t.mem(BK, 16))
    tile = 0x200 + 0x40 * (bk[3] - 1) + BK_COL if bk[3] else None
    oam = bytes(t.mem(0x07000000, 0x400))
    pieces = []
    for i in range(128):
        a0, a1, a2 = (oam[8 * i + j] | oam[8 * i + j + 1] << 8 for j in (0, 2, 4))
        if tile is not None and a0 & 0x300 != 0x200 and a2 & 0x3FF == tile:
            pieces.append((a1 & 0x1FF, a0 & 0xFF, a2 >> 12, a1 >> 12 & 1, a0 >> 14, a1 >> 14))
    return {"k": k, "x": int.from_bytes(s[4:8], "little", signed=True), "y": int.from_bytes(s[8:12], "little", signed=True),
            "vy": int.from_bytes(s[0x10:0x14], "little", signed=True), "g": s[2], "dj": s[0x25],
            "hippo": t.read(MV + 2, 8), "used": t.read(MV + 3, 8), "bonk": t.read(FT, 8), "anim": t.read(ANIM, 8),
            "snd_last": t.read(SND + 0xA6, 16), "snd_n": t.read(SND + 0xA0, 16), "shake": t.read(SHAKE_Y, 8),
            "bk": list(bk[:4]) + [int.from_bytes(bk[4:6], "little", signed=True),
                                  int.from_bytes(bk[6:8], "little", signed=True)] + [bk[0xC], bk[0xD]],
            "cam": (t.read(BG1[0], 16) >> 2, t.read(BG1[1], 16) >> 2), "pieces": pieces,
            "pal": bytes(t.mem(0x05000200 + 32 * (7 + bk[3]), 32)).hex() if bk[3] and bk[0] else None}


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


def bonk_judge(t, g, b, want):
    """B (round 5, the lead, 2026-11-20: "Hippogryph is missing the head bonk animation and sound"): on the stop's frame
    Aria's song 184 starts and Fusion's vertical screen shake runs (its timer 16); five 8 x 8 entries of the pieces'
    tile are drawn in the slot's row, each piece i at age a inside Aria's envelope (cvaos sub_080331D8 and
    sub_080330F4, read: across (i - 2) / 2 +- 1/2 px plus (i - 2) / 2 +- 1/4 px a frame, down -16 +- 16 px plus
    -1.5 +- 1/4 px a frame and 1/8 px a frame per frame), drawn at its place less (4, 4) (measured in Aria), one frame
    late; the slot's tile is the common sheet's cell (6, 1) and its row Aria's row 6 while they show."""
    import layout
    lay = layout.load()
    r = {"stop": b, "snd": [(q["snd_last"], q["snd_n"]) for q in g[b - 1:b + 2]],
         "shake": [q["shake"] for q in g[b - 1:b + 3]], "bk": g[b]["bk"]}
    want(g[b]["snd_last"] == SONG_BONK and g[b]["snd_n"] > g[b - 1]["snd_n"],
         "B: Aria's bonk song (184) did not start on the stop's frame: %r", r["snd"])
    want(g[b]["shake"] in (15, 16) and g[b - 1]["shake"] == 0, "B: no vertical screen shake from the stop: %r",
         r["shake"])
    bk = g[b]["bk"]
    want(bk[0] == 1 and bk[3] and bk[6] == g[b - 1]["bk"][6] + 1,
         "B: no bonk made on the stop's frame, or no slot for its pieces: %r", bk)
    X, Y = bk[4], bk[5]
    bad, shown = [], []
    for a in range(1, 24):
        q = g[b + a + 1] if b + a + 1 < len(g) else None          # drawn a frame late
        if q is None:
            break
        cx, cy = g[b + a]["cam"]
        shown.append(len(q["pieces"]))
        if len(q["pieces"]) != 5:
            continue
        for i, pc in enumerate(q["pieces"]):
            v = i - 2
            px = (pc[0] - 512 if pc[0] >= 256 else pc[0]) + cx + 4 - X
            py = (pc[1] - 256 if pc[1] >= 160 else pc[1]) + cy + 4 - Y
            xlo, xhi = v * 0.5 - 0.5 + (v * 0.5 - 0.25) * a - 1, v * 0.5 + 0.5 + (v * 0.5 + 0.25) * a + 1
            fall = 0.125 * a * (a - 1) / 2
            ylo, yhi = -32 - 1.75 * a + fall - 1, 0 - 1.25 * a + fall + 1
            if not (xlo <= px <= xhi and ylo <= py <= yhi) or pc[4] or pc[5] or pc[2] != 7 + bk[3]:
                bad.append((a, i, px, py, pc))
    r["shown"], r["bad"] = shown, bad[:6]
    want(shown and max(shown) == 5 and shown[1] == 5, "B: the five pieces were not drawn from the bonk on: %r", shown)
    want(not bad, "B: a piece's entry is not where Aria's figures put it (8 x 8 in the slot's row): %r", bad[:4])
    tile = 0x200 + 0x40 * (bk[3] - 1) + BK_COL
    r["tile_ok"] = bytes(t.mem(0x06010000 + 32 * tile, 32)) == bytes(t.mem(lay.to_combined("aria", SHEET_CELL), 32))
    want(r["tile_ok"], "B: the pieces' tile is not the common sheet's cell (6, 1)")
    row6 = bytes(t.mem(lay.to_combined("aria", ROW6), 32)).hex()
    r["row_ok"] = [g[b + a]["pal"] == row6 for a in (2, 3, 10) if b + a < len(g)]
    want(r["row_ok"] and all(r["row_ok"]), "B: the slot's palette row is not Aria's row 6 while the pieces show: %r",
         r["row_ok"])
    return r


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
            r["B"] = bonk_judge(t, g, b, want)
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
