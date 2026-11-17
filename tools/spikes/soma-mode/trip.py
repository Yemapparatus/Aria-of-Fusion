#!/usr/bin/env python3
"""soma-mode spike (m8, the journey; docs/design/m8-soma-mode.md 1): the mode's image as `make samus-mode` builds it,
New as SOMA on a blank chip: the castle's start and its opening (A through it, START), Mina's question, Yes, and the
station: Fusion's room, Fusion's pose and y (gSamusData), Soma's unit state, frame by frame, with pictures. Then
BOARD=1 walks him away and back under the ship and follows the boarding and the departure. Writes
build/soma-mode/trip/.

    python3 tools/spikes/soma-mode/trip.py"""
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
from emu_checks import samus_mode as SM  # noqa: E402
import sram_trace as T  # noqa: E402

sm = json.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
opts = dict(C.base_opts("mars"))
opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                 samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
img, _ = C.build_variant("soma-trip", units="all", front_end=True, hero_screen=True, hero_units=True,
                         links=sm["links"], **opts)
out = os.path.join(TOOLS, "..", "build", "soma-mode", "trip")
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
P = []
p = AP.Play(t, P)
res = {}
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    res["new"] = H.new_game(p, 1, P, "New as SOMA")
    seen, hold_at, xs = 0, None, None
    for i in range(400):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1:
            seen += 1
            if xs is None:
                xs = W.a_x(t)
            if hold_at is None and t.read(C.A_LOCK, 8):
                hold_at = seen
            if hold_at is not None and seen > hold_at + 30:
                break
    t.shot(os.path.join(out, "1-castle.png"))
    res["castle"] = {"room": list(W.a_room(t)), "x": xs, "hold_after": hold_at}
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    t.shot(os.path.join(out, "2-free.png"))
    res["question"] = SM.talk(p, SM.MINA_X)
    t.shot(os.path.join(out, "3-question.png"))
    rows = []
    if res["question"]["presses"] is not None:
        res["yes"] = SM.go_yes(p, P, "yes")
        for i in range(400):
            t.run(1)
            r = {"f": i, "room": [t.read(0x0300002C, 8), t.read(0x0300002D, 8)], "mode": t.read(C.F_MODE, 16),
                 "pose": t.read(SM.POSE, 8), "fx": t.read(SM.X, 16) // 4, "fy": t.read(SM.Y, 16) // 4}
            if not rows or {k: v for k, v in r.items() if k != "f"} != {k: v for k, v in rows[-1].items() if k != "f"}:
                rows.append(r)
            if i in (0, 30, 60, 90, 150, 250, 399):
                t.shot(os.path.join(out, "4-station-%03d.png" % i))
        res["station_rows"] = rows
        if not os.environ.get("BOARD"):
            t.keys("RIGHT")
            t.run(40)
            t.keys("none")
            t.run(20)
            res["walk"] = {"fx": t.read(SM.X, 16) // 4, "pose": t.read(SM.POSE, 8), "mode": t.read(C.F_MODE, 16)}
            t.shot(os.path.join(out, "5-walked.png"))
        else:
            res["boarding"], res["departure"] = SM.board_and_depart(t, out, "6-departure-%d.png")
            rws, r = p.until(lambda r: r["engine"] == "aria" and r["lit"] and r["a_gs"] == 4, 400)
            res["back"] = {"arrived": r is not None, "room": list(W.a_room(t)), "x": W.a_x(t)}
            t.run(60)
            t.shot(os.path.join(out, "7-castle-again.png"))
finally:
    t.close()
json.dump(res, open(os.path.join(out, "trip.json"), "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in res.items() if k != "station_rows"}, default=str)[:1500])
for r in res.get("station_rows", [])[:40]:
    print(r)
print("problems", P)
