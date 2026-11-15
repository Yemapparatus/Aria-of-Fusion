"""Aria's poison and curse on her, as the lead decided (2026-11-15: "Yes. Both suggestions are good" -- poison drains
her energy, curse blocks her missiles; docs/design/m5-samus-castle.md 42).

Aria keeps poison and curse in bits 0 and 1 of its status word (0x02013270), each with a counter (0x02013272,
0x02013274) that a hit sets from the table at 0x080E1338 (600 frames for both, in the ROM) and that its status step
(sub_08021994, run by its own hero's update, never for her) takes one off a frame, clearing the bit at zero. Each
ailment is set here as that hit sets it -- its bit and its counter -- in the save room 00-14 (no enemies).

samus-ailments-mars-demo   The demo image of `make demo-mars`. Two tracer sessions:
  N  New as SOMA, Aria's own hero: the yardstick -- how many frames each ailment lasts by Aria's own clock.
  S  New as SAMUS:
     - poison, 99 energy: it must last as long as his (within 12 frames), take one energy each time its counter
       reaches a multiple of 15 (585 down to 15: 39 in a whole poisoning), and never count as a hit (the unit's hit
       counter unchanged, so no hurt pose);
     - poison again with 3 energy: it stops at 1, never 0;
     - curse, 10 missiles, her arm-missile button held with B pressed every 12 frames for 240 frames: no missile
       leaves (the count stays 10) and the unit counts the refused frames; the curse lasts as long as his; and
       once it has gone the same keys fire (the count falls), so the room and the keys can fire at all.
Mutations: SAMUS_AILMENTS_MUTATE=clock (SM_MUT_NO_AILMENT_CLOCK): neither ends; poison (SM_MUT_NO_POISON): no drain;
curse (SM_MUT_NO_CURSE): her missiles fire while cursed.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H

import sram_trace as T  # noqa: E402

SB = 0x02035800
EQ = SB + 0x1310                    # gEquipment: +0 energy, +2 max, +4 missiles, +6 max
ARM = SB + 0x1450                   # gButtonAssignments.armMissiles
STATUS, TIMERS = 0x02013270, 0x02013272
HITS = 0x0203F400 + 0x10            # the unit's count of hits taken (life.c VIS32(0x10))
DRAINED, REFUSED = 0x0203F7E4, 0x0203F7E6
ROOM = (0, 14)
KEYNAME = {0x100: "R", 0x200: "L", 0x004: "SELECT"}


def lasts(t, bit, maxf=900):
    """Frames until the status bit clears."""
    for f in range(0, maxf, 10):
        t.run(10)
        if not t.read(STATUS, 16) & (1 << bit):
            return f + 10
    return None


def session(img, out, tag, samus, P):
    from .crossing_progress import aria_room_request
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    r = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        if samus:
            H.new_game(p, 0, P, tag + ": New as SAMUS")
            W.ride_in(p, P, tag + ": New")
            W.step_off_and_board(p, 0, P, tag + ": board")
            W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
        else:
            H.new_game(p, 1, P, tag + ": New as SOMA")
            p.run(120)
        aria_room_request(t, ROOM[0], ROOM[1], 0x60, 0x80)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(C.A_MENU, 8) == 1:
                break
        t.run(60)
        for name, bit in (("poison", 0), ("curse", 1)):
            if samus and name == "curse":
                break
            t.write(TIMERS + 2 * bit, 16, 600)
            t.write(STATUS, 16, t.read(STATUS, 16) | (1 << bit))
            r[name + " lasts"] = lasts(t, bit)
        if not samus:
            return r
        # poison on 99 energy
        t.write(EQ, 16, 99)
        t.write(EQ + 2, 16, 99)
        t.run(4)
        h0, d0 = t.read(HITS), t.read(DRAINED, 16)
        t.write(TIMERS, 16, 600)
        t.write(STATUS, 16, t.read(STATUS, 16) | 1)
        r["poison lasts"] = lasts(t, 0)
        t.run(4)
        r["energy after a poisoning"] = t.read(EQ, 16)
        r["drained"] = t.read(DRAINED, 16) - d0
        r["hits counted"] = t.read(HITS) - h0
        # poison on 3 energy
        t.write(EQ, 16, 3)
        t.run(4)
        t.write(TIMERS, 16, 600)
        t.write(STATUS, 16, t.read(STATUS, 16) | 1)
        lasts(t, 0)
        t.run(4)
        r["energy after a poisoning from 3"] = t.read(EQ, 16)
        # curse: hold the arm button, press B
        arm = t.read(ARM, 16)
        r["arm button"] = "0x%03X" % arm
        key = KEYNAME.get(arm, "R")
        t.write(EQ + 4, 16, 10)
        t.write(EQ + 6, 16, 10)
        t.run(4)
        c0 = t.read(REFUSED, 16)
        t.write(TIMERS + 2, 16, 600)
        t.write(STATUS, 16, t.read(STATUS, 16) | 2)

        def fire(frames):
            for f in range(frames):
                t.keys(key + "+B" if f % 12 < 3 else key)
                t.run(1)
            t.keys("none")
            t.run(20)
        fire(240)
        r["missiles after cursed fire"] = t.read(EQ + 4, 16)
        r["refused frames"] = t.read(REFUSED, 16) - c0
        rest = lasts(t, 1)
        r["curse lasts"] = None if rest is None else 240 + 20 + rest
        fire(60)
        r["missiles after fire once it ended"] = t.read(EQ + 4, 16)
    finally:
        t.close()
    return r


def samus_ailments(check="samus-ailments-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_AILMENTS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    defines = {"clock": {"SM_MUT_NO_AILMENT_CLOCK": 1}, "poison": {"SM_MUT_NO_POISON": 1},
               "curse": {"SM_MUT_NO_CURSE": 1}}.get(mut)
    if defines:
        opts["defines"] = defines
    img, _ = C.build_variant("ailments-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    for name in ("poison", "curse"):
        hn, sn = n.get(name + " lasts"), s.get(name + " lasts")
        want(hn is not None and 590 <= hn <= 620, "N: %s lasted %r frames on Aria's own hero, not about 600: the "
             "room or the poke proves nothing", name, hn)
        want(sn is not None and hn is not None and abs(sn - hn) <= 12,
             "S: %s lasted %r frames on her and %r on Aria's own hero", name, sn, hn)
    want(s.get("energy after a poisoning") == 60 and s.get("drained") == 39,
         "S: a whole poisoning took %r energy (99 -> %r), not 39, one every 15 frames", s.get("drained"),
         s.get("energy after a poisoning"))
    want(s.get("hits counted") == 0, "S: the poison's drain was taken as %r hits", s.get("hits counted"))
    want(s.get("energy after a poisoning from 3") == 1, "S: poison from 3 energy left %r, not 1",
         s.get("energy after a poisoning from 3"))
    want(s.get("arm button") not in (None, "0x000"), "S: she has no arm-missile button, so the curse proves nothing")
    want(s.get("missiles after cursed fire") == 10 and (s.get("refused frames") or 0) > 100,
         "S: while cursed her missiles went from 10 to %r (refused frames %r)", s.get("missiles after cursed fire"),
         s.get("refused frames"))
    want((s.get("missiles after fire once it ended") or 10) < 10,
         "S: once the curse ended the same keys fired nothing (%r missiles), so the room or the keys cannot fire",
         s.get("missiles after fire once it ended"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-ailments-mars-demo": samus_ailments}
