#!/usr/bin/env python3
"""samus-mode spike (m7, the sixth play report): a hero put in a castle room by Aria's room request and walked with
held keys; every EVERY frames the room, x, y, Aria's hold. The MARS demo image of this tree by default (her whole kit),
IMG= another.

    HERO=samus|soma ROOM=07-27 AT=x,y KEYS=RIGHT FRAMES=300 EVERY=10 SHOTS=60,150 SUIT=0x20 TAG=name
SUIT (Samus) writes her gEquipment.suitMiscStatus before the walk (0 none, 0x20 Gravity). PRE=KEYS:n,KEYS:n runs key
steps before the logged walk. WAIT=n frames after the request (40). TAP=n presses KEYS for 2 frames of every n (fire). WATCH=0xADDR:bits,... adds memory reads to each line. POKE=0xADDR:bits:value,... writes after the arrival. Screenshots to build/samus-mode/walk-<hero>-<room><TAG>/."""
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
hero = 0 if E("HERO") == "samus" else 1
room = E("ROOM", "07-27")
sec, rm = int(room[:2]), int(room[3:])
at = [int(v) for v in E("AT", "40,120").split(",")]
keys = E("KEYS", "RIGHT")
frames, every = int(E("FRAMES", "300")), int(E("EVERY", "10"))
shots = [int(v) for v in E("SHOTS", "60,150").split(",") if v]
watch = [(int(a, 0), int(b)) for a, b in (w.split(":") for w in E("WATCH", "").split(",") if w)]
img = E("IMG") or os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "walk-%s-%s%s" % ("samus" if hero == 0 else "soma", room, E("TAG", "")))
os.makedirs(out, exist_ok=True)
SB_EQ = 0x02035800 + (0x03001310 - 0x03000000)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
P = []
p = AP.Play(t, P)


def y():
    return AP.AC.sx(t.read(W.A_P0 + 0x46, 16)) + t.read(0x0200A09E, 16)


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
    p.run(int(E("WAIT", "40")))
    if hero == 0 and E("SUIT") is not None:
        t.write(SB_EQ + 0x0C, 8, int(E("SUIT"), 0))
    for w in [w for w in E("POKE", "").split(",") if w]:
        a, b, v = w.split(":")
        t.write(int(a, 0), int(b), int(v, 0))
    print("arrived", W.a_room(t), "x", W.a_x(t), "y", y(), flush=True)
    t.shot(os.path.join(out, "0-arrived.png"))
    for step in [s for s in E("PRE", "").split(",") if s]:
        k, n = step.rsplit(":", 1)
        t.keys(k)
        p.run(int(n))
    tap = int(E("TAP", "0"))
    t.keys(keys)
    for i in range(0, frames, every):
        if tap:
            for f in range(i, i + every):
                t.keys(keys if f % tap < 2 else "none")
                p.run(1)
        else:
            p.run(every)
        print(i + every, "room", W.a_room(t), "x", W.a_x(t), "y", y(), "lock", t.read(C.A_LOCK, 8),
              " ".join("%X=%X" % (a, t.read(a, b)) for a, b in watch), flush=True)
        if i + every in shots:
            t.shot(os.path.join(out, "w%03d.png" % (i + every)))
    t.keys("none")
finally:
    t.close()
