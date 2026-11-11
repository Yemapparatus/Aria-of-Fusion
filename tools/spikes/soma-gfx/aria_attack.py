"""Spike (soma-gfx): Soma's weapon swing in Aria. Power on into an Aria cold-boot arrival, press B (attack) and record
every visible OAM entry per frame for 30 frames: which tiles, palettes, sizes the swing adds beyond Soma's own two parts.
    python3 tools/spikes/soma-gfx/aria_attack.py IMAGE OUTDIR
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import sram_trace as T  # noqa: E402
from aria_dump import oam_entries  # noqa: E402

SIZES = {(0, 0): 8 * 8, (0, 1): 16 * 16, (0, 2): 32 * 32, (0, 3): 64 * 64, (1, 0): 16 * 8, (1, 1): 32 * 8,
         (1, 2): 32 * 16, (1, 3): 64 * 32, (2, 0): 8 * 16, (2, 1): 8 * 32, (2, 2): 16 * 32, (2, 3): 32 * 64}


def main(img, out):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rec = []
    try:
        t.until(3000, 0x02000010, 8, "==", 1)
        t.run(120)
        base = {(e["tile"], e["pal"]) for e in oam_entries(t.mem(0x07000000, 1024))}
        t.press("B", 3, 0)
        for f in range(30):
            t.run(1)
            es = [e for e in oam_entries(t.mem(0x07000000, 1024)) if (e["tile"], e["pal"]) not in base]
            rec.append([(e["tile"], e["pal"], e["shape"], e["size"]) for e in es])
            if f in (4, 8):
                t.shot(os.path.join(out, "attack_%02d.png" % f))
    finally:
        t.close()
    json.dump(rec, open(os.path.join(out, "attack.json"), "w"))
    for f, r in enumerate(rec):
        tiles = sum(SIZES.get((s, z), 0) // 64 for _, _, s, z in r)
        print(f, len(r), "tiles", tiles, sorted(set((hex(a), b) for a, b, _, _ in r)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
