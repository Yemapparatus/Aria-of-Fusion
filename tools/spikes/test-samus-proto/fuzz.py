"""Adversarial test of samus-proto: random d-pad + A for N frames with the unit on, then the same frames with the
unit off; diff Aria's RAM outside the swapped ranges, the unit's EWRAM buffers and what the unit draws into.
    python3 tools/spikes/test-samus-proto/fuzz.py ARRIVAL [--frames 3000] [--fusion-base mars] [--mode on|off]
Output: build/test-samus-proto/<arrival>[-mars]/{on,off}.json, ram-*.bin, shots."""
import argparse, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_combined  # noqa
import sram_trace as T  # noqa
CTL = 0x0203B000; SD = 0x02035800 + 0x1244
ap = argparse.ArgumentParser(); ap.add_argument("arrival"); ap.add_argument("--frames", type=int, default=3000)
ap.add_argument("--fusion-base"); ap.add_argument("--mode", default="on"); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--chunk", type=int, default=8)
a = ap.parse_args()
tag = a.arrival + ("-" + a.fusion_base if a.fusion_base else "")
out = os.path.join(ROOT, "build", "test-samus-proto", tag); os.makedirs(out, exist_ok=True)
img = os.path.join(out, "img")
if not os.path.exists(os.path.join(img, "combined.gba")):
    build_combined.build(units="aria", out_dir=img, cold_boot_arrival="aria:" + a.arrival, test_hooks=("samus-proto",),
                         fusion_base=a.fusion_base)
rom = os.path.join(img, "combined.gba")
rng = random.Random(a.seed)
res = {"mode": a.mode, "rows": []}
t = T.Tracer(rom, os.path.join(out, "scratch-" + a.mode), timeout=59)
try:
    met, fr = t.until(1500, 0x02000064, 8, "==", 1); res["in_play"] = fr if met else None
    t.run(30)
    res["buf_nz_before"] = sum(1 for b in t.mem(0x02030000, 0xD400) if b)
    if a.mode == "on":
        t.write(CTL + 1, 8, 1 | 0x10 | 4 | 8 | 0x20 | 0x40)
        t.write(CTL + 0x1E, 8, 1)
        t.write(CTL, 8, 1)
    f0 = t.frame(); af0 = t.read(0x02000000)
    done = 0
    watch = [(0x02000000, 32), (0x02000064, 8), (CTL + 8, 16), (CTL + 4, 32), (SD + 1, 8), (SD + 0x16, 16), (SD + 0x18, 16), (CTL + 0x16, 8)]
    while done < a.frames:
        k = rng.choice([0, 0x10, 0x20, 0x40, 0x80, 0x01, 0x11, 0x21, 0x41, 0x81, 0x10, 0x20])
        if a.mode == "on":
            t.write(CTL + 0x18, 16, k)
        rows, _ = t.frames(a.chunk, watch=watch)
        for r in rows:
            res["rows"].append([r["frame"], k] + r["v"])
        done += a.chunk
        if done in (a.chunk * 10, a.frames // 2):
            t.shot(os.path.join(out, "%s-%d.png" % (a.mode, done)))
    res["emu_frames"] = t.frame() - f0; res["aria_frames"] = t.read(0x02000000) - af0
    res["max_cost"] = t.read(CTL + 0xA, 16); res["proto_frames"] = t.read(CTL + 4)
    t.shot(os.path.join(out, "%s-end.png" % a.mode))
    with open(os.path.join(out, "ram-%s-ewram.bin" % a.mode), "wb") as f: f.write(t.mem(0x02000000, 0x40000))
    with open(os.path.join(out, "ram-%s-iwram.bin" % a.mode), "wb") as f: f.write(t.mem(0x03000000, 0x8000))
except Exception as e:  # noqa
    res["error"] = repr(e)
finally:
    t.close()
json.dump(res, open(os.path.join(out, a.mode + ".json"), "w"))
rows = res["rows"]
print(tag, a.mode, {k: v for k, v in res.items() if k != "rows"}, "rows", len(rows))
if rows and a.mode == "on":
    ys = [r[8] for r in rows]; xs = [r[7] for r in rows]; costs = [r[4] for r in rows]
    print("x range", min(xs), max(xs), "y range", min(ys), max(ys), "max cost", max(costs), "menu set", sorted(set(r[3] for r in rows)),
          "breadcrumb nonzero", sum(1 for r in rows if r[9]))
    lag = sum(1 for i in range(1, len(rows)) if rows[i][2] == rows[i - 1][2])
    print("frames where aria counter did not advance", lag)
