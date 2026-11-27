#!/usr/bin/env python3
"""Spike (lane X2, the coordinating session's test of 2026-11-26): with the ship standing in 05-07 and Aria's OBJ slots
8-9 held for it, do the heaviest things a hero can draw there still draw (or fall back as Aria does), without writing
over the ship? The ship-garden image (one pool, MARS base), New at the landing, Stay; then:
  Soma:  the Imp (blue 22, a familiar: R), Death's Sickle (weapon 39: B), Legion (red 48, a large bullet soul: UP+B),
         the Giant Bat (blue 2: R), MP refilled before each;
  Samus: every beam (charge first: B held, then let go) and missiles (R to arm, B).
After each: Aria's slot table, our ship's tiles against the snapshot taken before, OAM entries that are not the ship's
and use tiles in its slots (0x200-0x20F, 0x280-0x28F and the rows below), entries shown, a screenshot.
Lane S of batch 16 (the full-size ship, m14-ship-garden.md 9; the coordinating session's condition for its grant): the
ship's slots are 8-10 (tiles 0x200-0x37F, columns 0-15) and its OAM entries 98-127; every frame of every step also
records the highest OAM index of an entry shown that is not the ship's ("aria_max", which must stay below 98) and any
entry of Aria's in 98-127.

    python3 tools/spikes/x2-neighbour-ends/ship_stress.py [soma|samus]   # -> build/x2-ship/stress-<hero>.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402
import sram_trace as T  # noqa: E402

WEAPON, RED, BLUE = 0x02013268, 0x02013269, 0x0201326A
MP, MAXMP = 0x0201327C, 0x02013280
SHIP_TILES = [0x200 + r * 32 + c for r in range(12) for c in range(16)]     # slots 8, 9 and 10 (lane S)
SAMPLE = {"aria_max": -1, "aria_in_ship_range": 0}


def is_ship(a2):
    return (a2 >> 12) in (12, 13) and 0x200 <= (a2 & 0x3FF) < 0x380 and (a2 & 0x3FF) & 31 < 16


def sample(t):
    oam = t.mem(0x07000000, 1024)
    for i in range(128):
        a0, a1, a2 = (oam[8 * i + 2 * k] | oam[8 * i + 2 * k + 1] << 8 for k in range(3))
        if (a0 >> 8) & 3 == 2 or (a1 & 0x1FF) == 0x1E0 or (a0 == 0 and a1 == 0x1E0) or is_ship(a2):
            continue
        SAMPLE["aria_max"] = max(SAMPLE["aria_max"], i)
        if i >= 98:
            SAMPLE["aria_in_ship_range"] += 1


class SPlay(AP.Play):
    """Play, frame by frame, sampling OAM on each."""
    def run(self, n):
        out = []
        for _ in range(n):
            out += self.step(1)[0]
            sample(self.t)
        return out


def snap(t):
    v = t.mem(0x06010000, 0x8000)
    return {k: bytes(v[32 * k:32 * k + 32]) for k in SHIP_TILES}


def state(t, before, tag, out):
    oam = t.mem(0x07000000, 1024)
    shown, foreign = 0, []
    for i in range(128):
        a0, a1, a2 = (oam[8 * i + 2 * k] | oam[8 * i + 2 * k + 1] << 8 for k in range(3))
        if (a0 >> 8) & 3 == 2 or (a1 & 0x1FF) == 0x1E0:
            continue
        shown += 1
        tile = a2 & 0x3FF
        ours = is_ship(a2)
        if not ours and (tile & 31) < 16 and 0x200 <= tile < 0x380:
            foreign.append({"i": i, "tile": hex(tile), "pal": a2 >> 12})
    now = snap(t)
    tab = t.mem(0x02012FF0, 17 * 8)
    t.shot(os.path.join(out, "stress-%s.png" % tag))
    return {"slots": [i for i in range(17) if tab[8 * i] & 1], "shown": shown, "foreign_in_ship": foreign,
            "ship_tiles_changed": [hex(k) for k in SHIP_TILES if now[k] != before[k]],
            "ship_drawn": G.ours_in_oam(t)[0], "aria_max_so_far": SAMPLE["aria_max"],
            "aria_in_98_127_so_far": SAMPLE["aria_in_ship_range"]}


def main(argv):
    hero = argv[0] if argv else "soma"
    out = os.path.join(projconfig.BUILD, "x2-ship")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    if os.environ.get("NO_CLAIM"):                # the comparison: the same without the slots marked
        opts = G.SS.mode_opts()
        opts.update(start_arrival_samus="aria:ship-landing", start_arrival_soma="aria:ship-landing", one_pool=True,
                    soma_pickups="seeds/soma-pickups.json", defines={"ARIA_TEST_SHIP_NO_CLAIM": 1})
        img, _ = C.build_variant("ship-garden-noclaim", units="all", front_end=True, hero_screen=True,
                                 hero_units=True, **opts)
        hero += "-noclaim"
    else:
        img, _ = G.image("")
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=120)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    p = SPlay(t, [])
    res = {"hero": hero, "steps": []}
    try:
        AP.wait_screen(p)
        AP.choose(p, "A", "A", "UP" if hero.startswith("samus") else "DOWN")
        AP.launch(p, "aria", "New at the landing", [])
        for _ in range(400):
            t.run(1)
            if t.read(G.LANDING, 8) == 2:
                break
        p.run(14)
        p.press("A", 2, 40)
        SAMPLE.update(aria_max=-1, aria_in_ship_range=0)     # from here on: in play in 05-07, not the front end
        p.press("RIGHT", 20, 10)              # out from under the ship, facing right
        before = snap(t)
        res["steps"].append(dict(state(t, before, hero + "-0-start", out), what="standing"))

        def step(what, fn):
            fn()
            res["steps"].append(dict(state(t, before, "%s-%d" % (hero, len(res["steps"])), out), what=what))

        if hero.startswith("soma"):
            def mp():
                t.write(MP, 16, t.read(MAXMP, 16) or 300)
            t.write(WEAPON, 8, 39)
            t.write(RED, 8, 48)
            t.write(BLUE, 8, 22)
            mp()
            step("Imp out (R), 60 frames", lambda: (p.press("R", 2, 60)))
            step("Death's Sickle (B), twice", lambda: (p.press("B", 2, 40), p.press("B", 2, 40)))
            step("Legion (UP+B), 15 frames", lambda: (mp(), p.press("UP+B", 2, 15)))
            step("Legion, 75 frames on", lambda: p.run(75))
            step("Imp away (R); Giant Bat (R), 60 frames", lambda: (p.press("R", 2, 20), t.write(BLUE, 8, 2), mp(),
                                                                   p.press("R", 2, 60)))
            step("bat away (R)", lambda: p.press("R", 2, 40))
        else:
            eq = H.EQ_SWAP
            t.write(eq + 6, 16, 50)
            t.write(eq + 4, 16, 50)
            t.write(eq + 0x0A, 8, 0x1F)
            t.write(eq + 0x0B, 8, t.read(eq + 0x0B, 8) | 0x01)
            step("charge shot (B held 80, let go), 40 frames", lambda: (p.press("B", 80, 40)))
            step("charge shot again", lambda: (p.press("B", 80, 40)))
            step("missiles: R held, B three times", lambda: (p.keys("R"), p.run(4), p.keys("R+B"), p.run(3),
                                                             p.keys("R"), p.run(10), p.keys("R+B"), p.run(3),
                                                             p.keys("R"), p.run(10), p.keys("R+B"), p.run(3),
                                                             p.keys("none"), p.run(40)))
    finally:
        t.close()
    with open(os.path.join(out, "stress-%s.json" % hero), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    for s in res["steps"]:
        print(json.dumps(s))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
