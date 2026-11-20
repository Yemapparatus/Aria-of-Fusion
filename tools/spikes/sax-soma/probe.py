#!/usr/bin/env python3
"""Lane S spike (docs/design/m12-sax-soma.md): the SA-X boss's room with Soma as the hero, measured.

The Soma mode's image (make samus-mode's options, Soma's pickups off), New as SOMA on a blank chip, Mina's question,
Yes, the station; then go mode is set (MARS's PermanentUpgrades +3, the infant Metroids, raised to the count MARS's
MetroidCountPointer names: MARS's event 0x63, CheckEvent case 0x63, room state S0-0D => S0-55) and the Operations Deck
is loaded through its top-left door (0/193, as soma_boss.warp loads a boss room). Writes build/sax-soma/<tag>/.

    python3 tools/spikes/sax-soma/probe.py TAG [STEP ...]

Steps: K:N (hold keys K for N frames), watch:N (N frames, a line when the SA-X's pose changes), dump:NAME (OAM, the
OBJ palette, the sprites, the OBJ tiles the OAM names, gSaXData; NAME.json), shot:NAME (a picture), oamscan:N (N
frames: every OBJ tile and palette row any OAM entry names, by owner: his entries are the ones soma_gfx.c writes,
the rest Fusion's), w:ADDR=V/B, hp:N (his HP), frame:N (N frames, the frame time of each: Fusion's 8-bit counter's
steps and the frames that missed). Environment: DEFINES=NAME[,NAME] (image defines), IMAGE=NAME reuses
build/sax-soma/images/NAME, WEAPON=n and RED=n (Aria's weapon and red soul owned and equipped in the castle before
the trip).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
import sram_trace as T  # noqa: E402

INFANT = 0x0300003B + 3                 # MARS PermanentUpgrades_InfantMetroids
METROID_COUNT_PTR = 0x087FF010          # MARS reserve_pointer MetroidCountPointer: total, required
SAX_DATA = 0x03001458                   # mf gSaXData
OAM_BUF = 0x03000DE8                    # mf gOamData (128 x 8 B)
NEXT_OAM = 0x030011EE                   # mf gNextOamSlot
SAX_BOSS = 0xC0
F_FRAME8 = 0x03000BE5                   # gFrameCounter8Bit
PAL_OBJ = 0x05000200
OAM_HW = 0x07000000
SOMA_HP = 0x03006030
ARIA_PLAYER = 0x0201325C                # cvaos unk_1325C, his player block in the castle (+0xC weapon, +0xD red)


def oam(raw):
    out = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * i)
        if (a0 & 0x300) == 0x200:
            continue
        shape, size = a0 >> 14, a1 >> 14
        w, h = [[(8, 8), (16, 16), (32, 32), (64, 64)], [(16, 8), (32, 8), (32, 16), (64, 32)],
                [(8, 16), (8, 32), (16, 32), (32, 64)], [(8, 8)] * 4][shape][size]
        out.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "w": w, "h": h, "tile": a2 & 0x3FF,
                    "pal": a2 >> 12, "prio": (a2 >> 10) & 3, "affine": bool(a0 & 0x100)})
    return out


def tiles_of(e):
    """The OBJ tiles a 2D-mapped entry names (32 tiles a row)."""
    out = set()
    for r in range(e["h"] // 8):
        for c in range(e["w"] // 8):
            out.add((e["tile"] + 32 * r + c) & 0x3FF)
    return out


def sax(t):
    return [s for s in B.sprites(t) if s["id"] == SAX_BOSS and not s["sec"]]


def sax_data(t):
    d = bytes(t.mem(SAX_DATA, 0x20))
    return {"screen": d[0], "pose": d[1], "pal": d[5], "x": d[0xA] | d[0xB] << 8, "y": d[0xC] | d[0xD] << 8}


MH, MIR = 0x03006C40, 0x02019C00


def mir(t):
    h = bytes(t.mem(MH, 16))
    m = bytes(t.mem(MIR, 0x80))
    u16 = lambda o: m[o] | m[o + 1] << 8
    s32 = lambda o: struct.unpack_from("<i", m, o)[0]
    return {"owner": h[0], "on": h[1], "slot": h[2], "soulOut": h[3], "frame": h[5], "drawn": h[0xA],
            "set": list(m[4:8]), "cls": m[8], "state": m[0xB], "x": s32(0xC) >> 8, "y": s32(0x10) >> 8,
            "vx": s32(0x14), "vy": s32(0x18), "grounded": m[0x1E], "right": m[0x1F], "anim": m[0x20],
            "t": m[0x28], "n": m[0x29], "kind": m[0x2A], "atk": u16(0x38), "def": u16(0x3A), "mp": u16(0x40),
            "reach": struct.unpack_from("<h", m, 0x48)[0], "swings": u16(0x50), "swingHits": u16(0x52),
            "throws": u16(0x54), "soulHits": u16(0x56), "jumps": u16(0x58), "bd": u16(0x5A), "hitsTaken": u16(0x5C),
            "heroDmg": u16(0x5E), "lastFig": u16(0x60), "lastCost": u16(0x62), "copies": u16(0x64),
            "prof": list(m[0x78:0x7C])}


def state(t):
    s = sax(t)
    return {"room": [t.read(B.AREA, 8), t.read(B.ROOM, 8)], "him": list(B.pos(t)), "hp": t.read(SOMA_HP, 16),
            "sax": [{k: x[k] for k in ("i", "pose", "x", "y", "hp", "st")} for x in s], "saxdata": sax_data(t)}


def main():
    tag = sys.argv[1]
    steps = sys.argv[2:]
    C.set_out(os.path.join(TOOLS, "..", "build", "sax-soma"))
    out = C.out_dir(tag)
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {d: 1 for d in os.environ.get("DEFINES", "").split(",") if d}
    name = os.environ.get("IMAGE") or ("probe" + ("-" + "-".join(sorted(defines)) if defines else ""))
    C.set_images(os.path.join(TOOLS, "..", "build", "sax-soma", "images"))
    img_path = os.path.join(TOOLS, "..", "build", "sax-soma", "images", name, "combined.gba")
    if not (os.environ.get("IMAGE") and os.path.exists(img_path)):
        img_path, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                      links=sm["links"], defines=defines or None, **opts)
    log = []

    def note(what, **kw):
        row = dict(what=what, **kw)
        log.append(row)
        print(json.dumps(row, default=str))

    problems = []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)
            print("PROBLEM", msg % a if a else msg)

    t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    try:
        weapon = int(os.environ["WEAPON"]) if os.environ.get("WEAPON") else None
        B.to_station(t, p, P, want, weapon=weapon)
        if os.environ.get("RED"):
            t.write(0x03006205, 8, int(os.environ["RED"]))      # combat.c Cmb +5
        if os.environ.get("BLUE"):
            t.write(0x030061C5, 8, int(os.environ["BLUE"]))     # combat.c struct Guard +1
        ptr = t.read(METROID_COUNT_PTR, 32)
        need = t.read(ptr + 1, 8)
        t.write(INFANT, 8, need)
        note("gomode", ptr=hex(ptr), total=t.read(ptr, 8), need=need)
        room = B.warp(t, 0, 193)
        note("warp", reached=room, **state(t))
        for st in steps:
            k, _, v = st.partition(":")
            if k == "watch":
                last = None
                for i in range(int(v)):
                    t.run(1)
                    s = sax(t)
                    cur = (s[0]["pose"], s[0]["st"] & 0x8000) if s else None
                    if cur != last:
                        note("watch", f=i, **state(t))
                        last = cur
            elif k == "dump":
                raw = bytes(t.mem(OAM_BUF, 1024))
                hw = bytes(t.mem(OAM_HW, 1024))
                pal = list(struct.unpack("<256H", bytes(t.mem(PAL_OBJ, 512))))
                ents = oam(hw)
                d = {"state": state(t), "next_oam": t.read(NEXT_OAM, 8), "oam_hw": ents, "oam_buf": oam(raw),
                     "pal_rows_nonzero": [r for r in range(16) if any(pal[16 * r + 1:16 * r + 16])],
                     "sprites": B.sprites(t)}
                tiles = set()
                for e in ents:
                    tiles |= tiles_of(e)
                d["tiles"] = sorted(tiles)
                d["pal_rows_named"] = sorted({e["pal"] for e in ents})
                with open(os.path.join(out, v + ".json"), "w") as f:
                    json.dump(d, f, indent=1, default=str)
                note("dump", name=v, entries=len(ents), rows=d["pal_rows_named"],
                     tile_ranges=ranges(d["tiles"]))
            elif k == "oamscan":
                tiles, rows, n = {}, {}, 0
                for i in range(int(v)):
                    t.run(1)
                    for e in oam(bytes(t.mem(OAM_HW, 1024))):
                        for tl in tiles_of(e):
                            tiles[tl] = tiles.get(tl, 0) + 1
                        rows[e["pal"]] = rows.get(e["pal"], 0) + 1
                        n += 1
                note("oamscan", frames=int(v), entries=n, rows=rows, tile_ranges=ranges(sorted(tiles)))
            elif k == "shot":
                t.shot(os.path.join(out, v + ".png"))
            elif k == "w":
                a, _, vb = v.partition("=")
                val, _, bits = vb.partition("/")
                t.write(int(a, 0), int(bits or 8), int(val, 0))
            elif k == "hp":
                t.write(SOMA_HP, 16, int(v))
            elif k == "frame":
                f0 = t.read(F_FRAME8, 8)
                miss = 0
                for i in range(int(v)):
                    a = t.read(F_FRAME8, 8)
                    t.run(1)
                    b = t.read(F_FRAME8, 8)
                    miss += ((b - a) & 0xFF) != 1
                note("frame", frames=int(v), counter=(t.read(F_FRAME8, 8) - f0) & 0xFF, missed=miss)
            elif k == "clip":
                bg = bytes(t.mem(0x03000084, 0x20))
                ptr = struct.unpack_from("<I", bg, 0x18)[0]
                w, h = struct.unpack_from("<HH", bg, 0x1C)
                beh = struct.unpack_from("<I", bytes(t.mem(0x03004DDC, 12)), 8)[0]
                clip = struct.unpack("<%dH" % (w * h), bytes(t.mem(ptr, 2 * w * h)))
                kinds = sorted(set(clip))
                bmap = {c: t.read(beh + 2 * c, 16) for c in kinds}
                rows = ["".join("." if clip[y * w + x] == 0 else ("#" if bmap[clip[y * w + x]] == 0 else "+")
                                for x in range(w)) for y in range(h)]
                with open(os.path.join(out, "clip.txt"), "w") as f:
                    f.write("\n".join("%2d %s" % (i, r) for i, r in enumerate(rows)))
                note("clip", w=w, h=h, kinds=len(kinds))
            elif k == "poke":
                x, y = (int(z, 0) for z in v.split(","))
                t.write(0x0300125A, 16, x)
                t.write(0x0300125C, 16, y)
                t.run(1)
                note("poke", him=list(B.pos(t)))
            elif k == "shotat":
                # shotat:N  N frames; a picture each frame the mirror's attack clock is 2, 6 or 12, or a soul is out
                taken = 0
                for i in range(int(v)):
                    t.run(1)
                    m = mir(t)
                    if (m["t"] in (2, 6, 12) or (m["soulOut"] and i % 6 == 0)) and taken < 12:
                        t.shot(os.path.join(out, "at%03d-k%d-t%d.png" % (i, m["kind"], m["t"])))
                        taken += 1
                note("shotat", taken=taken, **mir(t))
            elif k == "keepaway":
                for i in range(int(v)):
                    sx = sax(t)
                    kk = "none"
                    if sx:
                        dx = sx[0]["x"] - t.read(B.F_X, 16)
                        if abs(dx) < 256:
                            kk = "LEFT" if dx > 0 else "RIGHT"
                    t.keys(kk)
                    t.run(1)
                    if i % 8 == 0:
                        m = mir(t)
                        mm = bytes(t.mem(MIR + 0xB6, 4))
                        note("ka", f=i, kk=kk, him=list(B.pos(t)), mx=m["x"], my=m["y"], st=m["state"], t=m["t"],
                             kind=m["kind"], thr=m["throws"], ref=list(mm), wait=t.read(MIR + 0x2E, 8))
                t.keys("none")
            elif k == "mir":
                note("mir", **mir(t), **state(t))
            elif k == "mirwatch":
                for i in range(int(v)):
                    t.run(1)
                    if i % 10 == 0:
                        note("mirwatch", f=i, **mir(t), hp_sax=[x["hp"] for x in sax(t)], hp=t.read(SOMA_HP, 16),
                             him=list(B.pos(t)), dash=t.read(MIR + 0xC0, 16), blue=t.read(MIR + 6, 8),
                             wait=t.read(MIR + 0x2E, 8))
            elif k == "state":
                note("state", **state(t))
            else:
                B.hold(t, k, int(v))
                note("held", keys=k, n=int(v), **state(t))
        note("problems_play", P=P + p.violations)
    finally:
        t.close()
    with open(os.path.join(out, "log.json"), "w") as f:
        json.dump({"log": log, "problems": problems}, f, indent=1, default=str)


def ranges(xs):
    out, start, prev = [], None, None
    for x in xs:
        if start is None:
            start = prev = x
        elif x == prev + 1:
            prev = x
        else:
            out.append("%#x-%#x" % (start, prev))
            start = prev = x
    if start is not None:
        out.append("%#x-%#x" % (start, prev))
    return out


if __name__ == "__main__":
    main()
