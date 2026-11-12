#!/usr/bin/env python3
"""Fusion's dying sequence, Samus against Soma: frames from the dying pose to game mode 8 and the sequence's own
counters per frame (docs/design/m4-soma-life.md 2.3).

    python3 tools/spikes/soma-life/death_rate.py samus|soma [BASE]
"""
import os
import sys

import sl

WHO = sys.argv[1]
BASE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "vanilla" else None


def main():
    img, info = sl.image("life", BASE)
    s = sl.Session(img, os.path.join(sl.OUT, "death-rate-" + WHO))
    t = s.t
    try:
        if WHO == "soma":
            s.to_fusion(0x0003, 200, 60)
        else:
            t.sram_load(b"\x00" * 0x8000)
            t.cmd("reset")
            t.clear_trace()
            sl.F.wait_screen(t)
            sl.F.key(t, "A")
            sl.F.key(t, "A")
            t.keys("A")
            sl.F.catch_entry(t, 40)
            t.keys("none")
            s.first_fusion_frame()
            t.run(30)
            s.exit_to(0x0003)
            s.first_fusion_frame()
            t.run(30)
        s.play((("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 40)))
        print("room", t.read(0x0300002D, 8), "soma on", t.read(sl.SOMA_ON, 8))
        if WHO == "soma":
            t.write(sl.SOMA_HP, 16, 1)
            t.run(1)
            t.write(sl.SPRITES + 0x38 + 4, 16, t.read(sl.F_X, 16))
            t.write(sl.SPRITES + 0x38 + 2, 16, t.read(sl.F_Y, 16) + 1)
        else:
            t.write(sl.G_EQUIPMENT, 16, 1)
            t.run(1)
            t.write(sl.SPRITES + 0x38 + 4, 16, t.read(sl.F_X, 16))
            t.write(sl.SPRITES + 0x38 + 2, 16, t.read(sl.F_Y, 16) + 1)
        n = None
        prev = None
        for f in range(500):
            t.run(1)
            d = bytes(t.mem(sl.SAMUS, 0x24))
            st = bytes(t.mem(0x030012D8, 4))
            mode = t.read(sl.F_MODE, 16)
            if d[1] == 0x3E and n is None:
                n = f
            key = (d[1], d[0x0F] // 8, d[0x21], st[0], st[2], mode)
            if key != prev and n is not None:
                print(f - n, "pose %x counter %d animFrame %d animDur %d stage %d palRow %d mode %d subcounter(lastWall) %d" % (
                    d[1], d[0x0F], d[0x21], d[0x20], st[0], st[2], mode, d[0x10] | d[0x11] << 8))
                prev = key
            if mode == 8:
                break
        print("frames from the dying pose to mode 8:", f - n if n is not None else None)
    finally:
        s.close()


if __name__ == "__main__":
    main()
