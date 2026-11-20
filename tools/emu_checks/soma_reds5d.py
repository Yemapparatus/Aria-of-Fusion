"""Lane O4, round 5 (docs/design/m8-soma-souls.md 40.15 on): part 2 of the red souls, continued (soma-reds5c's
session and helpers; a session of its own so that each stays well inside the tracer's minute).

soma-reds5d      vanilla base; the soma-life image (hero units, hero-probe); soma-reds5c's session (room 21, he faces left).
  D  Dryad (40.15): its flight from 20 px in front and 26 up, 1 px a frame forward, -2 up and 0.125 down a frame (each
     axis capped at 4) is Aria's arithmetic (Aria's measured places); his HP held low and not refilled: the sprite on its
     path is hit (h), it holds on at its place against the sprite as the sprite moves from h + 1, heals him 8 HP with
     Aria's 0xD5 on h + 2 and on the frame after each later hit, the hits every 21 frames; its animation ends 162 frames
     after the hit, it blinks 16 and is gone after h + 179.
  B  Biphron (40.16), on a whole floor: the unseen runner from 20 px in front on the floor, 0.5 px + 1/16 a frame to 2
     (Aria's -20.8125 on frame 0), its fires left at its whole pixel on frames 0, 8, ... 64 (their offsets in its side
     state), 0xD9 on frame 8, the last fire gone after frame 110 (Aria's); the sprite at the first fire hit again every
     13 frames (round 6, Aria measured: m8-soma-souls.md 41.5). A wall before it turns the runner round.
  E  Nemesis (40.17): at his whole pixel, 8 px up and rising a pixel a frame to 38; its blink from frame 299 (shown on
     odd frames from then), gone after 329 (Aria's); 0x97.
  Y  Kyoma Demon (40.18): at his whole pixel; its affine entries' matrix Aria's measured (pa 32767 on frame 0, 2621, ...,
     256 on 16, ..., 2621 on 31: its width), hidden from frame 32, when Fusion's invincibility timer is set to 187; the
     sprite then kept on him (not frozen) for 100 frames takes nothing of his HP; gone after 211 (Aria's).
  C  Chronomage (40.19): 48 px above his whole pixel; its matrices Aria's measured (4096, 2048, ... 256 from 16; 292 on
     301, 409 on 305, 2048 on 313, 32767 from 317); its stop's end on frame 299, gone after 331 (Aria's); 0x19D and the
     tick 0x16E from frame 12, stopped at the end.
soma-reds5d-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS5D_MUTATE), each must make the check fail:
  dryadloose  REDS_MUT_DRYAD_LOOSE: the Dryad flies on through what it hit (D fails).
  dryadnoheal REDS_MUT_DRYAD_NO_HEAL: it heals nothing (D fails).
  biphturn    REDS_MUT_BIPH_NO_TURN: a wall does not turn the Biphron's runner (B fails).
  nemendless  REDS_MUT_NEM_ENDLESS: Nemesis never ends (E fails).
  kyonone     REDS_MUT_KYO_NONE: Kyoma Demon makes him invincible for nothing (Y fails).
"""
import json
import os

from . import _common as C
from .soma_souls_red import keep_on, hold_him, clear_slots, him, s16, SOMA_S, SOMA_MP, CMB, SPEAR0, ENEMY, BG1X, BG1Y
from .soma_life import INVINC
from .soma_reds5 import throw, oam_all, slots, SND_LAST
from .soma_reds5c import (track, keep_at, floor_value, Cells, common, wait_still, session as session_c, GFX, SONG)

MUTS = {"dryadloose": "REDS_MUT_DRYAD_LOOSE", "dryadnoheal": "REDS_MUT_DRYAD_NO_HEAL",
        "biphturn": "REDS_MUT_BIPH_NO_TURN", "nemendless": "REDS_MUT_NEM_ENDLESS", "kyonone": "REDS_MUT_KYO_NONE"}
