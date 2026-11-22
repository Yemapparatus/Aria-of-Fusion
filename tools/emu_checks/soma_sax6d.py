"""The SA-X's Soma, the final playtest batch (docs/design/m12-sax-soma.md 17; lane S; src/soma/mirror.c): the lead's
note of 2026-11-21, "Mimic Soma has a habit of flying up really high offscreen and then dropping directly on the player
with an attack without warning, doing pretty unavoidable damage. Curb this behavior please". The start is
tools/emu_checks/soma_sax.py's (the Soma mode's image on the MARS base, New as SOMA, go mode, the Operations Deck, the
ledge, the floor; the mirror comes), with what the lead's full save gives (m12 15.5): Death's Sickle (Aria's weapon 39,
its long swing reaching over the mirror's head) and all five of his ability souls on (the back-dash, the slide, Malphas,
Kicker Skeleton, the Hippogryph); the mirror copies them. His blue soul is the Giant Bat.

soma-sax-air
  appear    The mirror wears his abilities (struct Mir +0xA: 0x1F).
  hover     Once it has landed he stands in the arena's column (blocks 23-26, open from the floor to the ceiling), R (the
            Giant Bat), UP 70 frames (2 px a frame), then hovers there, 147 px over the floor (his MP, HP and
            invincibility kept up): the camera stands still. Below him the mirror jumps, takes Malphas's second jump and
            its Hippogryph (Aria's -10 px a frame, a rise of about 216 px; the old mirror's left the screen's top by 55-58
            px). Over 600 frames or two Hippogryphs: it took at least one; on every frame its whole body is on the screen
            (its feet at least BODY_TOP 36 px under the top: its tallest picture over its feet, measured), on every frame
            it rose its feet stay at or under the line (40 px under the top: BODY_TOP and the 4 px margin), and a
            Hippogryph's rise was stopped at the line (struct Ma +4, and its feet then exactly 40 px under the top).
  kick      The bat ends (R) and he stands on the floor (the camera on the floor: the screen's top 111.75 px over it);
            whenever the mirror stands within 48 px he is put 100 px from it (soma-sax-kick's rig), his HP kept up. Up to
            2,000 frames, until it has dive-kicked him and begun an air swing from above: each kick and each air swing it
            began with its feet over his head came after TELL_T 16 frames held still in the air (its state MS_TELL, its
            place unchanged, the kick drawn in Aria's 38, the kick's side the one it faced), and before that its whole
            body had been on the screen at least SEEN_MIN 16 frames; the kick then goes as Aria's (4 px a frame across);
            its kick plan's jumps were let go of at the line (struct Ma +7) and on every frame it rose its feet stayed at
            or under the line (frames its head was over the top are recorded, not judged: it may stand on the arena's
            platforms, 176 px over the floor, which are over the screen while he is on the floor). The frames from each tell's first frame to the kick's hit are recorded (his own kick from
            the top of his double jump lands in 12-13 frames: tools/spikes/sax-soma/air_reach.py hiskick).
Mutation (SOMA_SAX_MUTATE): air (SOMA_MUT_MIRROR_AIR_OLD: no line, no wait to be seen, no tell) fails hover and kick.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import soma_boss as B
from . import soma_sax as X

import sram_trace as T  # noqa: E402

MUT = {"air": "SOMA_MUT_MIRROR_AIR_OLD"}
MA = 0x03006D34                         # mirror.c struct Ma: +0 seen, +3 lineOn, +4 capped, +6 tells, +7 cuts, +A lineY
BG1 = 0x03001228                        # mf gBg1XPosition, gBg1YPosition (sub-pixels): the screen's left and top
SAMUS = 0x03001244                      # mf gSamusData: +0x16 x, +0x18 y, +0x26 the draw distance top
BAT = 0x03006380                        # soma.c struct Bat: +0 phase (2 flying)
ABIL_ALL = 0x1F                         # soma.c +0x22: back-dash 1, slide 2, Malphas 4, Kicker Skeleton 8, Hippogryph 0x10
GIANT_BAT = 2                           # the blue soul's byte (combat.c struct Guard +1)
DEATHS_SICKLE = 39                      # Aria's weapon 39 (class 1, ATK + STR 130: the full save's best, m12 15.5)
COLUMN = (1600, 1855)                   # the arena's column, blocks 23-26 (open from the floor to the ceiling)
BAT_UP = 70                             # frames of UP as the bat: 140 px
BODY_TOP, LINE = 36, 40                 # mirror.c BODY_TOP (px), and the line: BODY_TOP + CAP_MARGIN
SEEN_MIN, TELL_T = 16, 16               # mirror.c
MS_ATTACK, MS_KICK, MS_TELL = 2, 6, 8
AN_KICK_FAST = 38
DK_VX = 4096


def ma(t):
    m = bytes(t.mem(MA, 12))
    return {"seen": m[0], "tell": m[1], "tellKind": m[2], "lineOn": m[3], "capped": m[4] | m[5] << 8,
            "tells": m[6], "cuts": m[7], "held": m[8], "noRoom": m[9], "lineY": m[10] | m[11] << 8}


def row(t):
    """One frame: the mirror (struct Mir), the screen (gBg1X/YPosition), him (gSamusData), struct Ma, life.c's hits."""
    m = bytes(t.mem(X.MIR, 0x200))
    g = bytes(t.mem(BG1, 4))
    sd = bytes(t.mem(SAMUS, 0x2C))
    u16 = lambda b, o: b[o] | b[o + 1] << 8
    s32 = lambda o: struct.unpack_from("<i", m, o)[0]
    q = {"bgx": u16(g, 0), "bgy": u16(g, 2), "hx": u16(sd, 0x16), "hy": u16(sd, 0x18),
         "hdt": struct.unpack_from("<h", sd, 0x26)[0], "mx": s32(0xC) >> 8, "my": s32(0x10) >> 8, "vx": s32(0x14),
         "vy": s32(0x18), "st": m[0xB], "gr": m[0x1E], "right": m[0x1F], "anim": m[0x20], "hippoUsed": m[0xAE],
         "hippos": u16(m, 0xB0), "airSwings": u16(m, 0x7E), "kicks": m[0x1FE], "kickHits": m[0x1FF],
         "hits": t.read(X.LIFE + 6, 8), "ma": ma(t)}
    q["feet_sy"] = (q["my"] - q["bgy"]) / 4.0       # its feet on the screen, px under the top
    q["x_sx"] = (q["mx"] - q["bgx"]) / 4.0
    return q


