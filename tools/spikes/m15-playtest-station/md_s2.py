"""Lane PB, batch 15 (m15-playtest-station.md 11; the lead, 2026-11-26: Mandragora failed while crouched in "Sector 2
behind the power bomb block in the big main upper room"). Sector 2 room 0 (the big main room): a one-block tunnel on
row 28 from its right door (door 3, a tunnel door with no hatch, block x 31) to block 28, whose floor cell there is a
Power Bomb block (0x57 class, block (28, 29)) over a shaft down to the room's lower part. Soma comes in through door 3
(a door warp, as Fusion's door code loads it) with Mandragora owned and equipped and MP 400, and each way a player
could try it is pressed: UP+B where he arrives; DOWN+A slides to the tunnel's end, then UP+B; LEFT, then UP+B.
Recorded each frame: his place, move, grounded, the attack kind, the soul slots, MP; after each try whether the Power
Bomb block is still there.

    BASE=mars python3 tools/spikes/m15-playtest-station/md_s2.py SOUL TRY   # SOUL 38 (Mandragora); TRY a name of TRIES

One try a session (a second door warp in the same room lands elsewhere, and the block stays broken).

M15_IMAGE: a prebuilt image. Output build/m15-md-s2/md-s2-<base>-<soul>.json, lines, screenshots.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks.soma_life import Play, F_X, F_Y  # noqa: E402
import projconfig  # noqa: E402

TUBE_ROOM = 0x0001
CMB = 0x03006200
SOMA_S = 0x03006000
SOMA_MP = 0x03006032
CLIP = (0x0300009C, 0x030000A0)
PB_CELL = (28, 29)


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


TRIES = {
    "arrive-upb": (("none", 30), ("UP+B", 4), ("none", 80)),
    "end-upb": (("none", 30), ("LEFT", 2), ("none", 2), ("DOWN", 3), ("DOWN+A", 3), ("none", 60), ("UP+B", 4),
                ("none", 80)),
    "end-right-upb": (("none", 30), ("LEFT", 2), ("none", 2), ("DOWN", 3), ("DOWN+A", 3), ("none", 60), ("RIGHT", 4),
                      ("UP+B", 4), ("none", 80)),
    "end-downb": (("none", 30), ("LEFT", 2), ("none", 2), ("DOWN", 3), ("DOWN+A", 3), ("none", 60), ("DOWN+B", 4),
                  ("none", 80)),
    "end-down-upb": (("none", 30), ("LEFT", 2), ("none", 2), ("DOWN", 3), ("DOWN+A", 3), ("DOWN", 60),
                     ("DOWN+UP+B", 4), ("none", 80)),
    "stopped-upb": (("none", 30), ("LEFT", 2), ("none", 2), ("DOWN", 3), ("DOWN+A", 3), ("none", 17), ("UP+B", 4),
                    ("none", 80)),
    "mid-upb": (("none", 30), ("LEFT", 2), ("none", 2), ("DOWN", 3), ("DOWN+A", 2), ("none", 4), ("UP+B", 4),
                ("none", 80)),
}


def main(argv):
    soul = int(argv[1]) if len(argv) > 1 else 38
    only = argv[2] if len(argv) > 2 else "arrive-upb"
    base = os.environ.get("BASE", "mars")
    out = os.path.join(projconfig.BUILD, "m15-md-s2")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img = os.environ.get("M15_IMAGE")
    if not img:
        img, _ = C.build_variant("m15-md-s2" + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                                 hero_units=True, test_hooks="hero-probe", **C.base_opts(base))
    p = Play(img, out, "tmp-%s-%d-%d" % (base, soul, os.getpid()))
    t = p.t
    log = {"soul": soul, "base": base, "tries": []}

    def state():
        return {"move": t.read(SOMA_S + 0x23, 8), "gr": t.read(SOMA_S + 2, 8), "x": t.read(F_X, 16),
                "y": t.read(F_Y, 16), "kind": t.read(CMB, 8), "thrown": t.read(CMB + 9, 8),
                "mp": t.read(SOMA_MP, 16), "dir": t.read(0x03001256, 16), "room": t.read(B.ROOM, 8),
                "on": [t.read(CMB + 0x28 + 0x18 * i, 8) for i in range(6)], "refused": t.read(CMB + 0x0A, 8)}

    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0D] = soul
        idx = soul - 1
        block[0xC0 + idx // 2] |= 1 << (4 * (idx & 1))
        block[0x24:0x26] = (400).to_bytes(2, "little")
        p.put_record(bytes(block), 100, 400)
        p.exit_to(TUBE_ROOM)
        p.fusion_lit()
        for name, seq in ((only, TRIES[only]),):
            room = B.warp(t, 2, 3)
            t.write(SOMA_MP, 16, 400)
            pb0 = t.read(clip_addr(t, *PB_CELL), 16)
            rows = []
            for k, n in seq:
                t.keys(k)
                for _ in range(n):
                    t.run(1)
                    rows.append(dict(state(), k=k))
                    if k == "UP+B" and len([r for r in rows if r["k"] == "UP+B"]) == 2:
                        t.shot(os.path.join(out, "md-s2-%s-%d-%s.png" % (base, soul, name)))
            t.keys("none")
            for _ in range(200):
                t.run(1)
                if not t.read(0x03000110, 8) and not any(state()["on"]):
                    break
            pb1 = t.read(clip_addr(t, *PB_CELL), 16)
            before = [r for r in rows if r["k"] != "UP+B"]
            press = next((i for i, r in enumerate(rows) if r["k"] == "UP+B"), None)
            at = rows[press - 1] if press else None
            got = {"name": name, "room": room, "at_press": at, "after_press": rows[press:press + 6] if press else None,
                   "thrown": rows[-1]["thrown"] - rows[0]["thrown"], "mp": (rows[0]["mp"], rows[-1]["mp"]),
                   "pb_cell": (pb0, pb1), "moves": sorted({r["move"] for r in rows}),
                   "kinds": sorted({r["kind"] for r in rows}), "slots": sorted({tuple(r["on"]) for r in rows})}
            log["tries"].append(got)
            print(name, "room", room, "at", at and (at["x"], at["y"], at["move"], at["gr"], hex(at["dir"])),
                  "thrown", got["thrown"], "mp", got["mp"], "kinds", got["kinds"], "pb", got["pb_cell"],
                  "slots", got["slots"][-3:], flush=True)
    finally:
        t.close()
    with open(os.path.join(out, "md-s2-%s-%d-%s.json" % (base, soul, only)), "w") as f:
        json.dump(log, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
