#!/usr/bin/env python3
"""Lane SX, round R2 (docs/design/m14-sox.md 3; the lead's answer 4): Main Deck room 13's collision map in go mode,
read from Fusion's own RAM in the emulator (gBackgroundsData +0x18 pClipDecomp, its width and height; each block's
collision type through gTilemapAndClipPointers +4 pClipCollisions or, for tilemap values, Fusion's
sClipdataTilemapCollisionTypes, as soma.c soma_clip_kind reads them), with the Core-X target's place (sprite 0x0E).

    python3 tools/spikes/sox/room13.py TAG

sox-steal's start to the Ice Beam Core-X (tools/emu_checks/sox.py to_core). Prints an ASCII map, one character a block
(16 px): '#' solid, '.' air, '=' pass-through from below, '/' '\\' slopes, 'D' door, 'o' other; 'X' the target's
block, 'S' his. Writes build/sox/room13-<TAG>/map.txt. Emulator only (mGBA through tools/sram_trace.py).
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import sox as X  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

BGD, TCP = 0x03000084, 0x03004DDC
TILEMAP_TYPES = 0x083BF5C0             # mf sClipdataTilemapCollisionTypes (vanilla; the Fusion half is not moved)
CH = {0: ".", 1: "#", 2: "/", 3: "\\", 4: "/", 5: "/", 6: "\\", 7: "\\", 8: "o", 9: "o", 10: "o", 11: "D", 12: "="}


def main():
    tag = sys.argv[1]
    out = os.path.join(projconfig.BUILD, "sox", "room13-" + tag)
    os.makedirs(out, exist_ok=True)
    C._STATE["out"] = out
    img = X.image("sox-room13", "")
    res, problems = {}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        X.to_core(t, p, P, want, res, out)
        ptr = t.read(BGD + 0x18, 32)
        w, h = t.read(BGD + 0x1C, 16), t.read(BGD + 0x1E, 16)
        raw = bytes(t.mem(ptr, 2 * w * h))
        coll = t.read(TCP + 4, 32)
        ctab = bytes(t.mem(coll, 0x400))
        ttab = bytes(t.mem(layout.load().to_combined("fusion", TILEMAP_TYPES), 0x400))
        tgt = [s for s in B.sprites(t) if s["id"] == 0x0E]
        hx, hy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
    finally:
        t.close()
    lines = ["room 13: %d x %d blocks; target %r; Soma (%d, %d)" % (w, h, [(s["x"], s["y"]) for s in tgt], hx, hy)]
    tx, ty = (tgt[0]["x"] >> 6, tgt[0]["y"] >> 6) if tgt else (-1, -1)
    lines.append("     " + "".join(str((x // 10) % 10) for x in range(w)))
    lines.append("     " + "".join(str(x % 10) for x in range(w)))
    for y in range(h):
        row = []
        for x in range(w):
            c = struct.unpack_from("<H", raw, 2 * (y * w + x))[0]
            k = ttab[c & 0x7FFF] if c & 0x8000 else ctab[c & 0x3FF]
            ch = CH.get(k, "o")
            if (x, y) == (tx, ty):
                ch = "X"
            elif (x, y) == (hx >> 6, (hy - 1) >> 6):
                ch = "S"
            row.append(ch)
        lines.append("%4d %s" % (y, "".join(row)))
    text = "\n".join(lines)
    open(os.path.join(out, "map.txt"), "w").write(text + "\n")
    print(text)
    print(problems)


if __name__ == "__main__":
    main()
