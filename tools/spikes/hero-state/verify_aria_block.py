"""Independent run-time check of docs/design/port-hero-state.md (Aria side). One tracer session (< 60 s).

Aria-only image under build/verify-hero-state/img-aria. New game until Soma is in control, then snapshots of Soma's
player block (0x0201325C, 0x190 bytes) and the world pieces (0x02000094-0x0200037F) at: control (A), after walking
right through a room change (B), after a statue save in the save room the save checks use (C). Reports which block
offsets change at each step. Output: build/verify-hero-state/aria_block.json.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import save_survival as SS  # noqa: E402

OUT = os.path.join(ROOT, "build", "verify-hero-state")
BLOCK, BLEN = 0x0201325C, 0x190
WORLD, WLEN = 0x02000094, 0x380 - 0x94


def grab(t, a, n):
    return bytes(t.read(a + i, 8) for i in range(n))


def diff(a, b, base):
    return ["0x%08X:%02X->%02X" % (base + i, a[i], b[i]) for i in range(len(a)) if a[i] != b[i]]


def main():
    os.makedirs(OUT, exist_ok=True)
    d = os.path.join(OUT, "img-aria")
    build_combined.build(units="aria", out_dir=d, front_end=False)
    img = os.path.join(d, "combined.gba")
    res = {}
    t = T.Tracer(img, os.path.join(OUT, "tmp"))
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.keys("SELECT")
        t.cmd("reset")
        t.run(30)
        t.keys("none")
        res["title"] = SS.aria_to_title(t)
        res["control"] = SS.aria_new_game(t)
        snaps = {"A": (grab(t, BLOCK, BLEN), grab(t, WORLD, WLEN), t.read(C.A_ROOM))}
        room0 = t.read(C.A_ROOM)
        t.keys("RIGHT")
        changed = False
        for _ in range(200):
            t.run(5)
            if t.read(C.A_ROOM) != room0:
                changed = True
                break
        t.keys("none")
        SS.aria_wait_control(t, 600)
        res["room_changed"] = changed
        snaps["B"] = (grab(t, BLOCK, BLEN), grab(t, WORLD, WLEN), t.read(C.A_ROOM))
        # damage Soma a little (HP poke) so a statue refill would show
        hp = t.read(C.A_HP, 16)
        t.write(C.A_HP, 16, max(1, hp - 10))
        t.run(2)
        snaps["B2"] = (grab(t, BLOCK, BLEN), grab(t, WORLD, WLEN), t.read(C.A_ROOM))
        res["statue"] = SS.aria_statue_save(t)
        snaps["C"] = (grab(t, BLOCK, BLEN), grab(t, WORLD, WLEN), t.read(C.A_ROOM))
        res["chip_slot0_written"] = t.sram()[0x4A10:0x4E8C] != b"\xff" * 0x47C
    finally:
        t.close()
    for a, b in (("A", "B"), ("B", "B2"), ("B2", "C")):
        res["block_%s_to_%s" % (a, b)] = diff(snaps[a][0], snaps[b][0], BLOCK)
        res["world_%s_to_%s_count" % (a, b)] = len(diff(snaps[a][1], snaps[b][1], WORLD))
        res["world_%s_to_%s_first" % (a, b)] = diff(snaps[a][1], snaps[b][1], WORLD)[:12]
    res["rooms"] = {k: "0x%08X" % v[2] for k, v in snaps.items()}
    with open(os.path.join(OUT, "aria_block.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
