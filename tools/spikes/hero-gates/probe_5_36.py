"""Verifier probe (port-hero-gates.md 7): fresh Samus from arrival s3-s5-tube-s5 through 5/36. Run from the repository root:
    python3 tools/spikes/hero-gates/probe_5_36.py   (writes build/verify-hero-gates/emu2/)"""
import sys, os, json
sys.path.insert(0, "tools")
from emu_checks import _common as C
from emu_checks import fusion_crossing as F
out = os.path.abspath("build/verify-hero-gates/emu2"); os.makedirs(out, exist_ok=True); C.set_out(out)
img, _ = C.build_variant("vhg-s3-s5-tube-s5", units="fusion", cold_boot_arrival="fusion:s3-s5-tube-s5")
r = C.Runner(img, aos=False)
log = []
def s(): x = F.sample(r); return (x["area"], x["room"], x["x"], x["y"], x["pose"])
try:
    r.run(120)
    exec("for i in range(60):\n r.keys('LEFT'+('+B' if i%6==0 else '+A' if i%6 in (1,2,3) else '')); r.run(10)\n if F.sample(r)['room']==36 and i>45: break"); log.append(("left500", s())); r.shot(os.path.join(out, "536-left500.png"))
    r.keys("RIGHT"); r.run(40); r.keys("none"); r.run(30); log.append(("step", s())); r.shot(os.path.join(out, "536-step.png"))
    r.keys("none"); r.run(10)
    for i in range(12):   # jump, then shoot down in the air
        r.keys("A"); r.run(15); r.keys("A+DOWN+B"); r.run(10); r.keys("none"); r.run(30)
    log.append(("shootdown", s())); r.shot(os.path.join(out, "536-shootdown.png"))
    for key in ("RIGHT", "LEFT"):
        for i in range(30):
            r.keys(key + ("+B" if i % 3 == 0 else "")); r.run(10)
        log.append((key, s())); r.shot(os.path.join(out, "536-%s.png" % key))
    rooms=[]
    for key in ("DOWN","DOWN+LEFT","LEFT","RIGHT"):
        for i in range(25):
            r.keys(key + ("+B" if i % 4 == 0 else "")); r.run(10)
            q=s()
            if not rooms or rooms[-1]!=q[:2]: rooms.append(q[:2])
        log.append((key+"2", s())); r.shot(os.path.join(out, "536-%s-2.png" % key))
    log.append(("rooms", rooms))
finally:
    r.close()
print(json.dumps(log))
