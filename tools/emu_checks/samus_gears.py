"""The Clock Tower's gear floors carry her as they carry Aria's own hero (the lead's play report of 2026-11-13:
"Clock tower gears don't move Samus when she stands on them"; src/samus/samus.c spike_check and the push applied
before Fusion's collision; docs/design/m5-samus-castle.md 13).

Aria's floor effects are four: the cell carries one when (b & 0xC4) == 4, and its type is (b & 0x30) >> 4. Types 0
and 1 hurt; types 2 and 3 are the gear floors, which store +/- Aria's own gear speed (the word at 0x020004C4,
16.16 pixels a frame) in the hero's +0x2C and let his movement carry him. The unit hurt her on every type but 0,
so a gear floor hurt her where it carries him, and carried nobody.

samus-gears-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, in room 174
of the Clock Tower (reached by its header pointer, the room list at vanilla 0x0850E9AC), where a gear floor runs
along y 111 between room x 87 and 154:
  N  New as SOMA, Aria's own hero: the yardstick. LEFT until he is at x 134 or less, then nothing for 20 frames.
  S  New as SAMUS: the same keys in the same place.
Judged, against what Aria did to its own hero in the same image and never against a figure of ours:
  - he is carried left while he stands there, and the word Aria wrote in his +0x2C is its own gear speed;
  - she is carried left too, and by the same distance in the same number of frames (within a pixel);
  - the unit counted the frames it carried her (CTL block LIFE+0x3C).
Mutation (SAMUS_GEARS_MUTATE=none, the build defines SM_MUT_NO_GEAR): she stands still while he is carried.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H

import sram_trace as T  # noqa: E402

A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
ROOM_LIST = 0x0850E9AC             # vanilla: the room header pointers, one per room index
P0 = 0x020004E4                    # Aria's entity array; slot 0 is the hero
GEAR_WORD = 0x020004C4             # cvaos: the gear floor's push, 16.16 pixels a frame
GEAR_FRAMES = 0x0203F63C           # samus.c GEAR_FRAMES: frames the unit carried her
ARIA_HP = 0x0201327A
ROOM, START_X, START_Y = 174, 168, 120
TARGET_X = 134                     # inside the gear floor (it runs from about x 87 to 154 at y 111)
WATCH = 20                         # frames of standing still: short enough that the room's harpy stays away


def session(img, out, tag, samus, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {}
    x = lambda: t.read(P0 + 0x40, 32) / 65536.0                       # noqa: E731
    s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v            # noqa: E731
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        if samus:
            H.new_game(p, 0, P, tag + ": New as SAMUS")
            W.ride_in(p, P, tag + ": New")
            W.step_off_and_board(p, 0, P, tag + ": board")
            W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
        else:
            H.new_game(p, 1, P, tag + ": New as SOMA")
            p.run(120)
        hdr = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + ROOM * 4)
        t.write(C.A_ROOM, 32, 0)
        t.write(A_ROOM_REQ[0], 32, hdr)
        t.write(A_ROOM_REQ[1], 32, 0)
        t.write(A_ROOM_REQ[2], 32, START_X | (START_Y << 16))
        t.write(C.A_MENU + 1, 8, 0)
        t.write(C.A_MENU, 8, 8)
        res["entered"] = t.until(600, C.A_ROOM, 32, "==", hdr)[0]
        for _ in range(200):
            t.run(2)
            if t.read(C.A_MENU, 8) == 1:
                break
        t.run(40)
        t.write(ARIA_HP, 16, 900)
        if samus:
            t.write(0x02035800 + 0x1312, 16, 999)
            t.write(0x02035800 + 0x1310, 16, 900)
        t.keys("LEFT")
        for _ in range(160):
            t.run(1)
            if x() <= TARGET_X:
                break
        t.keys("none")
        t.run(8)
        res["stood at"] = (round(x(), 2), round(t.read(P0 + 0x44, 32) / 65536.0, 2))
        x0 = x()
        xs = []
        for _ in range(WATCH):
            t.run(1)
            xs.append(round(x(), 2))
        t.keys("none")
        res["x each frame"] = xs
        res["carried px"] = round(xs[-1] - x0, 2)
        res["aria's gear word"] = s32(t.read(GEAR_WORD, 32))
        res["hero +0x2C"] = s32(t.read(P0 + 0x2C, 32))
        res["frames the unit carried her"] = t.read(GEAR_FRAMES, 32) if samus else None
        t.shot(os.path.join(out, "%s.png" % tag))
    finally:
        t.close()
    return res


def samus_gears(check="samus-gears-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_GEARS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "none":
        opts["defines"] = {"SM_MUT_NO_GEAR": 1}
    img, _ = C.build_variant("gears-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    want(n.get("entered") and s.get("entered"),
         "a hero did not reach room %d (N %r, S %r)", ROOM, n.get("entered"), s.get("entered"))
    want((n.get("carried px") or 0) <= -5,
         "N: Aria carried its own hero %r px in %d frames; the gear floor is the yardstick and it did not run",
         n.get("carried px"), WATCH)
    want(n.get("hero +0x2C") == n.get("aria's gear word"),
         "N: Aria put %r in its hero's +0x2C and its own gear word is %r, so the floor under him is not a gear "
         "floor", n.get("hero +0x2C"), n.get("aria's gear word"))
    want((s.get("carried px") or 0) <= -5,
         "S: she was carried %r px in %d frames where Aria carried its own hero %r",
         s.get("carried px"), WATCH, n.get("carried px"))
    want(n.get("carried px") is not None and s.get("carried px") is not None
         and abs(s["carried px"] - n["carried px"]) <= 1.5,
         "S: she was carried %r px and Aria's own hero %r in the same %d frames",
         s.get("carried px"), n.get("carried px"), WATCH)
    want((s.get("frames the unit carried her") or 0) >= WATCH - 2,
         "S: the unit counted %r carried frames of %d", s.get("frames the unit carried her"), WATCH)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-gears-mars-demo": samus_gears}
