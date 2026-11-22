"""Spike (lane S2, round R1; docs/design/m14-swap.md 10): the landing's save, without the Omega's fight.

On the ship-prompt check's image (the Samus playtest mode's options), New as SOMA, Mina's question to the station, the
ship's "To castle"; while the departure's scene runs, the departure's state byte (Fusion IWRAM 0x03006370) is given
its after-the-Omega bit (4), so the hand-over goes to the landing's arrival as the flight after the Omega does. In
the castle: the question, then SWAP=1: Swap first (Samus), then Stay; the death (his or hers); then 240 frames after
the restore, sampled every 10 frames (lit pixels, Aria's in-game state gEwramData+0x64, the hero's x) with pictures.

    python3 tools/spikes/swap/landing_probe.py [swap]
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import ship_swap as X  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    swap = sys.argv[1:] == ["swap"]
    C.set_out(os.path.join(projconfig.BUILD, "swap2", "spike"))
    out = C.out_dir("landing" + ("-swap" if swap else ""))
    img, _ = C.build_variant("ship-prompt", units="all", front_end=True, hero_screen=True, hero_units=True,
                             **X.mode_opts())
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
    P = []
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        for _ in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
                break
        t.run(30)
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        SM.talk(p, SM.MINA_X)
        SM.go_yes(p, P, "yes")
        SM.release(t)
        X.walk_under(t)
        X.asked(t)
        for k in ("RIGHT", "RIGHT", "A"):
            p.press(k, 2, 6)
        for i in range(300):
            t.run(1)
            if t.read(SM.MODE_STATE, 8) & 3:
                t.write(SM.MODE_STATE, 8, t.read(SM.MODE_STATE, 8) | 4)
                break
        for i in range(1500):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and AP.engine_of(p.run(1)[-1]) == "aria":
                break
        for i in range(200):
            t.run(1)
            if t.read(X.A_SWAP_STATE + 5, 8) == 2:
                break
        t.run(12)
        res["asked"] = t.read(X.A_SWAP_STATE + 5, 8)
        if swap:
            p.press("LEFT", 2, 6)
            p.press("A", 2, 6)
            for i in range(300):
                t.run(1)
                if t.read(X.A_SWAP_STATE + 5, 8) == 2:
                    break
            t.run(12)
        p.press("A", 2, 30)
        res["saves"] = X.saves(t)
        res["x_saved"] = W.a_x(t)
        t.shot(os.path.join(out, "1-saved.png"))
        if swap:
            f = H.samus_dies_in_castle(p, P, out, t.read(0x020004E4, 32), "death")
        else:
            f = AP.soma_dies(p, "death", P)
        res["death"] = f
        trace = []
        for i in range(240):
            row = p.run(1)[-1]
            if i % 10 == 0:
                trace.append((i, row["lit"], t.read(C.A_GS, 8), t.read(C.A_MENU, 8), W.a_x(t), list(W.a_room(t))))
            if i in (5, 15, 30, 60, 120, 239):
                t.shot(os.path.join(out, "2-after-%03d.png" % i))
        res["after"] = trace
    finally:
        t.close()
    res["problems"] = P[:10]
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
