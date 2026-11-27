#!/usr/bin/env python3
"""Spike (lane S of batch 16; the lead, 2026-11-27: "As for Hammer, his dialogue needs to immobilize the player during.
I was able to pause during dialogue and it really messed up the screen"). Reproduces both, for HERO in 05-07 (the
ship-garden image, New at the landing, Stay, walk to Hammer, UP) and for Soma in 00-00 (vanilla's own Hammer, the
hammer-text-00 setup) as the yardstick:
  M  during his first page: LEFT for 20 frames, then B, then A (jump) - the hero's x and y, the hold bit
     (gEwramData+0x42C bit 0), the in-game menu byte (gEwramData+0x64), Aria's game mode;
  P  START during his talk: the menu byte for 60 frames, screenshots in the pause, after START again, after the
     talk's next A and after his lines end.
Numbers and screenshots only, under build/ship-full/hammer-<where>/.

    python3 tools/spikes/ship-full/hammer_pause.py garden-soma|garden-samus|room00
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import hammer_garden as HG  # noqa: E402
from emu_checks import hammer_text as HT  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402
import sram_trace as T  # noqa: E402

KS = [int(k) if k.isdigit() else k for k in os.environ.get("KS", "1,6,20,last+1,last+8").split(",")]
HOLD = 0x0200042C
MENU = 0x02000064
GAME_MODE = 0x03000000 + 0x0  # unused placeholder


def snap(t):
    return {"x": G.sx(t.read(G.PX, 16)), "y": G.sx(t.read(G.PY, 16)), "hold": t.read(HOLD, 32) & 1,
            "menu": t.read(MENU, 8), "text_state": t.read(HT.TEXT_STATE, 8) & 0xF}


def leave(R, x_him):
    """Out of whatever is open (the pause: START; the shop: B until in play), back beside him."""
    t, p = R.t, R.p
    for _ in range(20):
        m = t.read(MENU, 8)
        if m == 1 and not t.read(HOLD, 32) & 1:
            break
        p.press("B" if m in (6, 9) else "A", 2, 40)
    p.run(30)
    HG.to_him(R, x_him)


def probe(R, out, tag, x_him):
    """START at k frames after UP, one talk each; and at k frames after the last page's A."""
    t, p = R.t, R.p
    res = {"tries": []}
    # M: movement and attacks while the box is open (the first page typing)
    p.press("UP", 2, 2)
    p.run(20)
    m = {"before": snap(t)}
    p.keys("LEFT")
    p.run(20)
    m["after_left"] = snap(t)
    p.keys("none")
    res["M"] = m
    leave(R, x_him)
    for k in KS:
        if k == "plainpause":                   # START away from him: the pause, then talk; screenshots
            p.keys("RIGHT")
            p.run(30)
            p.keys("none")
            p.run(20)
        elif k == "upstart":                      # START on the frame UP is pressed
            p.keys("UP+START")
            p.run(2)
            p.keys("none")
        elif k == "shop":                       # START in his shop (menu state 9), on its first page and after BUY
            p.press(os.environ.get("TALK", "UP"), 2, 0)
            for _ in range(10):
                if t.read(MENU, 8) == 9:
                    break
                p.press("A", 2, 30)
            p.run(30)
        elif k == "shopbuy":
            p.press(os.environ.get("TALK", "UP"), 2, 0)
            for _ in range(10):
                if t.read(MENU, 8) == 9:
                    break
                p.press("A", 2, 30)
            p.run(30)
            p.press("A", 2, 60)
        elif k == "aftershop":                  # START on the frames after the shop closes
            p.press(os.environ.get("TALK", "UP"), 2, 0)
            for _ in range(10):
                if t.read(MENU, 8) == 9:
                    break
                p.press("A", 2, 30)
            p.run(30)
            for _ in range(12):
                p.press("B", 2, 1)
                if t.read(MENU, 8) != 9:
                    break
        elif isinstance(k, str):
            p.press(os.environ.get("TALK", "UP"), 2, 0)
            for _ in range(8):
                HT.wait_page(t, 300)
                if t.read(HT.TEXT_PTR) and _ >= 1:
                    pass
                p.keys("A")
                p.run(2)
                p.keys("none")
                if t.read(HT.TEXT_STATE, 8) & 0xF not in (1, 2, 4):
                    break
            p.run(int(k.split("+")[1]))
        else:
            p.press(os.environ.get("TALK", "UP"), 2, 0)
            p.run(k)
        before = snap(t)
        key = os.environ.get("PRESS", "START")
        p.keys(key)
        p.run(int(os.environ.get("HOLDF", "2")))
        p.keys("none")
        menus, xs = [], []
        for i in range(50):
            t.run(1)
            menus.append(t.read(MENU, 8))
            xs.append(snap(t)["x"])
        shot = os.path.join(out, "%s-%s-%s.png" % (tag, key.lower().replace("+", ""), k))
        t.shot(shot)
        rec = {"k": k, "key": key, "before": before, "menus": sorted(set(menus)), "after": snap(t),
               "xs": sorted(set(xs)), "a_game_mode": t.read(0x03002B34, 8)}
        if 6 in menus:
            for _ in range(6):
                if t.read(MENU, 8) != 6:
                    break
                p.press("B", 2, 40)
            p.run(30)
            t.shot(os.path.join(out, "%s-start-%s-resumed.png" % (tag, k)))
            rec["resumed"] = snap(t)
            for _ in range(10):
                if t.read(MENU, 8) == 9 or (t.read(MENU, 8) == 1 and not t.read(HOLD, 32) & 1):
                    break
                p.press("A", 2, 40)
            t.shot(os.path.join(out, "%s-start-%s-after.png" % (tag, k)))
            rec["after_talk"] = snap(t)
        res["tries"].append(rec)
        print(json.dumps(rec), flush=True)
        leave(R, x_him)
    return res


