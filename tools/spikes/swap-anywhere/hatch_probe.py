#!/usr/bin/env python3
"""swap-anywhere spike (research only; docs/design/m15-swap-anywhere.md 5): Fusion's hatch-lock state (gLockedHatches,
gDoorUnlockTimer, gEventCounter) where New as Samus starts under the ship in the goal image (the Samus playtest mode's
starts), over the first frames of play, to see whether the "fight" refusal (hatches locked, not unlocking) is set there.

    python3 tools/spikes/swap-anywhere/hatch_probe.py IMAGE
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import fusion_save as FS  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    img = sys.argv[1]
    info = json.load(open(os.path.join(os.path.dirname(img), "combined.json")))
    out = os.path.join(ROOT, "build", "swap-anywhere", "hatch")
    os.makedirs(out, exist_ok=True)
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "UP")
    launch(p, "fusion", "New as Samus", P)
    rows = []
    for i in range(12):
        p.run(50)
        rows.append({"f": i * 50, "room": [t.read(FS.AREA, 8), t.read(FS.ROOM, 8)], "locked": t.read(0x03004E3B, 8),
                     "timer": t.read(0x03000046, 8), "event": t.read(0x03000B87, 8), "sub": t.read(0x03000BE0, 16)})
    t.shot(os.path.join(out, "end.png"))
    print(json.dumps(rows))
    t.close()


if __name__ == "__main__":
    main()
