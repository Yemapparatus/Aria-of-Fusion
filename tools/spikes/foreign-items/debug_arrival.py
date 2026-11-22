"""Spike (lane F, R1): is the Fusion unit's arrival drain reached? New as Samus (a new-game arrival) and New as Soma
then the probe's hand-over to the tube room; the drain's diagnostic bytes (IWRAM 0x0300641E-F) after each.
Run after foreign-castle has built its image: python3 tools/spikes/foreign-items/debug_arrival.py [TEST_OUT under build/].
Found (2026-11-21): on the MARS base the drain never ran at a fresh arrival (fusion_mars_exit_pos), m14-foreign-items.md 4.3."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks import foreign_items as FI  # noqa: E402
import projconfig  # noqa: E402

out = os.path.join(projconfig.BUILD, "foreign-items-spike")
os.makedirs(out, exist_ok=True)
img = os.path.join(projconfig.BUILD, sys.argv[1] if len(sys.argv) > 1 else "test", "images", "foreign-castle", "combined.gba")
for soma in (False, True):
    p = FI.Play(img, out, "tmp-arr")
    t = p.t
    try:
        p.new(soma=soma)
        if soma:
            FI.aria_in_play(t)
            p.exit_to(FI.TUBE_ROOM)
        seen = set()
        for i in range(120):
            t.run(1)
            d = bytes(t.mem(0x0300641E, 2)).hex()
            if d not in seen or i % 40 == 0:
                seen.add(d)
                print("soma" if soma else "samus", i, "diag", bytes(t.mem(0x0300641E, 2)).hex(), "mode",
                      t.read(0x03000BDE, 16), "keep_door/xing", bytes(t.mem(0x03000000, 1)).hex())
    finally:
        t.close()
