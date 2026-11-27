"""Lane PA (the playtest batch after R2; docs/design/m15-playtest-castle.md 1): saving twice at a castle statue, as
each hero, with the statue's dialogue (src/aria/swap.c). The lead (2026-11-22): "I saved as Samus in the post creaking
skull save, and the graphics broke. I then saved again with the broken graphics and it crashed", and "I saved as Soma
in the final save in the corridor and graphics broke". Emulator only (mGBA 0.10.5, HLE BIOS, through the save-chip
tracer); every frame judged by adventure_play's rules and every chip store by the ownership rules.

statue-twice-samus   The demo image (what `make demo` builds). New as Soma; Aria's room request into 00-14 (the save
                     room beyond the Creaking Skull's 00-10 and 00-35); the walk to the statue; UP, Swap: Samus. Then
                     UP, B (Cancel), and twice UP, A (Save).
statue-twice-soma    The same in 00-31 (the Castle Corridor's last save room), as Soma: Cancel, then two saves.
Judged after the Cancel and after each save (the "saved" sequence over, 60 frames later):
  - the room's BG tiles (VRAM 0x06006800-0x0600DFFF, all but the dialogue's glyph area and the maps) are byte for byte
    what they were before the first dialogue (the defect cleared 0x06005000-0x0600CFFF);
  - the picture: at most SCREEN_MAX of the pixels below the HUD differ from the picture before the first dialogue (the
    hero's frame and the statue's flame differ; the defect changed nearly the whole room);
  - the statue is in state 0 with the hold lifted (the defect left the second save in state 21 with the hero held);
  - each save is a save: the directory's save count goes 1, 2 (Cancel leaves it as it was);
  - the hero walks afterwards (RIGHT moves him or her).

Deliberate breakage (AOF_STATUE_MUTATE=NAME; each must fail both checks; results in m15-playtest-castle.md 1):
  room-window    ARIA_MUT_SWAP_ROOM_WINDOW: the room's text window put back after the dialogue, as before.
  stale-statue   ARIA_MUT_SWAP_STALE_STATUE: the statue kept after a save with its children's flags still set.
"""
import os

from . import _common as C
from . import demo_world as W
from . import swap_statue as S
from .adventure_play import Session, choose, launch, wait_screen
from .crossing_progress import aria_room_request
from .heroes_play import image as heroes_image

import sram_trace as T  # noqa: E402

A_CAM_X = 0x0200A09A
TILES = (0x06006800, 0x0600E000)       # the room's BG tiles, below the BG maps and above the dialogue's glyph area
HUD_ROWS = 24                          # the picture judged below the HUD
SCREEN_MAX = 0.35                      # the largest share of differing pixels allowed (the flame alone: up to 17 %)
ROOMS = {"samus": 14, "soma": 31}

MUTATIONS = {"room-window": {"ARIA_MUT_SWAP_ROOM_WINDOW": 1}, "stale-statue": {"ARIA_MUT_SWAP_STALE_STATUE": 1}}


