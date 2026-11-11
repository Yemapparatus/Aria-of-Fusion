"""Spike (soma-hero): which of Soma's animations Aria plays for each move. Power on into an Aria cold-boot arrival,
press a key sequence and record per frame the player entity's animation pointer (+0x68), mapped to an index of the
animation list (vanilla 0x08639660), plus the DMA-queue entries that copy into the weapon block (tiles 0x310-0x37F).
    python3 tools/spikes/soma-hero/aria_anims.py IMAGE OUTDIR
Image: build_combined --units all --cold-boot-arrival aria:<room>. Addresses vanilla; Aria half at + ARIA_DELTA.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

ENT = 0x020004E4
LIST = 0x08639660
QUEUE = 0x030034B8
SEQ = [("stand", None, 40), ("walkL", "LEFT", 40), ("turnR", "RIGHT", 12), ("walkL2", "LEFT", 20), ("idle", None, 30),
       ("jump", "A", 70),
       ("land", None, 40), ("attack", "B", 6), ("attack2", None, 34), ("crouch", "DOWN", 40), ("up", None, 30),
       ("back", "B", 6), ("back2", None, 30)]


def main(img, out):
    os.makedirs(out, exist_ok=True)
    meta = json.load(open(img[:-4] + ".json")) if os.path.exists(img[:-4] + ".json") else {}
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rec = {"frames": [], "weapon_dma": []}
    try:
        t.until(3000, 0x02000010, 8, "==", 1)
        t.run(120)
        # The list lives in ROM; read through the bus at its translated address. Find its delta from the entity's
        # pointer: whatever the delta, the stand animation pointer appears in the list.
        lst = t.mem(LIST + layout_delta(), 4 * 128)
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        rec["list"] = ["0x%08X" % p for p in ptrs]
        for name, k, n in SEQ:
            t.keys(k)
            for f in range(n):
                t.run(1)
                e = t.mem(ENT, 0x84)
                a = int.from_bytes(e[0x68:0x6C], "little")
                idx = ptrs.index(a) if a in ptrs else None
                q = t.mem(QUEUE, 16 * 16)
                for j in range(16):
                    s, d = (int.from_bytes(q[j * 16 + o:j * 16 + o + 4], "little") for o in (0, 4))
                    if 0x06016200 <= d < 0x06017200:
                        rec["weapon_dma"].append({"seq": name, "f": f, "src": "0x%08X" % s, "dst": "0x%08X" % d,
                                                  "w2": q[j * 16 + 8:j * 16 + 16].hex()})
                rec["frames"].append({"seq": name, "f": f, "anim": idx, "ptr": "0x%08X" % a, "e6c": e[0x6C:0x70].hex()})
                if f in (5, n - 1):
                    t.shot(os.path.join(out, "aria_%s_%02d.png" % (name, f)))
        rec["pal1"] = t.mem(0x05000220, 32).hex()
    finally:
        t.close()
    json.dump(rec, open(os.path.join(out, "anims.json"), "w"), indent=0)
    last = None
    for r in rec["frames"]:
        key = (r["seq"], r["anim"])
        if key != last:
            print(r["seq"], r["f"], "anim", r["anim"], r["ptr"])
            last = key
    seen = {}
    for w in rec["weapon_dma"]:
        seen.setdefault((w["src"], w["dst"]), w)
    for k, w in list(seen.items())[:30]:
        print("wdma", w["seq"], w["f"], k, w["w2"])


def layout_delta():
    return layout.load().aria_delta


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
