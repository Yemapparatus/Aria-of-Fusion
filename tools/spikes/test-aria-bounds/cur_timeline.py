"""cur sector/room bytes over time: after an arrival vs after a vanilla door entry into the same end.
python3 tools/spikes/test-aria-bounds/cur_timeline.py IMAGE END_INDEX..."""
import os, sys
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C
from emu_checks import aria_bounds as AB
import sram_trace as T
img = sys.argv[1]
recs = AB.bound_arrivals()
t = T.Tracer(img, os.path.join(ROOT, "build/test-aria-bounds/scratch-tl"), timeout=58)
W = [(0x0200009E, 8), (0x0200009F, 8), (C.A_MENU, 8), (C.A_ROOM, 32)]
def tl(rows):
    out, last = [], None
    for i, r in enumerate(rows):
        v = tuple(r["v"][:3])
        if v != last:
            out.append((i, v)); last = v
    return out
try:
    for n, k in enumerate(int(x) for x in sys.argv[2:]):
        rec = recs[k]
        if n or k:
            t.write(AB.BOX + 1, 8, rec["id"] & 0xFF); t.write(AB.BOX + 2, 8, rec["id"] >> 8)
            t.write(AB.BOX + 15, 8, 0); t.write(AB.BOX, 8, AB.CMD_HANDOVER)
        rows, _ = t.frames(200, W)
        print(rec["name"], "record cur", (rec["cur_sector"], rec["cur_room"]), "ARRIVAL timeline (row,(sec,room,menu)):", tl(rows))
        back = "RIGHT" if rec["facing"] else "LEFT"; fwd = "LEFT" if rec["facing"] else "RIGHT"
        t.keys(back); t.until(300, C.A_MENU, 8, "==", 3); t.until(90, C.A_MENU, 8, "==", 1); t.keys("none")
        t.run(30)
        t.keys(fwd); t.until(300, C.A_MENU, 8, "==", 3)
        rows, _ = t.frames(200, W); t.keys("none")
        print(rec["name"], "VANILLA entry timeline from door trigger:", tl(rows))
finally:
    t.close()
