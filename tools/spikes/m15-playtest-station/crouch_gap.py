"""Lane PB (m15-playtest-station.md 10; the lead, 2026-11-26: "Bomber Armor needs to be useable while crouched, and I
still couldn't deploy Mandragora while crouched either"). Soma in a real one-tile tunnel of the station (Main Deck
room 20, its tunnel on row 17 from block 12, the floor outside level with the tunnel's; found in the vanilla base's
clipdata with pass-through platforms left out), reached the way a player does: a door warp into the room (door 43),
put on the floor two blocks before the tunnel's mouth, DOWN+A slides him in (his slide's soul switched on), and then
each way a player could press UP+B, and DOWN+B and B. Recorded: his move (1 crouched, 2 sliding), the throw's count
and MP, the attack kind, the soul slots.

    python3 tools/spikes/m15-playtest-station/crouch_gap.py SOUL    # SOUL: Aria's equipped red byte (38, 47)

M15_IMAGE: a prebuilt image (the soma-mandragora check's kind: units all, hero units, the hero-probe test unit).
Output build/m15-gap/gap-SOUL.json and lines.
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
ROOM_DOOR = (0, 43)                 # Main Deck room 20, its door 43
MOUTH = (10 * 64 + 32, 18 * 64 - 1)  # on the floor two blocks before the tunnel (row 17 from block 12)


def main(argv):
    soul = int(argv[1])
    out = os.path.join(projconfig.BUILD, "m15-gap")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img = os.environ.get("M15_IMAGE")
    if not img:
        img, _ = C.build_variant("m15-gap", units="all", front_end=True, hero_screen=True, hero_units=True,
                                 test_hooks="hero-probe")
    p = Play(img, out, "tmp-gap-%d-%d" % (soul, os.getpid()))
    t = p.t
    log = {"soul": soul, "tries": []}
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
        log["room"] = B.warp(t, *ROOM_DOOR)
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 2)

        def state():
            return {"move": t.read(SOMA_S + 0x23, 8), "gr": t.read(SOMA_S + 2, 8), "x": t.read(F_X, 16),
                    "y": t.read(F_Y, 16), "kind": t.read(CMB, 8), "thrown": t.read(CMB + 9, 8),
                    "mp": t.read(SOMA_MP, 16), "soul": t.read(CMB + 5, 8),
                    "on": [t.read(CMB + 0x28 + 0x18 * i, 8) for i in range(6)]}

        for name, seq in (("together", (("UP+B", 4), ("none", 40))),
                          ("up-first", (("UP", 10), ("UP+B", 4), ("UP", 10), ("none", 30))),
                          ("down-then-up", (("DOWN", 10), ("UP", 3), ("UP+B", 4), ("none", 30))),
                          ("down+b", (("DOWN", 10), ("DOWN+B", 4), ("none", 30))),
                          ("b-only", (("B", 4), ("none", 30)))):
            B.put_at(t, *MOUTH)
            t.write(SOMA_MP, 16, 400)
            t.keys("RIGHT")
            t.run(2)
            t.keys("none")
            t.run(20)
            st0 = state()
            t.keys("DOWN")
            t.run(3)
            t.keys("DOWN+A")
            t.run(3)
            t.keys("none")
            t.run(40)
            st1 = state()
            rows = []
            for k, n in seq:
                t.keys(k)
                for _ in range(n):
                    t.run(1)
                    rows.append(state())
                    if len(rows) == 14:
                        t.shot(os.path.join(out, "gap-%d-%s-14.png" % (soul, name)))
            t.keys("none")
            got = {"name": name, "before": st0, "in": st1, "thrown": rows[-1]["thrown"] - st1["thrown"],
                   "mp": (st1["mp"], min(r["mp"] for r in rows)), "moves": sorted({r["move"] for r in rows}),
                   "kinds": sorted({r["kind"] for r in rows}),
                   "slots": sorted({tuple(r["on"]) for r in rows})}
            log["tries"].append(got)
            print(name, "in:", st1["move"], st1["x"], st1["y"], "thrown", got["thrown"], "mp", got["mp"], "moves",
                  got["moves"], "kinds", got["kinds"], "slots", got["slots"], flush=True)
            t.shot(os.path.join(out, "gap-%d-%s.png" % (soul, name)))
            t.run(200)
    finally:
        t.close()
    with open(os.path.join(out, "gap-%d.json" % soul), "w") as f:
        json.dump(log, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
