"""Tester (test-fusion-elevators): the check's chain over the Sector 1 elevator with the arrival switched off
(AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL=1); it must fail. Output build/test-fusion-elevators/fusion-elevator/nohook/."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa
from emu_checks import fusion_elevator as E  # noqa
C.set_out(os.path.join(C.projconfig.BUILD, "test-fusion-elevators"))
ok, res = E.run_chain(["s1"], tag="nohook", defines={"AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL": 1})
print(ok, res["problems"])