def whole_on_screen(q):
    return q["feet_sy"] - BODY_TOP >= 0 and q["feet_sy"] <= 160 and 0 <= q["x_sx"] <= 240


def line_kept(rows):
    """Frames it rose with its feet over the line (40 px under the screen's top), and frames its head was over the top."""
    rose = [(b["i"], b["feet_sy"]) for a, b in zip(rows, rows[1:]) if b["my"] < a["my"] and b["feet_sy"] < LINE]
    head = [(q["i"], q["feet_sy"]) for q in rows if q["feet_sy"] < BODY_TOP]
    return rose, head


def keep_up(t, inv=True):
    t.write(X.SOMA_HP, 16, 9999)
    t.write(B.SOMA_MP, 16, 80)
    if inv:
        t.write(X.HERO_INV, 8, 30)


# ---- hover: its Hippogryph under a still screen ----
def hover(t, want, r):
    for i in range(300):                        # (until it has landed: its line applies from then)
        keep_up(t)
        t.run(1)
        if X.mir(t)["grounded"]:
            break
    t.write(B.F_X, 16, COLUMN[0])
    t.write(B.F_Y, 16, COLUMN[1])
    for k in ["none"] * 60 + ["R"] + ["none"] * 14 + ["UP"] * BAT_UP + ["none"] * 30:
        keep_up(t)
        t.keys(k)
        t.run(1)
    t.keys("none")
    phase = t.read(BAT, 8)
    rows, h0 = [], t.read(X.MIR + 0xB0, 16)        # (struct Mir +0xB0: Hippogryph rises)
    for i in range(600):
        keep_up(t)
        t.run(1)
        q = row(t)
        q["i"] = i
        rows.append(q)
        if q["hippos"] >= h0 + 2 and q["gr"]:
            break
    rose, head = line_kept(rows)
    taken = rows[-1]["hippos"] - h0 if rows else 0
    capped = rows[-1]["ma"]["capped"] - rows[0]["ma"]["capped"] if rows else 0
    apex = [q["feet_sy"] for a, q in zip(rows, rows[1:]) if q["hippoUsed"] and a["vy"] < 0 <= q["vy"]]
    r["hover"] = {"bat_phase": phase, "frames": len(rows), "bgy": sorted({q["bgy"] for q in rows}),
                  "his_y": sorted({q["hy"] for q in rows}), "hippos": taken, "capped": capped, "apex_feet_sy": apex,
                  "min_feet_sy": min(q["feet_sy"] for q in rows) if rows else None, "rose_over_line": rose[:8],
                  "head_over_top": head[:8], "frames_head_over_top": len(head)}
    want(phase == 2 and len(r["hover"]["bgy"]) == 1,
         "hover: the rig did not hold him still as the Giant Bat under a still camera: %r", r["hover"])
    want(taken >= 1, "hover: the mirror took no Hippogryph under him: %r", r["hover"])
    want(not head and not rose,
         "hover: the mirror's body left the screen's top or rose over the line (40 px under it): %r", r["hover"])
    want(capped >= 1 and apex and all(a == LINE for a in apex),
         "hover: its Hippogryph's rise was not stopped at the line (feet 40 px under the screen's top): %r", r["hover"])
    for i in range(12):                         # (the bat ends: R, and he lands)
        keep_up(t)
        t.keys("R" if i == 0 else "none")
        t.run(1)
    t.keys("none")


