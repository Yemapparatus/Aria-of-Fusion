#!/usr/bin/env python3
"""hero-sound spike: what Aria's sound driver holds, frame by frame, while Samus plays the castle.

    python3 tools/spikes/hero-sound/aria_probe.py LABEL [soma]

Builds the samus-in-aria check's image (Aria-only, front end, hero units) under build/hero-sound/LABEL/, chooses
SAMUS (or SOMA) at New and presses a fixed list of keys, logging every frame the song header and status of Aria's
eight music players (gMPlayTable 0x0827CCD8: info RAM read from the ROM) and the mixer's reverb byte. Output:
build/hero-sound/LABEL/probe.json and screenshots. Emulator only (tools/sram_trace.py), about 20 s."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import samus_in_aria as SI  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
import sram_trace as T  # noqa: E402

INFO = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]
SOUNDINFO = 0x030054F0
SND = 0x0203F700                         # src/samus/sound.c: +0x20 + 4p the Fusion header player p last got
WATCH = [(a, 32) for a in INFO] + [(a + 4, 32) for a in INFO] + [(SOUNDINFO + 5, 8)] \
    + [(SND + 0x20 + 4 * p, 32) for p in range(1, 8)]   # the tracer takes 24 at most

STEPS = [("none", 30), ("B", 4), ("none", 50), ("A", 20), ("none", 60), ("R", 4), ("R+B", 4), ("none", 60),
         ("DOWN", 4), ("none", 6), ("DOWN", 4), ("none", 30), ("B", 4), ("none", 110), ("UP", 4), ("none", 30),
         ("LEFT", 30), ("LEFT+A", 30), ("LEFT", 60), ("none", 30)]


def log(t, steps, rows, label):
    for k, n in steps:
        t.keys(k)
        got, _ = t.frames(n, WATCH)
        for r in got:
            rows.append({"f": r["frame"], "k": k, "s": label, "hdr": r["v"][0:8], "st": r["v"][8:16],
                         "rev": r["v"][16], "src": [0] + r["v"][17:24]})
    t.keys("none")


def starts(rows):
    """(frame, player, header) each time a player's header or its start (status going from idle to busy) changes."""
    out, prev = [], None
    for r in rows:
        for p in range(8):
            busy = bool(r["st"][p] & 0xFFFF) and not (r["st"][p] & 0x80000000)
            if prev is not None:
                pb = bool(prev["st"][p] & 0xFFFF) and not (prev["st"][p] & 0x80000000)
                src = r.get("src", [0] * 8)[p]
                if busy and (not pb or prev["hdr"][p] != r["hdr"][p] or prev.get("src", [0] * 8)[p] != src):
                    ours = SND + 0x40 <= r["hdr"][p] < SND + 0xC0
                    out.append([r["f"], r["k"], r["s"], p, "0x%08X" % r["hdr"][p],
                                "fusion 0x%08X" % src if ours else "aria"])
        prev = r
    return out


def main(argv):
    label = argv[0]
    hero = 1 if "soma" in argv[1:] else 0
    out = os.path.join(projconfig.BUILD, "hero-sound", label)
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img, info = SI._image(None, "samus-aria")
    upd = SI.unit_symbol(info, "samus", "sm_update")
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows, res = [], {"image": img, "hero": hero}
    try:
        t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
        t.cmd("reset")
        SI.choose(t, hero)
        if hero == 0:
            res["in_play"] = SI.wait_her(t, upd)
        else:
            res["in_play"] = AS.wait_control(t, 900)
        log(t, STEPS[:3], rows, "fresh")
        t.shot(os.path.join(out, "fresh-shot.png"))
        if hero == 0:
            t.write(SI.EQ + 4, 16, 10)
            t.write(SI.EQ + 6, 16, 10)
            t.write(SI.EQ + 8, 8, 5)
            t.write(SI.EQ + 9, 8, 5)
            t.write(SI.EQ + 0x0A, 8, 0)
            t.write(SI.EQ + 0x0B, 8, 63)
            t.write(SI.EQ + 0x0C, 8, 127)
        log(t, STEPS[3:], rows, "kit")
        t.shot(os.path.join(out, "kit-end.png"))
        if hero == 0:
            hp = t.read(SI.HP, 16)
            t.write(SI.HP, 16, hp - 40)
            log(t, [("none", 60)], rows, "hit")
            res["energy_after_hit"] = t.read(SI.EQ, 16)
            res["hits"] = t.read(SI.VISV + 0x10)
            res["snd"] = {"started": t.read(SND + 0x14), "stopped": t.read(SND + 0x18), "dropped": t.read(SND + 1, 8),
                          "refused": t.read(SND + 2, 8), "lost": t.read(SND + 3, 8)}
        res["frame_end"] = t.frame()
    finally:
        t.close()
    res["starts"] = starts(rows)
    res["reverb"] = sorted({r["rev"] for r in rows})
    res["rows"] = len(rows)
    with open(os.path.join(out, "probe.json"), "w") as fh:
        json.dump({"res": res, "rows": rows}, fh)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
