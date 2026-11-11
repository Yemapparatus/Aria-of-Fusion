"""Spike (soma-gfx): what Fusion gives Samus each frame. On an image without the soma-gfx unit: per frame, the OAM
slots SamusDraw writes (gNextOamSlot before and after is not visible from outside, so the OAM entries whose tile
number is below 0x80 are counted), the six graphics lengths in gSamusGraphicsInfo and gSamusPaletteLength.
    python3 tools/spikes/soma-gfx/samus_budget.py IMAGE OUTDIR
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import sram_trace as T  # noqa: E402

GI = 0x0300129C   # gSamusGraphicsInfo (mf linker.ld)


def main(img, out):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rec = []
    try:
        t.until(1500, 0x03000BDE, 16, "==", 1)
        t.run(150)
        for k, n in ((None, 20), ("RIGHT", 40), ("A", 30), ("LEFT", 40), ("B", 20)):
            t.keys(k)
            for f in range(n):
                t.run(1)
                o = t.mem(0x07000000, 1024)
                ents = []
                for i in range(128):
                    a0 = o[i * 8] | o[i * 8 + 1] << 8
                    a2 = o[i * 8 + 4] | o[i * 8 + 5] << 8
                    a1 = o[i * 8 + 2] | o[i * 8 + 3] << 8
                    y = a0 & 0xFF
                    if (a0 & 0x300) != 0x200 and (a2 & 0x3FF) < 0x80 and (y < 160 or y >= 192) and (a0 | a1 | a2):
                        ents.append((i, a2 & 0x3FF, a2 >> 12, (a2 >> 10) & 3))
                g = t.mem(GI, 0x30)
                rec.append({"k": k, "pose": t.read(0x03001245, 8), "samus_oam": ents,
                            "gi": g.hex(), "pal_len": t.read(0x03004D88, 32)})
    finally:
        t.close()
    json.dump(rec, open(os.path.join(out, "samus_budget.json"), "w"), indent=1)
    print("max OAM entries with tile < 0x80:", max(len(r["samus_oam"]) for r in rec))
    print("palette rows used:", sorted({e[2] for r in rec for e in r["samus_oam"]}))
    print("priorities:", sorted({e[3] for r in rec for e in r["samus_oam"]}))
    print("max tile:", max((e[1] for r in rec for e in r["samus_oam"]), default=None))
    print("pal_len:", sorted({r["pal_len"] for r in rec}))
    print("poses:", sorted({r["pose"] for r in rec}))
    print("sample gi:", rec[30]["gi"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
