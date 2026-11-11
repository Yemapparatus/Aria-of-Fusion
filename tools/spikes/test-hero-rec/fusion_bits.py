"""Reproduce two VERIFIED claims of port-hero-records.md in Fusion: suitMiscStatus bit 7 set by the game after a
poke of 0x3B, and weaponHighlighted rewritten every frame. python3 tools/spikes/test-hero-rec/fusion_bits.py"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402
OUT = os.path.join(ROOT, "build", "test-hero-rec")
t = T.Tracer(os.path.join(OUT, "img-fusion", "combined.gba"), os.path.join(OUT, "tmp"))
r = {}
try:
    t.until(1500, 0x03000BDE, 16, "==", 1)
    t.run(60)
    for v in (0x3B, 0x01, 0x10, 0x20):
        t.write(0x0300131C, 8, v)
        t.run(2)
        r["suit poke 0x%02X -> after 2 frames" % v] = hex(t.read(0x0300131C, 8))
    for v in (1, 2):
        t.write(0x0300124C, 8, v)
        t.run(2)
        r["whl poke %d -> after 2" % v] = t.read(0x0300124C, 8)
finally:
    t.close()
json.dump(r, open(os.path.join(OUT, "result-fusion-bits.json"), "w"), indent=1)
print(r)
