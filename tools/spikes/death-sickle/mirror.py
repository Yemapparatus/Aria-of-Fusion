#!/usr/bin/env python3
"""Spike (research only): the SA-X's Soma (src/soma/mirror.c) swinging Death's Sickle, its weapon picture against Aria's
drawing (docs/design/m8-soma-weapons.md 19; the lead's note of 2026-11-21).

    python3 tools/spikes/death-sickle/mirror.py [TAG] [WEAPON]

soma-sax's image and start (tools/emu_checks/soma_sax.py: the playtest options on the MARS base; to_fight, appear)
with his weapon Death's Sickle (39) or WEAPON, so that the mirror takes it when it comes. Then he stands (his HP held
up) while the mirror walks to him and swings, up to 900 frames. On every frame the mirror's turned weapon entries are
read from OAM (tiles 0x280-0x2EF, row 10: its sheet, mirror.c SHEET_TILE) with its body's (0x200-0x23F, row 8), and
rasterized as the GBA shows them (soma_weapon_gfx.raster: double size included); Aria's entries for the same turn step
(found from the mirror's matrix: the step whose matrix it is) and facing are the drawing model's (model.predict, equal
to Aria's OAM: predict.py, and the castle against the station in capture.py), rasterized from the ROM's sheet. Both as
colour indices relative to the top-left of the mirror's body cell. Prints, per frame drawn, equal or how many pixels
each has alone. Writes build/death-sickle/mirror<TAG>/: pictures of the frames that differ (model left, mirror right).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "soma-weapons-draw"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_sax as X  # noqa: E402
from emu_checks import soma_weapon_gfx as G  # noqa: E402
import sram_trace as T  # noqa: E402
import model as M  # noqa: E402
import turns as TU  # noqa: E402
import capture as CA  # noqa: E402

SHEET_TILE, WEAPON_ROW = 0x280, 10      # mirror.c
BODY_TILE, BODY_ROW = 0x200, 8


def matrices(rom, wid):
    out = {}
    rec = M.record(rom, wid)
    life = rom[M.LIFE - M.B + rec[0x16]]
    for left in (True, False):
        for t in range(1, life):
            _, ang, _, _ = M.heavy(rom, wid, t - 1, left, False)
            sn, cs = M.sine16(rom, ang), M.sine16(rom, ang + 0x4000)
            m = [M.q8(cs), M.q8(sn), M.q8(-sn), M.q8(cs)]
            if left:
                m[0], m[1] = -m[0], -m[1]
            out.setdefault(tuple(m), (t, left))
    return out


def plain_raster(rom, wid, ents):
    """{(x, y): colour index} of the model's plain entries (classes 0, 2-5), relative to his body cell, first in front."""
    sheet = M.sheet(rom, wid)
    px = {}
    for shape, size, X, Y, hf, vf, (tx, ty), _ in ents:
        w, h = M.dims(shape, size)
        for j in range(h):
            for i in range(w):
                c = TU.texel(sheet, tx, ty, w - 1 - i if hf else i, h - 1 - j if vf else j)
                if c:
                    px.setdefault((X + i, Y + j), c)
    return px


def plain_frames(t, rom, wid, out, frames=900):
    """The mirror's plain weapon entries (Valmanway's whip and the other classes but 1) against the model's frame at
    the mirror's clock (struct Mir +0x28) less one or less two (the OAM shown is a pass behind): which one equals."""
    rows = []
    for f in range(frames):
        t.write(X.SOMA_HP, 16, 9999)
        t.run(1)
        ents = G.oam(t.mem(G.OAM, 1024))
        body = [o for o in ents if BODY_TILE <= o["tile"] < BODY_TILE + 0x40 and o["pal"] == BODY_ROW]
        wpn = [o for o in ents if SHEET_TILE <= o["tile"] < SHEET_TILE + 0x70 and o["pal"] == WEAPON_ROW]
        if not body or not wpn:
            continue
        bx, by = min(o["x"] for o in body), min(o["y"] for o in body)
        vram = bytes(t.mem(G.VRAM_OBJ + SHEET_TILE * 32, 0x80 * 32))
        got = G.raster(wpn, vram, SHEET_TILE, [k & 15 for k in range(256)], bx, by)
        mt, left = t.read(X.MIR + 0x28, 8), not t.read(X.MIR + 0x1F, 8)
        match = [s for s in (mt - 2, mt - 1, mt) if s >= 1 and plain_raster(rom, wid, M.predict(rom, wid, s, left,
                                                                                                False, 99)) == got]
        rows.append({"f": f, "mt": mt, "left": left, "entries": len(wpn), "n": len(got), "equals_step": match})
    return rows


