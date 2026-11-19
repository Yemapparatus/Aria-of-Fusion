#!/usr/bin/env python3
"""soma-pickups spike (research only): how Aria breaks a soul canister and how its soul flies into Soma, for the
station's canister spots (docs/design/m8-soma-pickups.md 16, lane P's P7). The demo image of `make demo-mars` with
the hero units (as samus-breakables builds it); New as SOMA (Aria's own hero), Aria's room request into 00-05 (the
merman room's soul canister, cvaos sub_08044840), Soma walked to it and swinging until it breaks (samus_breakables
hit_one). From the frame before the break, per frame: every entity of Aria's pickup and effect pool (0x49-0xCF:
update, place, state, counters, cell, the soul's angle, turn and speed), the player's place, every OAM entry, the
OBJ palette rows the entries use, Aria's music players' song ids (gSongTable), the game's frame counter and whether
the keys move him (MOVE=LEFT holds LEFT from the break on). Screenshots at chosen frames. Writes
build/soma-pickups/canister-break/<tag>/break.json and PNGs; prints a summary. Nothing of the ROM is written
anywhere else.

    MOVE=none python3 tools/spikes/soma-pickups/canister_break.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_breakables as SB  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
POOL = list(range(0x10, 0x1B)) + list(range(0x49, 0xD0))
INFO = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]
SONGS = 0x0827CD38
CANISTER = 0x08044840
FRAMES = int(os.environ.get("FRAMES", "300"))
SHOTS = {0, 1, 2, 4, 6, 8, 10, 12, 16, 20, 24, 30, 36, 42, 48, 56, 64, 80, 100, 130, 160, 200, 260}
DIMS = {0: ([8, 16, 32, 64], [8, 16, 32, 64]), 1: ([16, 32, 32, 64], [8, 8, 16, 32]),
        2: ([8, 8, 16, 32], [16, 32, 32, 64])}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def u32(d, o):
    return int.from_bytes(d[o:o + 4], "little")


def oam_list(oam):
    out = []
    for i in range(128):
        a0, a1, a2 = (oam[i * 8 + k] | oam[i * 8 + k + 1] << 8 for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200:
            continue
        sh, sz = a0 >> 14, a1 >> 14
        out.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "w": DIMS[sh][0][sz], "h": DIMS[sh][1][sz],
                    "tile": a2 & 0x3FF, "pal": a2 >> 12, "prio": (a2 >> 10) & 3, "hf": (a1 >> 12) & 1,
                    "vf": (a1 >> 13) & 1, "aff": (a0 >> 8) & 1, "mode": (a0 >> 10) & 3})
    return out


def main():
    move = os.environ.get("MOVE", "none")
    tag = "move-" + move.lower() + ("-new" if os.environ.get("NEW") == "1" else "")
    out = os.path.join(TOOLS, "..", "build", "soma-pickups", "canister-break", tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-pickups"))
    opts = dict(C.base_opts("mars-demo"))
    opts.update(W.starts())
    img, _ = C.build_variant("canister-break", units="all", front_end=True, hero_screen=True, hero_units=True,
                             links=W.LINKS, **opts)
    rom = open(img, "rb").read()
    delta = layout.load().aria_delta
    tab = SONGS + delta - 0x08000000
    ids = {u32(rom, tab + 8 * i): i for i in range(495)}
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    P = []
    p = AP.Play(t, P)
    rows = []
    res = {"move": move}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        p.run(90)
        ok = SB.to_room(p, t, False, (0, 5), (215, 300))
        res["entered"] = ok
        can = [e for e in POOL if (t.read(P0 + e * SLOT, 32) & ~1) - delta == CANISTER]
        res["canister_slot"] = can
        if not can:
            raise SystemExit("no canister in 00-05: %r" % P)
        a = P0 + can[0] * SLOT
        if os.environ.get("NEW") == "1":                # Soma does not own the canister's soul (ability 0)
            b = t.read(0x0201325C + 0x136, 8)
            t.write(0x0201325C + 0x136, 8, b & 0xF0)
            res["cleared_owned"] = [b, t.read(0x0201325C + 0x136, 8)]
        cd = t.mem(a, SLOT)
        res["canister"] = {"x": s32(u32(cd, 0x40)) / 65536, "y": s32(u32(cd, 0x44)) / 65536,
                           "kind": cd[0x36], "soul": cd[0x32] | cd[0x33] << 8, "b5c": cd[0x5C], "b5a": cd[0x5A],
                           "raw": cd.hex()}
        # walk and swing until it breaks (state +0x0A goes to 1)
        for k in range(200):
            if t.read(a + 0x0A, 8) or not t.read(a, 32):
                break
            dx = AP.AC.sx(t.read(a + 0x42, 16)) - AP.AC.sx(t.read(P0 + 0x42, 16))
            side = "RIGHT" if dx > 0 else "LEFT"
            fire = (k % 8) < 2
            if abs(dx) > 14:
                t.keys(side + "+B" if fire else side)
            else:
                t.keys(side + "+B" if fire else side)
            t.run(1)
        res["break_after"] = k
        t.keys(move if move != "none" else "none")
        for f in range(FRAMES):
            pool = t.mem(P0 + 0x10 * SLOT, SLOT * 11) + t.mem(P0 + 0x49 * SLOT, SLOT * 0x87)
            pl = t.mem(P0, SLOT)
            oam = t.mem(0x07000000, 1024)
            mus = [(t.read(INFO[q], 32), t.read(INFO[q] + 4, 32)) for q in range(8)]
            ents = []
            for j, e in enumerate(POOL):
                d = pool[j * SLOT:(j + 1) * SLOT]
                upd = u32(d, 0)
                if not upd:
                    continue
                ents.append({"slot": e, "upd": "0x%08X" % ((upd & ~1) - delta if upd >= 0x08800000 else upd & ~1),
                             "x": s32(u32(d, 0x40)) / 65536, "y": s32(u32(d, 0x44)) / 65536,
                             "sx": s16(d[0x42] | d[0x43] << 8), "sy": s16(d[0x46] | d[0x47] << 8),
                             "a": d[0x0A], "d": d[0x0D], "f": d[0x0F], "b36": d[0x36], "b5a": d[0x5A],
                             "b5c": d[0x5C], "b58": d[0x58], "b59": d[0x59], "b6d": d[0x6D], "b6e": d[0x6E],
                             "w18": s32(u32(d, 0x18)), "w1c": s32(u32(d, 0x1C)), "w20": s32(u32(d, 0x20)),
                             "vx": s32(u32(d, 0x48)) / 65536, "vy": s32(u32(d, 0x4C)) / 65536})
            rows.append({"f": f, "frame": t.read(0x02000000, 32), "ents": ents,
                         "player": {"x": s32(u32(pl, 0x40)) / 65536, "y": s32(u32(pl, 0x44)) / 65536,
                                    "sx": s16(pl[0x42] | pl[0x43] << 8), "sy": s16(pl[0x46] | pl[0x47] << 8)},
                         "oam": oam_list(oam),
                         "songs": [ids.get(h, "0x%X" % h) if h else 0 for h, _ in mus],
                         "status": ["0x%08X" % s for _, s in mus]})
            if f in SHOTS:
                t.shot(os.path.join(out, "f%03d.png" % f))
            if f == 0:
                res["obj_pal"] = t.mem(0x05000200, 512).hex()
            t.run(1)
        res["obj_pal_end"] = t.mem(0x05000200, 512).hex()
        res["vram"] = t.mem(0x06010000, 0x8000).hex()
    finally:
        t.close()
    res["rows"] = rows
    res["problems"] = P
    with open(os.path.join(out, "break.json"), "w") as fh:
        json.dump(res, fh)
    print("canister", {k: v for k, v in res["canister"].items() if k != "raw"}, "broke after", res["break_after"])
    seen = {}
    prev_songs = None
    for r in rows:
        for e in r["ents"]:
            s = seen.setdefault((e["slot"], e["upd"]), [r["f"], r["f"]])
            s[1] = r["f"]
        if r["songs"] != prev_songs:
            print("f%3d songs %s" % (r["f"], r["songs"]))
            prev_songs = r["songs"]
    for (slot, upd), (f0, f1) in sorted(seen.items(), key=lambda kv: kv[1][0]):
        print("slot 0x%02X %s frames %d-%d" % (slot, upd, f0, f1))
    print("problems", P)


if __name__ == "__main__":
    main()
