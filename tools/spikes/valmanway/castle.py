#!/usr/bin/env python3
"""Spike (research only): Valmanway (Aria's weapon 58, class 5) in the castle, frame by frame, and the same inputs on
the station (the lead, 2026-11-21: "Valmanway should be in the pool as well and playable"; m8-soma-weapons.md 20).

    python3 tools/spikes/valmanway/castle.py [vanilla|mars-demo] [TAG]
        RUNS="tap crouch air hold mash walk right turn stand" (default all) WEAPON=58 (another weapon to compare)
        DEFINES="SOMA_PROF=1 SOMA_PROF_BURN=70" (unit defines: the frame margin, m8-soma-weapons.md 20.3)

The image and the hand-overs are soma-weapon-gfx's. In the castle (03-23, Aria's own Soma) and then on the station
(Sector 1's tube room; the air run in the save room), each run from standing still, facing left:
  tap     B for 2 frames;              crouch  DOWN held, DOWN+B for 2 frames;
  air     A held 6 frames, then A+B for 2 frames, A let go;
  hold    B held 40 frames;            mash    B pressed 2 frames in every 4, 40 frames;
  walk    LEFT held throughout, B for 2 frames;         right  as tap, facing right;
  turn    as tap, RIGHT held frames 4-6 (he turns under it); stand  crouched at the press, standing from frame 4.
Per frame from the press (FRAMES): in the castle his state (+0x0A), animation (index of Aria's list), its entry and
tick, his flags (+0x10, bit 0x20 the attack), his place, the weapon entity (gEwramData +0x1311C: its state, sprite frame
+0x65, place, its attack box relative to his place as soma_swing.aria_frame reads it); on the station soma_swing's
station_frame (his drawn animation, the attack state, struct Ws's box); in both the weapon's picture
(soma_weapon_gfx.frame: pixels relative to his body's first entry) and its entries. Writes
build/valmanway/<base><TAG>/castle.json, screenshots of tap's and crouch's frames 0-17 in each world, and the two
pictures side by side (pic-<run>-<frame>.png: the castle left, the station right).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "death-sickle"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import soma_weapon_gfx as G  # noqa: E402
from emu_checks import soma_swing as S  # noqa: E402
import layout  # noqa: E402
import capture as CA  # noqa: E402

SAVE_ROOM = 0x0003
FRAMES = int(os.environ.get("FRAMES", "48"))
ALL = "tap crouch air hold mash walk right turn stand"
SHOTS = 18


def keys_for(run, f):
    if run == "tap" or run == "right":
        return "B" if f < 2 else "none"
    if run == "crouch":
        return "DOWN+B" if f < 2 else "DOWN"
    if run == "air":
        return "A+B" if f < 2 else "none"
    if run == "hold":
        return "B" if f < 40 else "none"
    if run == "mash":
        return "B" if f < 40 and f % 4 < 2 else "none"
    if run == "walk":
        return "LEFT+B" if f < 2 else "LEFT"
    if run == "turn":           # he turns round while it is out
        return "B" if f < 2 else "RIGHT" if 4 <= f < 7 else "none"
    if run == "stand":          # crouched when it begins, standing from frame 4
        return "DOWN+B" if f < 2 else "DOWN" if f < 4 else "none"
    raise ValueError(run)


def lead_in(t, run):
    if run in ("crouch", "stand"):
        t.keys("DOWN")
        t.run(30)
    elif run == "air":
        t.keys("A")
        t.run(6)
    elif run == "walk":
        t.keys("LEFT")
        t.run(10)
    else:
        t.run(2)


def castle_row(t, ptrs):
    r = S.aria_frame(t, ptrs)
    e = t.mem(G.ENT, 0x84)
    r["flags"] = struct.unpack_from("<I", e, 0x10)[0]
    r["his"] = list(struct.unpack_from("<ii", e, 0x40))
    wp = t.read(S.WEAPON_ENT, 32)
    if 0x02000000 <= wp < 0x02040000:
        w = t.mem(wp, 0x84)
        r["went"] = {"state": w[0x0A], "frame": w[0x65], "place": list(struct.unpack_from("<ii", w, 0x40)),
                     "nobox": w[0x72] & 2, "flip": w[0x58] & 0x40}
    return r


def swing(t, world, run, ptrs, out):
    rows = []
    lead_in(t, run)
    for f in range(FRAMES):
        t.keys(keys_for(run, f))
        t.run(1)
        r = G.frame(t, world)
        r["px"] = {"%d,%d" % k: v for k, v in r["px"].items()}
        ents = G.oam(t.mem(G.OAM, 1024))
        body = [o for o in ents if (o["tile"] == 0x390 if world == "aria" else
                                    o["tile"] == 0 and o["shape"] == 1 and o["size"] == 3 and not o["affine"])]
        wpn = [o for o in ents if (0x200 <= o["tile"] < 0x390 if world == "aria" else 0x10 <= o["tile"] < 0x40)
               and o["pal"] == 1]
        if body:
            r["ents"] = [(o["x"] - body[0]["x"], o["y"] - body[0]["y"], o["shape"], o["size"], o.get("hflip"),
                          o.get("vflip")) for o in wpn]
        r["sw"] = castle_row(t, ptrs) if world == "aria" else S.station_frame(t)
        if run in ("tap", "crouch") and f < SHOTS:
            t.shot(os.path.join(out, "%s-%s-%02d.png" % (world, run, f)))
        rows.append(r)
    t.keys("none")
    t.run(60)
    return rows


def main():
    base = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "vanilla" else None
    tag = sys.argv[2] if len(sys.argv) > 2 else ""
    runs = os.environ.get("RUNS", ALL).split()
    wid = int(os.environ.get("WEAPON", "58"))
    defines = {}
    for d in os.environ.get("DEFINES", "").split():
        k, _, v = d.partition("=")
        defines[k] = int(v, 0) if v else 1
    out = os.path.join(ROOT, "build", "valmanway", (base or "vanilla") + tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(out, "test"))
    img, _ = C.build_variant("valmanway" + C.base_suffix(base) + tag, units="all", front_end=True, hero_screen=True,
                             hero_units=True, test_hooks="hero-probe", defines=defines or None, **C.base_opts(base))
    delta = layout.load().aria_delta
    aria, station = {}, {}
    t = F.tracer(img, out)

    def exit_to(to):
        for i, a in enumerate((G.NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, G.CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    def to_station(block, arrival, step):
        rec = G.soma_record(bytes(block))
        for i in range(0, len(rec), 4):
            t.write(G.HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        F.probe(t, G.CMD_HERO_WRITE, G.SOMA)
        exit_to(arrival)
        for f in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                break
        t.run(40)
        if step:
            t.keys("RIGHT")
            t.run(40)
            t.keys("none")
        t.run(30)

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
        lst = t.mem(S.ANIM_LIST + delta, 4 * 128)
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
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
        t.run(60)
        t.keys("none")
        t.run(30)
        for k, run in enumerate(["warm"] + runs):
            w = 0 if run == "warm" else wid
            for _ in range(10):
                t.write(G.A_WEAPON_INV + w, 8, 1)
                t.write(G.A_WEAPON, 8, w)
                t.run(3)
                if t.read(G.A_WEAPON, 8) == w:
                    break
            t.keys("RIGHT" if run in ("right", "walk") else "LEFT")
            t.run(3 if run != "walk" else 12)       # (walk: back to the right before walking left)
            t.keys("none")
            t.run(40)
            rows = swing(t, "aria", "tap" if run == "warm" else run, ptrs, out)
            if k:
                aria[run] = rows
        block = bytearray(t.mem(G.ARIA_PLAYER, 0x190))
        block[0x0C] = wid
        block[0x58 + wid] = 1
        to_station(block, G.TUBE, True)
        for run in runs:
            if run == "air":
                continue
            t.write(G.W_WEAPON, 8, wid)
            t.keys("RIGHT")
            t.run(6 if run != "walk" else 16)
            t.keys("none")
            t.run(20)
            if run != "right":
                t.keys("LEFT")
                t.run(3)
                t.keys("none")
            t.run(40)
            station[run] = swing(t, "fusion", run, None, out)
        if "air" in runs:
            to_station(block, SAVE_ROOM, False)
            t.write(G.W_WEAPON, 8, wid)
            t.keys("RIGHT")
            t.run(12)
            t.keys("none")
            t.run(20)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(40)
            station["air"] = swing(t, "fusion", "air", None, out)
    finally:
        t.close()

    for run in runs:
        a, s = aria[run], station[run]
        bad = [f for f in range(FRAMES) if a[f]["px"] != s[f]["px"]]
        print("%-6s castle drew %2d frames, station %2d; pictures differ on %d frames %r" % (
            run, sum(1 for r in a if r["px"]), sum(1 for r in s if r["px"]), len(bad), bad[:10]))
        for f in range(min(FRAMES, 30)):
            sa, ss = a[f]["sw"], s[f]["sw"]
            print("   f%2d castle st %2d anim %-4s e%d t%d atk %d went %-40s box %-22s | station anim %-4s atk %d box %s" % (
                f, sa["state"], sa["anim"], sa["entry"], sa["tick"], (sa["flags"] >> 5) & 1,
                sa.get("went") and "st%d fr%d nobox%d" % (sa["went"]["state"], sa["went"]["frame"],
                                                         sa["went"]["nobox"]), sa["box"], ss["anim"],
                ss["attacking"], ss["box"]))
        for f in range(min(FRAMES, SHOTS)):
            CA.side_by_side(os.path.join(out, "pic-%s-%02d.png" % (run, f)), [a[f]["px"], s[f]["px"]])
    with open(os.path.join(out, "castle.json"), "w") as fh:
        json.dump({"aria": aria, "station": station}, fh)


if __name__ == "__main__":
    main()
