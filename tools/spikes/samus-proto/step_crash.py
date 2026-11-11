"""Frame-by-frame look at the frames after a key is given to Samus (finding where a run crashes).
    python3 tools/spikes/samus-proto/step_crash.py KEY [N]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_proto as R  # noqa: E402

key = sys.argv[1] if len(sys.argv) > 1 else "RIGHT"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
d = os.path.join(R.OUT, "img")
R.build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:dance-hall-03-23", test_hooks=("samus-proto",))
t = R.T.Tracer(os.path.join(d, "combined.gba"), os.path.join(R.OUT, "scratch"), timeout=58)
try:
    t.until(1500, R.A_MENU, 8, "==", 1)
    t.run(30)
    t.write(R.CTL + 0x0E, 16, 8)
    t.write(R.CTL + 0x10, 16, 10)
    t.write(R.CTL + 0x02, 16, 10)
    t.write(R.CTL + 0x01, 8, 1 | 2 | (int(os.environ.get("SP_FLAGS", "0"))))
    t.write(R.CTL, 8, 1)
    t.run(10)
    t.keys(key)
    for i in range(n):
        t.run(1)
        s = R.sample(t, key)
        print(s["frame"], "aria", s["aria_frame"], "n", s["proto_frames"], "crumb", t.read(R.CTL + 0x16, 8),
              "pose", s["pose"], "xy", s["x"], s["y"], "v", s["xv"], s["yv"], "cost", s["cost"], "q", s["clip_queries"])
        if s["aria_frame"] == 0:
            break
finally:
    t.close()
