"""Samus reference jump apex in vanilla Fusion (Docking Bay savestate), plain and with Hi-Jump
(suitMiscStatus 0x0300131C bit 0).  Y at 0x0300125C is in 1/4 px.  Usage: python3 -I phys_samus.py"""
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from emu import Emu, MF_ROM, OUT
e = Emu(MF_ROM, aos=False)
res = {}
for name, suit in (("plain", None), ("hijump", 1)):
    e.cmd("loadstate %s/fusion-try.state" % OUT)
    e.run(2)
    if suit is not None:
        e.wr(0x0300131C, 8, e.rd(0x0300131C, 8) | suit)
    e.run(2)
    y0 = e.rd(0x0300125C, 16); ys = []
    for i in range(90):
        r = e.cmd("step %s 1 0x0300125C 2" % ("A" if i < 60 else "none"))
        h = r["regions"][0]; h = h["hex"] if isinstance(h, dict) else h
        ys.append(int.from_bytes(bytes.fromhex(h), "little"))
    res[name] = {"suitMisc": hex(e.rd(0x0300131C, 8)), "y0_qpx": y0, "apex_px": (y0 - min(ys)) / 4, "apex_frame": ys.index(min(ys)) + 1}
print(json.dumps(res)); e.close()
