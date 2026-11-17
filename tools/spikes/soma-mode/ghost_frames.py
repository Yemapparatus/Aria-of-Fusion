#!/usr/bin/env python3
"""soma-mode spike (research only): the Giant Ghost's picture as Aria draws it, for drawing it on the station
(docs/design/m8-soma-mode.md 35; made from ghost.py). The soma-combat lab's image: New as Soma, Giant Ghost given
and equipped, a hand-over to a castle room, R (on) for 120 frames, R (off), 30 frames. Per frame: the OAM entries that
are not his body (tile >= 0x300, palette row other than 0), their affine matrix when one is used, where in the ROM
the 16 tiles of the ghost's cell are (addresses only) and the entity's animation fields. Also every OAM entry's
offset from his position (the ghost's place). Screenshots at frames 4, 40, 124. FACE=right turns him right first. Writes
build/soma-combat/ghost-frames/ghost_frames.json.

    python3 tools/spikes/soma-mode/ghost_frames.py [ARRIVAL]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402
from ghost import string, BLUE_SOULS, A_BLUE, A_BLUE_INV  # noqa: E402,F401

CAM_X, CAM_Y = 0x020000AC, 0x020000B0     # not relied on: offsets are taken from his own OAM parts


def main():
    arrival = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8001
    lab = L.Lab("ghost-frames" + ("-right" if os.environ.get("FACE") == "right" else ""), None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0x11A + i) for i in range(25)]
    ghost = names.index("Giant Ghost")
    rom = open(L.C.rom("aria"), "rb").read()
    out = {"blue_byte": ghost, "frames": []}
    t = lab.t
    where = {}
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        t.write(A_BLUE_INV + ghost // 2, 8, t.read(A_BLUE_INV + ghost // 2, 8) | (1 << (4 * (ghost & 1))))
        t.write(A_BLUE, 8, ghost)
        t.write(L.A_MP, 16, 80)
        t.keys("LEFT")
        t.run(40)
        if os.environ.get("FACE") == "right":   # turn to face right without walking far (RIGHT crosses)
            t.keys("RIGHT")
            t.run(2)
        t.keys("none")
        t.run(30)
        before = {e[0] for e in lab.aria_row()["ents"]}
        t.keys("R")
        for f in range(150):
            if f in (3, 123):
                t.keys("none")
            if f == 120:
                t.keys("R")
            t.run(1)
            r = lab.aria_row()
            oam = oam_entries(t.mem(0x07000000, 1024))
            body = [o for o in oam if o["tile"] in (0x390, 0x398) and o["pal"] == 0]
            other = [o for o in oam if o["tile"] >= 0x300 and o not in body]
            row = {"f": f, "mp": r["mp"], "x": r["x"], "y": r["y"]}
            if body:
                row["body"] = (body[0]["x"], body[0]["y"], body[0]["hflip"])
            new = [e for e in r["ents"] if e[0] not in before]
            if new:
                b = t.mem(L.ENT + new[0][0] * 0x84, 0x84)
                row["ent"] = {"slot": new[0][0], "state": b[0x0A], "scale": int.from_bytes(b[0x28:0x2C], "little",
                                                                                          signed=True),
                              "anim_ptr": "%08X" % int.from_bytes(b[0x68:0x6C], "little"), "entry": b[0x6E],
                              "tick": b[0x6F], "flip": b[0x58]}
            ents = []
            for o in other:
                e = dict(o)
                if o["a0"] & 0x100:                       # affine: its matrix
                    m = (o["a1"] >> 9) & 31
                    raw = t.mem(0x07000000, 1024)
                    e["matrix"] = [int.from_bytes(raw[(m * 4 + j) * 8 + 6:(m * 4 + j) * 8 + 8], "little",
                                                  signed=True) for j in range(4)]
                    e["double"] = bool(o["a0"] & 0x200)
                if body:
                    e["dx"] = o["x"] - body[0]["x"]
                    e["dy"] = o["y"] - body[0]["y"]
                w = {0: [8, 16, 32, 64], 1: [16, 32, 32, 64], 2: [8, 8, 16, 32]}[o["shape"]][o["size"]]
                h = {0: [8, 16, 32, 64], 1: [8, 8, 16, 32], 2: [16, 32, 32, 64]}[o["shape"]][o["size"]]
                cells = b"".join(t.mem(0x06010000 + (o["tile"] + 32 * rr + cc) * 32, 32)
                                 for rr in range(h // 8) for cc in range(w // 8))
                key = hashlib.sha1(cells).hexdigest()[:12]
                if key not in where:
                    tl = []
                    for k in range(0, len(cells), 32):
                        d = cells[k:k + 32]
                        q = rom.find(d) if any(d) else -1
                        tl.append("0x%08X" % (0x08000000 + q) if q >= 0 else ("blank" if not any(d) else None))
                    where[key] = tl
                e["cells"] = key
                e["w"], e["h"] = w, h
                ents.append(e)
            row["oam"] = ents
            row["bld"] = [t.read(0x04000050, 16), t.read(0x04000052, 16)]
            out["frames"].append(row)
            if f in (4, 40, 124):
                t.shot(os.path.join(lab.out, "ghost-%03d.png" % f))
    finally:
        lab.close()
    out["cells"] = where
    lab.save("ghost_frames.json", out)
    for r in out["frames"]:
        print(r["f"], r["mp"], r.get("body"), r.get("ent", {}).get("state"), r.get("ent", {}).get("scale"),
              r.get("ent", {}).get("entry"), [(o["tile"], o["pal"], o["dx"] if "dx" in o else None,
                                             o.get("dy"), o["hflip"], o["w"], o["h"], o["cells"], o.get("matrix"))
                                            for o in r["oam"]], r["bld"])
    for k, v in where.items():
        print(k, v)


if __name__ == "__main__":
    main()
