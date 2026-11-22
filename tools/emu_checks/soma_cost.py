"""His per-frame cost against Fusion's frame (docs/design/m8-soma-engine-r4.md 8; the lead, 2026-11-19: "There was a
crazy amount of lag in the big room full of Novas prior to the Wide Beam X").

Measured (tools/spikes/soma-mode/nova_lag.py, SOMA_PROF: VCOUNT at his update's start and end, 1232 cycles a line,
228 lines a frame): in Sector 3 room 17 (the Novas' room before the Wide Core-X) Samus's own steps take about 5 lines
and she never lags; his update took 10 to 13 lines (a dozen probes through Fusion's ClipdataProcessForSamus among
them), and the room leaves only about 10 lines more while he walks (a burn of 10 more lines: 8 lag frames in 150), so
he lagged now and then, and a heavy weapon's swing (its picture's turn) lagged a quarter of its frames.

soma-cost            vanilla base; the hero image with SOMA_PROF (soma.c: the update's scanlines at 0x030067F0). One
  tracer session: New with SOMA, a hand-over to Sector 1's save room, Sector 3 room 17 loaded through its door 34 (as
  soma-boss's warp), 60 frames standing, 60 walking LEFT. Wanted: his update's mean, standing and walking, within the
  budget recorded here (BUDGET: the cost measured with round 4's savings plus about a line). Fusion's game frames are
  recorded beside them. A guard for the per-frame budget: anything that adds a line to every frame of his trips it
  (raise BUDGET only with a measurement in the write-up).
soma-cost-mars-demo  The same on the MARS demo base.

Mutation (SOMA_COST_MUTATE): slow (SOMA_MUT_COST_OLD: every collision probe through Fusion's routine, as before round
4) must make the check fail.
"""
import json
import os

from . import _common as C
from .soma_life import Play, SAVE_ROOM, F_X
from .soma_boss import warp

PROF = 0x030067F0                 # soma.c SOMA_PROF: +0 the update's lines; soma_gfx.c: +0xE his tile copy's most
FC16 = 0x03000002                 # gFrameCounter16Bit
BUDGET = {"still": 9.5, "walk": 10.5}      # measured 8.1 and 9.1 (vanilla and MARS demo alike); before round 4: 10.9, 13.1
# Walk raised 10.0 -> 10.5 at round 6's playtest batch (lane I, the coordinating session's word; m8-soma-mode.md 69.11):
# measured walking 9.80 at m1 90c1df1, 10.00 after lanes O2/O/S/C/R/P, 10.02 after E, 10.03 (vanilla) and 10.05 (MARS
# demo) after O-c and B, Fusion's game frames 60 of 60 throughout (no lag); the rise is spread over the lanes, no single
# cause. Trimming his per-frame work is on round 7's list. Standing: 8.73 throughout (its budget 9.0 kept).
# Still raised 9.0 -> 9.5 at round R1's batch 2 (lane I, the coordinating session's word; docs/design/m14-integration.md
# 3.4): measured standing 8.93 (MARS demo) at m1 713f48c, 8.98 with lane S's batch 2 merged (0860a38), 9.00 with lane
# PT's playtest fixes too (9889cd2; vanilla 8.93), walking 10.15 there; Fusion's game frames 60 of 60 (no lag). The
# frame's real headroom is far larger: on the same tree his heaviest swing frame leaves the heavy draw at line 148, and
# 4500 empty loop turns more (SW_BURN, about 45 lines) still give no lag, 5500 do (m8-soma-mode.md 65.2's runs), so about
# 45-55 lines are spare; half a line of standing cost is well inside that.
COPY_LINES = 4                    # round 5: his tile copy's most lines in a frame (by DMA; the CPU's copy took 8)
MUTATIONS = {"slow": "SOMA_MUT_COST_OLD", "cpu": "SOMA_MUT_CPU_TILES"}


def soma_cost(check="soma-cost", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_COST_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SOMA_COST_MUTATE %r" % mut]}
    defs = {"SOMA_PROF": 1}
    if mut:
        defs[MUTATIONS[mut]] = 1
    name = "soma-cost" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    p = Play(img, out, "tmp-c")
    t = p.t
    try:
        p.new()
        p.wait_aria()
        want(p.exit_to(SAVE_ROOM) == SAVE_ROOM and p.fusion_lit(), "no arrival in the save room")
        res["warp"] = warp(t, 3, 34)
        want(res["warp"] == [3, 17], "not in Sector 3 room 17: %r", res["warp"])
        t.run(30)
        for step, keys in (("still", "none"), ("walk", "LEFT")):
            t.keys(keys)
            t.write(PROF + 14, 8, 0)
            lines, fc0 = [], t.read(FC16, 16)
            for _ in range(60):
                t.run(1)
                lines.append(t.read(PROF, 8))
            res[step] = {"mean": round(sum(lines) / len(lines), 2), "max": max(lines),
                         "game_frames": (t.read(FC16, 16) - fc0) & 0xFFFF, "x": t.read(F_X, 16)}
            want(res[step]["mean"] <= BUDGET[step], "%s: his update took %.2f lines a frame (budget %.1f)", step,
                 res[step]["mean"], BUDGET[step])
            res[step]["copy_max"] = t.read(PROF + 14, 8)
        # T (round 5, m8-soma-engine-r5.md 2.1): his frame's tiles go by DMA 3, so the V-blank's copy takes a fraction
        # of the CPU's 8 lines on the frames his picture changes (the walk changes it every few frames)
        want(res["walk"]["copy_max"] and res["walk"]["copy_max"] <= COPY_LINES,
             "T: his tile copy took up to %r lines while he walked (wanted 1 to %d: by DMA)", res["walk"]["copy_max"],
             COPY_LINES)
        t.keys("none")     # (the game frames are recorded, not judged: with the CPU's tile copy the vanilla base still
                           # lags 3 frames in 60 standing there; m8-soma-engine-r4.md 8.5)
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-cost": soma_cost,
          "soma-cost-mars-demo": lambda: soma_cost("soma-cost-mars-demo", "mars-demo")}
