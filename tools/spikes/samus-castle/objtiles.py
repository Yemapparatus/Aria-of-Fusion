#!/usr/bin/env python3
"""samus-castle spike: which of Aria's 1024 OBJ tiles does Aria itself write, room by room?

The slot geometry had been read two different ways (m5 22.1's table of sixteen bases, and cvaos GetVRAMOffset
0x0803D8B4, which computes base = (flags & 4 ? 0x200 : 0) + size * slot with size 0x40 or 0x80), and the two
disagree. Rather than settle it from the code, this measures the thing that matters: it enters a list of rooms
with each hero, lets each settle, and reads the whole of OBJ VRAM (0x06010000, 16 KiB) in each. A block of tiles
whose contents are the same in every room is a block nothing room-dependent writes; a block that differs between
rooms is Aria's.

    python3 tools/spikes/samus-castle/objtiles.py [frames]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402
import layout  # noqa: E402
from emu_checks import _common as C  # noqa: E402

OBJ = 0x06010000
ROOM_LIST = 0x0850E9AC
A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
A_ROOM = 0x02000088
FLAGS = 0x02012FEC
TAB = 0x02012FF0
REC = 0x0200FEC4
# flat room indices: the Clock Tower's Death room, the breakable floors, the great gear, an ordinary room,
# the merman room with the canisters and torches, and the Top Floor's bottom room
ROOMS = [157, 164, 160, 251, 5, 16]
OUT = os.path.join(L.OUT, "objtiles")


def goto_flat(s, samus, room, x=160, y=128):
    t = s.t
    hdr = t.read(layout.load().to_combined("aria", ROOM_LIST) + room * 4)
    t.write(A_ROOM, 32, 0)
    t.write(A_ROOM_REQ[0], 32, hdr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, (x & 0xFFFF) | ((y & 0xFFFF) << 16))
    t.write(0x02000065, 8, 0)
    t.write(0x02000064, 8, 8)
    if not t.until(600, A_ROOM, 32, "==", hdr)[0]:
        return False
    return L.wait_play(t, samus)


def blocks(vram, size):
    """A hash per block of `size` tiles."""
    return [hashlib.sha1(vram[i * size * 32:(i + 1) * size * 32]).hexdigest()[:8]
            for i in range(1024 // size)]


def one(hero, frames, rooms, defines=None, tag=None):
    samus = hero == "samus"
    tag = tag or hero
    img, _ = L.build("objtiles-" + tag, hero, defines=defines)
    s = L.Sess(img, OUT, tag)
    res = {"rooms": {}}
    try:
        if not L.wait_play(s.t, samus):
            return {"error": "never reached play"}
        for room in rooms:
            if not goto_flat(s, samus, room):
                res["rooms"][room] = {"error": "never reached it"}
                continue
            s.t.run(frames)
            vram = s.t.mem(OBJ, 0x4000)
            res["rooms"][room] = {
                "slots64": blocks(vram, 64),
                "strips16": blocks(vram, 16),
                "flags": "0x%04X" % s.t.read(FLAGS, 16),
                "table": s.t.mem(TAB, 17 * 8).hex(),
                "records": s.t.mem(REC, 17 * 20).hex(),
                "oam tiles": sorted({e["tile"] for e in L.oam(s.t)}),
            }
            s.shot("r%d" % room)
    finally:
        s.close()
    return res


def main():
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 90
    rooms = [int(a) for a in sys.argv[2:]] or ROOMS
    os.makedirs(OUT, exist_ok=True)
    out = {}
    if os.environ.get("OLD_WINDOW"):
        out["samus-old"] = one("samus", frames, rooms, {"SM_MUT_PROJ_TILES_IN_POOL": 1}, "samus-old")
    else:
        for hero in ("soma", "samus"):
            out[hero] = one(hero, frames, rooms)
    L.dump(os.path.join(OUT, "objtiles.json"), out)
    for hero, r in out.items():
        print("==", hero)
        if "error" in r:
            print("  ", r["error"]); continue
        got = {k: v for k, v in r["rooms"].items() if "error" not in v}
        print("   rooms read:", list(got), "  flags:", {k: v["flags"] for k, v in got.items()})
        if not got:
            continue
        for size, key in ((64, "slots64"), (16, "strips16")):
            same = []
            for i in range(1024 // size):
                vals = {v[key][i] for v in got.values()}
                if len(vals) == 1:
                    same.append(i)
            print("   blocks of %d tiles identical in every room (%d of %d):" % (size, len(same), 1024 // size))
            print("     ", " ".join("%d[0x%03X-0x%03X]" % (i, i * size, i * size + size - 1) for i in same))
    print("json:", os.path.join(OUT, "objtiles.json"))


if __name__ == "__main__":
    main()
