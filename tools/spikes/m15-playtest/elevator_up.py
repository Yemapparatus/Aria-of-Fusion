"""Spike (lane PC, 2026-11-22): the lead's note "When a castle door leads to a sector elevator heading up, the player
starts on the elevator pad phasing into the top of the elevator station. The player arrives fine but the elevator
cutscene is all messed up".

Seed 1's image with the test unit hero-probe (castle_box.py builds it). New as Soma (the castle), the hero chosen by
the probe, then the probe's hand-over to a Fusion elevator arrival; every frame of the ride: Fusion's mode, the hero's
pose, x, y, the camera, and the elevator sprite's slot; pictures along the way.

    python3 tools/spikes/m15-playtest/elevator_up.py [ARRIVAL_ID_HEX ...]
Outputs in build/m15-playtest/elevator-up/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.foreign_items import aria_in_play  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "m15-playtest", "elevator-up")
os.makedirs(OUT, exist_ok=True)
C._STATE["out"] = OUT
IMG = os.path.join(projconfig.BUILD, "m15-playtest", "castle-box", "image")
F_MODE, F_SUB1, F_AREA, F_ROOM, F_DOOR = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D, 0x0300002E
F_X, F_Y, F_POSE = 0x0300125A, 0x0300125C, 0x03001245
CAM_X, CAM_Y = 0x03001228, 0x0300122A          # mf gBg1XPosition, gBg1YPosition
SPRITES = 0x03000140                          # mf gSpriteData: 24 slots of 0x38 (status +0, y +2, x +4, id +0x1D)


def sprites(t):
    out = []
    for i in range(24):
        d = bytes(t.mem(SPRITES + 0x38 * i, 0x38))
        if d[0] & 1:
            out.append((i, d[0x1D], int.from_bytes(d[2:4], "little"), int.from_bytes(d[4:6], "little"), d[0x24]))
    return out


def main():
    ids = [int(a, 16) for a in sys.argv[1:]] or [0x001D, 0x001E]
    with open(os.path.join(IMG, "combined.json")) as f:
        info = json.load(f)
    res = {}
    for hero, tag in ((V.SOMA, "soma"), (V.SAMUS, "samus")):
        for aid in ids:
            s = D.Session(os.path.join(IMG, "combined.gba"), info, OUT, "tmp-%s-%04x" % (tag, aid))
            t = s.t
            rows = []
            try:
                s.p.new(soma=True)
                aria_in_play(t)
                ok, box = F.probe(t, 10, hero)
                got = s.p.exit_to(aid)
                for i in range(420):
                    t.run(1)
                    rows.append((i, t.read(F_MODE, 16), t.read(F_SUB1, 16), t.read(F_AREA, 8), t.read(F_ROOM, 8),
                                 t.read(F_POSE, 8), t.read(F_X, 16), t.read(F_Y, 16), t.read(CAM_X, 16),
                                 t.read(CAM_Y, 16), sprites(t)))
                    if i % 20 == 0:
                        t.shot(os.path.join(OUT, "%s-%04x-%03d.png" % (tag, aid, i)))
                res["%s-%04x" % (tag, aid)] = {"probe": ok, "exit_to": got, "rows": rows}
            finally:
                s.close()
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(res, f, default=str)
    for k, v in res.items():
        print(k, v["probe"], v["exit_to"])
        last = None
        for r in v["rows"]:
            key = r[1:6]
            if key != last or r[0] % 30 == 0:
                print("  ", r[:10], [x for x in r[10] if x[1] in (0x10, 0x11, 0x12, 0x13)][:3] if r[10] else [])
                last = key


if __name__ == "__main__":
    main()
