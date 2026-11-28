#!/usr/bin/env python3
"""f-castle-speed spike: the samus-lag check's two sessions (tools/emu_checks/samus_lag.py) on any image, e.g. the
image of m1 before this lane, for the check's "before" figures.

    python3 tools/spikes/f-castle-speed/check_on.py IMAGE TAG      # build/f-castle-speed/check-<TAG>/result.json"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import samus_lag as SL  # noqa: E402

img, tag = sys.argv[1], sys.argv[2]
if os.environ.get("WAITCNT"):
    # a probe of the lead's options only: Aria's WAITCNT (0x4017: the cartridge's first access 3 cycles, the next 1,
    # prefetch on) replaced once in 09-04 (e.g. 0x401B, first access 2 cycles), to see what faster wait states buy
    _start = SL.Fight.start

    def start(self):
        r = _start(self)
        self.t.write(0x04000204, 16, int(os.environ["WAITCNT"], 0))
        return r
    SL.Fight.start = start
out = os.path.join(ROOT, "build", "f-castle-speed", "check-" + tag)
os.makedirs(out, exist_ok=True)
P = []
res = {"image": img, "S": SL.session(img, out, "S", 0, P)}
if os.environ.get("SOMA", "1") == "1":
    res["N"] = SL.session(img, out, "N", 1, P)
res["S_lag"] = sum(res["S"][k]["lag"] for k in "123")
res["problems"] = P
json.dump(res, open(os.path.join(out, "result.json"), "w"), indent=1, default=str)
print(tag, "S lag", res["S_lag"], [(k, res["S"][k]["lag"], res["S"][k]["work_mean"], res["S"][k].get("update_mean"),
                                    res["S"][k].get("swap_mean"), res["S"][k].get("physics_max")) for k in "123"], P)
