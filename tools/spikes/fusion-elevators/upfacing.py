"""Spike (fusion-elevators): does UP start the sector ride after walking back onto the platform facing left?"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402

C.set_out(os.path.join(C.projconfig.BUILD, "fusion-elevators", "spike"))
img, _ = C.build_variant("elev-24-23-0", units="fusion", cold_boot_arrival="fusion:24",
                         defines={"AOF_FUSION_TEST_EXIT_TARGET": 23})
r = C.Runner(img, aos=False)
rd = lambda: (r.read(0x0300125A, 16), r.read(0x0300125C, 16), r.read(0x03001245, 8), r.read(0x03001256, 16), r.read(0x03001258, 16))
try:
    r.run(320)
    print("settled", rd())
    r.keys("RIGHT"); r.run(2); r.keys("0x0"); r.run(20)
    r.keys("RIGHT"); r.run(30); r.keys("0x0"); r.run(20)
    print("right", rd())
    r.keys("LEFT")
    for _ in range(90):
        r.run(1)
        if r.read(0x0300125A, 16) <= 608:
            break
    r.keys("0x0"); r.run(30)
    print("back", rd())
    for i in range(12):
        r.keys("RIGHT"); r.run(4); r.keys("0x0"); r.run(15)
        a = rd()
        r.keys("UP"); r.run(4); r.keys("0x0"); r.run(6)
        print("at", a, "UP ->", rd())
        if rd()[2] == 23:
            break
finally:
    r.close()
