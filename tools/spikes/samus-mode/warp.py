#!/usr/bin/env python3
"""samus-mode spike (the sixth play report: "Can't save after using warp - suspend fixes it"). New as HERO=samus|soma
in the MARS demo image (IMG= another); Aria's room request to warp room 01-12 (so that it is a visited warp point),
then to warp room 00-01; UP on its warp point opens the warp map (Aria's state 7), KEYS picks the other point, A
warps. Slot 0 (0x84 bytes) and a few of Aria's words are dumped before the warp and after the arrival, and the bytes
that differ are printed. Pictures and the dumps to build/samus-mode/warp-<hero>/."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

E = os.environ.get
hero = 0 if E("HERO", "samus") == "samus" else 1
img = E("IMG") or os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "warp-%s" % ("samus" if hero == 0 else "soma"))
os.makedirs(out, exist_ok=True)
pick = E("KEYS", "LEFT")
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
p = AP.Play(t, [])
WORDS = {"state": (0x02000064, 8), "hold": (0x0200001B, 8), "gs": (0x02000010, 8), "keys_held": (0x0200001C, 16),
         "boss": (0x0200042C, 8), "standing": (0x02013190, 32)}


def snap(tag):
    s = {"slot0": bytes(t.mem(0x020004E4, 0x84)).hex()}
    for k, (a, b) in WORDS.items():
        s[k] = t.read(a, b)
    s["room"] = list(W.a_room(t))
    t.shot(os.path.join(out, tag + ".png"))
    return s


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, hero, [], "New")
    if hero == 0:
        W.ride_in(p, [], "r")
        W.step_off_and_board(p, 0, [], "b")
        W.elevator_to_castle(p, [], "c")
    p.run(100)
    aria_room_request(t, 1, 12, 120, 120)
    p.run(120)
    aria_room_request(t, 0, 1, 120, 120)
    p.run(120)
    before = snap("1-before")
    t.keys("UP")
    p.run(4)
    t.keys("none")
    p.run(60)
    t.shot(os.path.join(out, "2-map.png"))
    for k in (pick, "none"):
        t.keys(k)
        p.run(6)
    p.run(20)
    t.shot(os.path.join(out, "3-picked.png"))
    t.keys("A")
    p.run(4)
    t.keys("none")
    seen = []
    for i in range(400):
        p.run(1)
        st = (t.read(0x02000064, 8), list(W.a_room(t)))
        if not seen or seen[-1][1:] != list(st):
            seen.append([i] + list(st))
    after = snap("4-after")
    p.run(120)
    later = snap("5-later")
finally:
    t.close()
diff = [(i, before["slot0"][2 * i:2 * i + 2], later["slot0"][2 * i:2 * i + 2]) for i in range(0x84)
        if before["slot0"][2 * i:2 * i + 2] != later["slot0"][2 * i:2 * i + 2]]
res = {"before": before, "after": after, "later": later, "path": seen,
       "slot0_diff": ["+0x%02X %s -> %s" % d for d in diff]}
json.dump(res, open(os.path.join(out, "warp.json"), "w"), indent=1)
print("path", seen)
for k in WORDS:
    print(k, before[k], after[k], later[k])
print("rooms", before["room"], after["room"], later["room"])
print("slot0 diff", res["slot0_diff"])
