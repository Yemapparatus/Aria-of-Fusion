#!/usr/bin/env python3
"""samus-mode spike (m7, the way back, src/aria/mode.c): on the mode's image with the Samus start moved to the castle's
start (aria:castle-start-00-00, to skip the journey), New as SAMUS, the opening with A, START; beside Mina UP, A until
her talk ends: the question (screenshots, the mode's state bytes 0x0203F7F8); RIGHT, LEFT; B (no): free again; UP and
A again, LEFT, A (yes): the fade, the hand-over and the station (Fusion's room, her pose and y frame by frame).
HERO=soma: New as SOMA on the same image (his start there: the castle's start too). WHO=arikado: the talks are with
Arikado (x 270) instead; WHO=later: out of 00-00 to the right and back first, so that the talks are script 27's
(Arikado on a later visit). Writes build/samus-mode/way-back/.

    python3 tools/spikes/samus-mode/way_back.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
import sram_trace as T  # noqa: E402

MODE = 0x0203F7F8
F_Y, F_POSE = 0x0300125C, 0x03001245
opts = dict(C.base_opts("mars"))
opts.update(dict(start_arrival_samus="aria:castle-start-00-00", start_arrival_soma="aria:castle-start-00-00",
                 samus_mode=True))
img, info = C.build_variant("way-back", units="all", front_end=True, hero_screen=True, hero_units=True,
                            links="crossings/links-samus-mode.json", **opts)
out = os.path.join(TOOLS, "..", "build", "samus-mode", "way-back")
os.makedirs(out, exist_ok=True)
hero = 1 if os.environ.get("HERO") == "soma" else 0
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
P = []
p = AP.Play(t, P)


def st():
    return {"phase": t.read(MODE, 8), "cursor": t.read(MODE + 1, 8), "fade": t.read(MODE + 2, 8),
            "slot": t.read(MODE + 3, 8), "lock": t.read(C.A_LOCK, 8), "x": W.a_x(t), "room": W.a_room(t)}


WHO = os.environ.get("WHO", "mina")
TALK_X = {"mina": 128, "arikado": 270, "later": 132}[WHO]


def talk():
    W.castle_to_x(p, TALK_X)
    p.press("UP", 4, 30)
    print("UP", st(), flush=True)
    for i in range(90):                               # A, then up to 30 frames for the question before the next A
        p.press("A", 4, 0)
        for _ in range(30):
            p.run(1)
            if t.read(MODE, 8):
                p.run(12)
                print("question after", i + 1, "A", st(), flush=True)
                return True
    print("no question", st(), flush=True)
    return False


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, hero, P, "New")
    t.run(120)
    for i in range(60):
        p.press("A", 4, 12)
        if t.read(C.A_LOCK, 8) == 0 and i > 20:
            break
    p.press("START", 4, 20)
    t.run(60)
    print("after the opening", st(), flush=True)
    if WHO == "later":
        W.castle_walk(p, "RIGHT", 900)
        print("out", st(), flush=True)
        W.castle_walk(p, "LEFT", 600)
        p.run(60)
        print("back", st(), flush=True)
    if talk():
        p.run(10)
        t.shot(os.path.join(out, "1-question.png"))
        for k in ("LEFT", "RIGHT", "LEFT"):
            p.press(k, 4, 10)
            print(k, st(), flush=True)
            t.shot(os.path.join(out, "2-%s.png" % k))
        p.press("B", 4, 30)
        print("after B", st(), flush=True)
        t.shot(os.path.join(out, "3-after-B.png"))
        x0 = W.a_x(t)
        p.keys("RIGHT")
        p.run(30)
        p.keys("none")
        p.run(10)
        print("RIGHT moved", W.a_x(t) - x0, st(), flush=True)
        if talk():
            p.press("LEFT", 4, 10)
            t.shot(os.path.join(out, "4-yes.png"))
            p.press("A", 2, 0)
            rows, r = p.until(lambda r: r["token"] is not None, 120)
            print("hand-over after", len(rows), "frames; lit", [x["lit"] for x in rows][:24], flush=True)
            rows2, r2 = p.until(lambda r: r["engine"] == "fusion" and r["lit"] and r["f_mode"] == 1, 300)
            print("first lit Fusion frame after", len(rows2), "more", flush=True)
            f = AP.judge_window(rows + rows2, "aria", "fusion", "way back", P)
            print("window", f, flush=True)
            poses, ys = [], []
            for _ in range(150):
                poses.append(t.read(F_POSE, 8))
                ys.append(t.read(F_Y, 16) // 4)
                t.run(1)
            print("station: room", t.read(0x0300002C, 8), t.read(0x0300002D, 8), "poses", poses[0], poses[-1],
                  "y", ys[0], ys[-1], flush=True)
            t.shot(os.path.join(out, "5-station.png"))
    print("violations", p.violations)
    print("problems", P)
finally:
    t.close()
