#!/usr/bin/env python3
"""soma-mode spike (research only): two of the lead's notes of 2026-11-18 (second playtest), in the playtest image
(build/samus-mode/aria-of-fusion-samus-mode.gba, `make samus-mode`). One tracer session: New as SOMA, the station.

  swing     a shot block (clip 0x50) put in the room's clipdata at floor level one block ahead of him; B standing,
            then the same crouched (DOWN held): is it broken? (the lead: "Swords can't hit floor level blocks while
            crouching")
  recharge  Main Deck room 8 (its energy-and-ammunition recharge pad, block 11), loaded through one of its doors; he
            walks onto the pad and stops; the box's text when it is up (struct Pk +0x10) and a picture.

    python3 tools/spikes/soma-mode/notes_1118.py [swing|recharge ...]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_walker as SW  # noqa: E402
import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402

IMG = os.path.join(ROOT, "build", "samus-mode", "aria-of-fusion-samus-mode.gba")
OUT = os.path.join(ROOT, "build", "soma-mode", "notes-1118")
CLIP = (0x0300009C, 0x030000A0)          # gBackgroundsData.pClipDecomp, .clipdataWidth
SHOT_BLOCK = 0x50


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


W = 0x03006040                           # soma.c struct WeapState: +3 t, +0x28 caaCalls; SomaState +0x23 move


def swing(t, r, crouch, chest=False):
    x, y = t.read(SW.F_X, 16), t.read(SW.F_Y, 16)
    right = t.read(SW.F_DIR, 16) & 0x10
    bx = (x // 4 + 6) // 16 + 1 if right else (x // 4 - 6) // 16 - 1     # the next block ahead of his front
    by = (y - 4) // 64 - (1 if chest else 0)                             # floor level: the row over his feet
    a = clip_addr(t, bx, by)
    before = t.read(a, 16)
    t.write(a, 16, SHOT_BLOCK)
    if crouch:
        t.keys("DOWN")
        t.run(12)
    c0 = t.read(W + 0x28, 8)
    t.keys("DOWN+B" if crouch else "B")
    moves, ts = [], []
    for f in range(44):
        if f == 4:
            t.keys("DOWN" if crouch else "none")
        t.run(1)
        moves.append(t.read(0x03006023, 8))
        ts.append(t.read(W + 3, 8))
    after = t.read(a, 16)
    t.keys("none")
    t.run(20)
    t.shot(os.path.join(OUT, "swing-%s.png" % ("crouched" if crouch else "standing")))
    t.write(a, 16, before)
    r[("crouched" if crouch else "standing") + ("-chest" if chest else "")] = {
        "him": [x / 4, y / 4], "cell": [bx, by], "before": before, "after": after, "broken": after != SHOT_BLOCK,
        "caa_calls": t.read(W + 0x28, 8) - c0, "moves": sorted(set(moves)), "swing_t_max": max(ts)}


def recharge(t, r):
    rom = fusion_base.rom("mars")
    door = next(d for d in fusion_doors.doors(rom, 0) if d["room"] == 8)
    SW.warp(t, 0, door["index"])
    r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
    pad_x = 11 * 64 + 32
    x = t.read(SW.F_X, 16)
    t.keys("RIGHT" if x < pad_x else "LEFT")
    for _ in range(300):
        t.run(1)
        if abs(t.read(SW.F_X, 16) - pad_x) <= 16:
            break
    t.keys("none")
    seen, types = None, []
    for f in range(1200):
        t.run(1)
        for i in range(24):
            s = bytes(t.mem(0x03000140 + 0x38 * i, 0x38))
            if s[0] & 1 and s[0x1D] == 0x21:
                if (i, s[0x1E]) not in types:
                    types.append((i, s[0x1E]))
                if seen is None and 15 <= s[0x1E] <= 17:
                    seen = {"frame": f, "type": s[0x1E]}
        if seen and f == seen["frame"] + 150:
            t.shot(os.path.join(OUT, "recharge-box.png"))
            break
        if f in (200, 600):
            t.shot(os.path.join(OUT, "recharge-%d.png" % f))
    r["banner"], r["banners"], r["text"] = seen, types, SW.box_text(t)
    r["at"], r["hp_mp"] = [t.read(SW.F_X, 16) / 4, t.read(SW.F_Y, 16) / 4], [t.read(SW.SOMA_HP, 16), t.read(SW.SOMA_MP, 16)]


def main():
    which = sys.argv[1:] or ["swing", "recharge"]
    os.makedirs(OUT, exist_ok=True)
    t = T.Tracer(IMG, os.path.join(OUT, "tmp"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        if "swing" in which:
            swing(t, r, True)
            swing(t, r, False, chest=True)
            swing(t, r, False)
        if "recharge" in which:
            recharge(t, r)
    finally:
        t.close()
    json.dump(r, open(os.path.join(OUT, "result.json"), "w"), indent=1)
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
