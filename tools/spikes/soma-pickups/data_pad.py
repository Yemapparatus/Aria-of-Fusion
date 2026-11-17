#!/usr/bin/env python3
"""soma-pickups spike (research only; docs/design/m8-soma-pickups.md, P2): the hero in play taken to a station room
by a door load (gCurrentArea, gLastDoorUsed, gSubGameMode1 = 0, Fusion's own room load from that door), then left
standing or walked, frame by frame. Uses the soma-pickups check's image (run `python3 tools/test_emu.py soma-pickups`
first) or IMG.

    python3 tools/spikes/soma-pickups/data_pad.py [soma|samus] AREA DOOR [KEYS FRAMES]...

Per 10 frames: room, his (her) position, Samus's pose, the sprites' ids and poses, lane P's RAM, MARS's LastAbility,
MajorLocations, the hero record's first bytes; pictures to build/soma-pickups/pad/.
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks.soma_life import Play, F_X, F_Y  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402

PK = 0x03006400
REC = 0x0203E800
SPRITES = 0x03000140
SPR = 0x38


def sprites(t):
    m = bytes(t.mem(SPRITES, 24 * SPR))
    out = []
    for i in range(24):
        s = m[i * SPR:(i + 1) * SPR]
        if s[0] & 1:
            out.append("%d:%02x/%02x%s@%d,%d" % (i, s[0x1D], s[0x24], "s" if s[0x34] & 0x80 else "",
                                                 s[4] | s[5] << 8, s[2] | s[3] << 8))
    return " ".join(out)


def core(t, sid, pose, slot=20, src=1):
    """Sprite slot `slot` made a copy of slot `src` (a valid animation), then a Core-X of id `sid` in pose `pose`
    at his middle: exists, on screen, not drawn; hitbox +-32 subpixels; samusCollision SSC_CORE_X_ABILITY (0x0C)."""
    b = bytearray(t.mem(SPRITES + src * SPR, SPR))
    y, x = t.read(F_Y, 16) - 40, t.read(F_X, 16)
    b[0:2] = (0x0007).to_bytes(2, "little")
    b[2:4], b[4:6] = y.to_bytes(2, "little"), x.to_bytes(2, "little")
    for o, v in ((0x0A, -32), (0x0C, 32), (0x0E, -32), (0x10, 32)):
        b[o:o + 2] = (v & 0xFFFF).to_bytes(2, "little")
    b[0x1D], b[0x24], b[0x25], b[0x26] = sid, pose, 0x0C, 0
    b[0x27] = b[0x28] = b[0x29] = 0x20
    b[0x34] = 0
    for i in range(0, SPR, 4):
        t.write(SPRITES + slot * SPR + i, 32, int.from_bytes(b[i:i + 4], "little"))


def report(t, f, out, tag):
    print(f, "room", t.read(0x0300002C, 8), t.read(0x0300002D, 8), "sub", t.read(0x03000BE0, 16),
          "pos", t.read(F_X, 16), t.read(F_Y, 16), "spose", hex(t.read(0x03001244, 8)),
          "ability", t.read(0x0300001B, 8),
          "majors", hex(t.read(0x030006AC + 8, 32)), "pk", bytes(t.mem(PK, 12)).hex(), "eq", bytes(t.mem(0x03001310, 16)).hex(),
          "rec", bytes(t.mem(REC + 0x10 + 0xC0, 0x1C)).hex(), "spr", sprites(t))
    t.shot(os.path.join(out, "%s-%03d.png" % (tag, f)))


def main():
    who = sys.argv[1]
    area, door = int(sys.argv[2], 0), int(sys.argv[3], 0)
    plan = [(sys.argv[i], int(sys.argv[i + 1], 0)) for i in range(4, len(sys.argv) - 1, 2)]
    img = os.environ.get("IMG") or os.path.join(ROOT, "build", "test", "images", "soma-pickups", "combined.gba")
    out = os.path.join(ROOT, "build", "soma-pickups", "pad")
    os.makedirs(out, exist_ok=True)
    p = Play(img, out, "tmp-" + who)
    t = p.t
    try:
        if who == "soma":
            p.new()
            p.wait_aria()
            block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
            print("record", p.put_record(block, 100, 10) is not None)
            print("exit", p.exit_to(0x0001), p.fusion_lit())
        else:
            print("new", p.new(soma=False), p.fusion_lit())
        t.write(0x0300002C, 8, area)
        t.write(0x0300002E, 8, door)
        t.write(0x03000BE0, 16, 0)
        f = 0
        for _ in range(120):
            t.run(1)
            f += 1
            if t.read(0x03000BE0, 16) == 2 and f > 10:
                break
        report(t, f, out, who)
        for k, n in plan:
            if k.startswith("X="):                   # his position written: X=x, n = y (0 keeps it)
                for _ in range(3):
                    t.write(F_X, 16, int(k[2:]))
                    if n:
                        t.write(F_Y, 16, n)
                    t.run(1)
                    f += 1
                continue
            if k.startswith("CORE="):                # a Core-X written into sprite slot 20 at his middle: CORE=id, n = pose
                core(t, int(k[5:], 0), n)
                continue
            t.keys(k)
            for _ in range(n):
                t.run(1)
                f += 1
                if f % 10 == 0:
                    report(t, f, out, who)
            t.keys("none")
    finally:
        t.close()


if __name__ == "__main__":
    main()
