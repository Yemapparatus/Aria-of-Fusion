"""Spike (lane C, batch 16): Samus's jump in 00-05 on castle-messages' image: her Aria entity's y (+0x44) and screen
y (+0x46) frame by frame while A is held, as castle_messages.air_take presses it."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks.foreign_items import aria_in_play, to_room, TUBE_ROOM  # noqa: E402
from emu_checks.soma_life import Play  # noqa: E402
import projconfig  # noqa: E402

out = os.path.join(projconfig.BUILD, "c16-compass")
C.set_out(os.path.join(out, "spike"))
img = os.path.join(projconfig.BUILD, "test", "images", "castle-messages", "combined.gba")
p = Play(img, out, "tmp-jump")
t = p.t
try:
    p.new(soma=False)
    p.exit_to(TUBE_ROOM)
    t.keys("LEFT")
    F.catch_entry(t, 400)
    t.keys("none")
    aria_in_play(t)
    to_room(t, 0, 5, 215, 300)
    t.run(120)
    t.keys("LEFT")
    t.run(10)
    t.keys("none")
    t.run(20)
    rows = []
    for k, f in ((os.environ.get("KEY", "A"), 12), ("none", 30)):
        t.keys(k)
        for _ in range(f):
            t.run(1)
            rows.append((k, hex(t.read(0x020004E4 + 0x44, 32)), t.read(0x020004E4 + 0x46, 16),
                         t.read(0x0300125C, 16)))
    print(json.dumps(rows))
finally:
    t.close()
