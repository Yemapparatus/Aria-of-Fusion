"""Samus on Aria's stairs, and her shinespark at them (the lead's play report of 2026-11-12: "Strange collision with
stairs, stairs also cancel a shinespark"; the lead's decision the same day, docs/design/00-lead-directives.md: her feet
follow Aria's floor under her centre, a stair cell is no wall to her, her spark at stairs as at the station's slopes;
src/samus/samus.c stair_snap; docs/design/m3-heroes.md section 5). The spark's rule in the castle was changed by the
lead on 2026-11-18 (00-lead-directives.md, "the bonk ledge's place"; docs/design/m7-sixth-report.md 31; samus.c
spark_ride): a sideways spark rides Aria's slopes instead of ending at them as Fusion's does on the station.

samus-stairs-mars-demo   The demo image of `make demo-mars`. Three tracer sessions, each under a minute.
  N  New as SOMA, 00-00 by Aria's room request (x 168 on the bottom floor), RIGHT up the stairs (1:4 slope cells from
     x 288 to 415, the floor rising from y 704 to 672): Aria's own hero, the yardstick. His feet (slot 0's room y) at
     each x.
  T  New as SAMUS, the ride into 1/41 (the station, where she is native): from the flat bottom of the room's bowl a
     sideways shinespark (a stored spark poked into gSamusAnimationInfo.shinesparkTimer, mf 0x030012DC, the same on
     MARS: mars-fusion-asm inc/structs.inc) to the right. It meets the rising side and ends into a run (Fusion's own
     rule, which stands on the station: her native engine, where spark_ride does not run).
  S  New as SAMUS, the real ride and crossing into 00-04, then 00-00 at the same place as N: RIGHT up the stairs, a
     stop, LEFT down them; then 00-00 again and the same sideways spark as in T, to the right into the stairs.
Judged: up and down, on every frame on the stairs, her feet (slot 0's room y) equal Soma's at the same x, she is on
the ground (no mid-air frame), never moves against her run and keeps her full run speed; her spark stays a spark up
the stairs and past their top (x 420), its height above the floor (against Soma's feet at the same x) on the stairs
what it was on the flat before them, or up to 3 px more (her leading foot is on the higher step), and past the top
what it was before them (measured: 7.25, 9.25 on the stairs, 7.25 past the top).
  J  New as SAMUS, walked on her own legs into 00-05 (the room of the lead's video of 2026-11-14, whose
     staircases are 45 degrees where 00-00's are 1:4) and four jumps pressed there: standing on the flat below
     the stairs, running on that flat, running up the stairs and standing on them. Each must start (a jumping
     pose within four frames) and the one made while running up the stairs must rise at least four fifths of
     what the same jump rises on the flat below them. Before the fix every jump pressed while running up those
     stairs was cancelled the frame it started (docs/design/m5-samus-castle.md 18).
Mutation (SAMUS_STAIRS_MUTATE=jumpslope, the build defines SM_MUT_NO_JUMP_SLOPE: a floor slope is named as one
while she is rising, as before, so Fusion's jumping check turns the jump into a landing): J fails.
Mutation (SAMUS_STAIRS_MUTATE=nosnap, the build define SM_MUT_NO_SNAP: Fusion's probes alone, as before): at each
32 px junction one mid-air frame and a landing at speed 0, her feet 1 px above his, and going down a step back at
each junction: S fails.
Mutation (SAMUS_STAIRS_MUTATE=lands, the build define SM_MUT_SPARK_LANDS: Fusion's landing rule for the spark, as
before 2026-11-18): her spark ends into a run where it meets the stairs: S fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

P0 = 0x020004E4
SB = 0x02035800                   # her IWRAM swap buffer in the castle (0x03000000 + n)
SPARK_TIMER = 0x12DC              # gSamusAnimationInfo + 4 (mf; MARS SamusAnimations + ShinesparkTimer)
SD = 0x1244                       # gSamusData: +0x16 x, +0x18 y (1/4 px), +0x1A xVelocity, +1 pose, +0x20 standing
STAIRS = (288, 415)               # 00-00's stairs (room x)
TOP_X = 420
POSE_RUNNING, POSE_SPARKING = 3, 36


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def slot(t):
    return (s16(t.read(P0 + 0x42, 16)) + t.read(0x0200A09A, 16), s16(t.read(P0 + 0x46, 16)) + t.read(0x0200A09E, 16))


def her(t, base):
    return {"x4": t.read(base + SD + 0x16, 16), "y4": t.read(base + SD + 0x18, 16),
            "vx": s16(t.read(base + SD + 0x1A, 16)), "pose": t.read(base + SD + 1, 8),
            "standing": t.read(base + SD + 0x20, 8), "slope": t.read(base + SD + 0x1E, 16)}


def to_room(p, t, samus, room, x, y):
    aria_room_request(t, 0, room, x, y)
    p.run(30)
    for _ in range(300):
        p.run(2)
        if t.read(0x02000064, 8) == 1 and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
            break
    p.run(40)


def frames(t, keys, n, fn):
    t.keys(keys)
    out = []
    for _ in range(n):
        t.run(1)
        out.append(fn())
    return out


def session_n(img, out, P):
    t = T.Tracer(img, os.path.join(out, "tmp-n"), timeout=60)
    p = AP.Play(t, P)
    feet = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "N: New as SOMA")
        p.run(120)
        to_room(p, t, False, 0, 168, 655)
        for x, y in frames(t, "RIGHT", 200, lambda: slot(t)):
            feet.setdefault(x, set()).add(y)
    finally:
        t.close()
    return {str(x): sorted(v) for x, v in sorted(feet.items())}


def spark(t, base, n):
    """A stored spark, then A with RIGHT: the sideways spark (mf SamusShinesparking)."""
    t.write(base + SPARK_TIMER, 8, 180)
    t.keys("RIGHT+A")
    t.run(2)
    return frames(t, "RIGHT", n, lambda: her(t, base))


def run_after_spark(log):
    """The frames from the one where the spark (pose 36) has ended into a run (pose 3)."""
    for i in range(1, len(log)):
        if log[i - 1]["pose"] == POSE_SPARKING and log[i]["pose"] == POSE_RUNNING:
            return log[i:]
    return []


def session_t(img, out, P):
    t = T.Tracer(img, os.path.join(out, "tmp-t"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "T: New as SAMUS")
        W.ride_in(p, P, "T: New")
        p.press("RIGHT", 2, 10)
        # to the flat bottom of 1/41's bowl (spark_st.py's measured route)
        for k, n in (("LEFT", 60), ("none", 30), ("RIGHT", 36), ("none", 80)):
            frames(t, k, n, lambda: None)
        log = spark(t, 0x03000000, 50)
        run = run_after_spark(log)
        res = {"start": her(t, 0x03000000) if not log else log[0], "run": run[:10],
               "rise_px": (run[0]["y4"] - run[min(8, len(run) - 1)]["y4"]) / 4 if run else None}
        t.shot(os.path.join(out, "T-spark.png"))
    finally:
        t.close()
    return res


def session_s(img, out, P):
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
        to_room(p, t, True, 0, 168, 655)

        def f():
            d = her(t, SB)
            d["slot"] = slot(t)
            return d
        res["up"] = frames(t, "RIGHT", 130, f)
        frames(t, "none", 10, f)
        res["down"] = frames(t, "LEFT", 140, f)
        t.shot(os.path.join(out, "S-stairs.png"))
        to_room(p, t, True, 0, 168, 655)
        frames(t, "none", 20, f)
        res["spark"] = spark(t, SB, 130)
        t.shot(os.path.join(out, "S-spark.png"))
    finally:
        t.close()
    return res


JUMP_POSES = {0x04, 0x09, 0x0A, 0x0B, 0x0C, 0x1E, 0x1F, 0x20}   # mf SPOSE_MID_AIR, _STARTING_SPIN_JUMP, ...
BANNER = 270                     # frames 00-05's room-name banner holds the player on the way in


def session_j(img, out, P):
    """Her jumps in 00-05, the room of the lead's video, walked there on her own legs. Its staircases are 45
    degrees (Aria cells 0x41 and 0x45) where 00-00's, above, are 1:4."""
    t = T.Tracer(img, os.path.join(out, "tmp-j"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "J: New as SAMUS")
        W.ride_in(p, P, "J: New")
        W.step_off_and_board(p, 0, P, "J: board")
        W.elevator_to_castle(p, P, "J: elevator -> 00-04")
        t.keys("RIGHT")
        for _ in range(100):
            t.run(1)
            if W.a_room(t) == (0, 5):
                break
        t.keys("none")
        t.run(BANNER)
        res["room"] = W.a_room(t)

        def jump(keys, label):
            b = her(t, SB)
            t.keys(keys)
            log = []
            for _ in range(3):
                t.run(1)
                log.append(her(t, SB))
            t.keys("RIGHT" if "RIGHT" in keys else "none")
            for _ in range(12):
                t.run(1)
                log.append(her(t, SB))
            res[label] = {"at": (b["x4"] / 4 - 64, b["y4"] / 4), "slope": b["slope"],
                          "poses": [d["pose"] for d in log[:4]],
                          "rise_px": (b["y4"] - min(d["y4"] for d in log)) / 4.0,
                          "started": any(d["pose"] in JUMP_POSES for d in log[:4])}

        jump("A", "standing on the flat")
        t.keys("RIGHT")
        t.run(8)
        jump("RIGHT+A", "running on the flat")
        t.keys("RIGHT")
        for _ in range(40):
            t.run(1)
            if her(t, SB)["y4"] / 4 < 410:
                break
        jump("RIGHT+A", "running up the 45 stairs")
        t.keys("none")
        t.run(20)
        jump("A", "standing on the 45 stairs")
        t.shot(os.path.join(out, "J-jumps.png"))
    finally:
        t.close()
    return res


def judge_walk(name, log, feet, want):
    on = [d for d in log if STAIRS[0] <= d["slot"][0] <= STAIRS[1]]
    compared = [d for d in on if str(d["slot"][0]) in feet]
    off = [(d["slot"], feet[str(d["slot"][0])]) for d in compared if d["slot"][1] not in feet[str(d["slot"][0])]]
    air = [(d["slot"], d["pose"]) for d in on if d["standing"] != 0]
    back, slow = [], []
    for a, b in zip(on, on[1:]):
        if a["vx"] and (b["x4"] - a["x4"]) * a["vx"] < 0:
            back.append((a["slot"], b["slot"]))
    # her run speed on the stairs: the most she has there (96, Fusion's running cap, reached before the stairs; after
    # 120 frames of running Fusion starts raising the cap, which the down run's first frames may still show)
    top = max((abs(d["vx"]) for d in on), default=0)
    slow = [(d["slot"], d["vx"]) for d in on if abs(d["vx"]) < top]
    want(len(compared) >= 25, "%s: only %d frames on the stairs at an x where Soma stood", name, len(compared))
    want(top >= 96, "%s: her speed on the stairs reached only %d", name, top)
    want(not off, "%s: her feet not where Soma's are at the same x on %d frames: %r", name, len(off), off[:5])
    want(not air, "%s: off the ground on the stairs: %r", name, air[:5])
    want(not back, "%s: moved against her run: %r", name, back[:5])
    want(not slow, "%s: below her run speed %d on the stairs: %r", name, top, slow[:5])
    return {"frames_on_stairs": len(on), "compared": len(compared), "feet_off": len(off), "mid_air": len(air),
            "backward": len(back), "slow": len(slow), "speed": top}


def samus_stairs(check="samus-stairs-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_STAIRS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "nosnap":
        opts["defines"] = {"SM_MUT_NO_SNAP": 1}
    elif mut == "jumpslope":
        opts["defines"] = {"SM_MUT_NO_JUMP_SLOPE": 1}
    elif mut == "lands":
        opts["defines"] = {"SM_MUT_SPARK_LANDS": 1}
    img, _ = C.build_variant("stairs-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    feet = session_n(img, out, P)
    tres = session_t(img, out, P)
    s = session_s(img, out, P)
    res.update({"N_feet": feet, "T": tres})
    want(sum(1 for x in feet if STAIRS[0] <= int(x) <= STAIRS[1]) >= 60, "N: Soma stood at only %d x on the stairs",
         sum(1 for x in feet if STAIRS[0] <= int(x) <= STAIRS[1]))
    trun = tres.get("run") or []
    v_st = trun[0]["vx"] if trun else None
    want(v_st and v_st > 96 and all(d["vx"] == v_st and d["pose"] == POSE_RUNNING for d in trun)
         and (tres.get("rise_px") or 0) > 0, "T: on the station the spark did not end into a run up the slope "
         "(run %r)", trun[:4])
    res["up"] = judge_walk("S up", s.get("up") or [], feet, want)
    res["down"] = judge_walk("S down", s.get("down") or [], feet, want)
    slog = s.get("spark") or []
    i0 = next((i for i, d in enumerate(slog) if d["pose"] == POSE_SPARKING), None)
    sp = slog[i0:] if i0 is not None else []
    upto = []
    for d in sp:                                       # the spark's frames until past the stairs' top
        upto.append(d)
        if d["x4"] / 4 - 64 > TOP_X:
            break
    reached = bool(upto) and upto[-1]["x4"] / 4 - 64 > TOP_X and all(d["pose"] == POSE_SPARKING for d in upto)

    def clear(d):                                      # her height above Soma's feet at her x (within 3 px)
        x = d["x4"] / 4 - 64
        near = [int(k) for k in feet if abs(int(k) - x) <= 3]
        if not near:
            return None
        k = min(near, key=lambda k: abs(k - x))
        return feet[str(k)][0] - d["y4"] / 4

    flat = [c for c in (clear(d) for d in sp if d["x4"] / 4 - 64 < STAIRS[0] - 8) if c is not None]  # (a foot)
    c0 = flat[0] if flat else None
    on = [(d["x4"] / 4 - 64, clear(d)) for d in sp if STAIRS[0] <= d["x4"] / 4 - 64 <= STAIRS[1]]
    top = [(d["x4"] / 4 - 64, clear(d)) for d in sp if TOP_X <= d["x4"] / 4 - 64 <= TOP_X + 25]
    want(reached, "S: her spark did not stay a spark up the stairs and past their top (x %d): %r", TOP_X,
         [(d["x4"] / 4 - 64, d["y4"] / 4, d["vx"], d["pose"]) for d in upto if d["pose"] != POSE_SPARKING][:3])
    want(c0 is not None and all(c == c0 for c in flat) and on and top
         and all(c is not None and c0 <= c <= c0 + 3 for _, c in on)
         and all(c is not None and abs(c - c0) <= 1 for _, c in top),
         "S: her spark's height above the floor did not hold (on the flat %r, on the stairs %r, past the top %r)",
         flat[:3], on[:6], top[:4])
    res["spark"] = {"station_speed": v_st, "clearance_flat": c0, "on_stairs": on, "past_top": top,
                    "reached": reached, "end": sp and (sp[-1]["x4"] / 4 - 64, sp[-1]["y4"] / 4, sp[-1]["pose"])}
    res["logs"] = {k: [(d["x4"] / 4 - 64, d["y4"] / 4, d["vx"], d["pose"], d["standing"]) + tuple(d.get("slot", ()))
                       for d in v] for k, v in s.items()}
    j = session_j(img, out, P)
    res["J"] = j
    for name in ("standing on the flat", "running on the flat", "standing on the 45 stairs",
                 "running up the 45 stairs"):
        d = j.get(name) or {}
        want(d.get("started"), "J: the jump %s did not start: poses %r at %r (a jump pressed from the ground "
             "must leave the ground)", name, d.get("poses"), d.get("at"))
    flat, up = j.get("running on the flat") or {}, j.get("running up the 45 stairs") or {}
    want((up.get("slope") or 0) != 0,
         "J: she was not on a slope for the stairs jump (slopeType %r at %r), so the room's staircase was not "
         "reached and the judgment proves nothing", up.get("slope"), up.get("at"))
    want(up.get("rise_px") and flat.get("rise_px") and up["rise_px"] >= flat["rise_px"] * 0.8,
         "J: her jump while running up the 45 degree stairs rose %r px, against %r px on the flat below them",
         up.get("rise_px"), flat.get("rise_px"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-stairs-mars-demo": samus_stairs}
