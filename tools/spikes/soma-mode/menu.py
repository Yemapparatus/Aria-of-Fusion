#!/usr/bin/env python3
"""soma-mode spike (m8, his menu; docs/design/m8-soma-mode.md 12): the playtest mode's image (build/samus-mode), New as
SOMA, the castle's start, Mina's question, Yes; on the station START (Fusion's pause: the map), R (the status page,
MARS's equipment toggles), pictures of each, then B and START back. Writes build/soma-mode/menu/.

    python3 tools/spikes/soma-mode/menu.py          (HERO=samus: New as SAMUS, her status page through the same hook)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
import sram_trace as T  # noqa: E402

img = os.path.join(TOOLS, "..", "build", "samus-mode", "aria-of-fusion-samus-mode.gba")
out = os.path.join(TOOLS, "..", "build", "soma-mode", "menu")
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
P = []
p = AP.Play(t, P)
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    if os.environ.get("HERO") == "samus":
        H.new_game(p, 0, P, "New as SAMUS")
        SM.release(t)
        for tag, key, wait in (("s1-map", "START", 90), ("s2-status", "R", 90), ("s3-status-down", "DOWN", 20),
                               ("s4-back", "B", 60), ("s5-play", "START", 90)):
            p.press(key, 4, wait)
            print(tag, "Fusion game mode", t.read(C.F_MODE, 16), flush=True)
            t.shot(os.path.join(out, tag + ".png"))
        raise SystemExit(0)
    H.new_game(p, 1, P, "New as SOMA")
    for i in range(400):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
            break
    t.run(30)
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    SM.talk(p, SM.MINA_X)
    SM.go_yes(p, P, "yes")
    SM.release(t)
    p.press("RIGHT", 2, 30)
    for tag, key, wait in (("1-map", "START", 90), ("2-status", "R", 90), ("3-status-a", "A", 30),
                           ("4-back", "B", 60), ("5-play", "START", 90)):
        p.press(key, 4, wait)
        print(tag, "Fusion game mode", t.read(C.F_MODE, 16), flush=True)
        t.shot(os.path.join(out, tag + ".png"))
        if tag == "2-status":
            io = bytes(t.mem(0x04000000, 0x60))
            hw = lambda o: io[o] | io[o + 1] << 8
            print("DISPCNT %04X" % hw(0), " ".join("BG%dCNT %04X HOFS %d VOFS %d" % (i, hw(8 + 2 * i), hw(0x10 + 4 * i),
                                                                                 hw(0x12 + 4 * i)) for i in range(4)))
            for cb in range(4):
                v = bytes(t.mem(0x06000000 + cb * 0x4000, 0x4000))
                used = [n for n in range(512) if any(v[n * 32:(n + 1) * 32])]
                print("char block %d: %d of 512 tiles non-zero, first free run" % (cb, len(used)),
                      max(((b - a, a) for a, b in zip([-1] + used, used + [512])), default=None))
            pal = bytes(t.mem(0x05000000, 0x200))
            print("BG palette rows all zero:", [r for r in range(16) if not any(pal[r * 32:(r + 1) * 32])])
            for r in range(16):
                print("row %2d" % r, " ".join("%04X" % (pal[r * 32 + 2 * i] | pal[r * 32 + 2 * i + 1] << 8) for i in range(16)))
            m24 = bytes(t.mem(0x0600C000, 0x800))
            print("BG0 map (0x0600C000) non-zero halfwords:", sum(1 for i in range(0, 0x800, 2) if m24[i] | m24[i + 1]))
finally:
    t.close()
print("problems", P)
