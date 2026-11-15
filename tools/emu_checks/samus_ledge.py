"""Her ledge grab on Aria's terrain, and on the one-way ledges the castle is built from
(the lead's play report of 2026-11-15, "Yatsustsuna check in Corridor didn't allow a Samus ledge grab", and the
lead's decision when told what the two engines do, "Let her grab them"; docs/design/m5-samus-castle.md 33, 35).

Fusion grabs a ledge from mf SamusCheckCollisions and asks each of its three side questions of
CLIPDATA_TYPE_SOLID_FLAG, which a one-way block never carries (mf src/clipdata.c), so Fusion cannot grab its own
one-way platforms and she could grab none of Aria's solid-topped cells -- which is what the castle's thin
walkways and perches are made of. src/samus/samus.c `ledge_catch` asks Fusion's own four questions again after
its collision, with Aria's one-way **terrain** counted as solid (never a standable object, the registered shape
or the water's line), and sets the pose Fusion would have set.

samus-ledge-mars-demo   The demo image of `make demo-mars`. One tracer session, under a minute, in room 00-05
(reached by Aria's room request), whose collision layer holds both kinds of ledge
(tools/spikes/samus-collision/room_map.py):
  * a full-block ledge: cells 12-21 solid at row 320 with air above, so its top is y 320 and its left edge x 96;
  * a solid-topped (one-way) platform: cells 56-59 at row 336, top y 336, left edge x 448.
She is dropped past each at three x and two heights, holding the direction that faces it, and must end hanging
(mf SPOSE_HANGING_ON_LEDGE, pose 24) from **that** ledge: her feet 25 to 45 px below its own top, which is where
SamusSetPose's own case for the pose leaves her (it puts her y on Fusion's sixteen pixel grid). The control at
each is the same drop holding nothing: Fusion grabs only while the direction she faces is held.
Judged:
  - the full-block ledge is grabbed at every drop (Fusion's own rule, and the proof that the probe works);
  - the one-way ledge is grabbed at every drop (the repair);
  - neither is grabbed with no key held.
Mutation:
  SAMUS_LEDGE_MUTATE=oneway (SM_MUT_NO_ONEWAY_LEDGE)   `ledge_catch` is left out, as before 2026-11-15: the
                                                       full-block ledge is still grabbed and the one-way ledge
                                                       never is.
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
SD = SB + 0x1244                   # her gSamusData in the swap buffer
EQ = SB + 0x1310
ARIA_HP = 0x0201327A
HANG = 24                          # mf SPOSE_HANGING_ON_LEDGE
HURT = (0x11, 0x12, 0x13, 0x14)    # mf SPOSE_GETTING_HURT .. _KNOCKED_BACK_IN_MORPH_BALL
ROOM = (0, 5)
# (name, the x she is dropped at, the height she is dropped from, the key that faces the ledge)
# (name, the x she is dropped at, the heights she is dropped from, the key that faces it, its own top)
LEDGES = (("the full-block ledge at x 96, top y 320", (84, 86, 88), (336, 342), "RIGHT", 320),
          ("the one-way ledge at x 448, top y 336", (436, 440, 444), (352, 358), "RIGHT", 336))
HANGS_BELOW = (25, 45)             # px her feet end below the ledge's own top (mf puts her on its 16 px grid)


def let_go(t):
    """Off any ledge she is hanging from and back on her feet: a grab leaves her held, and the next drop would
    read as a grab that never happened."""
    for _ in range(6):
        t.cmd("keys DOWN")
        t.run(3)
    t.cmd("keys none")
    t.run(30)
    return t.read(SD + 1, 8)


def drop(t, x, y, key, frames=36):
    before = let_go(t)
    for _ in range(3):
        t.write(SD + 0x16, 16, (x + 64) * 4)
        t.write(SD + 0x18, 16, y * 4)
        t.write(SD + 0x1C, 16, 0)
        t.run(1)
    t.cmd("keys " + key if key else "keys none")
    poses, hurt = [], 0
    for _ in range(frames):
        t.run(1)
        p = t.read(SD + 1, 8)
        poses.append(p)
        if p in HURT:
            hurt += 1
    t.cmd("keys none")
    t.run(4)
    return {"x": x, "from": y, "key": key or "none", "pose before": before, "knocked back": hurt,
            "grabbed": before != HANG and HANG in poses,
            "poses": sorted(set(poses)), "ended": [round(t.read(SD + 0x16, 16) / 4.0 - 64, 2),
                                                   round(t.read(SD + 0x18, 16) / 4.0, 2), t.read(SD + 1, 8)]}


def session(img, out, P):
    t = T.Tracer(img, os.path.join(out, "tmp-S"), timeout=60)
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
        from .crossing_progress import aria_room_request
        aria_room_request(t, ROOM[0], ROOM[1], 120, 300)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(C.A_MENU, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        t.run(30)
        res["room"] = t.read(0x0200009E, 16)
        t.write(ARIA_HP, 16, 900)
        t.write(EQ, 16, 900)
        t.write(EQ + 2, 16, 999)
        t.write(0x0200042C, 32, t.read(0x0200042C, 32) | 1)   # cvaos: the player held invulnerable (+0x1E = 2)
        t.run(10)
        for name, xs, heights, key, top in LEDGES:
            res[name] = [drop(t, x, y, key) for x in xs for y in heights]
            res[name + " (no key)"] = [drop(t, xs[1], heights[0], "")]
        t.shot(os.path.join(out, "S.png"))
    finally:
        t.close()
    return res


def samus_ledge(check="samus-ledge-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_LEDGE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    defines = {"oneway": {"SM_MUT_NO_ONEWAY_LEDGE": 1}}.get(mut)
    if defines:
        opts["defines"] = defines
    img, _ = C.build_variant("ledge-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    s = session(img, out, P)
    res["S"] = s
    for name, xs, heights, key, top in LEDGES:
        rows = s.get(name) or []
        ok = [r for r in rows if r["grabbed"] and HANGS_BELOW[0] <= r["ended"][1] - top <= HANGS_BELOW[1]]
        hurt = [r for r in rows if r["knocked back"]]
        want(len(rows) == len(xs) * len(heights) and len(ok) >= len(rows) - len(hurt) and len(ok) >= 4,
             "S: dropped past %s holding %s she grabbed it at %d of %d places (%d of them knocked back by the "
             "room's own enemies), hanging %d to %d px below its own top: %r", name, key, len(ok), len(rows),
             len(hurt), HANGS_BELOW[0], HANGS_BELOW[1],
             [{k: r[k] for k in ("x", "from", "grabbed", "poses", "ended")} for r in rows])
        ctl = (s.get(name + " (no key)") or [{}])[0]
        want(not ctl.get("grabbed"),
             "S: dropped past %s holding nothing she grabbed it anyway, so the drops above prove nothing about "
             "the direction Fusion asks for: %r", name, ctl)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-ledge-mars-demo": samus_ledge}
