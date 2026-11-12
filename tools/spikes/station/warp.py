#!/usr/bin/env python3
"""MARS's "Warp to start?" on the MARS demo (docs/design/m5-station.md 1): where each hero lands, and the walk on.

    python3 tools/spikes/station/warp.py IMAGE.gba IMAGE.json HERO(samus|soma) OUTDIR [after]

New as the hero, to the station (Samus rides in; Soma walks the castle to 00-04 and rides down), off the platform to
the floor on the right, START, L, LEFT (Yes), A. Prints where the hero is every 30 frames and takes screenshots.
With `after`: then the demo's route to the save pad of 1/1 (a save), back to the elevator and up into the castle.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import fusion_save as FS  # noqa: E402
from emu_checks.heroes_play import new_game  # noqa: E402


def main():
    img, info_p, hero, out = sys.argv[1:5]
    after = "after" in sys.argv[5:]
    h = 1 if hero == "soma" else 0
    info = json.load(open(info_p))
    os.makedirs(out, exist_ok=True)
    P = []
    s = AP.Session(out, "warp-" + hero, img, info, b"\xff" * 0x8000, P)
    p = s.open()
    t = p.t

    def where(tag):
        r = p.log[-1]
        d = {"engine": r["engine"], "area": t.read(FS.AREA, 8), "room": t.read(FS.ROOM, 8), "x": t.read(W.F_X, 16),
             "y": t.read(W.F_Y, 16), "pose": "0x%02X" % t.read(W.F_POSE, 8), "mode": r["f_mode"], "sub": r["f_sub"],
             "soma": t.read(0x03006000, 8), "hp": t.read(0x03006030, 16), "energy": t.read(0x03001310, 16),
             "lit": r["lit"], "frame": p.frame()}
        print(tag, d, flush=True)
        return d

    try:
        new_game(p, h, P, "New")
        if h:
            p.aria_ctl()
            W.soma_start_to_statue(p, P, "x")
            W.soma_statue_to_0004(p, P, "x")
            W.door_to_station(p, P, "x")
        else:
            W.ride_in(p, P, "x")
        where("rode in")
        p.press("RIGHT", 2, 10)
        W.hold(p, "RIGHT", W.f_x(p, ">=", 900), 120)
        p.run(20)
        if h:
            t.write(0x03006030, 16, 155)
        else:
            t.write(0x03001310, 16, 55)
        p.run(5)
        where("before")
        t.shot(os.path.join(out, hero + "-1-before.png"))
        p.press("START", 3, 90)
        p.press("L", 3, 60)
        p.press("LEFT", 3, 30)
        t.shot(os.path.join(out, hero + "-2-yes.png"))
        f0 = p.frame()
        p.press("A", 3, 0)
        for i in range(16):
            p.run(30)
            w = where("+%d" % (p.frame() - f0))
            if i in (1, 3, 6, 10, 15):
                t.shot(os.path.join(out, "%s-3-warp-%04d.png" % (hero, p.frame() - f0)))
            if w["engine"] == "fusion" and w["mode"] == 1 and w["sub"] == 2 and i >= 6:
                break
        where("landed")
        t.shot(os.path.join(out, hero + "-4-landed.png"))
        if after:
            # the demo's own route (tools/emu_checks/demo_world.py, as the heroes checks walk it): to the save pad
            # of 1/1 and a save, back to the platform of 1/41, UP into the castle
            r = W.to_station_save(p, h, P, "after the warp")
            where("save room %r" % r)
            t.shot(os.path.join(out, hero + "-5-save-room.png"))
            W.after_station_save(p)
            ok = W.save_room_to_elevator(p, h, P, "back")
            where("boarded %r" % ok)
            f = W.elevator_to_castle(p, P, "up")
            print("castle", f, flush=True)
            t.shot(os.path.join(out, hero + "-6-castle.png"))
    finally:
        res = s.close()
    print("problems", P)
    print("ownership", res["ownership"])
    print("violations", res["violations"])


if __name__ == "__main__":
    main()
