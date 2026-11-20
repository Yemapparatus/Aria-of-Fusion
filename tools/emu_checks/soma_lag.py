"""His HUD's cost against Fusion's frame (docs/design/m8-soma-bosses.md 11; the lead, 2026-11-20: "Serris is really
laggy", "Nettori is really laggy", "Nightmare is super laggy", "Sector 4 overall was very laggy").

Measured (tools/spikes/soma-bosses/r5.py scenarios lag and sweep, SOMA_PROF): with Samus those rooms never lag and
leave 44 to 98 of the frame's lines unused; with Soma they left 7 to 30, and Nightmare's room lagged 111 frames in
410. The difference was his HUD (hud.c sa_hud_draw): 41 lines a frame against Samus's 3.4, of which 34.5 drew his
"HP" and "MP" labels pixel by pixel and 4.7 his HP digits, every frame. Built: the labels from precomputed masks,
the HP block only when it may differ from the screen.

soma-lag   the playtest image (make samus-mode's options) with SOMA_PROF (soma.c, soma_gfx.c, hud.c, life.c: scanline
  stamps; test images only). New as Soma, the station, Nightmare's room (Sector 5 room 20) by its door 58, RIGHT 60
  frames, Nightmare up (its pose 0x3A). His HP kept full.
  hud    the label tiles (OBJ 0x50-0x52, 0x58-0x59) hold what put_glyph's rule draws with the sampled colours (worked out
         here from the glyphs, as tools/spikes/soma-bosses/hud_labels.py); his HP set to 1234, 5, 9999: the digit
         tiles 0x71-0x74 hold Fusion's energy digits (read from the image), leading zeros blank; then tiles 0x71 and
         0x74 overwritten with HP unchanged (as a reload of the HUD's graphics would): drawn again within 2 frames.
  frame  300 frames (still 60, LEFT 60, RIGHT 60, B 3 frames in 12 for 120): no lag frame (emulator frames against
         gFrameCounter16Bit), his HUD's mean within HUD_BUDGET lines (measured 4.9; Samus's own HUD 3.4).
Mutations (SOMA_LAG_MUTATE): slow (SOMA_MUT_HUD_SLOW: the labels by put_glyph and the HP block every frame, as
before) fails frame; stale (SOMA_MUT_HUD_STALE: the screen is not looked at before the HP block is skipped) fails hud.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import soma_boss as B

import sram_trace as T  # noqa: E402

PROF_END = 0x03006D70           # life.c / hud.c / soma_gfx.c under SOMA_PROF: +0 the in-game frame's last line,
                                # +2 HudDraw's first, +8 its last (lane B's round-5 range, test images only)
FC16 = 0x03000002               # mf gFrameCounter16Bit
BOX = 0x03006130                # hud.c mailbox: +6 the labels' colours (outline | fill << 4)
VRAM_OBJ = 0x06010000
ENERGY_DIGITS = 0x083E7F1C      # symbols.txt sa_sEnergyDigitsGfx (Fusion, every base): a 32-byte tile per digit
HUD_BUDGET = 6.0                # his HUD's mean lines a frame (measured 4.9 after; 41 before; Samus's 3.4)
MUTATIONS = {"slow": "SOMA_MUT_HUD_SLOW", "stale": "SOMA_MUT_HUD_STALE"}
GLYPHS = {"H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11], "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
          "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11]}
LABELS = ((0x50, "H", 1), (0x51, "P", 0), (0x58, "M", 1), (0x59, "P", 0))


def glyph_tile(g, x0, o, f):
    """hud.c put_glyph's rule (the round-4 code, kept under SOMA_MUT_HUD_SLOW): a one-pixel outline in colour o
    around the glyph, then its fill in f; 32 bytes of 4bpp."""
    px = [[0] * 8 for _ in range(8)]
    for y in range(1, 8):
        for x in range(5):
            if g[y - 1] & (0x10 >> x):
                for dy in range(3):
                    for dx in range(3):
                        yy, xx = y + dy - 1, x0 + x + dx - 1
                        if 0 <= yy < 8 and 0 <= xx < 8 and not px[yy][xx]:
                            px[yy][xx] = o
    for y in range(1, 8):
        for x in range(5):
            if g[y - 1] & (0x10 >> x) and x0 + x < 8:
                px[y][x0 + x] = f
    return b"".join(sum(px[y][x] << (4 * x) for x in range(8)).to_bytes(4, "little") for y in range(8))


def tile(t, n):
    return bytes(t.mem(VRAM_OBJ + n * 32, 32))


def soma_lag(check="soma-lag"):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_LAG_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SOMA_LAG_MUTATE %r" % mut]}
    defs = {"SOMA_PROF": 1}
    if mut:
        defs[MUTATIONS[mut]] = 1
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("soma-lag" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defs, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    try:
        B.to_station(t, p, P, want)
        res["room"] = B.warp(t, 5, 58)
        want(res["room"] == [5, 20], "the warp did not reach Sector 5 room 20: %r", res["room"])
        B.hold(t, "RIGHT", 60)
        up = None
        for i in range(0, 1500, 10):
            n = B.find(t, B.NIGHTMARE)
            if n and n["pose"] == 0x3A:
                up = i
                break
            t.write(B.SOMA_HP, 16, 9999)
            t.run(10)
        res["nightmare_up_after"] = up
        want(up is not None, "start: Nightmare did not rise: %r", B.find(t, B.NIGHTMARE))
        hud_step(t, want, res)
        frame_step(t, want, res)
        t.shot(os.path.join(out, "end.png"))
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def hud_step(t, want, res):
    t.write(B.SOMA_HP, 16, 9999)
    t.run(2)
    cols = t.read(BOX + 6, 8)
    o, f = cols & 15, cols >> 4
    bad = [hex(n) for n, g, x0 in LABELS if tile(t, n) != glyph_tile(GLYPHS[g], x0, o, f)]
    if tile(t, 0x52) != bytes(32):
        bad.append("0x52")
    h = res["hud"] = {"colours": [o, f], "labels_wrong": bad}
    want(o and not bad, "hud: the label tiles are not put_glyph's (colours %r): %r", [o, f], bad)
    digits = [bytes(t.mem(ENERGY_DIGITS + d * 32, 32)) for d in range(10)]

    def shown(hp):
        s = "%4d" % hp
        return [bytes(32) if c == " " else digits[int(c)] for c in s]

    h["values"] = {}
    for hp in (1234, 5, 9999):
        t.write(B.SOMA_HP, 16, hp)
        t.run(2)
        got = [tile(t, 0x71 + k) for k in range(4)]
        ok = got == shown(hp)
        h["values"][hp] = ok
        want(ok, "hud: HP %d is not shown in tiles 0x71-0x74 as Fusion's digits, leading zeros blank", hp)
    # as a reload of the HUD's graphics would: two of his digit tiles overwritten, his HP unchanged
    t.write(VRAM_OBJ + 0x71 * 32, 32, 0x12345678)
    t.write(VRAM_OBJ + 0x74 * 32, 32, 0)
    t.write(VRAM_OBJ + 0x74 * 32 + 4, 32, 0)
    t.run(2)
    got = [tile(t, 0x71 + k) for k in range(4)]
    h["redrawn_after_overwrite"] = got == shown(9999)
    want(h["redrawn_after_overwrite"], "hud: his HP digits were overwritten and not drawn again within 2 frames")


def frame_step(t, want, res):
    rows, fc0, n = [], t.read(FC16, 16), 0
    for name, k, m in (("still", "none", 60), ("left", "LEFT", 60), ("right", "RIGHT", 60), ("swing", "B", 120)):
        for i in range(m):
            t.write(B.SOMA_HP, 16, 9999)
            t.keys(k if k != "B" or i % 12 < 3 else "none")
            f0 = t.read(FC16, 16)
            t.run(1)
            n += 1
            if t.read(FC16, 16) != f0:
                e = t.mem(PROF_END, 16)
                rows.append((e[0], (e[8] - e[2]) % 228))
    t.keys("none")
    lag = n - ((t.read(FC16, 16) - fc0) & 0xFFFF)
    hud = [h for _, h in rows]
    spare = sorted(160 - e for e, _ in rows if e < 160)
    f = res["frame"] = {"frames": n, "lag": lag, "hud_mean": round(sum(hud) / max(1, len(hud)), 2),
                        "hud_max": max(hud or [0]),
                        "spare_mean": round(sum(spare) / max(1, len(spare)), 1), "spare_least": spare[:1]}
    want(lag == 0 and f["hud_mean"] <= HUD_BUDGET,
         "frame: %d lag frames in %d, or his HUD took %.2f lines a frame (budget %.1f): %r", lag, n, f["hud_mean"],
         HUD_BUDGET, f)


CHECKS = {"soma-lag": soma_lag}