def main():
    if sys.argv[1:2] == ["--plain"]:
        return main_plain()
    tag = sys.argv[1] if len(sys.argv) > 1 else ""
    wid = int(sys.argv[2]) if len(sys.argv) > 2 else 39
    out = os.path.join(ROOT, "build", "death-sickle", "mirror" + tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(out, "test"))
    sm = json.load(open(os.path.join(ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("death-sickle-mirror" + tag, units="all", front_end=True, hero_screen=True,
                             hero_units=True, links=sm["links"], **opts)
    rom = open(TU.ROM, "rb").read()
    mats = matrices(rom, wid)
    res, problems = {}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    rows = []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    P = []
    p = AP.Play(t, P)
    try:
        X.to_fight(t, p, P, want, res, weapon=wid)
        ok = X.appear(t, want, res, weapon=wid)
        print("appear:", ok, problems[:3])
        for f in range(900):
            t.write(X.SOMA_HP, 16, 9999)
            t.run(1)
            ents = G.oam(t.mem(G.OAM, 1024))
            body = [o for o in ents if BODY_TILE <= o["tile"] < BODY_TILE + 0x40 and o["pal"] == BODY_ROW]
            wpn = [o for o in ents if SHEET_TILE <= o["tile"] < SHEET_TILE + 0x70 and o["pal"] == WEAPON_ROW]
            if not body or not wpn or not any(o["affine"] for o in wpn):
                continue
            bx, by = min(o["x"] for o in body), min(o["y"] for o in body)
            vram = bytes(t.mem(G.VRAM_OBJ + SHEET_TILE * 32, 0x80 * 32))
            got = G.raster(wpn, vram, SHEET_TILE, [k & 15 for k in range(256)], bx, by)
            m = tuple(next(o["m"] for o in wpn if o["affine"]))
            step = mats.get(m)
            if step is None:
                rows.append({"f": f, "step": None})
                continue
            # the last steps of a swing share one matrix: the mirror's own clock (struct Mir +0x28, read after the
            # pass whose OAM is shown on the next frame: so its clock less one) names the step then
            mt = t.read(X.MIR + 0x28, 8) - 1
            if mt >= step[0] and mats.get(m) == step:
                _, ang_mt, _, _ = M.heavy(rom, wid, mt - 1, step[1], False)
                _, ang_st, _, _ = M.heavy(rom, wid, step[0] - 1, step[1], False)
                if ang_mt == ang_st:
                    step = (mt, step[1])
            exp, _ = TU.raster(rom, wid, M.predict(rom, wid, step[0], step[1], False, 99))
            rows.append({"f": f, "step": step, "same": got == exp, "n": (len(exp), len(got)),
                         "only_model": len(set(exp) - set(got)), "only_mirror": len(set(got) - set(exp)),
                         "entries": len(wpn), "double": [o.get("double") for o in wpn if o["affine"]]})
            if got != exp and sum(1 for r in rows if r.get("same") is False) <= 6:
                pal = M.palette(rom, wid)
                col = lambda d: {"%d,%d" % k: pal[2 * v] | pal[2 * v + 1] << 8 for k, v in d.items()}
                CA.side_by_side(os.path.join(out, "f%03d-t%02d.png" % (f, step[0])), [col(exp), col(got)])
    finally:
        t.close()
    drawn = [r for r in rows if r.get("step")]
    print("frames with the mirror's turned weapon: %d, equal to Aria's: %d, unknown matrix: %d" % (
        len(drawn), sum(1 for r in drawn if r["same"]), sum(1 for r in rows if not r.get("step"))))
    for r in drawn[:40]:
        print("  f%3d t%2d %s %s entries %d double %r  pixels model %d mirror %d, only model %d, only mirror %d" % (
            r["f"], r["step"][0], "L" if r["step"][1] else "R", "same" if r["same"] else "DIFF", r["entries"],
            r["double"], r["n"][0], r["n"][1], r["only_model"], r["only_mirror"]))
    with open(os.path.join(out, "mirror.json"), "w") as fh:
        json.dump({"rows": rows, "res": res, "problems": problems}, fh, indent=1, default=str)


def main_plain():
    """python3 mirror.py --plain [TAG] [WEAPON]: the mirror's plain weapon (default Valmanway, 58) frame by frame."""
    tag = sys.argv[2] if len(sys.argv) > 2 else ""
    wid = int(sys.argv[3]) if len(sys.argv) > 3 else 58
    out = os.path.join(ROOT, "build", "death-sickle", "mirror-plain" + tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(out, "test"))
    sm = json.load(open(os.path.join(ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("death-sickle-mirror-plain" + tag, units="all", front_end=True, hero_screen=True,
                             hero_units=True, links=sm["links"], **opts)
    rom = open(TU.ROM, "rb").read()
    res, problems = {}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    P = []
    p = AP.Play(t, P)
    try:
        X.to_fight(t, p, P, want, res, weapon=wid)
        print("appear:", X.appear(t, want, res, weapon=wid), problems[:3])
        rows = plain_frames(t, rom, wid, out)
    finally:
        t.close()
    print("frames with the mirror's weapon drawn: %d, equal to the model's at a step of its clock: %d" % (
        len(rows), sum(1 for r in rows if r["equals_step"])))
    for r in rows[:40]:
        print("  ", r)
    with open(os.path.join(out, "mirror-plain.json"), "w") as fh:
        json.dump({"rows": rows, "problems": problems}, fh, indent=1)


if __name__ == "__main__":
    main()
