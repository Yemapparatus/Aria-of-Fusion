#!/usr/bin/env python3
"""Lane V's spike (R2 batch 16; docs/design/m14-vampire-metroid.md): what 09-00 holds in seed 1's image, as Soma.
Evidence only; the check is tools/emu_checks/vampire_metroid.py.

    python3 tools/spikes/vampire-metroid/probe.py room [X Y [SECTOR ROOM]]
        Aria's room request into SECTOR-ROOM (default 09-00) at screen (X, Y); the room, sub-state, pickup pool and
        pictures at 0, 20, 80, 200 and 800 frames. Environment:
          IMAGE=drops          lane D's drops image instead of seed 1's own
          HERO=samus           Samus made the hero by the probe first
          VIA_ARENA=1          09-00 by its door: Graham's boss flag and event 58, a request into 09-04, LEFT
          ARENA_ONCE=1, ARENA_X, ARENA_Y, ARENA_WAIT   one request at (X, Y) into 09-04, then the wait
          FINE=1               frame by frame for 200 frames: room, sub-state, the hero's place
          BACK_RIGHT=1         then RIGHT for 600 frames (back into the arena)
Found (2026-11-27): a request straight into 09-00 or 09-01 never ends its transition (sub-state 3); by the arena's
door at y 150 Samus came in inside 09-00's floor and fell into a transition that never ended; at y 120 she arrives on
the stairs and walks back. Outputs under build/vampire-metroid/.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import vampire_metroid as VM  # noqa: E402
from emu_checks.demo_world import a_room  # noqa: E402
from emu_checks.foreign_items import aria_in_play, to_room  # noqa: E402

OUT = os.path.join(C.projconfig.BUILD, "vampire-metroid")


def room(x=224, y=150, sector=9, rm=0):
    C.set_out(OUT)
    os.makedirs(OUT, exist_ok=True)
    if os.environ.get("IMAGE") == "drops":        # lane D's drops image (no seed composition, no goal)
        img, info = D.image("probe-drops", OUT, seed=False)
    else:
        img, info, spec = VM.seed_image(OUT)
    s = D.Session(img, info, OUT, "tmp-probe")
    t = s.t
    out = {}
    try:
        aid = s.p.new(soma=True)
        out["new"] = aid
        out["in_play"] = aria_in_play(t)
        if os.environ.get("HERO") == "samus":         # Samus made the hero and handed into the castle by the probe
            from emu_checks import frontend_common as F
            from emu_checks import soma_visitor as V
            ok, box = F.probe(t, 10, V.SAMUS)
            out["samus"] = [ok, box[4], s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16)),
                            aria_in_play(t, 60)]
        out["start"] = {"room": a_room(t), "player": [t.read(D.P0 + 0x42, 16), t.read(D.P0 + 0x46, 16)]}
        t.shot(os.path.join(OUT, "start.png"))
        if (sector, rm) == (9, 0) and os.environ.get("VIA_ARENA"):          # through Graham's arena: his boss flag, then LEFT through its door
            t.write(0x0200037E, 8, t.read(0x0200037E, 8) | 1)
            t.write(0x0200033C + 4, 32, t.read(0x0200033C + 4, 32) | (1 << (58 - 32)))   # event 58 (goal_castle.py)
            if os.environ.get("ARENA_ONCE"):           # one request, no wait for 09-04 (the check's way)
                from emu_checks.crossing_progress import aria_room_request
                aria_room_request(t, 9, 4, int(os.environ.get("ARENA_X", "24")), int(os.environ.get("ARENA_Y", "150")))
                t.run(int(os.environ.get("ARENA_WAIT", "30")))
                out["in_arena"] = [list(a_room(t)), t.read(0x02000064, 8), t.read(D.P0 + 0x42, 16),
                                   t.read(D.P0 + 0x46, 16)]
                t.shot(os.path.join(OUT, "arena.png"))
            else:
                out["arena"] = to_room(t, 9, 4, int(os.environ.get("ARENA_X", "24")), 150)
            t.keys("LEFT")
            for _ in range(300):
                t.run(2)
                if a_room(t) == (9, 0) and t.read(0x02000064, 8) == 1:
                    break
            t.keys("none")
            out["to_room"] = a_room(t) == (9, 0)
        else:
            out["to_room"] = to_room(t, sector, rm, x, y)
        if os.environ.get("FINE"):                    # frame by frame: room, sub-state, the hero's place and HP
            fine = []
            for k in range(200):
                t.run(1)
                fine.append([k, list(a_room(t)), t.read(0x02000064, 8), t.read(D.P0 + 0x42, 16),
                             t.read(D.P0 + 0x46, 16)])
                if k in (10, 60):
                    t.shot(os.path.join(OUT, "fine-%d.png" % k))
            out["fine"] = [f for i, f in enumerate(fine) if i % 5 == 0 or (i and fine[i - 1][1:] != f[1:])]
        for k in (0, 20, 60, 120, 600):
            t.run(k)
            out["f%d" % k] = {"room": a_room(t), "pool": {k_: list(v) for k_, v in s.pool().items()},
                              "gs": t.read(0x02000010, 8), "sub": t.read(0x02000064, 8),
                              "cam": [t.read(0x0200A09A, 16), t.read(0x0200A09E, 16)],
                              "player": [t.read(D.P0 + 0x42, 16), t.read(D.P0 + 0x46, 16)]}
            t.shot(os.path.join(OUT, "room-%d.png" % k))
        if os.environ.get("BACK_RIGHT"):              # then RIGHT, back through 09-00's door into the arena
            t.keys("RIGHT")
            trail = []
            for k in range(60):
                t.run(10)
                trail.append([list(a_room(t)), t.read(0x02000064, 8),
                              [t.read(D.P0 + 0x42, 16), t.read(D.P0 + 0x46, 16)]])
            t.keys("none")
            out["back_right"] = trail
            t.shot(os.path.join(OUT, "back-right.png"))
        ents = []
        for e in range(0x1B, 0x49):
            d = t.mem(D.P0 + e * D.SLOT, D.SLOT)
            upd = int.from_bytes(d[0:4], "little")
            if upd:
                ents.append({"slot": e, "upd": "0x%08X" % upd, "x": d[0x42] | d[0x43] << 8,
                             "y": d[0x46] | d[0x47] << 8, "0x30": d[0x30] | d[0x31] << 8})
        out["entities"] = ents
    finally:
        s.close()
    with open(os.path.join(OUT, "room.json"), "w") as f:
        json.dump(out, f, indent=1, default=str)
    print(json.dumps(out, indent=1, default=str)[:4000])


if __name__ == "__main__":
    a = sys.argv[1:] or ["room"]
    if a[0] == "room":
        room(*[int(v) for v in a[1:5]])
