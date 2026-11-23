"""Lane PB (m15-playtest-station.md 3): the lead's "I entered a door in Fusion, then turned around instantly as the
hatch was closing again and I got stuck in the hatch and softlocked" (2026-11-22). Each hero, on the soma-hatch image
(MARS demo base, hero-probe): the probe's hand-over to Sector 1's save room 19, a shot at its left hatch, LEFT through
it into room 21, then the way back pressed `delay` frames after the room change and held; then LEFT, RIGHT and a
shot. Rows per frame: room, x, y, the hatch's state.

    python3 tools/spikes/m15-playtest-station/hatch_turn.py [soma|samus] [walk|dash|slide|jump|turnslide] [delay ...]

Output build/m15-hatch/<hero>-<delay>.json and a summary on stdout.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_life import F_X, F_Y, SAVE_ROOM, Play  # noqa: E402
from emu_checks.soma_hatch import TO_HATCH, ROOM21, hatch_state  # noqa: E402
import projconfig  # noqa: E402

SAMUS = 0x03001244
# the way back (each pressed from `delay` frames after the room change), then the same tries to leave
APPROACH = {"walk": (("RIGHT", 90),),
            "dash": (("L", 2), ("none", 60)),                          # Soma's back-dash (he faces left)
            "slide": (("RIGHT", 2), ("DOWN", 1), ("DOWN+A", 2), ("none", 60)),
            "jump": (("RIGHT+A", 30), ("RIGHT", 60)),
            "turnslide": (("RIGHT", 4), ("DOWN+RIGHT", 2), ("DOWN+RIGHT+A", 2), ("RIGHT", 60)),
            # put in the closing hatch right of its block's middle (as soma-hatch's P and Y1000), then wait
            "put1000": (("put", 1000), ("none", 60))}
ESCAPE = (("none", 20), ("LEFT", 40), ("none", 10), ("RIGHT", 60), ("none", 10), ("B", 4), ("none", 20),
          ("LEFT", 40), ("RIGHT", 60))


def run(img, out, soma, delay, how="walk"):
    tag = "%s-%s-%d" % ("soma" if soma else "samus", how, delay)
    p = Play(img, out, "tmp-" + tag)
    t = p.t
    rows = []
    try:
        p.new(soma=soma)
        p.wait_aria()
        if soma:
            block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
            p.put_record(block, 300, 20)
        p.exit_to(SAVE_ROOM)
        p.fusion_lit()
        p.keys(TO_HATCH)
        r0 = t.read(F.F_ROOM, 8)
        t.keys("LEFT")
        for _ in range(400):
            t.run(1)
            if t.read(F.F_ROOM, 8) != r0:
                break

        def row(k):
            rows.append({"k": k, "room": t.read(F.F_ROOM, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16),
                         "hatch": hatch_state(t), "pose": t.read(SAMUS + 1, 8)})

        t.keys("none")
        for _ in range(delay):
            t.run(1)
            row("none")
        for phase, n in APPROACH[how] + ESCAPE:
            if phase == "put":
                t.write(F_X, 16, n)
                continue
            t.keys(phase)
            for _ in range(n):
                t.run(1)
                row(phase)
        t.shot(os.path.join(out, tag + "-end.png"))
    finally:
        t.close()
    return rows


def main(argv):
    hero = argv[1] if len(argv) > 1 else "soma"
    how = argv[2] if len(argv) > 2 else "walk"
    delays = [int(a) for a in argv[3:]] or [0]
    out = os.path.join(projconfig.BUILD, "m15-hatch")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img = os.environ.get("M15_IMAGE")         # a prebuilt image (parallel runs must not build the same variant)
    if not img:
        img, _ = C.build_variant("m15-hatch", units="all", front_end=True, hero_screen=True, hero_units=True,
                                 test_hooks="hero-probe", **C.base_opts("mars-demo"))
    for d in delays:
        rows = run(img, out, hero == "soma", d, how)
        with open(os.path.join(out, "%s-%s-%d.json" % (hero, how, d)), "w") as f:
            json.dump(rows, f)
        shut = next((i for i, r in enumerate(rows) if r["room"] == ROOM21 and r["hatch"] == 0), None)
        at = rows[shut] if shut is not None else None
        rooms = sorted({r["room"] for r in rows})
        print("%s %s delay %d: shut at row %r %r; rooms %r; last %r" % (hero, how, d, shut, at, rooms, rows[-1]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
