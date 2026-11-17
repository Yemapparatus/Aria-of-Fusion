#!/usr/bin/env python3
"""soma-pickups spike (research only; docs/design/m8-soma-pickups.md): a tank touched in Sector 4 room 23 by the hero
in play, frame by frame. Uses the soma-pickups check's image (run `python3 tools/test_emu.py soma-pickups` first).
Per frame: LastTankCollected (MARS 0x03004FA4), the hero's position, lane P's RAM, the hero record buffer's first
bytes; pictures every 10 frames to build/soma-pickups/touch/.

    python3 tools/spikes/soma-pickups/touch.py [soma|samus] [Y_OFFSET_SUBPIXELS]
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import soma_pickups as K  # noqa: E402
from emu_checks.soma_life import Play, F_X, F_Y  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
import crossings  # noqa: E402
import layout  # noqa: E402


def main():
    who = sys.argv[1] if len(sys.argv) > 1 else "soma"
    dy = int(sys.argv[2], 0) if len(sys.argv) > 2 else -1
    img = os.environ.get("IMG") or os.path.join(ROOT, "build", "test", "images", "soma-pickups", "combined.gba")
    out = os.path.join(ROOT, "build", "soma-pickups", "touch")
    os.makedirs(out, exist_ok=True)
    p = Play(img, out, "tmp-" + who)
    t = p.t
    try:
        if who == "soma":
            p.new()
            p.wait_aria()
            block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
            print("record", p.put_record(block, 100, 10) is not None)
        else:
            print("new", p.new(soma=False), p.fusion_lit())
        model = crossings.resolve(crossings.load(), layout.load())
        print("exit", p.exit_to(crossings.parse_arrival(K.ARRIVAL, model)), p.fusion_lit())
        print("room", t.read(0x0300002C, 8), t.read(0x0300002D, 8), "pos", t.read(F_X, 16), t.read(F_Y, 16),
              "last", hex(t.read(K.LAST_TANK, 32)), "rec", bytes(t.mem(K.REC, 8)).hex())
        t.shot(os.path.join(out, who + "-0.png"))
        for f in range(240):
            if f < 3:
                t.write(F_X, 16, K.BX * 64 + 32)
                t.write(F_Y, 16, (K.BY + 1) * 64 + dy)
            t.keys("A" if f % 40 == 30 else "none")
            t.run(1)
            if f % 10 == 0 or f < 8:
                print(f, "pos", t.read(F_X, 16), t.read(F_Y, 16), "last", hex(t.read(K.LAST_TANK, 32)),
                      "pk", bytes(t.mem(K.PK, 8)).hex(), "rec", bytes(t.mem(K.REC, 8)).hex(),
                      "pb", t.read(0x03001310 + 9, 8), "gm", t.read(0x03000BE0, 16),
                      "stop", t.read(0x03001348, 16), "ability", t.read(0x0300001B, 8), "jingle", t.read(0x03005730, 8),
                      "tanks", bytes(t.mem(0x030053DC, 16)).hex(), "mode", t.read(0x03000C70, 16))
            if f % 10 == 0:
                t.shot(os.path.join(out, "%s-%03d.png" % (who, f)))
    finally:
        t.close()


if __name__ == "__main__":
    main()
