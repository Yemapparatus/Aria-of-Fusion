"""Spike (fusion-elevators): the check's tour on an image whose elevator arrival hook is switched off
(AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL): the check must fail, showing what the hook changes."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import fusion_elevator as E  # noqa: E402

C.set_out(os.path.join(C.projconfig.BUILD, "fusion-elevators", "spike"))
ok, res = E.run_chain(["s1"], tag="nohook", defines={"AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL": 1})
print(ok, json.dumps(res["problems"]))
print(json.dumps(res["legs"][0])[:600])
