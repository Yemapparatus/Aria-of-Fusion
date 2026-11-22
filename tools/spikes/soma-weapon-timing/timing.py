#!/usr/bin/env python3
"""Spike (research only): when each world shows a heavy weapon's turned picture, counted from the press
(docs/design/m8-soma-weapons.md 18). The image and the inputs are the check soma-weapon-gfx's (the same build options,
the same hand-overs, the same swing: B held two frames, one tracer frame per row), so its frames are the check's.

    python3 tools/spikes/soma-weapon-timing/timing.py [vanilla|mars-demo] [TAG]
        DEFINES="SW_X=1" adds unit defines to the image (a variant of the unit to measure); TAG names the run;
        CHECKRUNS=1 swings the check's nine runs in its order for its 44 frames (default: Claimh Solais, the Short
        Sword, the Hammer, Claimh Solais crouched, 32 frames). Defines used in m8-soma-weapons.md 18: SW_PROF=1 (a
        column of scanlines since the V-blank began: entry, each part's unpack and turn, exit), SW_BURN=n (n empty
        loop turns on every heavy frame, about 100 to a scanline), SW_ROM=1 (the cartridge's loops, as before).

Per frame from the press, in the castle (Aria's own code): Aria's frame counter, the weapon's OAM entries and, for a
heavy weapon, the turn step t its matrix belongs to (the angle -0x3000 + t x step, read back from pa/pb through the
same sine table and cut as Aria's sub_0803E058 cuts it); on the station: Fusion's frame counter (a main-loop pass that
missed its V-blank does not count one), the swing clock (0x0300601A), weapons.c's struct Wd (+C pictures computed,
+10 the want word, whose low byte is the row of the last picture computed), and which castle frame's picture the
station's equals. Writes build/soma-weapon-timing/<base><TAG>/timing.json and prints a table.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "soma-weapons-draw"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import soma_weapon_gfx as G  # noqa: E402
import model as M  # noqa: E402

F_FRAME8 = 0x03000BE5           # gFrameCounter8Bit (the lag probe's, notes_1119c.py)
S_ATTACK = 0x0300601A
PROF = 0x030065B0               # weapons.c SW_PROF: VCOUNT at entry, before/after each part's unpack and turn, exit
WC = 0x0300659C                 # weapons.c struct Wc: +A IWRAM used, +B parts unpacked ahead, +C turns skipped, +F foreign
RUNS = [(G.CLAIMH, False), (G.SHORT_SWORD, False), (G.HAMMER, False), (G.CLAIMH, True)]
FRAMES = 32
if os.environ.get("CHECKRUNS"):         # the check's own nine runs, in its order, 44 frames each
    RUNS, FRAMES = [(w, c) for w, c, right in G.RUNS if not right], G.FRAMES   # (the check's runs facing left)


def matrices(rom, wid, left=True):
    """{(pa, pb, pc, pd): t} of the heavy weapon wid for t = 1 .. its life (the model's matrix, which equals Aria's)."""
    rec = M.record(rom, wid)
    life = rom[M.LIFE - M.B + rec[0x16]]
    out = {}
    for t in range(1, life):
        _, ang, _, _ = M.heavy(rom, wid, t - 1, left, False)
        sn, cs = M.sine16(rom, ang), M.sine16(rom, ang + 0x4000)
        m = [M.q8(cs), M.q8(sn), M.q8(-sn), M.q8(cs)]
        if left:
            m[0], m[1] = -m[0], -m[1]
        out.setdefault(tuple(m), t)        # (the last steps share one matrix: the earliest t is kept)
    return out


def swing(t, world, crouch, mats):
    rows = []
    t.keys("DOWN" if crouch else "none")
    t.run(30 if crouch else 2)
    fc0 = t.read(C.A_FRAME, 32) if world == "aria" else t.read(F_FRAME8, 8)
    for f in range(FRAMES):
        t.keys(("DOWN+B" if crouch else "B") if f < 2 else ("DOWN" if crouch else "none"))
        t.run(1)
        r = G.frame(t, world)
        row = {"f": f, "px": r["px"]}
        if world == "aria":
            row["fc"] = t.read(C.A_FRAME, 32) - fc0
            ents = [o for o in G.oam(t.mem(G.OAM, 1024)) if 0x200 <= o["tile"] < 0x390 and o["pal"] == 1]
            row["t"] = sorted({mats.get(tuple(o["m"]), "?") for o in ents if o["affine"]}, key=str)
            row["ents"] = len(ents)
        else:
            row["fc"] = (t.read(F_FRAME8, 8) - fc0) & 0xFF
            wd = bytes(t.mem(G.WD, 0x18))
            row["clock"] = t.read(S_ATTACK, 8)
            row["renders"] = wd[0xC] | wd[0xD] << 8
            row["want_row"] = wd[0x10]
            row["ready"] = wd[6]
            # SW_PROF images: the scanlines of the last heavy draw, as lines since the V-blank began (160)
            row["prof"] = [(v - 160) % 228 for v in bytes(t.mem(PROF, 7))]
            wc = bytes(t.mem(WC, 0x10))
            row["wc"] = {"iw": wc[0xA], "ahead": wc[0xB], "skipped": wc[0xC] | wc[0xD] << 8, "copies": wc[0xE],
                         "foreign": wc[0xF]}
        rows.append(row)
    t.keys("none")
    t.run(50)
    return rows


def main():
    base = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "vanilla" else None
    tag = sys.argv[2] if len(sys.argv) > 2 else ""
    defines = {}
    for d in os.environ.get("DEFINES", "").split():
        k, _, v = d.partition("=")
        defines[k] = int(v, 0) if v else 1
    out = os.path.join(ROOT, "build", "soma-weapon-timing", (base or "vanilla") + tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(out, "test"))
    img, _ = C.build_variant("timing" + C.base_suffix(base) + tag, units="all", front_end=True, hero_screen=True,
                             hero_units=True, test_hooks="hero-probe", defines=defines or None, **C.base_opts(base))
    rom = open(C.rom("aria"), "rb").read()
    mats = {w: matrices(rom, w) for w in (G.CLAIMH, G.HAMMER)}
    aria, station = {}, {}
    t = F.tracer(img, out)

    def exit_to(to):
        for i, a in enumerate((G.NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, G.CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        t.until(600, F.A_GS, 8, "==", G.GS_IN_GAME)
        t.run(20)
        exit_to(G.CASTLE)
        t.run(5)
        t.until(600, F.A_GS, 8, "==", G.GS_IN_GAME)
        calm = 0
        for _ in range(1500):
            calm = calm + 1 if t.read(F.A_GS, 8) == G.GS_IN_GAME and t.mem(G.ENT, 0x84)[0x0A] == 0 else 0
            if calm >= 90:
                break
            t.run(1)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        for k, (w, crouch) in enumerate([(0, False)] + RUNS):
            for _ in range(10):
                t.write(G.A_WEAPON_INV + w, 8, 1)
                t.write(G.A_WEAPON, 8, w)
                t.run(3)
                if t.read(G.A_WEAPON, 8) == w:
                    break
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(40)
            rows = swing(t, "aria", crouch, mats.get(w, {}))
            if k:
                aria[(w, crouch)] = rows
        block = bytearray(t.mem(G.ARIA_PLAYER, 0x190))
        block[0x0C] = RUNS[0][0]
        block[0x58 + RUNS[0][0]] = 1
        rec = G.soma_record(bytes(block))
        for i in range(0, len(rec), 4):
            t.write(G.HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        F.probe(t, G.CMD_HERO_WRITE, G.SOMA)
        exit_to(G.TUBE)
        for f in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                break
        t.run(40)
        t.keys("RIGHT")
        t.run(40)
        t.keys("none")
        t.run(30)
        for w, crouch in RUNS:
            t.write(G.W_WEAPON, 8, w)
            t.keys("RIGHT")
            t.run(6)
            t.keys("none")
            t.run(20)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(40)
            station[(w, crouch)] = swing(t, "fusion", crouch, mats.get(w, {}))
    finally:
        t.close()

    res = {}
    for key in RUNS:
        a, s = aria[key], station[key]
        label = "%d%s" % (key[0], "c" if key[1] else "")
        lines = []
        for f in range(FRAMES):
            match = [g for g in range(FRAMES) if a[g]["px"] == s[f]["px"]] if s[f]["px"] else []
            lines.append({"f": f, "aria_t": a[f].get("t"), "aria_ents": a[f].get("ents"), "aria_fc": a[f]["fc"],
                          "st_fc": s[f]["fc"], "clock": s[f]["clock"], "renders": s[f]["renders"],
                          "want_row": s[f]["want_row"], "ready": s[f]["ready"], "st_drawn": bool(s[f]["px"]),
                          "aria_drawn": bool(a[f]["px"]), "same": a[f]["px"] == s[f]["px"],
                          "st_equals_aria_f": match[:3], "prof": s[f]["prof"], "wc": s[f]["wc"]})
        res[label] = lines
        print("==", label, "(f: Aria frame counter, t shown | station: frame counter, clock, renders, row of the last "
              "picture, drawn, equal to Aria's frame)")
        for ln in lines:
            print("  f%2d  A fc%3d t%-8s ents %d | S fc%3d clk%3d ren%5d row%3d rdy%d drawn %d same %d = A%-10s %s" % (
                ln["f"], ln["aria_fc"], ln["aria_t"], ln["aria_ents"] or 0, ln["st_fc"], ln["clock"], ln["renders"],
                ln["want_row"], ln["ready"], ln["st_drawn"], ln["same"], ln["st_equals_aria_f"],
                " ".join("%3d" % v for v in ln["prof"]) if "SW_PROF" in os.environ.get("DEFINES", "") else ""))
        print("  struct Wc at the end:", lines[-1]["wc"])
    with open(os.path.join(out, "timing.json"), "w") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
