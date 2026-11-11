"""Tester (test-fusion-elevators): build the chain image on both bases into build/test-fusion-elevators/."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa
from emu_checks import fusion_elevator as E  # noqa
C.set_out(os.path.join(C.projconfig.BUILD, "test-fusion-elevators"))
out = C.out_dir("img")
arr, _ = E._ends()
order = E.chain_order(E.SECTORS)
links = E.write_chain_links(out, order)
for base in (None, "mars"):
    img, info = C.build_variant("chain" + C.base_suffix(base), units="fusion",
                                cold_boot_arrival="fusion:%d" % arr[order[0]]["id"], links=links, **C.base_opts(base))
    print(base, img)
