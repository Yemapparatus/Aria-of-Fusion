"""Spike (lane PC, batch 14): the four BG canister pictures (tools/soma_pickups.py canister_pictures), the new whole
ones above the old half ones, in Aria's OBJ row 6's colours, scaled up, into build/m15-playtest/canister-preview.png.

    python3 tools/spikes/m15-playtest/canister_preview.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(__file__))
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402
from zoom import write_png  # noqa: E402


def pixels(pic):
    px = [[0] * 16 for _ in range(16)]
    for t, (ty, tx) in enumerate(((0, 0), (0, 8), (8, 0), (8, 8))):
        for y in range(8):
            for x in range(8):
                b = pic[32 * t + 4 * y + x // 2]
                px[ty + y][tx + x] = (b >> (4 * (x & 1))) & 15
    return px


def main():
    rom = SP.aria_rom()
    row6 = SP._u16s(rom, SP.ARIA_OBJ_ROWS[6], 16)
    rows = [SP.canister_pictures(rom)[0], SP.canister_pictures(rom, half=True)[0]]
    k, gap = 8, 4
    w, h = 4 * (16 + gap) * k, 2 * (16 + gap) * k
    rgb = bytearray([40, 40, 60] * w * h)
    for r, pics in enumerate(rows):
        for c, pic in enumerate(pics):
            px = pixels(pic)
            for y in range(16):
                for x in range(16):
                    v = px[y][x]
                    if not v:
                        continue
                    col = row6[v]
                    cc = bytes(((col & 31) * 8, ((col >> 5) & 31) * 8, ((col >> 10) & 31) * 8))
                    for dy in range(k):
                        for dx in range(k):
                            X = (c * (16 + gap) + x) * k + dx
                            Y = (r * (16 + gap) + y) * k + dy
                            rgb[(Y * w + X) * 3:(Y * w + X) * 3 + 3] = cc
    out = os.path.join(projconfig.BUILD, "m15-playtest", "canister-preview.png")
    write_png(out, w, h, rgb)
    print(out)


if __name__ == "__main__":
    main()