# ---- kick: its dive kick and its air swing from above, shown first ----
def told(rows, j, kind_anim=None):
    """The TELL_T rows before row j: its state MS_TELL, its place unchanged (and from the row before the tell), in
    kind_anim if given. Returns (ok, the frames its whole body was on the screen before the tell)."""
    a = j - TELL_T
    if a < 1:
        return False, 0
    tell = rows[a:j]
    ok = all(q["st"] == MS_TELL and q["my"] == rows[a - 1]["my"] and q["mx"] == rows[a - 1]["mx"] for q in tell)
    if kind_anim is not None:
        ok = ok and all(q["anim"] == kind_anim for q in tell)
    seen, k = 0, a - 1
    while k >= 0 and whole_on_screen(rows[k]):
        seen += 1
        k -= 1
    return ok, seen


def kick(t, want, r):
    for i in range(300):                        # (he has landed and the camera rests on the floor)
        keep_up(t)
        t.run(1)
        if t.read(0x03006002, 8) and i > 60:
            break
    t.write(B.F_X, 16, X.FLOOR[0])
    t.write(B.F_Y, 16, X.FLOOR[1])
    for i in range(150):
        keep_up(t)
        t.run(1)
    rows, c0 = [], (ma(t)["cuts"], X.mir(t)["kicks"])
    kicks, swings, done_at = [], [], None
    for i in range(2000):
        a = X.mir(t)
        hx = t.read(B.F_X, 16)
        if a["grounded"] and a["state"] == 0 and abs(a["x"] - hx) < 48 * 4:
            t.write(B.F_X, 16, a["x"] + 100 * 4 if a["x"] < X.MIDDLE else a["x"] - 100 * 4)
            t.write(B.F_Y, 16, X.FLOOR[1])
        keep_up(t, inv=False)
        t.keys("none")
        t.run(1)
        q = row(t)
        q["i"] = i
        rows.append(q)
        j = len(rows) - 1
        if j and q["kicks"] != rows[j - 1]["kicks"]:
            ok, seen = told(rows, j, AN_KICK_FAST)
            kicks.append({"i": i, "told": ok, "seen_before": seen, "vx": q["vx"], "facing_right": rows[j - 1]["right"],
                          "feet_sy": rows[j - 1]["feet_sy"], "hits0": rows[j - 1]["hits"], "hit_after": None})
        if j and q["airSwings"] != rows[j - 1]["airSwings"]:
            p = rows[j - 1]
            from_above = p["st"] == MS_TELL or p["my"] < p["hy"] + p["hdt"]
            ok, seen = told(rows, j)
            swings.append({"i": i, "from_above": from_above, "told": ok, "seen_before": seen,
                           "feet_sy": p["feet_sy"], "above_his_head_px": (p["hy"] + p["hdt"] - p["my"]) / 4.0})
        for k_ in kicks:
            if k_["hit_after"] is None and q["hits"] != k_["hits0"] and i - k_["i"] < 60:
                k_["hit_after"] = i - k_["i"]
        if done_at is None and any(k_["hit_after"] is not None for k_ in kicks) \
                and any(s["from_above"] for s in swings):
            done_at = i
        if done_at is not None and i >= done_at + 30:
            break
    rose, head = line_kept(rows)
    cuts = rows[-1]["ma"]["cuts"] - c0[0] if rows else 0
    r["kick"] = {"frames": len(rows), "kicks": kicks, "swings": swings, "cuts": cuts,
                 "bgy": sorted({q["bgy"] for q in rows})[:4], "rose_over_line": rose[:8], "head_over_top": head[:8],
                 "warning": [TELL_T + k_["hit_after"] for k_ in kicks if k_["told"] and k_["hit_after"] is not None]}
    want(kicks and any(k_["hit_after"] is not None for k_ in kicks),
         "kick: the mirror did not dive-kick him: %r", r["kick"])
    want(all(k_["told"] and k_["seen_before"] >= SEEN_MIN and abs(k_["vx"]) == DK_VX
             and (k_["vx"] > 0) == bool(k_["facing_right"]) for k_ in kicks),
         "kick: a kick was not shown first (%d frames still, after %d on the screen) or not Aria's after: %r", TELL_T,
         SEEN_MIN, kicks)
    above = [s for s in swings if s["from_above"]]
    want(above and all(s["told"] and s["seen_before"] >= SEEN_MIN for s in above),
         "kick: an air swing from above was not shown first (%d frames still, after %d on the screen): %r", TELL_T,
         SEEN_MIN, swings)
    want(cuts >= 1 and not rose,
         "kick: its jumps were not let go of at the line, or it rose over it: %r", r["kick"])


def run(check):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SAX_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {MUT[mut]: 1} if mut in MUT else None
    img, _ = C.build_variant(check + ("-mut-" + mut if defines else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defines, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        X.to_fight(t, p, P, want, res, weapon=DEATHS_SICKLE, abil=ABIL_ALL, blue=GIANT_BAT)
        if not problems and X.appear(t, want, res, weapon=DEATHS_SICKLE):
            m = X.mir(t)
            want(m["abil"] == ABIL_ALL, "appear: the mirror's abilities are %#x, not his %#x", m["abil"], ABIL_ALL)
            hover(t, want, res)
            kick(t, want, res)
        res["problems_play"] = P + p.violations
        res["ma_end"] = ma(t)
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def soma_sax_air(check="soma-sax-air"):
    return run(check)


CHECKS = {"soma-sax-air": soma_sax_air}
