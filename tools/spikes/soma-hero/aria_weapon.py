"""Spike (soma-hero): where the starting sword's swing tiles and palette come from. Press B in Aria; at each swing frame
dump the weapon OBJ block (tiles 0x310-0x37F) and OBJ palette row 1, and search the image for each non-empty tile and
for the palette. Prints offsets only (no ROM bytes are written anywhere).
    python3 tools/spikes/soma-hero/aria_weapon.py IMAGE OUTDIR
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
import sram_trace as T  # noqa: E402
from aria_dump import oam_entries  # noqa: E402


def main(img, out):
    os.makedirs(out, exist_ok=True)
    rom = open(img, "rb").read()
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rec = []
    try:
        t.until(3000, 0x02000010, 8, "==", 1)
        t.run(120)
        t.press("B", 3, 0)
        for f in range(26):
            t.run(1)
            blk = t.mem(0x06016200, 0x70 * 32)
            pal = t.mem(0x05000220, 32)
            allo = oam_entries(t.mem(0x07000000, 1024))
            oam = [e for e in allo if 0x310 <= e["tile"] < 0x380]
            soma = [(e["x"], e["y"], e["hflip"]) for e in allo if e["tile"] == 0x390]
            hits = []
            for i in range(0x70):
                tile = blk[i * 32:i * 32 + 32]
                if tile.count(0) == 32:
                    continue
                p = rom.find(tile)
                hits.append((hex(0x310 + i), hex(0x08000000 + p) if p >= 0 else None))
            pp = rom.find(pal)
            rec.append({"f": f, "oam": oam, "tiles": hits, "pal_at": hex(0x08000000 + pp) if pp >= 0 else None})
            print(f, "soma", soma, [(hex(e["tile"]), e["shape"], e["size"], e["hflip"], e["x"], e["y"], e["pal"]) for e in oam],
                  "pal", rec[-1]["pal_at"])
    finally:
        t.close()
    json.dump(rec, open(os.path.join(out, "weapon.json"), "w"), indent=0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
