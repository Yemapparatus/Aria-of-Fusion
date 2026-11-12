"""The damage numbers of Samus's hits in the castle (the lead's play report of 2026-11-12: "All damage values read as 1
when attacking enemies"; src/samus/weapons.c hit_enemy; docs/design/m3-heroes.md section 5).

samus-damage-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute.
  S  New as SAMUS, the real ride and crossing into 00-04, then 00-03 by Aria's room request: RIGHT with B taps into the
     zombies until a shot hits one.
  N  New as SOMA in the same image, the same room: RIGHT with B taps (his swing) until he hits one (Aria's own hero,
     the yardstick: his number is the HP his hit takes).
On the first frame an enemy's HP falls: every damage number Aria made that frame (an entity with the update routine
cvaos sub_08042DE8; its digits at +0x18..+0x22, right-aligned, 0x0C blank: read at run time, VERIFIED against the HP)
is read and compared with the HP each enemy lost.
Judged: in N the numbers are the HP taken (Aria's own rule, and the digit reading); in S the same, and more than 1.
Mutation (SAMUS_DAMAGE_MUTATE=one, the build define SM_MUT_DAMAGE_ONE): the old hit (the damage less 1 taken off by the
unit, then Aria's handler with an attack of 0, which deals 1 and shows 1): S fails.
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

P0, SLOT = 0x020004E4, 0x84
NUM_DIGITS = 0x18                 # the number entity's digits, 11 bytes, 0x0C blank


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def number_fn():
    out = subprocess.check_output([sys.executable, os.path.join(C.projconfig.ROOT, "tools", "layout.py"), "aria",
                                   "0x08042DE8"], text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16) | 1


def numbers(t, fn, before):
    out = []
    for e in range(0x49, 0xD0):
        if e in before or t.read(P0 + e * SLOT, 32) != fn:
            continue
        d = bytes(t.mem(P0 + e * SLOT + NUM_DIGITS, 11))
        digits = "".join(str(b) for b in d if b <= 9)
        if digits:
            out.append(int(digits))
    return sorted(out)


def session(img, out, tag, hero, fn, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        if hero == 0:
            H.new_game(p, 0, P, tag + ": New as SAMUS")
            W.ride_in(p, P, tag + ": New")
            W.step_off_and_board(p, 0, P, tag + ": board")
            W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
        else:
            H.new_game(p, 1, P, tag + ": New as SOMA")
            p.run(120)
        aria_room_request(t, 0, 3, 300, 159)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and (hero == 1 or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
                break
        p.run(40)

        def hps():
            return {e: s16(t.read(P0 + e * SLOT + 0x34, 16)) for e in range(0x1B, 0x49) if t.read(P0 + e * SLOT, 32)}
        for f in range(700):
            if f % 40 < 30:
                t.keys("RIGHT+B" if f % 8 < 2 else "RIGHT")
            else:
                t.keys("B" if f % 8 < 2 else "none")
            h0 = hps()
            before = {e for e in range(0x49, 0xD0) if t.read(P0 + e * SLOT, 32) == fn}
            t.run(1)
            h1 = hps()
            drops = sorted(h0[e] - h1[e] for e in h0 if e in h1 and h1[e] < h0[e])
            if drops:
                res = {"frame": f, "drops": drops, "numbers": numbers(t, fn, before)}
                t.keys("none")
                t.run(2)
                t.shot(os.path.join(out, "%s-hit.png" % tag))
                break
    finally:
        t.close()
    return res


def samus_damage(check="samus-damage-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_DAMAGE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "one":
        opts["defines"] = {"SM_MUT_DAMAGE_ONE": 1}
    img, _ = C.build_variant("damage-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    fn = number_fn()
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    s = session(img, out, "S", 0, fn, P)
    n = session(img, out, "N", 1, fn, P)
    res.update({"S": s, "N": n})
    want(n.get("drops") and n.get("numbers") == n.get("drops"), "N: Soma's hit took %r HP and Aria showed %r",
         n.get("drops"), n.get("numbers"))
    want(s.get("drops") and s.get("numbers") == s.get("drops") and min(s.get("numbers") or [0]) > 1,
         "S: her hit took %r HP and Aria showed %r (it must show what the hit took, more than 1)", s.get("drops"),
         s.get("numbers"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-damage-mars-demo": samus_damage}