def _mutation():
    m = os.environ.get("AOF_STATUE_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_STATUE_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image():
    m = _mutation()
    if not m:
        return heroes_image()                    # what `make demo` builds
    opts = dict(W.starts())
    opts["defines"] = dict(MUTATIONS[m])
    return C.build_variant("statue-twice-mut-" + m, units="all", front_end=True, hero_screen=True, hero_units=True,
                           links=W.LINKS, **opts)


def _sx(v):
    return v - 0x10000 if v & 0x8000 else v


def statue_x(t):
    st, _ = S.statue(t)
    return None if st is None else _sx(t.read(st + 0x42, 16)) + t.read(A_CAM_X, 16)


def walk_to_statue(p, maxf=400):
    t = p.t
    for _ in range(maxf):
        sx = statue_x(t)
        if sx is not None and abs(sx - W.a_x(t)) <= 3:
            break
        p.keys("none" if sx is None else ("RIGHT" if sx > W.a_x(t) else "LEFT"))
        p.run(1)
    p.keys("none")
    p.run(20)
    return {"hero_x": W.a_x(t), "statue_x": statue_x(t)}


def picture(t):
    w, h, rgb = t.pixels()
    return w, h, rgb


def differing(a, b):
    w, h, pa = a
    _, _, pb = b
    n = d = 0
    for y in range(HUD_ROWS, h):
        o = y * w * 3
        for x in range(w):
            i = o + 3 * x
            n += 1
            d += pa[i:i + 3] != pb[i:i + 3]
    return d / n


def statue_twice(hero):
    name = "statue-twice-" + hero
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation(), "room": [0, ROOMS[hero]], "hero": hero}
    img, info = image()

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t

    def judge(tag, tiles0, pic0, saves):
        p.run(60)
        st, _ = S.statue(t)
        f = {"statue_state": st and t.read(st + 0xA, 8), "hold": t.read(C.A_LOCK, 8),
             "tiles_same": t.mem(TILES[0], TILES[1] - TILES[0]) == tiles0,
             "saves": S.facts(t.sram())["saves"], "samus": S.at(t)["samus"]}
        f["screen_differs"] = round(differing(pic0, picture(t)), 4)
        t.shot(os.path.join(out, tag + ".png"))
        want(f["tiles_same"], "%s: the room's BG tiles changed (VRAM 0x%08X-0x%08X)", tag, *TILES)
        want(f["screen_differs"] <= SCREEN_MAX, "%s: %.0f %% of the picture changed (at most %.0f %%)", tag,
             100 * f["screen_differs"], 100 * SCREEN_MAX)
        want(f["statue_state"] == 0 and (f["hold"] >> 2) == 0,
             "%s: the statue is not back in state 0 with the hold lifted: %r", tag, f)
        want(f["saves"] == saves, "%s: %r saves on the chip, not %r", tag, f["saves"], saves)
        want(f["samus"] == (hero == "samus"), "%s: the hero is not %s", tag, hero)
        return f

    def body():
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        ptr = aria_room_request(t, 0, ROOMS[hero], 0x60, 0x80)
        _, r = p.until(lambda r: r["a_room"] == ptr, 600)
        want(r is not None, "the room request into 00-%02d did not arrive", ROOMS[hero])
        p.aria_ctl(1200)
        p.run(30)
        res["walk"] = walk_to_statue(p)
        if hero == "samus":
            d = S.open_dialogue(p)
            want(d["ours"], "the dialogue did not open for the swap: %r", d)
            res["swap"] = S.swap(p, "Soma -> Samus", P)
            p.run(30)
            res["walk2"] = walk_to_statue(p)
        tiles0 = t.mem(TILES[0], TILES[1] - TILES[0])
        pic0 = picture(t)
        saves0 = S.facts(t.sram())["saves"]
        t.shot(os.path.join(out, "0-before.png"))
        d = S.open_dialogue(p)
        want(d["ours"], "Cancel: the dialogue did not open: %r", d)
        p.press("B", 3, 30)
        res["cancel"] = judge("1-cancel", tiles0, pic0, saves0)
        for k in (1, 2):
            d = S.open_dialogue(p)
            want(d["ours"], "save %d: the dialogue did not open: %r", k, d)
            S.save_here(p)
            res["save%d" % k] = judge("%d-saved" % (k + 1), tiles0, pic0, k)
        x0 = W.a_x(t)
        p.press("RIGHT", 20, 10)
        res["walks_after"] = W.a_x(t) - x0
        want(res["walks_after"] > 0, "the hero does not walk after the second save (x %d -> %d)", x0, W.a_x(t))

    try:
        body()
    finally:
        r = s.close()
        res["session"] = {k: r[k] for k in ("frames", "violations", "ownership")}
    res["problems"] = P
    return not P, res


CHECKS = {"statue-twice-samus": lambda: statue_twice("samus"), "statue-twice-soma": lambda: statue_twice("soma")}
