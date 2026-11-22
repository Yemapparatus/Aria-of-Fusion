"""Lane S of round R1, batch 2: Samus's record on her first arrival on the station after a statue swap, on the MARS
demo image (lane I's reading of 2026-11-22: a fresh MARS arrival takes her record only in one-pool images; fixed in
src/fusion/crossing.c fusion_mars_exit_pos). Emulator only (mGBA 0.10.5, HLE BIOS, through the save-chip tracer); every
frame judged, every swap and crossing judged as a crossing, every chip store owned.

swap-first-station-mars   The `make demo-mars` image (variant heroes-demo-mars-demo). FILE 1, NEW, SOMA; his walk to
              00-36's statue; Swap: Samus stands there (her first time in play: Fusion's new game, 99 of 99). Her kit
              is given marks while she is in the castle (energy 120 of 150, missiles 20 of 25); her walk back to 00-04
              and out of its left door: the crossing onto the station is Fusion's first room of this adventure (no
              Fusion live copy: a fresh arrival, MARS's start-location step). On the station she must have the marks
              from her record (written at her exit: what she leaves the castle with), not MARS's new game's kit.

Deliberate breakage (AOF_SWAP_MUTATE=no-first-apply): FUSION_MUT_MARS_FIRST_NO_APPLY, her record taken on a fresh
MARS arrival only in one-pool images, as before the fix: the check fails (this is also the reproduction of the fault).
"""
import hashlib
import os

from . import _common as C
from . import demo_world as W
from .adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen
from .heroes_play import EQ_FUSION, EQ_SWAP, image as heroes_image
from .swap_statue import at, open_dialogue, swap

import sram_trace as T  # noqa: E402

MARKS = {"energy": 120, "max_energy": 150, "missiles": 20, "max_missiles": 25}


def image(base):
    if os.environ.get("AOF_SWAP_MUTATE") == "no-first-apply":
        opts = dict(C.base_opts(base))
        opts.update(W.starts())
        return C.build_variant("swap-first" + C.base_suffix(base) + "-mut-no-first-apply", units="all",
                               front_end=True, hero_screen=True, hero_units=True, links=W.LINKS,
                               defines={"FUSION_MUT_MARS_FIRST_NO_APPLY": 1}, **opts)
    return heroes_image(base)


def kit(t, a):
    return {"energy": t.read(a, 16), "max_energy": t.read(a + 2, 16), "missiles": t.read(a + 4, 16),
            "max_missiles": t.read(a + 6, 16)}


def swap_first_station(base=MARS_DEMO_BASE):
    name = "swap-first-station" + C.base_suffix(base)
    na = C.base_unavailable(base)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": os.environ.get("AOF_SWAP_MUTATE"), "base": base}
    img, info = image(base)
    with open(img, "rb") as fh:
        res["image_sha1"] = hashlib.sha1(fh.read()).hexdigest()
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["new"] = launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        res["walk"] = W.soma_start_to_statue(p, P, "walk")
        res["open"] = open_dialogue(p)
        res["swap"] = swap(p, "Soma -> Samus", P)
        res["at"] = a = at(t)
        if not a["samus"]:
            P.append("Samus is not the hero after the swap: %r" % a)
        t.write(EQ_SWAP + 2, 16, MARKS["max_energy"])
        t.write(EQ_SWAP, 16, MARKS["energy"])
        t.write(EQ_SWAP + 6, 16, MARKS["max_missiles"])
        t.write(EQ_SWAP + 4, 16, MARKS["missiles"])
        p.run(4)
        res["castle_kit"] = kit(t, EQ_SWAP)
        res["to_0004"] = W.samus_statue_to_0004(p, P, "statue -> 00-04")
        res["exit_kit"] = e = kit(t, EQ_SWAP)          # the walk may cost her a little energy: what she leaves with
        res["crossing"] = W.door_to_station(p, P, "00-04 -> the station")
        res["station_kit"] = k = kit(t, EQ_FUSION)
        t.shot(os.path.join(out, "station.png"))
        if k != e or e["max_energy"] != MARKS["max_energy"] or e["max_missiles"] != MARKS["max_missiles"]:
            P.append("on her first arrival on the station she does not have her record's kit %r: %r" % (e, k))
    finally:
        res["session"] = s.close()
        res["session"].pop("final", None)
    res["problems"] = P
    return not P, res


CHECKS = {"swap-first-station-mars": swap_first_station}
