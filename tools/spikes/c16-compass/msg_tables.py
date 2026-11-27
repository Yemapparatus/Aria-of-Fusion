"""Spike (lane C, batch 16): vanilla Fusion's English message table (MessageTextPtrs 0x0879CDF4, language 2) against
the MARS-based image's (the same lookup address, MARS's tables): for each of the image's entries, the vanilla entry
with the same pointer and whether the text bytes there are the vanilla ROM's. No text printed.

    IMG=build/leadseed/lead.gba python3 tools/spikes/c16-compass/msg_tables.py
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import projconfig  # noqa: E402
import verify_roms  # noqa: E402
import layout  # noqa: E402

LOOKUP, ENGLISH = 0x0879CDF4, 2


def w(b, a):
    return struct.unpack_from("<I", b, a - 0x08000000)[0]


def text_len(b, a):
    o = a - 0x08000000
    n = 0
    while struct.unpack_from("<H", b, o + 2 * n)[0] != 0xFF00 and n < 400:
        n += 1
    return 2 * (n + 1)


def main():
    van = verify_roms.verified_rom("fusion")
    img = open(os.environ.get("IMG", os.path.join(projconfig.BUILD, "leadseed", "lead.gba")), "rb").read()
    L = layout.load()
    off = L.to_combined("fusion", LOOKUP) - 0x08000000 if hasattr(L, "to_combined") else LOOKUP - 0x08000000
    vl = w(van, LOOKUP + 4 * ENGLISH)
    il_ptr = struct.unpack_from("<I", img, off + 4 * ENGLISH)[0]
    print("vanilla English list 0x%08X; image lookup at 0x%08X -> 0x%08X" % (vl, off + 0x08000000, il_ptr))
    vanilla = [w(van, vl + 4 * k) for k in range(80)]
    for i in range(60):
        try:
            p = struct.unpack_from("<I", img, L.to_combined("fusion", il_ptr) - 0x08000000 + 4 * i)[0]
        except Exception as e:  # noqa: BLE001
            print(i, "unreadable", e)
            break
        k = vanilla.index(p) if p in vanilla else None
        same = None
        if k is not None:
            n = text_len(van, p)
            a = L.to_combined("fusion", p) - 0x08000000
            same = img[a:a + n] == van[p - 0x08000000:p - 0x08000000 + n]
        print("%2d 0x%08X vanilla entry %s text bytes equal %s" % (i, p, k, same))


if __name__ == "__main__":
    main()
