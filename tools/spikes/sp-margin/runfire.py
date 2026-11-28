#!/usr/bin/env python3
"""sp-margin spike (R2 batch 17, lane SP; docs/design/m5-samus-speed.md 12): the samus-speed check's own session
(tools/emu_checks/samus_speed.py, unchanged keys and frames) with every pass of its running-and-firing phase in 00-00
written down: her update's cost (CTL+0x08), its nine segments (CTL+0x60..0x68), the scanline it ended at, the shots
alive, the laps of speed.c, the walk of kinds_scan, her sound requests (sound.c's log) and whether a VBlank fell
inside the update.

    python3 tools/spikes/sp-margin/runfire.py TAG [IMAGE]     # build/sp-margin/<TAG>/passes.json, prints a summary
    DEFINES=SM_MUT_SWAP_FULL python3 tools/spikes/sp-margin/runfire.py TAG       # the check's image with build defines
    PROF=160-171 python3 tools/spikes/sp-margin/runfire.py TAG     # those passes profiled (prof-NNN.txt; pdiff.py)

Without IMAGE the check's own image is built (as the check builds it) under build/sp-margin/images. Extra reads only:
reading memory does not change what the emulator runs, so the check's figures are the same as its own run's. Laps 7,
10 and 11 were filled only by a probe build of m5 12 (sp_start before swap(0), sp_lap(10) after it, sp_lap(7) after
REG_IME, sp_lap(11) after sm_snd_frame, under a define SM_PROBE_SEG4 that was not committed)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import samus_speed as SS  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
import sram_trace as T  # noqa: E402

CTL = SS.CTL
SPD = SS.SPD
SB = SS.SB
SEGS = ["swap_in", "physics", "collision", "graphics", "swap_out", "camera", "hit", "proj", "draw"]

tag = sys.argv[1]
out = os.path.join(ROOT, "build", "sp-margin", tag)
os.makedirs(out, exist_ok=True)
C._STATE["out"] = os.path.join(ROOT, "build", "sp-margin")
if len(sys.argv) > 2:
    img = os.path.abspath(sys.argv[2])
    iw = json.load(open(os.path.join(os.path.dirname(img), "combined.json")))["units"]["samus"].get("iwram") or {}
else:
    opts = dict(C.base_opts("mars-demo"))
    opts.update(W.starts())
    defs = {d: 1 for d in os.environ.get("DEFINES", "").split(",") if d}     # e.g. DEFINES=SM_MUT_SWAP_FULL
    if defs:
        opts["defines"] = defs
    img, info = C.build_variant("speed-demo-mars-demo" + "".join("-" + d.lower() for d in sorted(defs)), units="all",
                                front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    iw = info["units"]["samus"].get("iwram") or {}

passes = []
_read = T.Tracer.read


def read(self, addr, bits=32):
    v = _read(self, addr, bits)
    if addr == CTL + 0x08 and bits == 16:        # only the running-and-firing phase reads her update's cost
        seg = [_read(self, CTL + 0x60 + i, 8) for i in range(9)]
        end = _read(self, CTL + 0x5C, 16)        # seg_v: the scanline at seg(6), the update's last segment
        passes.append({"cost": v, "seg": dict(zip(SEGS, seg)), "end": end, "start": (end - v) % 228,
                       "aria": _read(self, 0x02000000, 32), "updates": _read(self, CTL + 4, 32),
                       "shots": sum(_read(self, SB + 0x960 + i * 0x20, 8) & 1 for i in range(16)),
                       "laps": [_read(self, SPD + i, 8) for i in range(12)],
                       "clip": _read(self, SPD + 0x10, 16), "kinds_wait": _read(self, 0x0203DC29, 8),
                       "hook": _read(self, CTL + 0xCC, 8), "hit": _read(self, CTL + 0x66, 8),
                       "snd_taken": _read(self, 0x0203F31F, 8), "snd_started": _read(self, 0x0203F314, 32),
                       "snd_log": [_read(self, 0x0203F3C0 + 2 * i, 16) for i in range(16)]})
    return v


T.Tracer.read = read
# PROF=A-B: passes A..B (0-based, of the running-and-firing phase) are run under the tracer's profiler, one frame each
# (prof steps the same frame with the same keys, one instruction at a time), into prof-NNN.txt
_run = T.Tracer.run
PROF = [int(x) for x in os.environ["PROF"].split("-", 1)] if os.environ.get("PROF") else None


def run(self, n):
    k = len(passes)
    if PROF and n == 1 and PROF[0] <= k <= PROF[1]:
        return self.cmd("prof 1 %s/prof-%03d.txt" % (out, k))
    return _run(self, n)


T.Tracer.run = run
P = []
res = SS.session(img, out, P, "", iw)
T.Tracer.read = _read
T.Tracer.run = _run
for p in passes:
    # a VBlank (scanline 160) inside the update: start before 160 and the end at or after it, or the update wrapping
    s, e = p["start"], p["end"]
    p["vblank_inside"] = (s < 160 <= e) if s <= e else (s < 160 or e >= 160)
json.dump({"image": img, "run firing": res.get("run firing"), "passes": passes}, open(os.path.join(out, "passes.json"),
                                                                                       "w"), indent=0)
costs = [p["cost"] for p in passes]
print(tag, res.get("run firing"), "passes", len(passes))
top = sorted(range(len(passes)), key=lambda i: -costs[i])[:12]
for i in top:
    p = passes[i]
    print("%3d cost %3d start %3d end %3d vbl %d shots %2d kw %2d seg %s laps %s" % (
        i, p["cost"], p["start"], p["end"], p["vblank_inside"], p["shots"], p["kinds_wait"],
        " ".join("%s=%d" % kv for kv in p["seg"].items()), p["laps"]))
for k in SEGS:
    v = [p["seg"][k] for p in passes]
    print("%-10s mean %5.1f max %3d" % (k, sum(v) / len(v), max(v)))
vb = [p["cost"] for p in passes if p["vblank_inside"]]
nv = [p["cost"] for p in passes if not p["vblank_inside"]]
print("VBlank inside: %d passes, mean %.1f max %s; outside: %d, mean %.1f max %s" % (
    len(vb), sum(vb) / max(1, len(vb)), max(vb) if vb else None, len(nv), sum(nv) / max(1, len(nv)),
    max(nv) if nv else None))
