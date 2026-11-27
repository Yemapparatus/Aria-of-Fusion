#!/usr/bin/env python3
"""Spike (lane X2, batch 15; the lead: Hammer in 05-07 with his endgame shop): does Hammer draw and talk in 05-07?
A scratch copy of the ship-garden image (never committed, nothing of it kept) whose 05-07 entity list pointer (room
header +0x14) points at a new list in unused image space: 05-07's own two records (the barrier, the lift), then a copy
of 00-00's Hammer record (special object 0x20, scene 26) placed at (X, Y) of 05-07, then the list's own end record.
New as HERO at the landing, Stay, walk to him, UP, then A a few times: the menu state (0x02000064; 9 = the shop),
the slot table, the entities' OBJ use, screenshots. Numbers only.

    python3 tools/spikes/x2-neighbour-ends/hammer_probe.py [soma|samus] [X] [Y]   # -> build/x2-hammer/
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

ROOM_0507 = 0x08517790          # vanilla Aria: 05-07's room header
HAMMER_REC = 0x08510A20         # vanilla Aria: 00-00's record of special object 0x20, scene 26 (Hammer)
NEW_LIST = 0x09700000           # unused image space (samus_in_aria), scratch copy only
A_MENU = 0x02000064


def main(argv):
    hero = argv[0] if argv else "soma"
    x = int(argv[1]) if len(argv) > 1 else 80
    y = int(argv[2]) if len(argv) > 2 else 191
    out = os.path.join(projconfig.BUILD, "x2-hammer")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img, _ = G.image("")
    data = bytearray(open(img, "rb").read())
    L = layout.load()

    def at(vanilla):
        return int(layout.translate(L, "aria", vanilla) if hasattr(layout, "translate") else 0) - 0x08000000

    room = 0x08D17790 - 0x08000000                      # tools/layout.py aria 0x08517790
    rec = 0x08D10A20 - 0x08000000                       # tools/layout.py aria 0x08510A20
    lst = struct.unpack_from("<I", data, room + 0x14)[0] - 0x08000000
    recs = []
    p = lst
    while struct.unpack_from("<H", data, p)[0] != 0x7FFF:
        recs.append(bytes(data[p:p + 12]))
        p += 12
    end = bytes(data[p:p + 12])
    ham = bytearray(data[rec:rec + 12])
    struct.pack_into("<hh", ham, 0, x, y)
    new = b"".join(recs) + bytes(ham) + end
    data[NEW_LIST - 0x08000000:NEW_LIST - 0x08000000 + len(new)] = new
    struct.pack_into("<I", data, room + 0x14, NEW_LIST)
    # scene 26's create (vanilla 0x08065CD8) deletes itself unless event flags 0x20 and 0x2E are set: in this scratch
    # copy only, its two branches to the deletion (0x08065CE4, 0x08065CEE, both beq) become no-ops
    for va in (0x08065CE4, 0x08065CEE):
        off = va + 0x00800000 - 0x08000000
        ins = struct.unpack_from("<H", data, off)[0]
        if ins >> 8 != 0xD0:
            raise SystemExit("not a beq at 0x%08X: 0x%04X" % (va, ins))
        struct.pack_into("<H", data, off, 0x46C0)
    scratch = os.path.join(out, "hammer-scratch.gba")
    open(scratch, "wb").write(bytes(data))
    t = T.Tracer(scratch, os.path.join(out, "scratch"), timeout=120)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    p = AP.Play(t, [])
    log = []
    try:
        AP.wait_screen(p)
        AP.choose(p, "A", "A", "UP" if hero == "samus" else "DOWN")
        AP.launch(p, "aria", "New at the landing", [])
        for _ in range(400):
            t.run(1)
            if t.read(G.LANDING, 8) == 2:
                break
        p.run(14)
        p.press("A", 2, 40)
        t.shot(os.path.join(out, "hammer-%s-0-standing.png" % hero))
        tab = t.mem(0x02012FF0, 17 * 8)
        log.append(("standing", [i for i in range(17) if tab[8 * i] & 1], t.read(A_MENU, 8)))
        ents = t.mem(0x020004E4, 0xE0 * 0x84)
        o20 = []
        for i in range(0xE0):
            e = ents[i * 0x84:(i + 1) * 0x84]
            upd = struct.unpack_from("<I", bytes(e), 0)[0]
            if upd == 0x0885B511:                       # Object20Update (vanilla 0x0805B510) in the image
                o20.append({"slot": i, "state": e[0xA], "scene": struct.unpack_from("<h", bytes(e), 0x30)[0],
                            "x": struct.unpack_from("<h", bytes(e), 0x42)[0], "y": struct.unpack_from("<h", bytes(e), 0x46)[0],
                            "talk": struct.unpack_from("<I", bytes(e), 0x14)[0]})
        log.append(("object 0x20 entities", o20))
        p.keys("LEFT")
        for _ in range(200):
            p.run(1)
            if G.sx(t.read(G.PX, 16)) <= x + 14:
                break
        p.keys("none")
        p.run(10)
        t.shot(os.path.join(out, "hammer-%s-1-near.png" % hero))
        log.append(("near", G.sx(t.read(G.PX, 16)), t.read(A_MENU, 8)))
        oam = t.mem(0x07000000, 1024)
        his = []
        for i in range(128):
            a0, a1, a2 = (oam[8 * i + 2 * k] | oam[8 * i + 2 * k + 1] << 8 for k in range(3))
            ox, oy = a1 & 0x1FF, a0 & 0xFF
            if (a0 >> 8) & 3 != 2 and x - 40 <= ox <= x + 16 and 80 <= oy <= 140:
                his.append({"i": i, "x": ox, "y": oy, "tile": hex(a2 & 0x3FF), "pal": a2 >> 12, "prio": (a2 >> 10) & 3})
        log.append(("his OAM", his))
        tab = t.mem(0x02012FF0, 17 * 8)
        log.append(("slots", [i for i in range(17) if tab[8 * i] & 1]))
        p.press("UP", 2, 30)
        t.shot(os.path.join(out, "hammer-%s-2-up.png" % hero))
        log.append(("up", t.read(A_MENU, 8)))
        for i in range(8):
            p.press("A", 2, 40)
            log.append(("A%d" % i, t.read(A_MENU, 8)))
            if t.read(A_MENU, 8) == 9:
                p.run(60)
                t.shot(os.path.join(out, "hammer-%s-3-shop.png" % hero))
                log.append(("pool", t.read(0x02000430, 8)))
                break
        for i in range(10):                     # out of the shop: B until back in play
            if t.read(A_MENU, 8) == 1:
                break
            p.press("B", 2, 40)
        p.run(60)
        log.append(("after the shop", t.read(A_MENU, 8), G.ours_in_oam(t), t.read(0x0203F2A8 + 8, 16)))
        t.shot(os.path.join(out, "hammer-%s-4-end.png" % hero))
    finally:
        t.close()
    for r in log:
        print(r)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
