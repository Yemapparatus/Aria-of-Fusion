"""Spike (lane PA): which Aria enemy ids each room holds once loaded through Aria's room request (as Soma, on the demo
image). ROOMS="4-0,4-1,..." (sector-index pairs of the room table). Prints the game's own sector/room and the ids
(an "o" after an id: no HP, an object).

    cd tools && ROOMS=4-0,4-1 python3 spikes/pa-castle/scan.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_statue as S  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    rooms = [tuple(int(v) for v in r.split("-")) for r in os.environ["ROOMS"].split(",")]
    C.set_out(os.path.join(projconfig.BUILD, "pa-castle", "spike"))
    P = []
    img, info = S.image()
    s = Session(C.out_dir("scan"), "X", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New", P)
        p.aria_ctl(300)
        for sec, rm in rooms:
            ptr = aria_room_request(t, sec, rm, 60, 60)
            p.until(lambda r: r["a_room"] == ptr, 600)
            p.run(int(os.environ.get("SETTLE", "60")))
            ids = []
            for i in range(0x1B, 0xD0):
                e = 0x020004E4 + 0x84 * i
                if t.read(e, 32):
                    ids.append("%02X" % t.read(e + 0x36, 8) + ("" if t.read(e + 0x34, 16) else "o")
                               + ("h" if t.read(e + 0x80, 32) else "") + ("x" if t.read(e + 0x72, 8) & 4 else ""))
            print(sec, rm, list(W.a_room(t)), " ".join(ids), flush=True)
    finally:
        s.close()


if __name__ == "__main__":
    main()
