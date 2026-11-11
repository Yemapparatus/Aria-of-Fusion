"""Spike (fusion-elevators): the Restricted Lab elevator (MD/67/d154 <-> S1/31/d65) through the check's tour,
at event 0 (the arrival record's fresh-game story state). Results: build/fusion-elevators/spike/fusion-elevator/lab/."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import fusion_elevator as E  # noqa: E402

C.set_out(os.path.join(C.projconfig.BUILD, "fusion-elevators", "spike"))
ok, res = E.run_chain(["lab"], tag="lab")
print(ok)
print(json.dumps(res, indent=1)[:4000])
