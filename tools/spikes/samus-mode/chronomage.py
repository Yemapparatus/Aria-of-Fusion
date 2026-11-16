#!/usr/bin/env python3
"""samus-mode spike (m7, Galamoth's equivalent). CORRECTION (2026-11-16, m7-sixth-report.md 9): enemy 55 (0x37) is
Gremlin, not Chronomage; Chronomage is enemy 0x28, in 04-02 only. What this spike measured is Gremlin's rooms.
Originally: a hero in Chronomage's room (enemy 55: rooms 06-14 and 06-23), walking
towards him from the room's left side; every 10 frames the room, x and y, Aria's hold, and Chronomage's slot (its
update, +0x30). HERO=samus or soma (default soma, the yardstick: without Galamoth he is rewound); ROOM=06-14 or 06-23;
FIRE=1 (Samus) fires first. The MARS demo image of this tree (her whole kit). Screenshots to build/samus-mode/chrono-*/.

    HERO=soma python3 tools/spikes/samus-mode/chronomage.py"""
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

hero = 0 if os.environ.get("HERO") == "samus" else 1
room = os.environ.get("ROOM", "06-14")
sec, rm = int(room[:2]), int(room[3:])
at = [int(v) for v in os.environ.get("AT", "40,120").split(",")]
keys = os.environ.get("KEYS", "RIGHT")
img = os.environ.get("IMG") or os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "chrono-%s-%s%s" % ("samus" if hero == 0 else "soma", room, os.environ.get("TAG", "")))
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
P = []
p = AP.Play(t, P)


def chrono():
    for e in range(0x1B, 0x49):
        a = 0x020004E4 + e * 0x84
        if t.read(a + 0x36, 8) == 55 and t.read(a, 32):
            return (e, "0x%08X" % t.read(a, 32), t.read(a + 0x40, 32) >> 16)
    return None


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, hero, P, "New")
    if hero == 0:
        W.ride_in(p, P, "r")
        W.step_off_and_board(p, 0, P, "b")
        W.elevator_to_castle(p, P, "c")
    p.run(100)
    aria_room_request(t, sec, rm, at[0], at[1])
    p.run(40)
    print("arrived", W.a_room(t), "x", W.a_x(t), "chrono", chrono(), flush=True)
    t.shot(os.path.join(out, "0-arrived.png"))
    if hero == 0 and os.environ.get("FIRE"):
        for k in range(5):
            t.keys("RIGHT+B"); p.run(3); t.keys("none"); p.run(12)
        print("after fire: chrono", chrono(), "freezes", t.read(0x0203DC92, 16), flush=True)
    t.keys(keys)
    for i in range(0, 300, 10):
        p.run(10)
        print(i, "room", W.a_room(t), "x", W.a_x(t), "lock", t.read(C.A_LOCK, 8), "chrono", chrono(), flush=True)
        if i in (60, 150, 290):
            t.shot(os.path.join(out, "w%03d.png" % i))
    t.keys("none")
finally:
    t.close()
