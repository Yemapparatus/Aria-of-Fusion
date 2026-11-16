#!/usr/bin/env python3
"""samus-mode spike (m7): the journey on the mode's image (make samus-mode): New as SAMUS, the gunship lowers her;
she steps away and back under it and stands still, it pulls her up; the departure (Fusion's ending, stage 2 of its
first cutscene) runs until the impact's sub-stage, a fade, the handover to the castle's start. Logs every change of
Fusion's game mode, the ending's sub-mode, the cutscene's stage and sub-stage and the mode's state (IWRAM 0x03006370),
then Aria's room and hold; screenshots to build/samus-mode/journey/.

    python3 tools/spikes/samus-mode/journey.py [IMAGE]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
import sram_trace as T  # noqa: E402

img = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TOOLS, "..", "build", "samus-mode", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "journey")
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
P = []
p = AP.Play(t, P)
X, Y, POSE = 0x0300125A, 0x0300125C, 0x03001245


def fstate():
    return (t.read(C.F_MODE, 16), t.read(0x03000BE0, 16), t.read(0x0300148C, 16), t.read(0x03001698, 8),
            t.read(0x03006370, 8))


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, P, "New as SAMUS")
    t.run(150)                                       # the release
    x0, y0 = t.read(X, 16), t.read(Y, 16)
    print("released at x %d y %d pose 0x%02X" % (x0 // 4, y0 // 4, t.read(POSE, 8)), flush=True)
    t.shot(os.path.join(out, "a-released.png"))
    t.keys("LEFT")
    t.run(25)
    t.keys("none")
    t.run(50)
    for _ in range(200):                             # back under the ship, to the same quarter-pixel column
        x = t.read(X, 16)
        if abs(x - x0) <= 4:
            break
        t.keys("RIGHT" if x < x0 else "LEFT")
        t.run(1)
    t.keys("none")
    print("back at x %d (ship x %d)" % (t.read(X, 16) // 4, x0 // 4), flush=True)
    last, n, shots = None, 0, 0
    for i in range(2400):
        t.run(1)
        st = fstate()
        if st != last:
            print(i, "mode %d sub %d stage %d substage %d state %d pose 0x%02X" % (st + (t.read(POSE, 8),)), flush=True)
            last = st
        if st[0] == 9 and i % 60 == 0 and shots < 8:
            t.shot(os.path.join(out, "b-ending-%d.png" % i))
            shots += 1
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1:
            n += 1
            if n == 60:
                t.shot(os.path.join(out, "c-castle.png"))
                print(i, "castle: room", W.a_room(t), "x", W.a_x(t), "lock", t.read(C.A_LOCK, 8), flush=True)
                break
    print("problems", P)
finally:
    t.close()
