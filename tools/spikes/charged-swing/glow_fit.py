"""Lane C, round 6 (docs/design/m13-charged-swing.md 4): the colour and strengths of Soma's charge glow, fitted to
Fusion's own.

Fusion's glow (mf samus.c SamusUpdatePalette) swaps her suit's palette for four palettes of
sSamusPal_ChargingChargeBeam_BothRows (vanilla 0x0828ECFC, 16 colours a step; ref/mf database.json) while the beam is
full. His palette is not hers, so hers cannot be copied onto him. This finds the one colour T and the strengths k0..k2
(of 32) for which blending each of her default colours (sSamusPal_Default_Row0_Fusion, 0x0828DD7C) towards T by k, as
src/soma/soma_gfx.c blend() does, comes nearest (least squares over the 13 colours that are not transparent, white
or grey) to her steps 0, 1 and 2 (her step 3 is step 1's palette: read). charge.c then blends his colours the same way.

Read from the user's Fusion ROM at run time; nothing of it is written anywhere. Prints the fit and its error.
Run: python3 tools/spikes/charged-swing/glow_fit.py   (a plain search)
Result at 92d4f92 (2026-11-20): T (31, 16, 17) (RGB15 0x461F), k 8, 17, 21; rms 4.0 colour units of 31, worst
one channel 16 off. 18 s.
"""
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import verify_roms  # noqa: E402

DEFAULT, CHARGING = 0x0828DD7C, 0x0828ECFC
USED = (2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15)


def main():
    r = verify_roms.verified_rom("fusion")

    def pal(a):
        return [(c & 31, (c >> 5) & 31, (c >> 10) & 31) for c in struct.unpack_from("<16H", r, a - 0x08000000)]
    d = pal(DEFAULT)
    steps = [pal(CHARGING + 32 * k) for k in range(4)]
    print("step 3 is step 1:", steps[3] == steps[1])

    def blend(a, b, k):
        v = (b - a) * k
        return a + (abs(v) // 32) * (1 if v >= 0 else -1)
    best = None
    for T in ((tr, tg, tb) for tr in range(16, 32) for tg in range(32) for tb in range(32)):
        tot, ks = 0, []
        for s in steps[:3]:
            bk = None
            for k in range(1, 33):
                e = sum((blend(d[i][j], T[j], k) - s[i][j]) ** 2 for i in USED for j in range(3))
                if bk is None or e < bk[0]:
                    bk = (e, k)
            tot += bk[0]
            ks.append(bk[1])
        if best is None or tot < best[0]:
            best = (tot, T, ks)
    tot, T, ks = best
    worst = max(abs(blend(d[i][j], T[j], k) - s[i][j]) for s, k in zip(steps, ks) for i in USED for j in range(3))
    print("T", T, "k", ks, "rms %.1f" % math.sqrt(tot / (3 * len(USED) * 3)), "worst", worst)
    print("RGB15 0x%04X" % (T[0] | T[1] << 5 | T[2] << 10))


if __name__ == "__main__":
    main()
