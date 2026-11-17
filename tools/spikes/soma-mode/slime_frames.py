#!/usr/bin/env python3
"""soma-mode spike (research only): the Slime's picture as Aria draws it frame by frame, for its animation on the
station (docs/design/m8-soma-mode.md 39; made from slime.py and mandragora_frames.py). The soma-combat lab's image:
New as Soma, the Slime equipped, a hand-over to a castle room, UP+B, 100 frames. Per frame the entity's position
(16.16, its slot found as the new one) and every OAM entry of palette row 2 with tile >= 0x300 (its offset from the
entity's screen place, the camera taken from his body's entry), a digest of its cells and once per digest where in
the ROM its tiles are (addresses only). Writes build/soma-combat/slime-frames/slime_frames.json.

    python3 tools/spikes/soma-mode/slime_frames.py [ARRIVAL]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402
from slime import string  # noqa: E402


def main():
    arrival = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8001
    lab = L.Lab("slime-frames", None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    slime = names.index("Slime")
    rom = open(L.C.rom("aria"), "rb").read()
    out, where = {"frames": []}, {}
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        lab.equip(red=slime + 1)
        t.write(L.A_MP, 16, 80)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        before = {e[0] for e in lab.aria_row()["ents"]}
        t.keys("UP+B")
        for f in range(100):
            if f == 3:
                t.keys("none")
            t.run(1)
            r = lab.aria_row()
            new = [e for e in r["ents"] if e[0] not in before]
            oam = oam_entries(t.mem(0x07000000, 1024))
            body = [o for o in oam if o["tile"] in (0x390, 0x398) and o["pal"] == 0]
            row = {"f": f, "him": (r["x"], r["y"])}
            if new and body:
                b = t.mem(L.ENT + new[0][0] * 0x84, 0x84)
                ex = int.from_bytes(b[0x40:0x44], "little", signed=True) / 65536.0
                ey = int.from_bytes(b[0x44:0x48], "little", signed=True) / 65536.0
                camx = r["x"] - 32 - body[0]["x"]
                row["ent"] = (round(ex, 2), round(ey, 2), b[0x58] >> 6 & 1, b[0x6E], b[0x6F])
                ents = []
                for o in oam:
                    if o in body or o["tile"] < 0x300 or o["pal"] != 2:
                        continue
                    d = t.mem(0x06010000 + o["tile"] * 32, 32)
                    key = hashlib.sha1(d).hexdigest()[:8]
                    if key not in where:
                        q = rom.find(d) if any(d) else -1
                        where[key] = "0x%08X" % (0x08000000 + q) if q >= 0 else None
                    sx = o["x"] - 512 if o["x"] >= 256 else o["x"]
                    ents.append({"tile": o["tile"], "cell": key, "dx": round(sx + camx - ex, 2),
                                 "y": o["y"], "hflip": o["hflip"], "shape": o["shape"], "size": o["size"]})
                row["oam"] = ents
            out["frames"].append(row)
    finally:
        lab.close()
    out["cells"] = where
    lab.save("slime_frames.json", out)
    for r in out["frames"]:
        print(r["f"], r.get("ent"), [(o["tile"], o["cell"], o["dx"], o["hflip"]) for o in r.get("oam", [])])
    print(where)


if __name__ == "__main__":
    main()
