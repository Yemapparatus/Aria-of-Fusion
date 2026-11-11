"""Spike (fusion-elevators): the check's tour on the MARS base. Results under build/fusion-elevators/spike/."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import fusion_elevator as E  # noqa: E402

C.set_out(os.path.join(C.projconfig.BUILD, "fusion-elevators", "spike"))
print(C.base_unavailable("mars"))
ok, res = E.run_chain(E.SECTORS, base="mars")
print(ok, res["problems"])
for leg in res["legs"]:
    print(leg["arrival"], json.dumps({k: leg[k] for k in leg if k != "arrival"})[:400])
