#!/usr/bin/env python3
"""swap-anywhere spike (research only; docs/design/m15-swap-anywhere.md): Aria's pause menu, main page, on the demo
image as Soma: dumps BG0's tiles and map, BG1's map, the palettes and the menu's state, so that the place and the look
of an eighth entry ("SWAP") can be chosen. Outputs under build/swap-anywhere/probe/. Nothing is changed.

    python3 tools/spikes/swap-anywhere/menu_probe.py [IMAGE]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.heroes_play import image as heroes_image  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "swap-anywhere", "probe")


def main():
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1:
        img = sys.argv[1]
        info = json.load(open(os.path.splitext(img)[0] + ".json"))
    else:
        img, info = heroes_image(None)
    P = []
    s = Session(OUT, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "aria", "New as Soma", P)
    p.aria_ctl(300)
    p.run(30)
    pos0 = {"x": t.read(0x020004E4 + 0x26, 16), "y": t.read(0x020004E4 + 0x2A, 16),
            "cam": [t.read(0x02000060 + 0x334 - 0x334 + 0xA078 - 0x60 + 0x0, 32)]}
    p.press("START", 3, 50)
    t.shot(os.path.join(OUT, "main.png"))
    d = {"mode": t.read(0x02000064, 8), "cursor": t.read(0x02025553, 8), "state": None,
         "dispcnt": "0x%04X" % t.read(0x04000000, 16), "bg0cnt": "0x%04X" % t.read(0x04000008, 16),
         "bg1cnt": "0x%04X" % t.read(0x0400000A, 16)}
    open(os.path.join(OUT, "vram.bin"), "wb").write(t.mem(0x06000000, 0x10000))
    open(os.path.join(OUT, "pal.bin"), "wb").write(t.mem(0x05000000, 0x400))
    open(os.path.join(OUT, "oam.bin"), "wb").write(t.mem(0x07000000, 0x400))
    bg0 = t.mem(0x0600E000, 0x800)
    used = sorted({int.from_bytes(bg0[i:i + 2], "little") & 0x3FF for i in range(0, 0x800, 2)})
    d["bg0_tiles_named"] = ["0x%03X" % u for u in used]
    bg1 = t.mem(0x0600E800, 0x800)
    d["bg1_rows_17_19"] = [["%04X" % int.from_bytes(bg1[(r * 32 + c) * 2:(r * 32 + c) * 2 + 2], "little")
                            for c in range(12)] for r in (11, 12, 17, 18, 19)]
    d["bg0_rows_12_19"] = [["%04X" % int.from_bytes(bg0[(r * 32 + c) * 2:(r * 32 + c) * 2 + 2], "little")
                            for c in range(10)] for r in range(11, 20)]
    print(json.dumps(d, indent=1))
    json.dump(d, open(os.path.join(OUT, "main.json"), "w"), indent=1)
    t.close()


if __name__ == "__main__":
    main()
