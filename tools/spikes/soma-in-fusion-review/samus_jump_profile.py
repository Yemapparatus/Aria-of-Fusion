"""Per-frame Samus y profile for the plain and Hi-Jump jumps from the study's Docking Bay savestate.
Checks whether the apex was capped by a ceiling (abrupt stop) rather than gravity. python3 -I samus_jump_profile.py"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "soma-in-fusion"))
from emu import Emu, MF_ROM, OUT
e = Emu(MF_ROM, aos=False)
for name, suit in (("plain", 0), ("hijump", 1)):
    e.cmd("loadstate %s/fusion-try.state" % OUT); e.run(2)
    e.wr(0x0300131C, 8, e.rd(0x0300131C, 8) | suit); e.run(2)
    ys = []
    for i in range(60):
        r = e.cmd("step %s 1 0x0300125C 2" % ("A" if i < 50 else "none"))
        h = r["regions"][0]; h = h["hex"] if isinstance(h, dict) else h
        ys.append(int.from_bytes(bytes.fromhex(h), "little"))
    d = [ys[i] - ys[i + 1] for i in range(len(ys) - 1)]
    print(name, "x/y0", e.rd(0x0300125A, 16), ys[0], "dy(qpx/f) up to apex:", d[:40])
e.close()
