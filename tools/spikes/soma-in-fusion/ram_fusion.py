"""Bound Fusion's free EWRAM/IWRAM.  From the in-control savestate (boot_fusion.py, reached through title, file select,
intro cutscenes, the Navigation briefing and the map screen; InitializeGame zero-fills RAM at power-on):
 1. nonzero map: every byte that is non-zero now was written since power-on;
 2. canary: fill every zero run >= 256 B (EWRAM, and IWRAM 0x03005630-0x03007BFF) with 0xA5, play (walk through a
    door, jump, shoot, pause + map, walk back) and record which canary bytes changed.
Usage: python3 -I ram_fusion.py <state>
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from emu import Emu, MF_ROM, OUT
st = sys.argv[1]
e = Emu(MF_ROM, aos=False)
e.cmd("loadstate " + st)
EW = (0x02000000, 0x40000)
IWC = (0x03005630, 0x03007C00 - 0x03005630)
ew0 = e.rb(*EW)
iw0 = e.rb(0x03000000, 0x8000)
def runs(buf, base, minlen, val=0):
    out, i, n = [], 0, len(buf)
    while i < n:
        if buf[i] == val:
            j = i
            while j < n and buf[j] == val:
                j += 1
            if j - i >= minlen:
                out.append((base + i, j - i))
            i = j
        else:
            i += 1
    return out
zr = runs(ew0, EW[0], 256)
for a, n in zr:
    e.fill(a, n, 0xA5)
e.fill(IWC[0], IWC[1], 0xA5)
def walk(k, n):
    e.cmd("keys " + k); e.run(n); e.cmd("keys none"); e.run(4)
pos = lambda: (e.rd(0x0300125A, 16), e.rd(0x0300125C, 16), e.rd(0x0300002D, 8))
trail = [("start", pos())]
walk("RIGHT", 240); trail.append(("right240", pos()))
walk("RIGHT", 240); trail.append(("right480", pos()))
for _ in range(6):
    e.press("B", 3, 10)
e.press("A", 20, 30); walk("RIGHT", 120); trail.append(("jump+right", pos()))
e.press("START", 4, 90); e.press("SELECT", 4, 60); e.press("START", 4, 90); e.run(60); trail.append(("pause", pos()))
walk("LEFT", 600); trail.append(("left600", pos()))
walk("RIGHT", 300); trail.append(("right300", pos()))
e.shot("ram-fusion-end.png")
ew1 = e.rb(*EW)
iw1 = e.rb(0x03000000, 0x8000)
# canary regions intact
intact = []
for a, n in zr:
    seg = ew1[a - EW[0]:a - EW[0] + n]
    intact += runs(seg, a, 256, 0xA5)
iwseg = iw1[IWC[0] - 0x03000000:IWC[0] - 0x03000000 + IWC[1]]
iw_intact = runs(iwseg, IWC[0], 64, 0xA5)
lowest_iw_touch = None
for i in range(len(iwseg)):
    if iwseg[i] != 0xA5:
        lowest_iw_touch = IWC[0] + i; break
highest_iw_touch = None
for i in range(len(iwseg) - 1, -1, -1):
    if iwseg[i] != 0xA5:
        highest_iw_touch = IWC[0] + i; break
big = [(hex(a), hex(n), n // 1024) for a, n in intact if n >= 0x800]
print(json.dumps({"trail": trail, "ewram_zero_runs_at_snapshot_kib": sum(n for a, n in zr) // 1024,
    "ewram_intact_after_play_kib": sum(n for a, n in intact) // 1024,
    "ewram_intact_runs_ge_2KiB": big,
    "iwram_canary_range": [hex(IWC[0]), hex(IWC[0] + IWC[1])],
    "iwram_intact_runs": [(hex(a), hex(n)) for a, n in iw_intact],
    "iwram_touched_lowest_highest": [hex(lowest_iw_touch) if lowest_iw_touch else None, hex(highest_iw_touch) if highest_iw_touch else None]}, indent=1))
print(e.close().get("result"))
