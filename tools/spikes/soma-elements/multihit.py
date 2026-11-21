#!/usr/bin/env python3
"""soma-elements spike (research only; the lead, 2026-11-21: "Multi hits don't work with weapons (tested with Cutall),
do a multihit audit"; docs/design/m11-soma-elements.md 16): how many times one swing of each weapon hits one enemy in
Aria, and how far apart.

The soma-combat lab's image (hero units, hero-probe): New as Soma, a room request to 00-03 (zombies, as rehit.py), the
nearest zombie faced. For each weapon given (Aria's weapon numbers): the weapon equipped (Aria's player block +0x0C),
the zombie held with its hurt box's middle D px in front of him (its place written each frame) with its HP held at 999, B pressed for 3
frames, FRAMES frames run. Per frame: the zombie's HP before the hold (a hit is a frame where it fell), its hit list
(+0x74..+0x76 kinds, +0x78..+0x7A waits), his attack flag. Also the weapon record's bytes +0x12..+0x17 (read from the
ROM: +0x17 is the candidate re-hit wait).

WEAPONS=a-b or a,b,c (default all 59); D=px in front of him for the zombie's hurt box's middle (default 18); FRAMES (default 70)
Writes build/soma-combat/multihit-<tag>/multihit.json (frame numbers and counts only; no ROM bytes) and prints a table.

    WEAPONS=40-49 python3 tools/spikes/soma-elements/multihit.py
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
sys.path.insert(0, os.path.join(HERE, "..", "soma-mode"))
import lab as L  # noqa: E402
from soul_door import ents, P0, SLOT, A_MODE  # noqa: E402

sys.path.insert(0, L.TOOLS)
import verify_roms  # noqa: E402
import soma_pickups as SP  # noqa: E402

WEAPONS = 0x08505D3C


def weapon_list():
    s = os.environ.get("WEAPONS", "0-58")
    out = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def run(lab, ws):
    t = lab.t
    from emu_checks.crossing_progress import aria_room_request
    rom = verify_roms.verified_rom("aria")
    aria_room_request(t, 0, 3, int(os.environ.get("RX", "300")), 159)
    t.run(30)
    for _ in range(300):
        t.run(2)
        if t.read(A_MODE, 8) == 1:
            break
    t.run(40)
    me = lab.aria_row()
    left = (bytes.fromhex(me["e"])[0x58] & 0x40) != 0
    cands = [e for e in ents(t, {}) if e["hp"] > 0 and e["kind"] not in (3, 5, 6, 9) and e["cflags"] & 1
             and abs(e["y"] - me["y"]) < 64 and 0 <= e["x"] < 240]
    cands.sort(key=lambda e: abs(e["x"] - me["x"]))
    res = {"me": [me["x"], me["y"]], "left": left, "cands": cands[:3], "weapons": {}}
    if not cands:
        return res
    tg = cands[0]["slot"]
    res["target"] = tg
    if (cands[0]["x"] < me["x"]) != left:
        t.keys("RIGHT" if left else "LEFT")
        t.run(1)
        t.keys("none")
        t.run(8)
        left = not left
    others = [e["slot"] for e in ents(t, {}) if e["hp"] > 0 and e["kind"] not in (3, 5, 6, 9) and e["cflags"] & 1
              and e["slot"] != tg]
    res["others"] = others

    def push_others():
        """every other enemy of the room held far off (so none reaches him and puts him in his hurt state, 12)"""
        for o in others:
            if t.read(P0 + o * SLOT, 32):
                t.write(P0 + o * SLOT + 0x40, 32, ((me0x + 400) * 65536) & 0xFFFFFFFF)
    me0x = int(lab.aria_row()["x"])
    d = int(os.environ.get("D", "18"))
    frames = int(os.environ.get("FRAMES", "70"))
    for w in ws:
        rec = WEAPONS - 0x08000000 + 28 * w
        info = {"name": SP.string(rom, 123 + w), "cls": rom[rec + 8], "atk": rom[rec + 10],
                "b12_17": list(rom[rec + 0x12:rec + 0x18])}
        me = lab.aria_row()
        zy = int(me["y"] * 65536)
        far = int((me["x"] + (-120 if left else 120)) * 65536)

        def away(n):
            for _ in range(n):
                t.write(P0 + tg * SLOT + 0x40, 32, far & 0xFFFFFFFF)
                t.write(P0 + tg * SLOT + 0x44, 32, zy & 0xFFFFFFFF)
                t.write(P0 + tg * SLOT + 0x34, 16, 999)
                t.write(L.A_HP, 16, 300)
                push_others()
                t.run(1)
        t.write(L.A_WEAPON_INV + w, 8, 1)
        t.write(L.A_WEAPON, 8, w)
        away(30)
        z0 = bytes(t.mem(P0 + tg * SLOT, SLOT))
        zb = list(struct.unpack_from("<bbbb", bytes(t.mem(0x03001A58 + 8 * z0[0x73], 8)), 4))
        # the zombie's hurt box's middle d px in front of him (its box is not centred on its origin)
        mid = zb[0] + zb[2] / 2.0
        zx = int((me["x"] + (-d if left else d) - mid) * 65536)
        info["zbox"] = zb
        rows, hits = [], []
        t.keys("B")
        for f in range(frames):
            if f == 3:
                t.keys("none")
            t.write(P0 + tg * SLOT + 0x40, 32, zx & 0xFFFFFFFF)
            t.write(P0 + tg * SLOT + 0x44, 32, zy & 0xFFFFFFFF)
            t.write(P0 + tg * SLOT + 0x34, 16, 999)
            t.write(L.A_HP, 16, 300)
            push_others()
            t.run(1)
            z = bytes(t.mem(P0 + tg * SLOT, SLOT))
            hp = int.from_bytes(z[0x34:0x36], "little", signed=True)
            pl = bytes(t.mem(L.ENT, 0x84))
            if os.environ.get("BOXES"):
                m = bytes(t.mem(P0, 16 * SLOT))
                bx = bytes(t.mem(0x03001A58, 2048))
                es = []
                for i in range(16):
                    b = m[i * SLOT:(i + 1) * SLOT]
                    if not int.from_bytes(b[0:4], "little"):
                        continue
                    hb = b[0x73]
                    es.append((i, b[0x70], int.from_bytes(b[0x42:0x44], "little", signed=True),
                               int.from_bytes(b[0x46:0x48], "little", signed=True), b[0x58] & 0x40,
                               list(struct.unpack_from("<bbbbbbbb", bx, 8 * hb)) if 8 * hb + 8 <= len(bx) else None))
                zb = z[0x73]
                print(f, pl[0x0A], es, "zombie", int.from_bytes(z[0x42:0x44], "little", signed=True),
                      int.from_bytes(z[0x46:0x48], "little", signed=True), z[0x58] & 0x40, zb,
                      list(struct.unpack_from("<bbbbbbbb", bx, 8 * zb)) if 8 * zb + 8 <= len(bx) else None, flush=True)
            row = {"f": f, "hp": hp, "list": list(z[0x74:0x77]), "timers": list(z[0x78:0x7B]),
                   "attack": bool(int.from_bytes(pl[0x10:0x14], "little") & 0x20), "state": pl[0x0A],
                   "x": int.from_bytes(pl[0x40:0x44], "little", signed=True) / 65536.0}
            rows.append(row)
            if hp < 999:
                hits.append({"f": f, "took": 999 - hp, "list": row["list"], "timers": row["timers"]})
        t.keys("none")
        away(40)
        info["hits"] = hits
        info["n"] = len(hits)
        info["gaps"] = [b["f"] - a["f"] for a, b in zip(hits, hits[1:])]
        info["busy"] = sum(1 for r in rows if r["attack"])
        info["states"] = sorted({r["state"] for r in rows})
        info["rows"] = rows
        res["weapons"][w] = info
        print("%2d %-16s cls %d +12..17 %s hits %d at %s gaps %s busy %d lists %s" % (
            w, info["name"], info["cls"], info["b12_17"], info["n"], [h["f"] for h in hits], info["gaps"],
            info["busy"], [(h["f"], h["list"], h["timers"]) for h in hits[:4]]), "states", info["states"], flush=True)
    return res


def main():
    ws = weapon_list()
    tag = os.environ.get("TAG", "%d-%d" % (ws[0], ws[-1]))
    lab = L.Lab("multihit-" + tag, None, variant="lab-spear")
    try:
        lab.new_soma()
        out = run(lab, ws)
    finally:
        lab.close()
    for w in out.get("weapons", {}).values():
        w.pop("rows", None) if not os.environ.get("ROWS") else None
    lab.save("multihit.json", out)


if __name__ == "__main__":
    main()
