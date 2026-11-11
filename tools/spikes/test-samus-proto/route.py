"""Flag-off identity: the aria-route walk on a combined image with samus-proto built in (flag off) against the same
image without it. Both runs --no-aos, boot selector (SELECT held 30 frames).  python3 tools/spikes/test-samus-proto/route.py"""
import json, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ROOT = os.path.normpath(os.path.join(ROOT, ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_combined, emu  # noqa
from emu_checks import _common as C, aria_route as AR  # noqa
OUT = os.path.join(ROOT, "build", "test-samus-proto", "route")
L = C.layout.load()
imgs = {}
for k, th in (("plain", ()), ("unit", ("samus-proto",))):
    d = os.path.join(OUT, "img-" + k)
    if not os.path.exists(os.path.join(d, "combined.gba")):
        build_combined.build(units="aria", out_dir=d, test_hooks=th, front_end=False)
    imgs[k] = os.path.join(d, "combined.gba")
orig = emu.Runner
class NoAos(orig):
    def __init__(self, rom, aos=True, **kw):
        super().__init__(rom, aos=False, **kw)
        self.keys("SELECT"); self.run(30); self.keys("0x0")
AR.C.Runner = NoAos
res = {k: AR.drive(imgs[k], os.path.join(OUT, k), L.to_combined("aria", AR.A_SECTOR_TABLE)) for k in imgs}
res["diff"] = {cp: emu.diff_checkpoint(os.path.join(OUT, "plain"), os.path.join(OUT, "unit"), cp, 0)
               for cp in ("control", "tour")}
res["steps_equal"] = res["plain"]["steps"] == res["unit"]["steps"]
json.dump(res, open(os.path.join(OUT, "result.json"), "w"), indent=1)
print(json.dumps({k: (v if k in ("diff", "steps_equal") else {x: v[x] for x in ("error", "fail", "result", "frames")}) for k, v in res.items()}, indent=1))
