#!/usr/bin/env python3
"""soma-combat stage 4 lab (docs/design/m4-soma-combat.md): Soma's swing, soul and MP measured in both worlds on one
image. The image is the hero checks' (front end with the hero question, both hero units, the test unit hero-probe for
hand-overs): New with SOMA puts him in the castle (Aria's own Soma: the reference), and a hand-over puts the same
Soma on the station (the Soma unit: the port).

    python3 tools/spikes/soma-combat/lab.py aria   [--base B] [--weapon N] [--tag T]   # per-frame log of Aria's swings
    python3 tools/spikes/soma-combat/lab.py fusion [--base B] [--weapon N] [--soul N] [--tag T] [--arrival 0x0001]
    python3 tools/spikes/soma-combat/lab.py hud    [--base B]                           # HUD screenshots on the station

Outputs under build/soma-combat/<tag>/ (git-ignored): frames.json, screenshots. One tracer session each (under 60 s).
Addresses are vanilla. Nothing here writes ROM bytes anywhere.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
import layout  # noqa: E402

OUT = os.path.join(TOOLS, "..", "build", "soma-combat")
GS_IN_GAME = 4
ENT = 0x020004E4                  # Aria's player entity (0x84 bytes)
ARIA_PLAYER = 0x0201325C          # Aria's player block (cvaos ewram.h), 0x190 bytes
A_WEAPON, A_RED, A_MP, A_HP = ARIA_PLAYER + 0x0C, ARIA_PLAYER + 0x0D, ARIA_PLAYER + 0x20, ARIA_PLAYER + 0x1E
A_WEAPON_INV, A_RED_INV = ARIA_PLAYER + 0x58, ARIA_PLAYER + 0xC0
ANIM_LIST = 0x08639660
HBUF = 0x0203E800
CMD_HERO_WRITE, CMD_HERO_EXIT = 9, 11
SOMA, NO_HERO = 1, 5
SOMA_S, SOMA_W, SOMA_A = 0x03006000, 0x03006040, 0x03006070
SAMUS = 0x03001244
G_EQUIPMENT = 0x03001310
PAYLOAD = 0x1A0


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def soma_record(block, engine=0xA0):
    p = bytearray(block[:0x190]) + bytes(0x10)
    c = crc16(p)
    return bytes([2, 1]) + PAYLOAD.to_bytes(2, "little") + c.to_bytes(2, "little") + bytes([engine]) + bytes(9) + bytes(p)


class Lab:
    def __init__(self, tag, base=None, defines=None, variant="soma-combat-lab"):
        self.out = os.path.join(OUT, tag)
        os.makedirs(self.out, exist_ok=True)
        C.set_out(OUT)
        self.img, self.info = C.build_variant(variant + C.base_suffix(base), units="all", front_end=True,
                                              hero_screen=True, hero_units=True, test_hooks="hero-probe",
                                              defines=defines, **C.base_opts(base))
        self.t = F.tracer(self.img, self.out)
        self.delta = layout.load().aria_delta
        self.ptrs = None

    def close(self):
        self.t.close()

    def new_soma(self):
        t = self.t
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        aid = F.catch_entry(t, 40)
        t.keys("none")
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        t.run(40)
        lst = t.mem(ANIM_LIST + self.delta, 4 * 128)
        self.ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        return aid, met

    def equip(self, weapon=None, red=None):
        t = self.t
        if weapon is not None:
            t.write(A_WEAPON_INV + weapon, 8, 1)
            t.write(A_WEAPON, 8, weapon)
        if red is not None:
            t.write(A_RED_INV + (red - 1 if red else 0), 8, 1)
            t.write(A_RED, 8, red)
        t.run(3)

    def aria_goto(self, arrival):
        """A hand-over (the probe) to another castle arrival; runs to play there."""
        t = self.t
        for i, a in enumerate((NO_HERO, arrival & 0xFF, arrival >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        aid = F.catch_entry(t, 60)
        t.run(5)
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        t.run(60)
        return aid, met

    def aria_row(self):
        t = self.t
        e = t.mem(ENT, 0x84)
        a = int.from_bytes(e[0x68:0x6C], "little")
        return {"x": int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0,
                "y": int.from_bytes(e[0x44:0x48], "little", signed=True) / 65536.0,
                "vx": int.from_bytes(e[0x48:0x4C], "little", signed=True) / 65536.0,
                "vy": int.from_bytes(e[0x4C:0x50], "little", signed=True) / 65536.0,
                "anim": self.ptrs.index(a) if a in self.ptrs else None, "e": e.hex(),
                "entry": e[0x6E], "tick": e[0x6F], "state": e[0x0A], "flip": e[0x58],
                "mp": t.read(A_MP, 16), "hp": t.read(A_HP, 16),
                "ents": [(i, "%08X" % int.from_bytes(b[0:4], "little"),
                          int.from_bytes(b[0x42:0x44], "little", signed=True),
                          int.from_bytes(b[0x46:0x48], "little", signed=True))
                         for i in range(1, 17)
                         for b in [t.mem(ENT + i * 0x84, 0x48)] if int.from_bytes(b[0:4], "little")]}

    def aria_seq(self, seq, shots=()):
        """seq: [(name, keys, frames)]; a row per frame."""
        t, rows = self.t, []
        for name, k, n in seq:
            t.keys(k)
            for f in range(n):
                t.run(1)
                r = self.aria_row()
                r.update(seq=name, f=f, keys=k or "")
                rows.append(r)
                if (name, f) in shots:
                    t.shot(os.path.join(self.out, "aria-%s-%02d.png" % (name, f)))
        t.keys("none")
        return rows

    def to_station(self, arrival=0x0001, edit=None):
        """Aria's own player block as his record (after `edit(block)`), then a hand-over to a Fusion arrival."""
        t = self.t
        block = bytearray(t.mem(ARIA_PLAYER, 0x190))
        if edit:
            edit(block)
        rec = soma_record(bytes(block))
        for i in range(0, len(rec), 4):
            t.write(HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        ok, box = F.probe(t, CMD_HERO_WRITE, SOMA)
        for i, a in enumerate((NO_HERO, arrival & 0xFF, arrival >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        aid = F.catch_entry(t, 60)
        lit = None
        for f in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                lit = f
                break
        t.run(60)
        return {"record_written": ok and box[4] == 1, "entry": aid, "lit": lit, "on": t.read(SOMA_S, 8)}

    def fusion_row(self):
        t = self.t
        s = t.mem(SOMA_S, 0x80)
        d = t.mem(SAMUS, 0x30)
        return {"x": int.from_bytes(s[4:8], "little", signed=True) / 1024.0,
                "y": int.from_bytes(s[8:12], "little", signed=True) / 1024.0,
                "vx": int.from_bytes(s[0x0C:0x10], "little", signed=True) / 1024.0,
                "vy": int.from_bytes(s[0x10:0x14], "little", signed=True) / 1024.0,
                "grounded": s[2], "move": s[0x23], "attack": s[0x1A], "hp": s[0x30] | s[0x31] << 8,
                "mp": s[0x32] | s[0x33] << 8, "w": s[0x40:0x70].hex(), "anim": s[0x70], "entry": s[0x71],
                "frame": s[0x73], "a": s[0x70:0x80].hex(), "pose": d[1], "dir": d[0x12], "whl": d[8],
                "newproj": d[9], "samus_x": (d[0x16] | d[0x17] << 8) / 4.0, "eq": t.mem(G_EQUIPMENT, 16).hex()}

    def fusion_seq(self, seq, shots=()):
        t, rows = self.t, []
        for name, k, n in seq:
            t.keys(k)
            for f in range(n):
                t.run(1)
                r = self.fusion_row()
                r.update(seq=name, f=f, keys=k or "")
                rows.append(r)
                if (name, f) in shots:
                    t.shot(os.path.join(self.out, "fusion-%s-%02d.png" % (name, f)))
        t.keys("none")
        return rows

    def save(self, name, obj):
        with open(os.path.join(self.out, name), "w") as f:
            json.dump(obj, f, indent=0)


# The key scripts both worlds run (the same presses in each). Every block starts from rest. d is the walking direction,
# o the opposite one. Names ending in -b hold the frame of the B press (the press frame P is its f 0).
def swing_seq(d="LEFT", o="RIGHT"):
    s = [("rest", None, 30),
         ("soul", "UP+B", 2), ("soul-rest", None, 50),
         ("stand-b", "B", 2), ("stand-rest", None, 58),
         ("walk", d, 20), ("walk-b", d + "+B", 2), ("walk-hold", d, 40), ("walk-stop", None, 24)]
    for n in (26, 27, 28):          # the earliest second swing: B again n frames after the first press
        s += [("re%d-b" % n, "B", 2), ("re%d-gap" % n, None, n - 2), ("re%d-again" % n, "B", 2),
              ("re%d-rest" % n, None, 60)]
    s += [("turn-b", "B", 2), ("turn-hold", o, 34), ("turn-rest", None, 30),
          ("back", d, 30), ("back-rest", None, 20),
          ("jmp-b", "B", 2), ("jmp-gap", None, 6), ("jmp-a", "A", 4), ("jmp-rest", None, 60),
          ("air", "A", 10), ("air-b", "A+B", 2), ("air-hold", "A", 20), ("air-land", None, 60),
          ("airw", o + "+A", 10), ("airw-b", o + "+A+B", 2), ("airw-hold", o + "+A", 20), ("airw-land", o, 30),
          ("airw-rest", None, 30),
          ("late", "A", 30), ("late-b", "B", 2), ("late-land", None, 60),
          ("crouch", "DOWN", 24), ("crouch-b", "DOWN+B", 2), ("crouch-hold", "DOWN", 56), ("crouch-up", None, 30),
          ("crw-b", "DOWN+B", 2), ("crw-rel", None, 50)]
    return s


def summarise(rows, world):
    """Print the changes of animation and the x track around each press."""
    last = None
    for i, r in enumerate(rows):
        key = (r["seq"], r["anim"])
        if key != last:
            print("%-5s %-14s f%-3d anim %-4s x %8.2f y %8.2f vx %6.2f" % (world, r["seq"], r["f"], r["anim"], r["x"],
                                                                           r["y"], r["vx"]))
            last = key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("aria", "fusion", "both"))
    ap.add_argument("--base")
    ap.add_argument("--weapon", type=int)
    ap.add_argument("--soul", type=int)
    ap.add_argument("--tag")
    ap.add_argument("--dir", default="LEFT")
    ap.add_argument("--fdir", default="RIGHT")
    ap.add_argument("--arrival", type=lambda s: int(s, 0), default=0x0001)
    a = ap.parse_args()
    tag = a.tag or "%s-w%s%s" % (a.what, a.weapon, C.base_suffix(a.base))
    lab = Lab(tag, a.base, variant="lab-" + tag)
    res = {}
    try:
        res["new"] = lab.new_soma()
        res["aria_weapon0"] = lab.t.read(A_WEAPON, 8)
        res["aria_red0"] = lab.t.read(A_RED, 8)
        res["aria_block"] = lab.t.mem(ARIA_PLAYER, 0x40).hex()
        lab.equip(a.weapon, a.soul)
        seq = swing_seq(a.dir)
        shots = {("walk", 18), ("walk-hold", 2), ("walk-hold", 8), ("walk-hold", 16), ("walk-hold", 24),
                 ("walk-hold", 30), ("stand-rest", 8), ("airw-hold", 8), ("crouch-hold", 8), ("soul-rest", 10)}
        if a.what in ("aria", "both"):
            res["aria_room"] = lab.aria_goto(0x8001)
            lab.equip(a.weapon, a.soul)
            lab.t.shot(os.path.join(lab.out, "aria-arrived.png"))
            rows = lab.aria_seq(seq, shots)
            lab.save("aria-frames.json", rows)
            summarise(rows, "aria")
        if a.what in ("fusion", "both"):
            res["station"] = lab.to_station(a.arrival)
            lab.t.shot(os.path.join(lab.out, "fusion-arrived.png"))
            rows = lab.fusion_seq(swing_seq(a.fdir, a.dir), shots)
            lab.save("fusion-frames.json", rows)
            summarise(rows, "fus")
    finally:
        lab.close()
    lab.save("result.json", res)
    print(json.dumps({k: v for k, v in res.items() if k != "aria_block"}, default=str))


if __name__ == "__main__":
    main()
