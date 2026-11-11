"""Which bytes of Fusion's IWRAM window does her code leave non-zero (the window starts all zero)? Runs the 03-23
prototype with drawing for about 300 frames of idle, run, jump and fall, then lists the non-zero spans of her buffer
(Fusion IWRAM offsets). Output: build/samus-proto/window_census.json.
    python3 tools/spikes/samus-proto/window_census.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_proto as R  # noqa: E402

d = os.path.join(R.OUT, "img-dance-hall-03-23")
R.build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:dance-hall-03-23", test_hooks=("samus-proto",))
t = R.T.Tracer(os.path.join(d, "combined.gba"), os.path.join(R.OUT, "scratch"), timeout=58)
try:
    t.until(1500, R.A_MENU, 8, "==", 1)
    t.run(30)
    t.write(R.CTL + 0x0E, 16, 6)
    t.write(R.CTL + 0x10, 16, 9)
    t.write(R.CTL + 0x01, 8, 1 | 4 | 8 | 0x10 | 0x20)
    t.write(R.CTL, 8, 1)
    for k, n in ((0, 60), (R.RIGHT, 40), (0, 20), (R.KA, 20), (0, 40), (R.LEFT, 40), (R.KA | R.LEFT, 30), (0, 40)):
        R.K(t, k)
        t.run(n)
    buf = t.mem(R.SAMUS_BUF, 0x5630)
finally:
    t.close()
spans, i = [], 0
while i < len(buf):
    if buf[i]:
        j = i
        while j < len(buf) and any(buf[j:j + 16]):
            j += 1
        spans.append([i, j])
        i = j
    else:
        i += 1
tot = sum(b - a for a, b in spans)
res = {"spans": [["0x%04X" % a, "0x%04X" % b] for a, b in spans], "bytes_in_spans": tot,
       "span_hull": ["0x%04X" % spans[0][0], "0x%04X" % spans[-1][1]] if spans else None}
json.dump(res, open(os.path.join(R.OUT, "window_census.json"), "w"), indent=1)
print(json.dumps(res))