def garden(hero):
    out = os.path.join(projconfig.BUILD, "ship-full", "hammer-garden-" + hero)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(projconfig.BUILD, "ship-full"))
    R = G.Run("hammer-pause-" + hero, hero)
    img, info = HT.image(None, goal=bool(os.environ.get("GOAL")))
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    try:
        AP.wait_screen(R.p)
        AP.choose(R.p, "A", "A", "UP" if hero == "samus" else "DOWN")
        AP.launch(R.p, "aria", "New at the landing", [])
        G._landed_and_saved(R)
        R.p.run(10)
        HG.to_him(R, HG.HAMMER_X)
        res = probe(R, out, "garden", HG.HAMMER_X)
    finally:
        t.close()
    return res


def room00():
    out = os.path.join(projconfig.BUILD, "ship-full", "hammer-00")
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(projconfig.BUILD, "ship-full"))
    R = G.Run("hammer-pause-00", "soma")
    img, info = HT.image(None, start="aria:castle-corridor-00-00")
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    p = R.p
    try:
        AP.wait_screen(p)
        AP.choose(p, "A", "A", "DOWN")
        AP.launch(p, "aria", "New at 00-00's right door", [])
        p.run(30)
        t.write(HG.FLAGS_20_3F, 32, t.read(HG.FLAGS_20_3F) | 1 | 1 << 14)
        room0 = t.read(0x02000088)
        p.keys("RIGHT")
        for _ in range(300):
            p.run(1)
            if t.read(0x02000088) != room0:
                break
        p.keys("none")
        p.run(60)
        p.keys("LEFT")
        for _ in range(300):
            p.run(1)
            if t.read(0x02000088) == room0 and t.read(MENU, 8) == 1:
                break
        p.run(40)
        p.keys("LEFT")
        for _ in range(400):
            p.run(1)
            now = HG.hammers(t)
            if now and abs(G.sx(t.read(G.PX, 16)) - now[0][2]) <= 20:
                break
        p.keys("none")
        p.run(10)
        res = probe(R, out, "room00", HG.hammers(t)[0][2])
    finally:
        t.close()
    return res


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "garden-soma"
    r = room00() if which == "room00" else garden(which.split("-")[1])
    path = os.path.join(projconfig.BUILD, "ship-full", "hammer-pause-%s.json" % which)
    with open(path, "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r, indent=1))
