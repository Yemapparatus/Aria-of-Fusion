#!/usr/bin/env python3
"""samus-walls spike (research only): what entities a room holds, and the state of its box bitmap.

New as SOMA in the MARS demo image, then a room by Aria's room request; every room entity slot is listed with its
update routine translated back to a vanilla address, with its HP, position and kind bytes, and the box bitmap
(0x0200F0C0, 0x400 bytes) is counted. How the breakable wall of 00-35 was found. < 60 s.
    python3 tools/spikes/samus-walls/room_entities.py SECTOR ROOM [X Y]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
BITMAP, BITMAP_LEN = 0x0200F0C0, 0x400
IMG = os.environ.get("SW_IMG") or os.path.join(ROOT, "build", "demo-mars", "combined.gba")


def main():
    sector, room = int(sys.argv[1]), int(sys.argv[2])
    x, y = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (200, 200)
    out = os.path.join(ROOT, "build", "samus-walls")
    os.makedirs(out, exist_ok=True)
    delta = layout.load().aria_delta
    t = T.Tracer(IMG, os.path.join(out, "tmp"), timeout=58)
    P = []
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "New as SOMA")
        p.run(90)
        aria_room_request(t, sector, room, x, y)
        p.run(30)
        for _ in range(150):
            p.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        p.run(60)
        from emu_checks import demo_world as W
        print("room asked", sector, room, "at", x, y, "| in game", W.a_room(t), "| mode",
              t.read(0x02000064, 8), "| soma x,y", t.read(P0 + 0x42, 16), t.read(P0 + 0x46, 16))
        for e in range(0x1B, 0xD0):
            fn = t.read(P0 + e * SLOT, 32)
            if not fn:
                continue
            van = (fn & ~1) - delta
            print("  slot %02X  update 0x%08X  hp %5d  x %4d y %4d  kind %02X/%02X"
                  % (e, van, t.read(P0 + e * SLOT + 0x34, 16), t.read(P0 + e * SLOT + 0x42, 16),
                     t.read(P0 + e * SLOT + 0x46, 16), t.read(P0 + e * SLOT + 0x36, 8),
                     t.read(P0 + e * SLOT + 0x37, 8)))
        b = bytes(t.mem(BITMAP, BITMAP_LEN))
        print("bitmap non-zero bytes:", sum(1 for v in b if v), "first:",
              [i for i, v in enumerate(b) if v][:8])
        t.shot(os.path.join(out, "room-%d-%02d.png" % (sector, room)))
    finally:
        t.close()
    print("problems", P)


if __name__ == "__main__":
    main()
