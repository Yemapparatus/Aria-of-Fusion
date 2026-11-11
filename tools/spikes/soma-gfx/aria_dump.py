"""Spike (soma-gfx): watch how Aria draws Soma. Power on into an Aria cold-boot arrival, then per frame record the OAM
entries that use Soma's OBJ block, the player entity, and every ROM pointer in it that falls in Soma's graphics pages.

    python3 tools/spikes/soma-gfx/aria_dump.py IMAGE OUTDIR
Writes OUTDIR/aria_dump.json and screenshots. Image: build_combined --units all --cold-boot-arrival aria:dance-hall-03-23.
Addresses below are vanilla Aria; the image's Aria half is at vanilla + ARIA_DELTA (read from layout.json).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

DELTA = layout.aria_delta() if hasattr(layout, "aria_delta") else None
ENT = 0x020004E4            # player entity slot 0 (0x84 bytes)
A_GS = 0x02000010


def oam_entries(raw):
    out = []
    for i in range(128):
        a0, a1, a2 = (raw[i * 8 + k] | raw[i * 8 + k + 1] << 8 for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200:      # hidden
            continue
        out.append({"i": i, "a0": a0, "a1": a1, "a2": a2, "tile": a2 & 0x3FF, "pal": a2 >> 12,
                    "prio": (a2 >> 10) & 3, "shape": a0 >> 14, "size": a1 >> 14, "hflip": (a1 >> 12) & 1,
                    "x": a1 & 0x1FF, "y": a0 & 0xFF})
    return out


def main(img, out):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rec = {"frames": []}
    try:
        t.until(3000, A_GS, 8, "==", 1)
        t.run(120)
        t.shot(os.path.join(out, "aria_stand.png"))
        seq = [("stand", None, 70), ("walk", "LEFT", 60)]
        rec["pal0_live"] = t.mem(0x05000200, 64).hex()
        for name, k, n in seq:
            t.keys(k)
            for f in range(n):
                t.run(1)
                oam = [e for e in oam_entries(t.mem(0x07000000, 1024)) if e["tile"] >= 0x300]
                ent = t.mem(ENT, 0x84)
                ptrs = {}
                for o in range(0, 0x84, 4):
                    v = int.from_bytes(ent[o:o + 4], "little")
                    if 0x08000000 <= v < 0x0A000000:
                        ptrs["+%02X" % o] = "0x%08X" % v
                blk = b"".join(t.mem(0x06010000 + (0x390 + 32 * r) * 32, 512) for r in range(4))
                rec["frames"].append({"seq": name, "f": f, "oam": oam, "ptrs": ptrs, "ent": ent.hex(), "blk": blk.hex()})
                if f == n - 1 or (name == "walk" and f % 10 == 0):
                    t.shot(os.path.join(out, "aria_%s_%02d.png" % (name, f)))
        t.keys(None)
        rec["pal0"] = t.mem(0x05000200, 64).hex()
        rec["vram_soma"] = t.mem(0x06010000 + 0x300 * 32, 0x100 * 32).hex()
    finally:
        t.close()
    with open(os.path.join(out, "aria_dump.json"), "w") as f:
        json.dump(rec, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
