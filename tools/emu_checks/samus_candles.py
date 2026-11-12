"""Samus breaks Aria's candles (the lead's decision of 2026-11-12, "Yes, she breaks them", and the second play report:
"Soul canisters and candles can't be broken"; src/samus/candles.c; docs/design/m3-heroes.md section 5).

samus-candles-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute.
  S  New as SAMUS, the real ride and crossing into 00-04, then 00-03 by Aria's room request under its candle (room x
     256; the candle hangs 79 px above the floor): UP+B, her beam straight up. The candle breaks (Aria's own candle
     update then removes it), and with her missiles full (the MP word is her missile count) the drop is money, which
     falls on her: Soma's gold rises. Then 00-03 again (the candle is back), her missiles poked to 5 of 10, UP+B: the
     drop is a heart (she jumps after it).
  N  New as SOMA in the same image, 00-03 under the same candle, his MP poked to 70 of 80: a jump and a swing break it
     (Aria's own hero, the yardstick).
Judged: S breaks the candle both times (it leaves the room's entity list) and collects the money; N breaks the same
candle (the yardstick: Aria's own hero, the same image). Not judged: what a heart gives her (it drifts as it falls, and
Aria's MP regeneration also reaches her missiles through the MP word; the largest one-frame rises are recorded).
Mutation (SAMUS_CANDLES_MUTATE=none, the build define SM_MUT_NO_CANDLES): her weapons break nothing: S fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import re
import subprocess
import sys

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

P0 = 0x020004E4
SB = 0x02035800
EQ = SB + 0x1310                  # her gEquipment in her swap buffer: +4 missiles, +6 max missiles
GOLD, MP, MAXMP = 0x02013290, 0x0201327C, 0x02013280
CAN = 0x0203F7A0                  # candles.c: +4 candles broken
CANDLE_ROOM, CANDLE_X = 3, 256


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def candle_fn():
    out = subprocess.check_output([sys.executable, os.path.join(C.projconfig.ROOT, "tools", "layout.py"), "aria",
                                   "0x08045EE0"], text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16) | 1


def candles(t, fn):
    return [e for e in range(0x1B, 0x49) if t.read(P0 + e * 0x84, 32) == fn]


def to_candle(p, t, samus):
    aria_room_request(t, 0, CANDLE_ROOM, CANDLE_X, 159)
    p.run(30)
    for _ in range(300):
        p.run(2)
        if t.read(0x02000064, 8) == 1 and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
            break
    p.run(40)


def new_entities(t, base):
    return sorted({t.read(P0 + e * 0x84, 32) for e in range(0x1B, 0x49)} - base - {0})


def keys(t, seq, watch=None):
    """Hold each key for its frames; with watch (address, bits), the largest one-frame rise of that value (a pickup
    lands on one frame; Aria's MP regeneration adds 1 at a time)."""
    best, last = 0, t.read(*watch) if watch else 0
    for k, n in seq:
        t.keys(k)
        for _ in range(n):
            t.run(1)
            if watch:
                v = t.read(*watch)
                best = max(best, v - last)
                last = v
    t.keys("none")
    t.run(10)
    return best


def session_s(img, out, fn, P):
    t = T.Tracer(img, os.path.join(out, "tmp-s"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "S: New as SAMUS")
        W.ride_in(p, P, "S: New")
        W.step_off_and_board(p, 0, P, "S: board")
        W.elevator_to_castle(p, P, "S: elevator -> 00-04")
        to_candle(p, t, True)
        g0, before = t.read(GOLD, 32), candles(t, fn)
        keys(t, (("UP", 6), ("UP+B", 4), ("UP", 20), ("none", 60)))   # the flame removes the candle in 40 frames
        res["money"] = {"candles_before": before, "candles_after": candles(t, fn), "gold": [g0, t.read(GOLD, 32)],
                        "broken": t.read(CAN + 4, 32), "missiles": t.read(EQ + 4, 16)}
        t.shot(os.path.join(out, "S-money.png"))
        to_candle(p, t, True)
        t.write(EQ + 4, 16, 5)
        t.run(4)
        m0, before = t.read(EQ + 4, 16), candles(t, fn)
        base = {t.read(P0 + e * 0x84, 32) for e in range(0x1B, 0x49)}
        keys(t, (("UP", 6), ("UP+B", 4), ("UP", 14)))
        drops = new_entities(t, base)
        # a heart floats down slowly, and the room's zombies may push her from under it: she jumps into it, as his
        # jump meets it in N
        jump = keys(t, (("A", 24), ("none", 140)), (EQ + 4, 16))
        res["heart"] = {"candles_before": before, "candles_after": candles(t, fn), "missiles": [m0, t.read(EQ + 4, 16)],
                        "broken": t.read(CAN + 4, 32), "largest_rise": jump, "drops": drops}
        t.shot(os.path.join(out, "S-heart.png"))
    finally:
        t.close()
    return res


def session_n(img, out, fn, P):
    t = T.Tracer(img, os.path.join(out, "tmp-n"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "N: New as SOMA")
        p.run(120)
        to_candle(p, t, False)
        t.write(MP, 16, 70)
        t.run(4)
        m0, before = t.read(MP, 16), candles(t, fn)
        base = {t.read(P0 + e * 0x84, 32) for e in range(0x1B, 0x49)}
        keys(t, (("A", 18), ("A+B", 2), ("none", 6)))
        drops = new_entities(t, base)
        jump = keys(t, (("none", 154),), (MP, 16))
        res["heart"] = {"candles_before": before, "candles_after": candles(t, fn), "mp": [m0, t.read(MP, 16)],
                        "max": t.read(MAXMP, 16), "largest_rise": jump, "drops": drops}
    finally:
        t.close()
    return res


def samus_candles(check="samus-candles-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CANDLES_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "none":
        opts["defines"] = {"SM_MUT_NO_CANDLES": 1}
    img, _ = C.build_variant("candles-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    fn = candle_fn()
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    s = session_s(img, out, fn, P)
    n = session_n(img, out, fn, P)
    res.update({"S": s, "N": n})
    sm, sh, nh = s.get("money") or {}, s.get("heart") or {}, n.get("heart") or {}
    want(sm.get("candles_before") and not sm.get("candles_after"), "S: her beam did not break the candle of 00-03 "
         "(candle slots before %r, after %r)", sm.get("candles_before"), sm.get("candles_after"))
    want(sm.get("gold") and sm["gold"][1] > sm["gold"][0], "S: no money collected with her missiles full (gold %r)",
         sm.get("gold"))
    want(sh.get("candles_before") and not sh.get("candles_after"), "S: the candle, back after the room was entered "
         "again, was not broken (before %r, after %r)", sh.get("candles_before"), sh.get("candles_after"))
    want(nh.get("candles_before") and not nh.get("candles_after"), "N: Soma did not break the candle (before %r, "
         "after %r)", nh.get("candles_before"), nh.get("candles_after"))
    # recorded, not judged: the largest one-frame rise of her missiles and of his MP after the break below full MP
    res["heart_gain"] = {"samus_missiles": sh.get("largest_rise"), "soma_mp": nh.get("largest_rise")}
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-candles-mars-demo": samus_candles}
