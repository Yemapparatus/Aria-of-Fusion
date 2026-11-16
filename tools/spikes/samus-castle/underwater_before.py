#!/usr/bin/env python3
"""m5 47: what Fusion's physics did in Aria's water on an image built before the underwater gate (or any image):
the samus-water check's Samus session (no Gravity Suit) run on IMAGE, printing her physics on 00-04's floor and at
her rest in 00-05's pool, the frames Fusion ran slowed there, and her fastest walk on the water.

    python3 tools/spikes/samus-castle/underwater_before.py IMAGE
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import samus_water as SW  # noqa: E402

img = sys.argv[1]
out = os.path.join(TOOLS, "..", "build", "samus-castle", "underwater-before")
os.makedirs(out, exist_ok=True)
P = []
r = SW.session_s(img, out, P, False, False)
for k in ("land physics", "water physics", "pool frames slowed", "fusion water effects"):
    print(k, r.get(k))
print("walk", r.get("walk"))
print("problems", P)
