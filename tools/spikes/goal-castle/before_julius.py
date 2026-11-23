"""goal-castle spike (lane GA; the lead, 2026-11-22, question 9: the room before Julius is "entered via downward through a
vertical transition and has one vertical platform"). Every castle room with a door above its top edge (cell y -1: the
way back up into the room that led down into it), with its special objects (entity type 2, by subtype: 0x06 the
barrier, 0x29 the lift) and its doors. Reads the user's vanilla Aria ROM; prints room numbers, cells and object ids
only. Usage: python3 tools/spikes/goal-castle/before_julius.py [SS-RR or SS- prefix ...]."""
import collections
import os
import struct
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import aria_doors  # noqa: E402

A = aria_doors.Aria()
rooms = A.rooms()
by_hdr = {h: k for k, h in rooms.items()}


def ents(hdr):
    out, p, n = [], A.w(hdr + 0x14), 0
    while p and struct.unpack_from("<h", A.b, p - 0x08000000)[0] != 0x7FFF and n < 300:
        o = p - 0x08000000
        out.append((A.b[o + 5], A.b[o + 6], struct.unpack_from("<h", A.b, o)[0], struct.unpack_from("<h", A.b, o + 2)[0]))
        p += 12
        n += 1
    return out


# Room size in screens from its doors: a door beyond an edge has cell = -1 or the size.
doors = {k: A.doors(h) for k, h in rooms.items()}
into = collections.defaultdict(list)          # dest -> [(from room, cell, dir)]
for k, ds in doors.items():
    for d in ds:
        dest = by_hdr.get(d["dest"])
        if dest is None:
            continue
        cx, cy = d["cell"]
        into[dest].append((k, (cx, cy)))

want = sys.argv[1:] or None
for k in sorted(rooms):
    # entered downward: the room has a door above its top edge (cy == -1), which is the way the room above led down
    top = [d for d in doors[k] if d["cell"][1] == -1]
    if not top:
        continue
    sp = [(s, x, y) for t, s, x, y in ents(rooms[k]) if t == 2]
    tag = "%02d-%02d" % k
    if want and tag not in want and not any(tag.startswith(w) for w in want):
        continue
    print(tag, "top doors to", sorted("%02d-%02d" % by_hdr.get(d["dest"], (-1, -1)) for d in top),
          "| specials", " ".join("%02X@%d,%d" % s for s in sp),
          "| doors", " ".join("%s>%02d-%02d" % (d["cell"], *by_hdr.get(d["dest"], (-1, -1))) for d in doors[k]))
