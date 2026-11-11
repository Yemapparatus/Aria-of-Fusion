"""Resumed Soma and held keys in the aria-bounds-exits image (links chain).
python3 tools/spikes/test-aria-bounds/resume_keys.py IMAGE"""
import os, sys
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C
from emu_checks import aria_bounds as AB
from emu_checks.aria_crossing import TOKEN, sx, P
import sram_trace as T
img = sys.argv[1]
by = {r["name"]: r for r in AB.bound_arrivals()}
t = T.Tracer(img, os.path.join(ROOT, "build/test-aria-bounds/scratch-rk"), timeout=58)
def dump(t):
    return t.mem(0x0201325C, 0x190), t.mem(0x02000094, 0x380 - 0x94)
def diff(a, b, base):
    return ["0x%08X:%02X->%02X" % (base + i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
try:
    rows = AB.run_rows(t, 120)
    a0 = AB.arrive(t, by["bound-09-24-left"], rows, 0, cold_boot=True)
    print("cold", a0["ok"])
    t.write(C.A_HP, 16, 123)          # distinctive state
    t.write(0x0200033C + 8, 8, 0x5A)  # an event-flag byte
    t.run(5)
    pb0, ew0 = dump(t)
    t.keys("RIGHT"); met, _ = t.until(240, C.A_MENU, 8, "==", 3); t.keys("none")
    rows = AB.run_rows(t, 80)
    a1 = AB.arrive(t, by["bound-09-24-right"], rows, 0)
    print("resumed arrival ok", a1["ok"], a1.get("asserts"))
    pb1, ew1 = dump(t)
    print("hp after", t.read(C.A_HP, 16))
    print("player-block diffs", diff(pb0, pb1, 0x0201325C)[:40])
    print("ewram 94-37F diffs", diff(ew0, ew1, 0x02000094)[:40])
    # held key: walk LEFT out of 09-24 (exit -> 06-34-left, x 4 facing right) and keep holding LEFT
    t.keys("LEFT")
    rows, _ = t.frames(900, [(TOKEN, 32), (C.A_GS, 8), (C.A_MENU, 8), (C.A_ROOM, 32)])
    seq, last = [], None
    for i, r in enumerate(rows):
        v = ("0x%06X" % (r["v"][0] & 0xFFFFFF), r["v"][1], "0x%08X" % r["v"][3])
        if v != last:
            seq.append((i,) + v); last = v
    print("holding LEFT 900 frames: (row, token, gs, room) changes:", seq)
    t.keys("none")
    t.shot(os.path.join(ROOT, "build/test-aria-bounds/held-left-end.png"))
    print("px", sx(t.read(P + 0x42, 16)), "hp", t.read(C.A_HP, 16))
finally:
    t.close()