DRYAD, BIPHRON, NEMESIS, KYOMA, CHRONO = 33, 37, 52, 54, 55
K_DRYAD, K_BIPHRON, K_NEMESIS, K_KYOMA, K_CHRONO = 0x2F, 0x30, 0x31, 0x32, 0x33
GFX.update({DRYAD: 13, BIPHRON: 15, NEMESIS: 21, KYOMA: 27, CHRONO: 1})
SONG.update({DRYAD: 0xE5, BIPHRON: 0x1A4, NEMESIS: 0x97, KYOMA: 0x97, CHRONO: 0x19D})
S_HP, S_MAXHP = 0x03006030, 0x03006128
SIDE_TRAIL, SIDE_FRAC = 0x03006600, 0x03006630
# Aria, measured (red_soul.py, thrown left), relative to his whole pixel
DRYAD_ARIA = {0: (-21.0, -27.875), 1: (-22.0, -29.625), 20: (-41.0, -39.125), 48: (-69.0, 29.0)}
BIPH_ARIA = {0: -20.5625, 1: -21.1875, 2: -21.875, 8: -27.3125}
BIPH_LAST = 110
NEM_BLINK, NEM_LAST = 299, 329
KYO_MTX = {1: 32767, 2: 2621, 14: 268, 15: 261, 16: 258, 17: 256, 18: 258, 30: 885, 31: 1337, 32: 2621}
KYO_HIDE, KYO_LAST, KYO_TIMER = 32, 211, 187
CHR_MTX = {1: 4096, 2: 2048, 14: 292, 15: 273, 16: 256, 100: 256, 302: 292, 306: 409, 310: 682, 314: 2048, 318: 32767}
CHR_END, CHR_LAST, CHR_TICK = 299, 331, 12


def throw_free(p, soul, mp, frames, keep, hp=None):
    """UP+B as soma_reds5's throw, but his HP not held (only Fusion's invincibility timer): per frame the slots, the
    sprite's health drop, his HP, OAM in row 2, the song started last."""
    t = p.t
    clear_slots(t)
    t.write(CMB + 5, 8, soul)
    t.write(SOMA_MP, 16, mp)
    if hp is not None:
        t.write(S_HP, 16, hp)
    for _ in range(4):
        t.write(INVINC, 8, 60)
        keep()
        t.run(1)
    hx, hy = him(t)
    mp0 = t.read(SOMA_MP, 16)
    rows = []
    t.keys("UP+B")
    for f in range(frames):
        if f == 2:
            t.keys("none")
        t.write(INVINC, 8, 60)
        keep()
        h0 = t.read(ENEMY + 0x14, 16)
        t.run(1)
        rows.append({"f": f, "sl": slots(t), "hit": h0 - t.read(ENEMY + 0x14, 16), "hp": t.read(S_HP, 16),
                     "snd": t.read(SND_LAST, 16), "mp": t.read(SOMA_MP, 16), "oam": oam_all(t)})
    return hx, hy, mp0, rows


