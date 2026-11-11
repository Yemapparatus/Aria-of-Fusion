"""Spike (soma-gfx): look for ROM pointers into Soma's graphics pages (vanilla 0x081604A8-0x081C0000, translated) held
in EWRAM or IWRAM, at two moments (standing; walking), to find where Aria keeps the per-frame tile source.
    python3 tools/spikes/soma-gfx/find_src.py IMAGE OUTDIR
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import sram_trace as T  # noqa: E402
LO, HI = 0x081604A8 + 0x00800000, 0x081C0000 + 0x00800000


def scan(t):
    hits = {}
    for base, size in ((0x02000000, 0x40000), (0x03000000, 0x8000)):
        m = t.mem(base, size)
        for o in range(0, size, 4):
            v = int.from_bytes(m[o:o + 4], "little")
            if LO <= v < HI:
                hits["0x%08X" % (base + o)] = "0x%08X" % v
    return hits


t = T.Tracer(sys.argv[1], os.path.join(sys.argv[2], "tmp"))
out = {}
try:
    t.until(3000, 0x02000010, 8, "==", 1)
    t.run(150)
    out["stand"] = scan(t)
    t.keys("LEFT")
    for i in range(6):
        t.run(3)
        out["walk%d" % i] = scan(t)
finally:
    t.close()
json.dump(out, open(os.path.join(sys.argv[2], "find_src.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v)
