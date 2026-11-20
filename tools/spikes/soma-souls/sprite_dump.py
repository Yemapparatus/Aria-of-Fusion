#!/usr/bin/env python3
"""soma-souls spike (research only, round 4): one of Aria's soul graphics entries (the table at 0x080E13BC, 12 B an
entry: tiles, palette, sprite data, each a pointer to a 4-byte header) as the station's souls.c reads it: its sprite
frames (each part's offset, sheet place, size and flips) and its animations (frame, duration). Prints offsets and
sizes only, from the user's ROM; nothing of the ROM is written anywhere (docs/design/m8-soma-souls.md, round 4).

    python3 tools/spikes/soma-souls/sprite_dump.py ENTRY [--frames N] [--anims N]
"""
import argparse
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import soma_pickups as SP  # noqa: E402

SOUL_GFX = 0x080E13BC


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entry", type=int)
    ap.add_argument("--frames", type=int, default=24)
    ap.add_argument("--anims", type=int, default=12)
    a = ap.parse_args()
    rom = SP.aria_rom()
    u32 = lambda p: struct.unpack_from("<I", rom, p - 0x08000000)[0]  # noqa: E731
    u16 = lambda p: struct.unpack_from("<H", rom, p - 0x08000000)[0]  # noqa: E731
    u8 = lambda p: rom[p - 0x08000000]  # noqa: E731
    e = SOUL_GFX + 12 * a.entry
    tiles, pal, spr = u32(e), u32(e + 4), u32(e + 8)
    print("entry %d: sheet 0x%08X palette 0x%08X sprite data 0x%08X" % (a.entry, tiles + 4, pal + 4, spr))
    tiles += 4
    pal += 4
    frames, anims = u32(spr + 4), u32(spr + 12)
    print("frames at 0x%08X, animations at 0x%08X" % (frames, anims))
    for f in range(a.frames):
        fr = frames + 16 * f
        if not (0x08000000 <= fr < 0x0A000000):
            break
        n = u8(fr + 5)
        parts = u32(fr + 12)
        if n > 16 or not (0x08000000 <= parts < 0x0A000000):
            print("frame %d: (%d parts, 0x%08X): end?" % (f, n, parts))
            break
        out = []
        for i in range(n):
            p = parts + 12 * i
            x, y = struct.unpack_from("<bb", rom, p - 0x08000000)
            out.append("(%d,%d) sheet (%d,%d) %dx%d fl %d" % (x, y, u8(p + 4), u8(p + 5), u8(p + 6), u8(p + 7),
                                                              u8(p + 10)))
        print("frame %2d: %s" % (f, "; ".join(out)))
    for an in range(a.anims):
        ap_ = u32(anims + 4 * an)
        if not (0x08000000 <= ap_ < 0x0A000000):
            break
        n = u16(ap_)
        if n > 64:
            break
        seq = [(u8(ap_ + 4 + 4 * i), u8(ap_ + 5 + 4 * i)) for i in range(n)]
        print("anim %2d: %s" % (an, " ".join("%d:%d" % s for s in seq)))


if __name__ == "__main__":
    main()
