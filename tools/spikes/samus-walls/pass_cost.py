#!/usr/bin/env python3
"""samus-walls spike (research only): what the breakable pass costs while she fires, measured in the speed check's own
room (00-03, three zombies and four candles) by turning the pass off at run time.

New as SAMUS in the MARS demo image, the real ride and crossing, then 00-03 by Aria's room request; her beam fired the
way samus-speed-mars-demo fires it, in three phases: the pass as it ships, the pass switched off (candles.c test
switch 0x0203F7A0 bits 0 and 1, which returns before the 46 slots are walked), then on again. Each phase reports
Aria's own frame counter against emulated frames. The order can be reversed, which is how the first phase's own cost
(the room settling, and the candles being broken by the first shots that reach them) was told apart from the pass's.
< 60 s.

    python3 tools/spikes/samus-walls/pass_cost.py [on-off|off-on]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

CAN, A_FRAME = 0x0203F7A0, 0x02000000
OUT = os.path.join(ROOT, "build", "samus-walls")


def main():
    os.makedirs(OUT, exist_ok=True)
    t = T.Tracer(os.path.join(ROOT, "build", "demo-mars", "combined.gba"), os.path.join(OUT, "tmp-p"), timeout=58)
    P = []
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "New")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator -> 00-04")
        aria_room_request(t, 0, 3, 60, 159)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        p.run(200)

        def phase(name, switch):
            t.write(CAN, 8, switch)
            f0, a0 = t.frame(), t.read(A_FRAME, 32)
            for _ in range(8):
                for k, n in (("RIGHT+B", 3), ("none", 12)):
                    t.keys(k)
                    t.run(n)
            t.keys("none")
            f1, a1 = t.frame(), t.read(A_FRAME, 32)
            res[name] = {"switch": switch, "pct": round(100.0 * (a1 - a0) / max(1, f1 - f0), 2),
                         "frames": f1 - f0, "aria": a1 - a0}

        order = sys.argv[1] if len(sys.argv) > 1 else "on-off"
        if order == "off-on":
            phase("pass_off", 3)
            phase("pass_on", 0)
            phase("pass_off_again", 3)
        else:
            phase("pass_on", 0)
            phase("pass_off", 3)
            phase("pass_on_again", 0)
        t.write(CAN, 8, 0)
    finally:
        t.close()
    print(json.dumps(res, indent=1))
    print("problems", P)


if __name__ == "__main__":
    main()
