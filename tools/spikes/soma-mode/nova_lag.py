#!/usr/bin/env python3
"""soma-mode spike (research only): the lag in Sector 3's room of Novas before the Wide Core-X (the lead, 2026-11-19:
"There was a crazy amount of lag in the big room full of Novas prior to the Wide Beam X. I think it was called by all
the Novas"; docs/design/m8-soma-engine-r4.md 8).

The hero checks' image (front end, hero question, both hero units, hero-probe), or the playtest image (IMG=path). New as
HERO (soma or samus), a hand-over to Sector 1's save room, then Sector 3 room 17 loaded through its door 34 (as
soma-boss's warp: gCurrentArea, gLastDoorUsed, the loading sub-mode), where the body arrives at its right end. Then
SCRIPT (default: still 120 frames, LEFT 120, still 60), and per frame: gFrameCounter16Bit (Fusion's game loop count:
it moves one a frame when the loop keeps up, less when it lags), the body's place, the live sprites (slot, id, pose,
status), the camera. Writes build/soma-mode/nova-<HERO>-<TAG>/nova.json and prints the lag per stretch.

    HERO=soma python3 tools/spikes/soma-mode/nova_lag.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks.soma_life import Play, SAVE_ROOM, F_X, F_Y  # noqa: E402
from emu_checks.soma_boss import warp  # noqa: E402

FC16 = 0x03000002
SPRITES = 0x03000140
DEFAULT = "still:none:120,left:LEFT:120,rest:none:60"


def sprites(t):
    m = bytes(t.mem(SPRITES, 24 * 0x38))
    out = []
    for i in range(24):
        s = m[i * 0x38:(i + 1) * 0x38]
        st = s[0] | s[1] << 8
        if st & 1:
            out.append((i, s[0x1D], s[0x24], st, s[2] | s[3] << 8, s[4] | s[5] << 8))
    return out


def main():
    hero = os.environ.get("HERO", "soma")
    tag = os.environ.get("TAG", "walk")
    out = os.path.join(TOOLS, "..", "build", "soma-mode", "nova-%s-%s" % (hero, tag))
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-mode"))
    img = os.environ.get("IMG")
    if not img:
        base = os.environ.get("BASE") or None
        extra = {}
        if os.environ.get("PLAYTEST") == "1":       # as make samus-mode's image, with the probe
            extra = dict(samus_mode=True, samus_pickups="seeds/samus-pickups.json",
                         soma_pickups="seeds/soma-pickups.json")
        prof = os.environ.get("PROF") == "1"       # soma.c / soma_gfx.c SOMA_PROF: scanlines spent, per frame
        defs = dict(os.environ.get("DEFS", "") and [(k.split("=")[0], int(k.split("=")[1]) if "=" in k else 1)
                                                    for k in os.environ["DEFS"].split(",")])
        if prof:
            defs["SOMA_PROF"] = 1
        img, _ = C.build_variant("nova-spike" + C.base_suffix(base) + ("-pt" if extra else "") + ("-prof" if prof else "")
                                 + "".join("-%s%s" % (k, defs[k]) for k in sorted(defs) if k != "SOMA_PROF"), units="all",
                                 front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
                                 defines=defs or None, **extra, **C.base_opts(base))
    p = Play(img, out, "tmp-n")
    t = p.t
    res = {"hero": hero}
    rows = []
    try:
        p.new(soma=hero == "soma")
        p.wait_aria() if hero == "soma" else t.run(200)
        if hero == "soma" and os.environ.get("WEAPON"):    # his record with that weapon of Aria's equipped
            from emu_checks import soma_visitor as V
            w = int(os.environ["WEAPON"])
            block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
            block[0x58 + w] = 1
            block[0x0C] = w
            res["weapon"] = (w, p.put_record(bytes(block), 320, 120) is not None)
        res["exit"] = p.exit_to(SAVE_ROOM)
        res["lit"] = p.fusion_lit()
        res["warp"] = warp(t, 3, int(os.environ.get("DOOR", "34")))
        t.run(30)
        res["sprites"] = sprites(t)
        f = 0
        for step in os.environ.get("SCRIPT", DEFAULT).split(","):
            name, keys, n = step.split(":")
            t.keys(keys)
            for _ in range(int(n)):
                t.run(1)
                f += 1
                rows.append({"f": f, "step": name, "fc": t.read(FC16, 16), "x": t.read(F_X, 16), "y": t.read(F_Y, 16),
                             "n": len(sprites(t)), "prof": list(t.mem(0x030067F0, 16))})
            if name == "still":
                t.shot(os.path.join(out, "still.png"))
        t.keys("none")
    finally:
        t.close()
    res["rows"] = rows
    with open(os.path.join(out, "nova.json"), "w") as fo:
        json.dump(res, fo, indent=0)
    print({k: v for k, v in res.items() if k not in ("rows",)})
    by = {}
    for a, b in zip(rows, rows[1:]):
        d = (b["fc"] - a["fc"]) & 0xFFFF
        by.setdefault(b["step"], []).append(d)
    for k, v in by.items():
        print(k, "frames", len(v), "game frames", sum(v), "lag frames", len(v) - sum(v), "sprites", rows[-1]["n"])
    if os.environ.get("PROF") == "1":
        for k in by:
            rs = [r for r in rows if r["step"] == k]
            for name, i in (("update", 0), ("swing", 2), ("souls", 4), ("draw", 6), ("m0-life", 8), ("m1-lifeout", 9),
                            ("m2-intent", 10), ("m3-move", 11), ("m4-vert", 12), ("m5-placed", 13)):
                vals = [r["prof"][i] for r in rs]
                print(k, name, "mean %.1f" % (sum(vals) / max(1, len(vals))), "max", max(vals or [0]))


if __name__ == "__main__":
    main()
