"""Spike (lane I3, batch 16; m14-integration.md 20.7): which Top Floor rooms (sector 9) hold a save statue, and where.

    python3 tools/spikes/i3-endgame/statues.py IMAGE [SECTOR]

New as Soma on IMAGE (a seed's image), then every room of the sector by Aria's room request: in play, the statue's
entity (swap_statue.statue: its update Object1CUpdate) and its x. Prints one line a room.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import swap_statue as SS  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

ROOMS = (45, 17, 22, 29, 22, 15, 35, 56, 23, 26, 12, 41)   # tools/aria_doors.py ROOM_COUNTS


def main(img, sector=9):
    P = []
    t = T.Tracer(img, os.path.join("build", "i3-endgame", "tmp-statues"), timeout=170)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        p.run(60)
        for r in range(ROOMS[sector]):
            aria_room_request(t, sector, r, 120, 100)
            for _ in range(200):
                t.run(1)
                if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and list(W.a_room(t)) == [sector, r]:
                    break
            t.run(10)
            st, _ = SS.statue(t)
            x = AP.AC.sx(t.read(st + 0x42, 16)) + t.read(0x0200A09A, 16) if st else None
            print("%02d-%02d in %r statue %s x %s" % (sector, r, list(W.a_room(t)), st and "0x%08X" % st, x))
    finally:
        t.close()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 9)
