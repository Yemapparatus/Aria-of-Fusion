#!/usr/bin/env python3
"""soma-mode spike (research only): Aria's damage number over an enemy Soma hits, for the station
(docs/design/m8-soma-mode.md 44). The soma-combat lab's image: New as Soma, a hand-over to 00-04's left edge (arrival
0x8017), LEFT into 00-03 (zombies), then LEFT+B taps until an entity with the number's update routine (cvaos
sub_08042DE8) exists; from then per frame for 45 frames: the entity (+0x0A kind, +0x0D counter, +0x40 x, +0x44 y,
+0x58 flags, digits +0x18..+0x22), the camera, every visible OAM entry, and, once, the OBJ palette and the tiles the
entries near the number use. Writes build/soma-combat/dmgnum/dmgnum.json and screenshots.

    python3 tools/spikes/soma-mode/dmgnum.py"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

P0, SLOT = 0x020004E4, 0x84


def fn_addr():
    out = subprocess.check_output([sys.executable, os.path.join(L.TOOLS, "layout.py"), "aria", "0x08042DE8"],
                                  text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16) | 1


def oam(t):
    m = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(m[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x0300) == 0x0200:
            continue
        out.append((i, a0, a1, a2))
    return out


def main():
    fn = fn_addr()
    lab = L.Lab("dmgnum", None, variant="lab-spear")
    t = lab.t
    res = {"fn": hex(fn), "rows": []}
    try:
        lab.new_soma()
        sys.path.insert(0, L.TOOLS)
        from emu_checks.crossing_progress import aria_room_request
        t.run(60)
        aria_room_request(t, 0, 3, 300, 159)
        t.run(30)
        for _ in range(300):
            t.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        t.run(40)
        t.shot(os.path.join(lab.out, "walked.png"))
        res["walked"] = lab.aria_row()["x"]
        found = None
        for i in range(600):
            t.keys("RIGHT+B" if i % 30 < 2 else ("none" if i % 60 < 30 else "RIGHT"))
            t.run(1)
            for e in range(0x49, 0xD0):
                if t.read(P0 + e * SLOT, 32) == fn:
                    found = e
                    break
            if found:
                break
        res["slot"] = found
        t.keys("none")
        if found:
            for f in range(45):
                b = bytes(t.mem(P0 + found * SLOT, SLOT))
                res["rows"].append({"f": f, "upd": b[0:4][::-1].hex(), "kind": b[0x0A], "n": b[0x0D],
                                    "x": int.from_bytes(b[0x40:0x44], "little", signed=True) / 65536.0,
                                    "y": int.from_bytes(b[0x44:0x48], "little", signed=True) / 65536.0,
                                    "f58": b[0x58], "f59": b[0x59], "digits": list(b[0x18:0x23]), "e": b.hex(),
                                    "cam": [t.read(0x0200A098, 32) / 65536.0, t.read(0x0200A09C, 32) / 65536.0],
                                    "oam": oam(t)})
                if f in (1, 10, 24):
                    t.shot(os.path.join(lab.out, "num-%02d.png" % f))
                    res["pal%d" % f] = bytes(t.mem(0x05000200, 512)).hex()
                    res["vram%d" % f] = bytes(t.mem(0x06010000, 0x8000)).hex()
                t.run(1)
    finally:
        lab.close()
    lab.save("dmgnum.json", res)
    print("fn", res["fn"], "slot", res.get("slot"), "walked to", res.get("walked"))
    for r in res["rows"]:
        print(r["f"], r["upd"], "kind", r["kind"], "n", r["n"], "pos (%.2f, %.2f)" % (r["x"], r["y"]), "cam", r["cam"],
              "f58 %02x f59 %02x" % (r["f58"], r["f59"]), r["digits"], len(r["oam"]))


if __name__ == "__main__":
    main()
