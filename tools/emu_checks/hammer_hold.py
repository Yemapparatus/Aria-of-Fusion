"""Hammer's lines and the ship's questions hold the hero and keep the pause shut (lane S of batch 16; the lead,
2026-11-27: "his dialogue needs to immobilize the player during. I was able to pause during dialogue and it really
messed up the screen"; docs/design/m14-ship-garden.md 9). Aria's own way, as the yardstick: a scene that talks
(Object20Update, cvaos code_08050A3C.s) holds the player while gEwramData+0x42C bit 0 is set (SetPlayerInput) and keeps
the pause and the map shut meanwhile (gEwramData+0xA074 bit 1 cleared, sub_0800C5A8(0)); START during his lines skips
to his shop (Object20Update's skip), never to the pause.

hammer-hold-00      vanilla's own Hammer, as measured: 00-00 in a fresh game as Soma (flag 0x2E poked, the room entered
                    again), UP beside him; then the probe below (the yardstick the 05-07 checks are held to).
hammer-hold-HERO    05-07 (the ship-garden image, New at the landing, Save), UP beside Hammer, then the probe:
                    H while his first page types: LEFT for 20 frames moves nobody; START: in the 60 frames after it the
                      pause (gEwramData+0x64 = 6) never opens, nor is the world stopped in play (gEwramData+0xA074
                      bit 0, which START toggles whenever bit 1 allows the pause, cvaos main.c; his shop, which START
                      skips to as vanilla's does, stops it itself).
                    Q (an image without Hammer, ARIA_MUT_HAMMER_NONE, so that no scene of Aria's shuts the pause for
                      us): START while the landing's question is up and while the beam's is up: the pause never opens,
                      the world is not stopped, the question stays, the hero held; after the beam has let him go,
                      START opens the pause (it was not left shut), and B closes it.

Mutations (HAMMER_HOLD_MUTATE): unheld (ARIA_MUT_HAMMER_UNHELD, a breakage of this check's own: whatever holds the hero
while no question of ours is up is let go every frame, so his lines hold nobody) breaks H; pause (ARIA_MUT_SHIP_PAUSE:
the ship's and the landing's holds leave the pause open) breaks Q.
"""
import os

from . import _common as C
from . import adventure_play as AP
from . import hammer_garden as HG
from . import ship_garden as G

import sram_trace as T  # noqa: E402

MENU, HOLD = 0x02000064, 0x0200042C
A074 = 0x0200A074                     # gEwramData+0xA074: bit 0 the world stopped (START toggles it while bit 1 allows
                                      # the pause: cvaos main.c), bit 1 the pause and the map may open
M_PAUSE, M_SHOP = 6, 9
MUTATIONS = {"unheld": "ARIA_MUT_HAMMER_UNHELD", "pause": "ARIA_MUT_SHIP_PAUSE"}


