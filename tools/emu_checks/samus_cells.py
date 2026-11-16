"""Her cell reader against Aria's own lookup (m5 48, the slowdown pass: docs/design/m5-samus-speed.md 10; src/samus
samus.c aria_cell_fast). The collision bridge reads Aria's 8 px collision cells directly instead of calling Aria's own
routine (cvaos sub_08001A00, about 550 cycles a call); this check holds the reader to Aria's routine, cell by cell.

samus-cells-mars-demo   The demo image of `make demo-mars`. One tracer session, under a minute: New as SAMUS, the
ride and crossing into 00-04, her energy set high, then the unit's sweep (test switch EWRAM 0x0203DC60 bit 1) in
each room of a tour by Aria's room request: every update 64 cells of the room and two cells around it are looked up
both ways, and the collision byte and the flips Aria leaves at IWRAM 0x03003CBC compared.
Judged, per room: one whole sweep from its first cell after the arrival, at least as many cells compared as the room
and its margin hold, none different, none handed to Aria's routine (every room of the tour has a collision table).
Over the tour: slope cells whose byte the horizontal flip changes, cells the 16 px block bitmap makes solid and cells
compared in that bitmap's mode were all met (the reader's two less common paths are exercised); and her own
collision made lookups through the reader in play (the unit's cache counted misses) with none handed to Aria's.
Mutations: SAMUS_CELLS_MUTATE=noflip (SM_MUT_CELL_NO_FLIP: a slope's horizontal flip left out) and noblocks
(SM_MUT_CELL_NO_BLOCKS: the bitmap left out): each must make cells differ; own (test switch bit 0 from the start:
Aria's routine for every lookup) fails the judgment on her play's lookups.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

AC = 0x0203DC60                # samus.c: +0 switch, +4 fallbacks, +8 compared, +0xC differed, +0x10 sweep index,
                               # +0x14 sweep metadata, +0x18 rooms swept, +0x1C last difference, +0x20 flipped slopes,
                               # +0x24 bitmap blocks, +0x28 cells in the bitmap's mode
CTL = 0x0203B000               # +0xF0 u32 Aria lookups made by her cache (misses)
META = 0x0200A094              # Aria: BG1's metadata (+0 width, +1 height in screens)
TOUR = [(0, 0), (0, 3), (0, 5), (0, 6), (0, 14), (0, 36), (1, 0), (2, 0), (3, 21), (3, 23), (4, 0), (5, 0), (7, 0),
        (8, 0)]


def cells_of(t):
    m = t.read(META, 32)
    w, h = t.read(m, 8), t.read(m + 1, 8)
    return ((w << 5) if w != 1 else 30) + 4, ((h << 5) if h != 1 else 26) + 4


def samus_cells(check="samus-cells-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CELLS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "noflip":
        opts["defines"] = {"SM_MUT_CELL_NO_FLIP": 1}
    elif mut == "noblocks":
        opts["defines"] = {"SM_MUT_CELL_NO_BLOCKS": 1}
    img, _ = C.build_variant("cells-demo" + C.base_suffix(base) + ("-mut-" + mut if mut in ("noflip", "noblocks")
                                                                   else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base, "rooms": []}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "New")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator -> 00-04")
        if mut == "own":
            t.write(AC, 8, 1)
        # Her play first, before the sweep: 120 frames of walking in 00-04 through the reader (or Aria's routine).
        f0, m0 = t.read(AC + 4, 32), t.read(CTL + 0xF0, 32)
        for k in ("RIGHT", "LEFT"):
            p.keys(k)
            p.run(60)
        p.keys("none")
        res["play"] = {"misses": t.read(CTL + 0xF0, 32) - m0, "handed to Aria": t.read(AC + 4, 32) - f0}
        t.write(0x02035800 + 0x1310, 16, 1999)            # her energy: no room's enemies end the tour
        t.write(AC, 8, t.read(AC, 8) | 2)
        k0 = [t.read(AC + o, 32) for o in (0x20, 0x24, 0x28)]
        for a, r in TOUR:
            aria_room_request(t, a, r, 60, 150)
            p.run(20)
            r0, c0, d0, b0 = (t.read(AC + o, 32) for o in (0x18, 0x08, 0x0C, 0x04))
            t.write(AC + 0x14, 32, 0)                     # the sweep starts again at the room's first cell
            n = 0
            while t.read(AC + 0x18, 32) == r0 and n < 600:
                p.run(5)
                n += 5
            wc, hc = cells_of(t)
            row = {"room": "%02d-%02d" % (a, r), "arrived": list(W.a_room(t)), "swept": t.read(AC + 0x18, 32) > r0,
                   "frames": n, "cells": wc * hc, "compared": t.read(AC + 0x08, 32) - c0,
                   "differed": t.read(AC + 0x0C, 32) - d0, "handed to Aria": t.read(AC + 0x04, 32) - b0,
                   "last difference": hex(t.read(AC + 0x1C, 32))}
            res["rooms"].append(row)
        k1 = [t.read(AC + o, 32) for o in (0x20, 0x24, 0x28)]
        res["paths"] = {"flipped slopes": k1[0] - k0[0], "bitmap blocks": k1[1] - k0[1], "bitmap mode cells": k1[2] - k0[2]}
    finally:
        t.close()
    for row in res["rooms"]:
        want(row["swept"] and row["compared"] >= row["cells"], "%s: no whole sweep (%r of %r cells in %r frames)",
             row["room"], row["compared"], row["cells"], row["frames"])
        want(row["differed"] == 0, "%s: %r cells differ from Aria's own lookup (the last at cell %s)", row["room"],
             row["differed"], row["last difference"])
        want(row["handed to Aria"] == 0, "%s: %r lookups were handed to Aria's routine", row["room"],
             row["handed to Aria"])
    pa = res.get("paths") or {}
    want(pa.get("flipped slopes", 0) > 0 and pa.get("bitmap blocks", 0) > 0 and pa.get("bitmap mode cells", 0) > 0,
         "the tour did not exercise the reader's flipped slopes and block bitmap: %r", pa)
    pl = res.get("play") or {}
    want(pl.get("misses", 0) > 0 and pl.get("handed to Aria", 1) == 0, "her play in 00-04 made %r lookups, %r of them "
         "handed to Aria's routine (none wanted)", pl.get("misses"), pl.get("handed to Aria"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-cells-mars-demo": samus_cells}
