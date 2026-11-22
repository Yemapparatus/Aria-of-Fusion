"""Spike (lane S2, round R1; docs/design/m14-swap.md 10): what the station's three-answer prompt looks like, and where
its cursor stands.

On the demo image (`make demo`'s options, New as Samus), Samus saves at Sector 1's station (1/1) as the `heroes`
check does, steps off and back onto the pad until "Save, or swap characters?" is up, and the cursor is read and the
screen shot at each place: on Save (its first frame), after RIGHT, after RIGHT again, after a third RIGHT (no wrap),
then LEFT twice. B then closes it (Cancel). Pictures in build/swap2/spike/prompt-look/.

    python3 tools/spikes/swap/prompt_look.py [mars]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import swap_station as S  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    base = MARS_DEMO_BASE if sys.argv[1:] == ["mars"] else None
    C.set_out(os.path.join(projconfig.BUILD, "swap2", "spike"))
    out = C.out_dir("prompt-look" + C.base_suffix(base))
    P = []
    img, info = H.image(base)
    s = Session(out, "L", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {}
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        launch(p, "fusion", "new", P)
        W.ride_in(p, P, "ride")
        W.to_station_save(p, 0, P, "walk")
        W.after_station_save(p)
        res["remount"] = S.remount(p, 0)
        seq = []
        for i, k in enumerate([None, "RIGHT", "RIGHT", "RIGHT", "LEFT", "LEFT"]):
            if k:
                p.press(k, 2, 6)
            seq.append((k, S.cursor_x(t), t.read(0x03006FDC + 1, 8)))
            t.shot(os.path.join(out, "%d-%s.png" % (i, k or "first")))
        res["cursor"] = seq
        p.press("B", 2, 30)
        res["after_b"] = {"cursor": S.cursor_x(t), "banner": S.banner_up(t), "pose": t.read(W.F_POSE, 8)}
    finally:
        s.close()
    res["problems"] = P
    print(res)


if __name__ == "__main__":
    main()
