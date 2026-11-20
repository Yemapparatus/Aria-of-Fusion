#!/usr/bin/env python3
"""soma-mode spike (research only): his menu's sounds after a pause from his landing (the lead, 2026-11-20: "If you access
the pause menu in Soma's landing pose, the sound doesn't work"; m8-soma-engine-r5.md 9).

The playtest image (as soma-menu builds it). New as SOMA, the station, Main Deck room 8 (as soma-menu). MODE:
  land   a jump (A 12 frames), START pressed on the frame he lands (struct SomaState +2 grounded again);
  stand  START pressed after standing 120 frames;
then in his menu DOWN, DOWN, UP (cursor sounds), and B back. Per frame: sound.c's counters (IWRAM 0x030062C0 +0xA0
started, +0xA2 refused, +0xA3 lost to InitTrack's rule or a busy track, +0xA6 the last id), Fusion's track group 2
(the one his landing and his menu's sounds share): its header pointer, flags +0, priority +3, +0x1C, +0x1D, +0x1E.
Writes build/soma-mode/land-pause-<MODE>/rows.json (counters and flags only).

    MODE=land python3 tools/spikes/soma-mode/land_pause.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_walker as SW  # noqa: E402
from emu_checks import soma_menu as MN  # noqa: E402
from emu_checks.soma_quarantine_bay import build_image  # noqa: E402
import sram_trace as T  # noqa: E402

SND = 0x030062C0
GROUNDED = 0x03006002
SUBMODE = 0x03000BE0


def track_of(img, g):
    """Fusion's sMusicTrackDataRom[g] (vanilla 0x080A8CDC, symbols.txt; Fusion's half is not moved in the image): the
    address of group g's track variables."""
    rom = open(img, "rb").read()
    o = 0x080A8CDC - 0x08000000 + 12 * g
    return int.from_bytes(rom[o:o + 4], "little")


def main():
    mode = os.environ.get("MODE", "land")
    out = os.path.join(TOOLS, "..", "build", "soma-mode", "land-pause-" + mode)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-mode"))
    img, info = build_image("land-pause-spike", "", {}, "mars")
    tr = track_of(img, 2)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P, rows = [], []
    p = AP.Play(t, P)

    def row(tag):
        m = bytes(t.mem(SND + 0xA0, 8))
        tk = bytes(t.mem(tr, 0x20))
        rows.append({"f": len(rows), "tag": tag, "started": m[0] | m[1] << 8, "refused": m[2], "lost": m[3],
                     "last": m[6] | m[7] << 8, "sub": t.read(SUBMODE, 16), "g": t.read(GROUNDED, 8),
                     "t_hdr": "%08X" % int.from_bytes(tk[0x10:0x14], "little"), "t_flags": tk[0], "t_prio": tk[3],
                     "t1c": tk[0x1C], "t1d": tk[0x1D], "t1e": tk[0x1E], "am": MN.am(t)})
    res = {"mode": mode, "track2": "%08X" % tr}
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, MN.door_to(0, 8))
        t.run(60)
        if mode == "land":
            t.keys("A")
            for i in range(12):
                t.run(1)
                row("jump")
            t.keys("none")
            for i in range(120):
                t.run(1)
                row("air")
                if rows[-1]["g"]:
                    break
        else:
            t.run(120)
        t.keys("START")
        t.run(2)
        t.keys("none")
        for i in range(60):
            t.run(1)
            row("pause")
        for k in ("DOWN", "DOWN", "UP"):
            t.keys(k)
            t.run(2)
            t.keys("none")
            for i in range(20):
                t.run(1)
                row(k)
        t.shot(os.path.join(out, "menu.png"))
        t.keys("B")
        t.run(2)
        t.keys("none")
        for i in range(60):
            t.run(1)
            row("back")
    finally:
        t.close()
    res["rows"] = rows
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    keep = None
    for r in rows:
        k = (r["tag"], r["started"], r["lost"], r["refused"], r["last"], r["t_hdr"], r["t_flags"], r["t_prio"],
             r["t1c"], r["t1d"], r["t1e"])
        if k != keep:
            print(r["f"], k, r["sub"])
            keep = k


if __name__ == "__main__":
    main()
