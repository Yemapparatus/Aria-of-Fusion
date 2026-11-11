"""Spike (soma-gfx): which ROM chunk is in Soma's OBJ block each frame. Reads aria_dump.json (aria_dump.py) and the
combined image, tests the hypothesis "frame n = 2 KiB chunk: n < 148 -> page n//4 at 0x081604A8 + (n//4)*0x2004 + 4 +
(n%4)*0x800; else blob at 0x081AA53C + (n-148)*0x804 + 4" (vanilla), and prints the frame index per captured frame
together with the animation pointer (entity +0x68).

    python3 tools/spikes/soma-gfx/match_frames.py IMAGE DUMP.json
"""
import json
import sys

DELTA = 0x00800000   # cross-checked against layout.json by the caller (tools/layout.py show); spike only


def chunk_addr(n):
    if n < 148:
        return 0x081604A8 + (n // 4) * 0x2004 + 4 + (n % 4) * 0x800
    return 0x081AA53C + (n - 148) * 0x804 + 4


def main(img, dump):
    d = open(img, "rb").read()
    rec = json.load(open(dump))
    table = {}
    for n in range(148 + 46):
        a = chunk_addr(n) + DELTA - 0x08000000
        table[d[a:a + 0x800]] = n
    last = None
    for fr in rec["frames"]:
        b = bytes.fromhex(fr["blk"])
        n = table.get(b)
        key = (fr["seq"], n, fr["ptrs"].get("+68"))
        if key != last:
            oam = [(e["tile"], e["hflip"], e["x"], e["y"]) for e in fr["oam"]][:2]
            print(fr["seq"], fr["f"], "frame", n, "anim", fr["ptrs"].get("+68"), oam)
            last = key
    print("pal0_live", rec.get("pal0_live"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
