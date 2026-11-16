#!/usr/bin/env python3
"""samus-mode spike (m7 1): vanilla Aria from power-on to its first frames in 00-00, START and A pressed in turn through
the title, the file select and the prologue. Records, every 10 frames once the room is 00-00, Soma's screen position
(player entity +0x40/+0x44, 16.16), the camera (0x0200A09A/0x0200A09E), his room position, facing (+0x58 bit 6),
Aria's game state, input lock and the current sector/room bytes (0x0200009E/F). Screenshots to
build/samus-mode/vanilla-start/. The user's vanilla Aria ROM, Aria mode of the runner (no emulator patching)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import emu  # noqa: E402
import projconfig  # noqa: E402

A_ENT, CAM, GS, LOCK, SR = 0x020004E4, (0x0200A09A, 0x0200A09E), 0x02000010, 0x0200001B, 0x0200009E
rom = projconfig.path(projconfig.load(), "ARIA_ROM")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "vanilla-start")
os.makedirs(out, exist_ok=True)
r = emu.Runner(rom, aos=True, timeout=60)


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


try:
    seen, frames, k = 0, 0, 0
    while frames < 9000 and seen < int(os.environ.get('SEEN', '70')):
        sr = (r.read(SR, 8), r.read(SR + 1, 8))
        ingame = r.read(GS, 8) == 4
        if ingame and sr == (0, 0):
            sx, sy = s32(r.read(A_ENT + 0x40, 32)) / 65536.0, s32(r.read(A_ENT + 0x44, 32)) / 65536.0
            cx, cy = r.read(CAM[0], 16), r.read(CAM[1], 16)
            if seen % 5 == 0:
                print("f %d screen (%.1f, %.1f) camera (%d, %d) room (%.1f, %.1f) facing %d lock %d" % (
                    frames, sx, sy, cx, cy, sx + cx, sy + cy, (r.read(A_ENT + 0x58, 8) >> 6) & 1, r.read(LOCK, 8)),
                    flush=True)
            if seen in (0, 10, 30, 60):
                r.shot(os.path.join(out, "s%02d.png" % seen))
            seen += 1
            if os.environ.get("PRESS_A") and seen % 3 == 0:
                r.press("A", 4, 6)                       # the opening's dialogue, line by line
            r.run(10)
            frames += 10
            continue
        r.press("START" if k % 2 == 0 else "A", 4, 16)
        k += 1
        frames += 20
    print("frames", frames, "seen", seen)
finally:
    r.close()
