"""Soma caught in a hatch as it shuts (the lead's play report of 2026-11-12: "Odd physics with hatch movement, I moved too
quickly after a hatch and got trapped between and softlocked"; docs/design/m3-heroes.md section 5).

soma-hatch-mars-demo   MARS demo base (the lead's image). Image: front end, hero units, hero-probe (as soma-life).
Each session: New as the hero, the probe's hand-over to Sector 1's save room 19 (s1-save-room), a swing or shot at its
left hatch, LEFT through it into room 21. Fusion starts closing room 21's hatch (block x 15) as he arrives; its blocks
stay passable for about 12 frames after the game resumes, then are solid.
  K  Soma, real keys only: RIGHT from the room change until he is back at x 946, then nothing: his slide stops him
     inside the closing hatch (the lead's case, reproduced: before the repair he was lifted up through it, up to 16 px a
     frame, to y 575, inside the walls above the room). Then LEFT for 20 frames.
  P  Soma put at x 1000 (right of the hatch block's middle) while it closes; nothing until it is shut; LEFT.
  Y  Samus the same at x 1000 and, in a fourth session, at 975: the yardstick, Fusion's own treatment of its hero in a
     shut hatch (measured 2026-11-12: never lifted, out by the nearer side).
Judged: K was really inside the hatch's block when it shut; neither hero ever rises above the floor (y never more than
2 px above where they stood); Soma leaves by the side Samus leaves by from the same side of the block's middle (left in
K and Samus at 975, right in P and Samus at 1000); after K he walks left in the room.
Mutation (SOMA_HATCH_MUTATE=lift, the build define SOMA_MUT_HATCH_LIFT, never in a shipping build): the old landing
code lifts him: K and P fail.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .soma_life import F_X, F_Y, SAVE_ROOM, Play

MUT_DEFINES = {"lift": "SOMA_MUT_HATCH_LIFT"}
SOMA = 0x03006000
HATCH = 0x03004DEC                # gHatchData (mf linker.ld), 6 x 4 bytes; the same on MARS (its free pool is above)
ROOM21, HATCH_BX, HATCH_BY = 21, 15, 35   # room 21's lower right-hand hatch, the one he comes through (another
#                                            hatch stands above it at the same x, block y 25)
BLOCK = 64                        # Fusion units per block (4 per px)
TO_HATCH = (("LEFT", 3), ("none", 10), ("B", 4), ("none", 60))


def hatch_state(t):
    """State of room 21's hatch at block x 15, y 35: 0 closed, 3 closing (None if not loaded)."""
    h = bytes(t.mem(HATCH, 24))
    for i in range(6):
        if h[4 * i] & 1 and h[4 * i + 2] == HATCH_BX and h[4 * i + 3] == HATCH_BY:
            return h[4 * i + 1] & 3
    return None


def session(img, out, tag, soma, plan, want):
    """plan: 'keys' (K) or an x to put the hero at while the hatch closes."""
    p = Play(img, out, "tmp-" + tag)
    t = p.t
    rows, res = [], {"tag": tag}
    try:
        p.new(soma=soma)
        p.wait_aria()
        if soma:
            block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
            want(p.put_record(block, 300, 20) is not None, "%s: the probe could not write his record", tag)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "%s: no lit Fusion frame", tag)
        p.keys(TO_HATCH)
        r0 = t.read(F.F_ROOM, 8)
        t.keys("LEFT")
        for _ in range(400):
            t.run(1)
            if t.read(F.F_ROOM, 8) != r0:
                break
        want(t.read(F.F_ROOM, 8) == ROOM21, "%s: not in room 21 (room %d)", tag, t.read(F.F_ROOM, 8))

        def row(k):
            rows.append({"k": k, "room": t.read(F.F_ROOM, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16),
                         "hatch": hatch_state(t), "unstuck": t.read(SOMA + 0x2A, 8)})

        if plan == "keys":
            t.keys("RIGHT")
            for _ in range(120):
                t.run(1)
                row("RIGHT")
                if rows[-1]["x"] >= 946 and rows[-1]["x"] < 1100:
                    break
        else:
            t.keys("none")
            for _ in range(50):                     # the room's fade-in; the game runs again, the hatch still closing
                t.run(1)
                row("none")
            t.write(F_X, 16, plan)
        t.keys("none")
        for _ in range(40):
            t.run(1)
            row("none")
        closing = [r for r in rows if r["hatch"] == 3]
        res["at_shut"] = closing[-1] if closing else None      # the last frame before it shut
        t.shot(os.path.join(out, "%s-shut.png" % tag))
        t.keys("LEFT")
        for _ in range(20):
            t.run(1)
            row("LEFT")
        t.keys("none")
        t.run(10)
        row("none")
        t.shot(os.path.join(out, "%s-end.png" % tag))
    finally:
        t.close()
    floor = rows[0]["y"] if rows else None
    in21 = [r for r in rows if r["room"] == ROOM21]
    res.update({"floor_y": floor, "min_y": min((r["y"] for r in in21), default=None),
                "last": rows[-1] if rows else None, "rows": rows})
    # where he went: left of the hatch block, right of it (or through the door into room 19)
    last = rows[-1] if rows else {}
    res["end_side"] = ("right" if last.get("room") != ROOM21 or last.get("x", 0) >= (HATCH_BX + 1) * BLOCK
                       else "left" if last.get("x", 0) < HATCH_BX * BLOCK else "inside")
    return res


def soma_hatch(check="soma-hatch-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_HATCH_MUTATE", "")
    name = "soma-hatch" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    k = session(img, out, "K", True, "keys", want)
    pr = session(img, out, "P", True, 1000, want)
    y1 = session(img, out, "Y1000", False, 1000, want)
    y9 = session(img, out, "Y975", False, 975, want)
    for s in (k, pr, y1, y9):
        res[s["tag"]] = {x: s[x] for x in s if x != "rows"}
        with open(os.path.join(out, "%s-rows.json" % s["tag"]), "w") as f:
            json.dump(s["rows"], f)
    shut = k.get("at_shut") or {}
    want(HATCH_BX * BLOCK - 24 < shut.get("x", 0) < HATCH_BX * BLOCK + 32,
         "K: he was not in the hatch, left of its middle, when it shut (%r): the case is not reached", shut)
    for s in (k, pr, y1, y9):
        want(s["min_y"] is not None and s["min_y"] >= s["floor_y"] - 8, "%s: lifted from y %r to %r in room 21",
             s["tag"], s["floor_y"], s["min_y"])
    want(y9["end_side"] == "left" and y1["end_side"] == "right", "Y: Samus left the shut hatch by %r from 975 and %r "
         "from 1000 (measured 2026-11-12: left and right)", y9["end_side"], y1["end_side"])
    want(k["end_side"] == y9["end_side"], "K: Soma (stopped at x %r, left of the block's middle) ended %r of the hatch, "
         "Samus from 975 %r", shut.get("x"), k["end_side"], y9["end_side"])
    want(pr["end_side"] == y1["end_side"], "P: from 1000 Soma left the shut hatch by %r, Samus by %r", pr["end_side"],
         y1["end_side"])
    kl = [r for r in k["rows"] if r["k"] == "LEFT"]
    want(len(kl) >= 2 and kl[0]["room"] == ROOM21 and kl[-1]["x"] <= kl[0]["x"] - 60,
         "K: he did not walk left after the hatch shut (x %r to %r)", kl[0]["x"] if kl else None,
         kl[-1]["x"] if kl else None)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-hatch-mars-demo": soma_hatch}