def part_d(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {6: None}
    _, _, mp0, rows = throw(p, DRYAD, 120, 45, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "D", DRYAD, mp0, rows, tiles, K_DRYAD)
    got = track(rows, K_DRYAD)
    got = got.get(next(iter(got), None), {})
    x, y, vy, bad = (hx - 20) * 1024, (hy - 26) * 1024, -2048, []
    for f in range(45):
        vy = min(vy + 128, 4096)
        x -= 1024
        y += vy
        if f in got and (got[f]["x"], got[f]["y"]) != (x, y):
            bad.append(f)
        if f in DRYAD_ARIA:
            want(abs(x / 1024 - hx - DRYAD_ARIA[f][0]) < 1e-9 and abs(y / 1024 - hy - DRYAD_ARIA[f][1]) < 1e-9,
                 "D: the rule is not Aria's measured place on frame %d", f)
    r["flight"] = bad[:3]
    want(got and not bad, "D: its flight is not Aria's arithmetic: %r", bad[:3])
    wait_still(t, 20)
    maxhp = t.read(S_MAXHP, 16)
    move = [0]

    def keep():
        hx2, hy2 = him(t)
        keep_on(t, (hx2 - 31 - move[0]) * 4, (hy2 - 40) * 4)
        t.write(ENEMY + 0x32, 8, 30)
        t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))
        if any(t.read(SPEAR0 + 0x18 * k, 8) == K_DRYAD and (t.read(SPEAR0 + 0x18 * k + 12, 32) >> 24 & 15) == 2
               for k in range(6)):
            move[0] += 1 if move[0] < 30 else 0
    hp0 = max(maxhp - 100, 1)
    _, _, _, rows = throw_free(p, DRYAD, 120, 230, keep, hp=hp0)
    got = track(rows, K_DRYAD)
    got = got.get(next(iter(got), None), {})
    hits = [q["f"] for q in rows if q["hit"]]
    h = hits[0] if hits else None
    heals = [(q["f"], q["hp"] - p_["hp"]) for p_, q in zip(rows, rows[1:]) if q["hp"] > p_["hp"]]
    r["hold"] = {"hits": hits[:10], "heals": heals[:10], "last": max(got, default=None), "maxhp": maxhp, "hp0": hp0}
    want(h is not None and len(hits) >= 6 and all(b - a == 21 for a, b in zip(hits, hits[1:])),
         "D: the sprite was not hit, then again every 21 frames: %r", hits[:8])
    exp = ([h + 2] + [g + 1 for g in hits[1:]]) if h is not None else []
    want(h is not None and [f for f, _ in heals] == [f for f in exp if f < 230][:len(heals)] and len(heals) >= 6
         and all(v == 8 for _, v in heals), "D: it did not heal 8 HP on h + 2 and the frame after each later hit: %r",
         (heals[:8], exp[:8]))
    want(h is not None and all(rows[f]["snd"] == 0xD5 for f, _ in heals[:3]), "D: not 0xD5 as it heals: %r",
         [(f, hex(rows[f]["snd"])) for f, _ in heals[:3]])
    if h is not None:
        held = [(f, s["x"] >> 10) for f, s in sorted(got.items()) if f > h + 1 and (s["vy"] >> 24 & 15) == 2][:60]
        r["hold"]["moved"] = held[:1] + held[-1:]
        want(len(held) > 20 and held[0][1] - held[-1][1] == min(held[-1][0], h + 31) - held[0][0],
             "D: held, it does not follow the sprite: %r", r["hold"]["moved"])
        want(max(got) == h + 179, "D: its animation, blink and end not 179 frames after the hit (Aria's as read): %r",
             (h, max(got)))
    wait_still(t, 30)
    return r


def biph_rule(hx, frames):
    x, v, out = (hx - 20) * 1024, 512, {}
    for f in range(frames):
        v = min(v + 64, 2048)
        x -= v
        out[f] = x
    return out


