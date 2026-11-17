#!/usr/bin/env python3
"""soma-mode spike (research only): a held blue soul (Black Panther, Flying Armor) as Aria runs it, for the station
(docs/design/m8-soma-mode.md 30, 31; made from bat.py). SOUL="Black Panther" (default), "Flying Armor" or any blue
soul's name; TAG names the output folder. The soma-combat lab's image: New as Soma, the soul given and equipped in
his player block, a hand-over to a castle room, a step LEFT (STEP=keys), then a key script; per frame his position, velocity, state bytes, animation, MP, the player
entity's update pointer and the soul's entities. The soul's 12-byte record in Aria's blue soul table (0x080E192C)
printed as numbers. Writes build/soma-combat/<tag>/hold.json.

    python3 tools/spikes/soma-mode/hold_soul.py [ARRIVAL] [SCRIPT]

SCRIPT is "name:KEYS:frames,..." (default below); KEYS "none" for no key, "+" joins keys (the tracer's own form: a
space would pass the first key only). SOUL_MP=N sets his maximum MP and MP to N first (a longer run). The room's
collision is printed as Aria's 8 x 8 cells around the camera (coll_grid), so a stop can be measured against a face.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

STRINGS, BLUE_SOULS = 0x08506B38, 0x080E192C
A_BLUE, A_BLUE_INV = L.ARIA_PLAYER + 0x0E, L.ARIA_PLAYER + 0xF8
DEFAULT = ("walk:LEFT:20,run:LEFT+R:60,stop:R:20,rel:none:20,turn:RIGHT+R:30,jump:RIGHT+R+A:20,"
           "land:RIGHT+R:30,off:none:30")


def string(img, delta, sid):
    q = int.from_bytes(img[STRINGS + delta - 0x08000000 + 4 * sid:][:4], "little") - 0x08000000
    q += 2 if img[q] == 1 else 0
    out = ""
    while 0x20 <= img[q] < 0x7F and len(out) < 40:
        out += chr(img[q])
        q += 1
    return out


def coll_grid(t, x0, y0, x1, y1):
    """Aria's 8 x 8 px collision bytes of the room (sub_08001A00's lookup, cvaos src/code_08001194.c, read):
    bgInfo[1].pBgMetadata at gEwramData + 0xA078 + 0x1C (gEwramData = 0x02000000, as the lab's addresses)."""
    md = t.read(0x0200A094, 32)
    m = t.mem(md, 16)
    w, flags = m[0], m[2] | m[3] << 8
    coll = int.from_bytes(m[8:12], "little")
    tmap = int.from_bytes(m[12:16], "little")
    if flags & 2:
        coll = 0x0200E0D0
    rows = []
    for py in range(y0, y1, 8):
        row = ""
        for px in range(x0, x1, 8):
            cx, cy = px >> 3, py >> 3
            v = t.read(tmap + 2 * ((cx >> 2) + ((cy >> 2) << 3) * w), 16)
            if v & 0x3FFF == 0:
                row += "."
                continue
            sx, sy = cx & 3, cy & 3
            if v & 0x4000:
                sx = 3 - sx
            if v & 0x8000:
                sy = 3 - sy
            b = t.read(coll + ((v & 0x3FFF) - 1) * 16 + sx + sy * 4, 8)
            row += "." if b == 0 else ("#" if b & 0xC0 == 0 else "%x" % (b >> 4))
        rows.append("%4d %s" % (py, row))
    return rows


def main():
    arrival = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8001
    script = sys.argv[2] if len(sys.argv) > 2 else DEFAULT
    steps = [(a, b, int(c))
             for a, b, c in (s.split(":") for s in script.split(","))]
    soul = os.environ.get("SOUL", "Black Panther")
    tag = os.environ.get("TAG", soul.lower().replace(" ", "-"))
    lab = L.Lab(tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0x11A + i) for i in range(25)]
    soul_b = names.index(soul)
    rec = img[BLUE_SOULS + lab.delta - 0x08000000 + 12 * soul_b:][:12]
    out = {"names": names, "blue_byte": soul_b, "record": list(rec), "track": []}
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        t.write(A_BLUE_INV + soul_b // 2, 8, t.read(A_BLUE_INV + soul_b // 2, 8) | (1 << (4 * (soul_b & 1))))
        t.write(A_BLUE, 8, soul_b)
        mp = int(os.environ.get("SOUL_MP", "80"))
        if mp > 80:
            t.write(L.A_MP + 4, 16, mp)
        t.write(L.A_MP, 16, mp)
        t.keys(os.environ.get("STEP", "LEFT"))  # away from the boundary end the arrival stands at
        t.run(40)
        t.keys("none")
        t.run(30)
        cam = (t.read(0x0200A098, 32) >> 16, t.read(0x0200A09C, 32) >> 16)
        out["cam"] = cam
        out["grid"] = coll_grid(t, cam[0] & ~7, cam[1] & ~7, (cam[0] & ~7) + 256, (cam[1] & ~7) + 168)
        before = {e[0] for e in lab.aria_row()["ents"]}
        t.shot(os.path.join(lab.out, "before.png"))
        for name, k, n in steps:
            t.keys(k)
            for f in range(n):
                t.run(1)
                r = lab.aria_row()
                e = bytes.fromhex(r["e"])
                row = {"seq": name, "f": f, "x": r["x"], "y": r["y"], "vx": r["vx"], "vy": r["vy"], "mp": r["mp"],
                       "anim": r["anim"], "state": r["state"], "b": e[0x0B], "upd": e[0:4][::-1].hex(),
                       "cam": [t.read(0x0200A098, 32) >> 16, t.read(0x0200A09C, 32) >> 16],
                       "f10": int.from_bytes(e[0x10:0x14], "little"),
                       "f13260": t.read(0x0201325C + 4, 32),
                       "box": e[0x50:0x58].hex(), "e": r["e"],
                       "ents": [x for x in r["ents"] if x[0] not in before]}
                out["track"].append(row)
                if f in (0, n // 2):
                    t.shot(os.path.join(lab.out, "s-%s-%02d.png" % (name, f)))
    finally:
        lab.close()
    lab.save("hold.json", out)
    print("camera", out["cam"])
    print("\n".join(out["grid"]))
    print(soul + ": blue byte %d, record %r" % (soul_b, out["record"]))
    for r in out["track"]:
        print(r["seq"], r["f"], "(%.2f, %.2f) v(%.3f, %.3f) mp %d st %d/%d an %s upd %s cam %r" % (
            r["x"], r["y"], r["vx"], r["vy"], r["mp"], r["state"], r["b"], r["anim"], r["upd"], r["cam"]),
            [(x[0], x[1][-5:], x[2], x[3]) for x in r["ents"]])


if __name__ == "__main__":
    main()
