#!/usr/bin/env python3
"""soma-souls spike (research only): the Giant Bat's easter eggs as Aria runs them (docs/design/m8-soma-souls.md 52;
the lead, 2026-11-21, "final playtest notes"). The soma-combat lab's image: New as Soma, the Giant Bat (blue byte 2),
a red soul and optionally a yellow one given and equipped in his player block, a hand-over to a castle room, a step
LEFT, R (the bat), then a key script; per frame his place, velocity, state bytes (+0x0A, +0x0B), animation, flip byte
and MP, every entity that was not there before R (slot, update pointer, place relative to him, velocity, state, its
hit box from Aria's table at 0x03001A58 + 8 x its +0x73), the song header of Aria's music players 1-6 (as
tools/spikes/soma-mode/sound_probe.py reads them) mapped to song ids. Writes build/soma-combat/egg-<tag>/egg.json
(numbers and pointers only, no ROM bytes).

    python3 tools/spikes/soma-souls/bat_egg.py RED [--yellow NAME] [--script "KEYS:frames,..."] [--mp 200] [--tag T]

RED and --yellow are soul names as Aria's strings give them ("Bat", "Blue Crow", "Red Crow" ...). KEYS "none" or keys
joined with "+". The script starts on the frame after R's 3 frames.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

STRINGS = 0x08506B38
HITBOXES = 0x03001A58
A_BLUE, A_BLUE_INV = L.ARIA_PLAYER + 0x0E, L.ARIA_PLAYER + 0xF8
A_YELLOW, A_YELLOW_INV, A_RED_NIB = L.ARIA_PLAYER + 0x0F, L.ARIA_PLAYER + 0x112, L.ARIA_PLAYER + 0xC0
INFO = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]
SONGS = 0x0827CD38
GIANT_BAT = 2


def string(img, delta, sid):
    q = int.from_bytes(img[STRINGS + delta - 0x08000000 + 4 * sid:][:4], "little") - 0x08000000
    q += 2 if img[q] == 1 else 0
    out = ""
    while 0x20 <= img[q] < 0x7F and len(out) < 40:
        out += chr(img[q])
        q += 1
    return out


def nib(t, base, i):
    t.write(base + i // 2, 8, t.read(base + i // 2, 8) | (1 << (4 * (i & 1))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("red")
    ap.add_argument("--yellow", default="")
    ap.add_argument("--script", default="none:20,B:3,none:40")
    ap.add_argument("--mp", type=int, default=200)
    ap.add_argument("--tag", default="")
    ap.add_argument("--arrival", type=lambda s: int(s, 0), default=0x8001)
    ap.add_argument("--rdelay", type=int, default=3, help="frames R is held (0: no bat, for the ordinary throw)")
    a = ap.parse_args()
    tag = "egg-" + (a.tag or (a.red + ("-" + a.yellow if a.yellow else ""))).lower().replace(" ", "-")
    lab = L.Lab(tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    reds = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    yellows = [string(img, lab.delta, 0x133 + i) for i in range(40)]
    red = reds.index(a.red)
    yel = yellows.index(a.yellow) if a.yellow else None
    tab = SONGS + lab.delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    out = {"red": a.red, "red_byte": red + 1, "yellow": a.yellow, "yellow_byte": (yel + 1) if yel is not None else 0,
           "script": a.script, "track": []}
    steps = [(k, int(n)) for k, n in (s.split(":") for s in a.script.split(","))]
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(a.arrival)
        nib(t, A_RED_NIB, red)
        t.write(L.A_RED, 8, red + 1)
        nib(t, A_BLUE_INV, GIANT_BAT)
        t.write(A_BLUE, 8, GIANT_BAT)
        if yel is not None:
            nib(t, A_YELLOW_INV, yel)
            t.write(A_YELLOW, 8, yel + 1)
        if a.mp > t.read(L.ARIA_PLAYER + 0x24, 16):
            t.write(L.ARIA_PLAYER + 0x24, 16, a.mp)
        t.write(L.A_MP, 16, a.mp)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        out["check"] = {"red": t.read(L.A_RED, 8), "blue": t.read(A_BLUE, 8), "yellow": t.read(A_YELLOW, 8),
                        "w13268": "%08X" % t.read(L.ARIA_PLAYER + 0x0C, 32)}
        before = {e[0] for e in lab.aria_row()["ents"]}
        f0 = 0
        for k, n in ([("R", a.rdelay)] if a.rdelay else []) + steps:
            t.keys(k)
            for i in range(n):
                t.run(1)
                r = lab.aria_row()
                e = bytes.fromhex(r["e"])
                row = {"f": f0 + i, "k": k, "x": r["x"], "y": r["y"], "vx": r["vx"], "vy": r["vy"], "mp": r["mp"],
                       "anim": r["anim"], "st": r["state"], "b": e[0x0B], "flip": r["flip"],
                       "songs": [ids.get(t.read(INFO[p], 32), None) for p in range(1, 7)],
                       "busy": [t.read(INFO[p] + 4, 32) for p in range(1, 7)], "ents": []}
                for en in r["ents"]:
                    if en[0] in before:
                        continue
                    b = t.mem(L.ENT + en[0] * 0x84, 0x84)
                    rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0  # noqa: E731
                    hb = t.mem(HITBOXES + 8 * b[0x73], 8) if b[0x73] != 0xFF else b""
                    row["ents"].append({"slot": en[0], "upd": en[1], "dx": round(rd(0x40) - r["x"], 4),
                                        "dy": round(rd(0x44) - r["y"], 4), "vx": rd(0x48), "vy": rd(0x4C),
                                        "st": b[0x0A], "b": b[0x0B], "d": b[0x0D], "flip": b[0x58],
                                        "ang": b[0x2C] | b[0x2D] << 8,
                                        "box": [int.from_bytes(hb[j:j + 1], "little", signed=(j < 2))
                                                for j in range(4)] if hb else None})
                out["track"].append(row)
            f0 += n
        t.keys("none")
    finally:
        lab.close()
    lab.save("egg.json", out)
    print("%s (red byte %d) + Giant Bat + %s (yellow byte %s); equipped %r" % (
        a.red, red + 1, a.yellow or "-", out["yellow_byte"], out["check"]))
    prev_songs = None
    for r in out["track"]:
        sg = "" if r["songs"] == prev_songs else " songs %r" % r["songs"]
        prev_songs = r["songs"]
        print("%3d %-8s (%.3f, %.3f) v(%.3f, %.3f) mp %3d st %d/%d an %s fl %02x%s" % (
            r["f"], r["k"], r["x"], r["y"], r["vx"], r["vy"], r["mp"], r["st"], r["b"], r["anim"], r["flip"], sg),
            [(x["slot"], x["upd"][-5:], "d(%.3f %.3f) v(%.3f %.3f) st %d d %d fl %02x box %s" % (
                x["dx"], x["dy"], x["vx"], x["vy"], x["st"], x["d"], x["flip"], x["box"])) for x in r["ents"]])


if __name__ == "__main__":
    main()