def part_b(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 200) // 16, hx // 16 + 2)], fv)
    cells.put([(c, frow - j) for c in range((hx - 200) // 16, (hx - 16) // 16) for j in (1, 2)], 0)   # (no wall)
    tiles = {12: None, 60: None}
    _, _, mp0, rows = throw(p, BIPHRON, 120, 116, keep_at(t, -22, -10), tiles_at=tiles)
    common(p, img, want, "B", BIPHRON, mp0, rows, tiles, K_BIPHRON)
    tr = track(rows, K_BIPHRON)
    k = next(iter(tr), None)
    got = tr.get(k, {})
    rule = biph_rule(hx, 65)
    bad = [f for f in rule if f not in got or got[f]["x"] != rule[f] or got[f]["y"] != (frow * 16 - 1) * 1024]
    offs = list(t.mem(SIDE_TRAIL + 8 * (k or 0), 8)) + [t.read(SIDE_FRAC + 2 * (k or 0), 8)]
    offs = [o - 256 if o > 127 else o for o in offs]
    want_offs = [(rule[8 * i] >> 10) - (hx - 20) for i in range(9)]
    r["prof"] = [q["prof"] for q in rows[10:40:3]]
    r["B"] = {"bad": bad[:3], "last": max(got, default=None), "offs": offs, "want": want_offs,
              "snd8": hex(rows[8]["snd"]), "dealt": [(q["f"], q["hit"]) for q in rows if q["hit"]]}
    want(not bad and max(got, default=None) == BIPH_LAST, "B: the runner is not Aria's, or the last fire not gone "
         "after %d: %r", BIPH_LAST, r["B"])
    want(all(abs(rule[f] / 1024 - hx - x) < 1e-9 for f, x in BIPH_ARIA.items()),
         "B: the rule is not Aria's measured places")
    want(offs == want_offs, "B: its fires not left where the runner was on frames 0, 8, ... 64: %r", (offs, want_offs))
    want(rows[8]["snd"] == 0xD9, "B: not 0xD9 as a fire is left: %r", r["B"]["snd8"])
    hits = [f for f, h in r["B"]["dealt"]]
    want(len(hits) >= 2 and all(b - a == 13 for a, b in zip(hits, hits[1:])),
         "B: the sprite at its first fire not hit again every 13 frames (Aria's, round 6 41.5): %r", r["B"]["dealt"])
    wait_still(t, 20)
    # a wall a little before it: the runner turns round
    wc = ((hx - 50) // 16, frow - 1)
    cells.put([wc], fv)
    _, _, _, rows = throw(p, BIPHRON, 120, 60, keep_at(t, 100, -100))
    cells.back()
    got = track(rows, K_BIPHRON)
    got = got.get(next(iter(got), None), {})
    xs = [s["x"] for f, s in sorted(got.items()) if f < 64]
    back = [i for i in range(1, len(xs)) if xs[i] > xs[i - 1]]
    r["turn"] = {"first_back": back[:1], "n": len(xs)}
    want(back and min(x >> 10 for x in xs) - 5 > wc[0] * 16 + 15 - 1, "B: a wall did not turn the runner: %r", r["turn"])
    wait_still(t, 60)
    return r


def part_e(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {20: None}
    _, _, mp0, rows = throw(p, NEMESIS, 120, 335, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "E", NEMESIS, mp0, rows, tiles, K_NEMESIS)
    got = track(rows, K_NEMESIS)
    got = got.get(next(iter(got), None), {})
    bad = [f for f, s in got.items() if (s["x"], s["y"]) != (hx * 1024, (hy - 8 - min(f + 1, 30)) * 1024)]
    blink = next((f for f, s in sorted(got.items()) if (s["vy"] >> 24 & 15) == 2), None)
    shown = [q["f"] - 1 for q in rows[1:] if q["oam"]]
    r["E"] = {"bad": bad[:3], "blink": blink, "last": max(got, default=None),
              "blink_shown": [f for f in shown if f >= NEM_BLINK][:5]}
    want(not bad and blink == NEM_BLINK and max(got, default=None) == NEM_LAST,
         "E: not at his whole pixel rising to 38 px up, blinking from %d and gone after %d (Aria's): %r", NEM_BLINK,
         NEM_LAST, r["E"])
    want(all(((f - NEM_BLINK) & 1) == 1 for f in shown if NEM_BLINK <= f <= NEM_LAST)
         and all(f in shown for f in range(0, NEM_BLINK)), "E: not shown to %d, then on odd frames from its blink: %r",
         NEM_BLINK, r["E"]["blink_shown"])
    wait_still(t, 20)
    return r


def part_y(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {10: None}
    # (to its hiding frame only: throw holds his invincibility timer at 60 before each frame)
    _, _, mp0, rows = throw(p, KYOMA, 120, KYO_HIDE + 1, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "Y", KYOMA, mp0, rows, tiles, K_KYOMA)
    timer = t.read(INVINC, 8)
    got = track(rows, K_KYOMA)
    k = next(iter(got), None)
    got = got.get(k, {})
    idx = 31 - (k or 0)
    mt = {f: rows[f]["mtx"].get(idx, [0])[0] for f in KYO_MTX}
    aff = [f for f in range(1, KYO_HIDE + 1) if not rows[f]["oam"] or any(e[5] != -1 for e in rows[f]["oam"])]
    r["Y"] = {"mtx": mt, "aff": aff[:3], "bad": [f for f, s in got.items()
                                                 if (s["x"], s["y"]) != (hx * 1024, hy * 1024)][:3]}
    want(mt == KYO_MTX and not aff, "Y: its affine entries' matrix is not Aria's measured width: %r", (mt, aff))
    # the frame it is hidden it sets Fusion's invincibility timer (Fusion counts it down on the same frame or the next)
    r["Y"]["timer_after"] = timer
    want(KYO_TIMER - 2 <= timer <= KYO_TIMER, "Y: Fusion's invincibility timer not set to %d: %r", KYO_TIMER, timer)
    # the sprite kept on him (not frozen) for 100 frames: no HP lost
    hp0 = t.read(S_HP, 16)
    lost = []
    for f in range(100):
        hx2, hy2 = him(t)
        keep_on(t, hx2 * 4, (hy2 - 16) * 4)
        t.write(ENEMY + 0x14, 16, 500)
        t.run(1)
        if f == 0:
            r["Y"]["oam_hidden"] = oam_all(t)               # (drawn on frame 32: hidden)
        if t.read(S_HP, 16) < hp0:
            lost.append(f)
    r["Y"]["lost"] = lost[:3]
    want(not r["Y"]["oam_hidden"] and not r["Y"]["bad"], "Y: not at his whole pixel and hidden from frame %d: %r",
         KYO_HIDE, r["Y"])
    want(not lost, "Y: the sprite on him took HP while he was invincible: %r", lost[:3])
    for f in range(KYO_LAST - KYO_HIDE - 100 + 4):
        keep_at(t, 100, -100)()
        hold_him(t)
        t.run(1)
    r["Y"]["after"] = [s["on"] for s in slots(t)]
    want(K_KYOMA not in r["Y"]["after"], "Y: not gone after frame %d: %r", KYO_LAST, r["Y"]["after"])
    wait_still(t, 30)
    return r


def part_c(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {30: None}
    _, _, mp0, rows = throw(p, CHRONO, 120, 336, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "C", CHRONO, mp0, rows, tiles, K_CHRONO)
    got = track(rows, K_CHRONO)
    k = next(iter(got), None)
    got = got.get(k, {})
    idx = 31 - (k or 0)
    mt = {f: rows[f]["mtx"].get(idx, [0])[0] for f in CHR_MTX}
    end = next((f for f, s in sorted(got.items()) if (s["vy"] >> 24 & 15) == 2), None)
    bad = [f for f, s in got.items() if (s["x"], s["y"]) != (hx * 1024, (hy - 48) * 1024)]
    ticks = [q["f"] for q, q0 in zip(rows[1:], rows) if q["snd"] == 0x16E and q0["snd"] != 0x16E]
    r["C"] = {"mtx": mt, "end": end, "last": max(got, default=None), "bad": bad[:3], "ticks": ticks[:3]}
    want(mt == CHR_MTX, "C: its matrices are not Aria's measured scale: %r", mt)
    want(not bad and end == CHR_END and max(got, default=None) == CHR_LAST,
         "C: not 48 px above him, its stop ended on %d and gone after %d (Aria's): %r", CHR_END, CHR_LAST, r["C"])
    want(ticks[:1] == [CHR_TICK], "C: the tick 0x16E not started on frame %d: %r", CHR_TICK, ticks[:3])
    wait_still(t, 20)
    return r


PARTS = [("D", part_d), ("B", part_b), ("E", part_e), ("Y", part_y), ("C", part_c)]


def soma_reds5d(check="soma-reds5d", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS5D_MUTATE", "")
    name = "soma-reds5d" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    if os.environ.get("SOMA_REDS5D_PROF"):          # (a measurement, not the check: the frame's scanlines recorded)
        defs["SOMA_PROF"] = 1
        name += "-prof"
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    parts = os.environ.get("SOMA_REDS5D_PARTS", "")
    res.update(session_c(img, out, want, parts.split(",") if parts else None, PARTS))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds5d": soma_reds5d,
          "soma-reds5d-mars-demo": lambda: soma_reds5d("soma-reds5d-mars-demo", "mars-demo")}