def _mutation():
    m = os.environ.get("HAMMER_HOLD_MUTATE", "")
    if m and m not in MUTATIONS:
        raise ValueError("HAMMER_HOLD_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def _snap(t):
    return {"x": G.sx(t.read(G.PX, 16)), "y": G.sx(t.read(G.PY, 16)), "hold": t.read(HOLD, 32) & 1,
            "menu": t.read(MENU, 8), "frozen": t.read(A074, 8) & 1}


def _menus_after(p, t, key, n=60):
    p.keys(key)
    p.run(2)
    p.keys("none")
    seen = set()
    for _ in range(n):
        t.run(1)
        seen.add(t.read(MENU, 8))
    return sorted(seen)


def _his_lines(R, tag):
    """UP beside him; while his first page types: LEFT for 20 frames, then START."""
    t, p = R.t, R.p
    p.press("UP", 2, 20)
    h = {"open": _snap(t)}
    p.keys("LEFT")
    p.run(20)
    p.keys("none")
    h["after_left"] = _snap(t)
    t.shot(os.path.join(R.out, tag + "-H-lines.png"))
    h["menus_after_start"] = _menus_after(p, t, "START")
    t.shot(os.path.join(R.out, tag + "-H-start.png"))
    h["after_start"] = _snap(t)
    R.want(h["open"]["hold"] == 1 and h["open"]["menu"] == 1 and h["after_left"]["x"] == h["open"]["x"]
           and M_PAUSE not in h["menus_after_start"]
           and not (h["after_start"]["menu"] == 1 and h["after_start"]["frozen"]),   # (his shop stops it: vanilla)
           "%s H: his lines did not hold the hero, or START opened the pause during them: %r", tag, h)
    return h


def _leave_shop(R):
    t, p = R.t, R.p
    for _ in range(12):
        m = t.read(MENU, 8)
        if m == 1 and not t.read(HOLD, 32) & 1:
            break
        p.press("B" if m in (M_PAUSE, M_SHOP) else "A", 2, 40)


def room_00():
    if G._base_skip():
        return G._base_skip()
    from . import hammer_text as HT
    R = G.Run("hammer-hold-00", "soma")
    img, _ = HT.image(None, start="aria:castle-corridor-00-00")
    t = T.Tracer(img, os.path.join(R.out, "tmp"), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    p = R.p
    try:
        AP.wait_screen(p)
        AP.choose(p, "A", "A", "DOWN")
        R.res["new"] = AP.launch(p, "aria", "New at 00-00's right door", [])
        p.run(30)
        t.write(HG.FLAGS_20_3F, 32, t.read(HG.FLAGS_20_3F) | 1 | 1 << 14)   # the start's flag, "Hammer met" (0x2E)
        room0 = t.read(0x02000088)
        p.keys("RIGHT")                         # through 00-00's door into 00-03 and back: 00-00 made again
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
        hs = HG.hammers(t)
        if not hs:
            R.want(False, "00: no Hammer in 00-00")
            return R.finish()
        p.keys("LEFT")
        for _ in range(400):
            p.run(1)
            now = HG.hammers(t)
            if now and abs(G.sx(t.read(G.PX, 16)) - now[0][2]) <= 20:
                break
        p.keys("none")
        p.run(10)
        R.res["H"] = _his_lines(R, "00")
    finally:
        t.close()
    return R.finish()


def garden(hero):
    if G._base_skip():
        return G._base_skip()
    mut = _mutation()
    R = G.Run("hammer-hold-" + hero, hero, extra=(MUTATIONS["unheld"],) if mut == "unheld" else ())
    R.mut = None                                 # ship_garden's own mutations are not this check's
    t = R.start()
    try:
        G._landed_and_saved(R)
        R.p.run(10)
        HG.to_him(R, HG.HAMMER_X)
        R.res["H"] = _his_lines(R, "garden")
        _leave_shop(R)
    finally:
        t.close()
    # Q: our questions, in an image without Hammer
    extra = ("ARIA_MUT_HAMMER_NONE",) + ((MUTATIONS["pause"],) if mut == "pause" else ())
    R.extra = extra
    t = R.start()
    try:
        R.landing()
        R.p.run(14)
        q = {"landing": {"menus": _menus_after(R.p, t, "START"), "after": _snap(t),
                         "question": t.read(G.LANDING, 8)}}
        t.shot(os.path.join(R.out, "Q-landing-start.png"))
        _leave_pause(R)
        R.answer("save")
        R.p.run(40)
        phases, asked = R.stand_under()
        R.p.run(14)
        q["beam"] = {"asked": asked, "menus": _menus_after(R.p, t, "START"), "after": _snap(t),
                     "question": t.read(G.LANDING, 8)}
        t.shot(os.path.join(R.out, "Q-beam-start.png"))
        _leave_pause(R)
        R.answer("cancel")
        q["lowered"] = R.lowered()
        q["free_menus"] = _menus_after(R.p, t, "START")
        t.shot(os.path.join(R.out, "Q-free-start.png"))
        _leave_pause(R)
        R.res["Q"] = q
        R.want(M_PAUSE not in q["landing"]["menus"] and q["landing"]["question"] == 2 and q["landing"]["after"]["hold"]
               and not q["landing"]["after"]["frozen"] and asked and M_PAUSE not in q["beam"]["menus"]
               and q["beam"]["question"] == 2 and q["beam"]["after"]["hold"] and not q["beam"]["after"]["frozen"],
               "Q: START opened the pause while the ship's question was up: %r", q)
        R.want(M_PAUSE in q["free_menus"], "Q: after the beam let him go, START did not open the pause (left shut): %r",
               q)
    finally:
        t.close()
    return R.finish()


def _leave_pause(R):
    for _ in range(6):
        if R.t.read(MENU, 8) != M_PAUSE:
            break
        R.p.press("B", 2, 40)
    R.p.run(20)


CHECKS = {"hammer-hold-00": room_00, "hammer-hold-samus": lambda: garden("samus"),
          "hammer-hold-soma": lambda: garden("soma")}
