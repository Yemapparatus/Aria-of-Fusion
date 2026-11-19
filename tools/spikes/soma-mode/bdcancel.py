#!/usr/bin/env python3
"""soma-mode spike (research only, lane E round 3, docs/design/m8-soma-engine-r3.md): does a back-dash cancel a swing in
Aria, and how? The soma-combat lab's image: New as Soma, a hand-over to the castle room 03-23 (arrival 0x8001), the
back-dash's ability soul given (Aria's ability soul 0: owned in the low nibble of player block +0x136, switched on by
bit 0 of +0x13A, as tools/spikes/backdash/moves.py gives it), the weapon put in his hands (Aria's equipped-weapon byte).
For every press frame K asked for: he is walked to the same place facing left, then B (or DOWN+B, A then A+B, UP+B) is
pressed on frame 0 and held 2 frames, and L is pressed alone on frame K (one frame, with the stance's own keys); per
frame from the press: his state (player entity +0x0A), flags (+0x10), animation (an index of Aria's list), entry, tick,
place in the room (entity +0x40 plus the camera) and speed, the weapon entity (gEwramData + 0x1311C) and its attack box
as Aria's overlap test reads it (as tools/emu_checks/soma_swing.py), and the weapon's OAM entries (tiles 0x200-0x38F in
palette row 1, as tools/emu_checks/soma_weapon_gfx.py tells them).

    python3 tools/spikes/soma-mode/bdcancel.py WEAPON STANCE K0 K1 [TAG]
        WEAPON  Aria's weapon index (3 Short Sword, 5 Whip Sword, 10 Mystletain, 27 Bamboo Sword, 34 Hammer,
                40 Rapier, 45 Lance, 50 Cestus, 55 Handgun)
        STANCE  ground | crouch | air | throw (UP+B: the red soul of a new Soma, the Winged Skeleton) | dash (a back-dash
                first, then B on frame K of it: does a swing start during a back-dash?) | bdl (B and L on frame 0,
                then L again on frame K) | upl (B, then UP+L on frame K) | dbl (a back-dash, B on its frame BDC_B
                (environment, default 3), L again on frame K) | dashup (a back-dash, UP+B on frame K of it)
        K0 K1   the press frames of L tried, K0 .. K1 inclusive (-1: no L, the plain swing)
Writes build/soma-combat/bdc-<tag>/bdc.json. One tracer session (keep a session under about 40 trials).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

WEAPON_ENT = 0x0201311C           # cvaos gEwramData->unk_13110.unk_1311C[0]: his weapon entity, 0 none
BOXES = 0x03001A58                # Aria's box table (8 bytes by an entity's +0x73)
CAM_X = 0x0200A09A                # the camera's x (tools/spikes/backdash/bd_lib.py)
ABIL_OWN, ABIL_ON = L.ARIA_PLAYER + 0x136, L.ARIA_PLAYER + 0x13A
SND_INFO = [0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320]     # players 2-6' info (sound_probe.py)


def frame(t, ptrs):
    e = t.mem(L.ENT, 0x84)
    cam = t.read(CAM_X, 16)
    a = int.from_bytes(e[0x68:0x6C], "little")
    px, py = struct.unpack_from("<h", e, 0x42)[0], struct.unpack_from("<h", e, 0x46)[0]
    row = {"state": e[0x0A], "flags": "%08X" % int.from_bytes(e[0x10:0x14], "little"),
           "anim": ptrs.index(a) if a in ptrs else None, "entry": e[0x6E], "tick": e[0x6F],
           "x": int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0 + cam,
           "vx": int.from_bytes(e[0x48:0x4C], "little", signed=True) / 65536.0,
           "flip": e[0x58], "went": 0, "box": None}
    wp = t.read(WEAPON_ENT, 32)
    if 0x02000000 <= wp < 0x02040000:
        row["went"] = 1
        w = t.mem(wp, 0x84)
        if not w[0x72] & 2:
            bx, by, bw, bh = struct.unpack_from("<bbBB", t.mem(BOXES + 8 * w[0x73], 4))
            ex, ey = struct.unpack_from("<h", w, 0x42)[0], struct.unpack_from("<h", w, 0x46)[0]
            if bw > 1 and bh > 1:
                x0 = ex - bx - bw + 1 if w[0x58] & 0x40 else ex + bx
                row["box"] = [x0 - px, x0 + bw - 1 - px, ey + by - py, ey + by + bh - 1 - py]
    oam = t.mem(0x07000000, 128 * 8)
    n = semi = vis = 0
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, 8 * i)
        if (a0 & 0x300) == 0x200:
            continue
        if (a0 & 0xFF) != 160:
            vis += 1                # entries not parked at y 160 (Aria parks its unused entries there)
        if 0x200 <= (a2 & 0x3FF) < 0x390 and (a2 >> 12) == 1:
            n += 1
        if (a0 >> 10) & 3 == 1:
            semi += 1               # semi-transparent entries (the back-dash's afterimages, if Aria draws them so)
    row["oam"] = n
    row["semi"] = semi
    row["vis"] = vis
    # Aria's music players 2-6 (tools/spikes/soma-mode/sound_probe.py): their song headers and status words
    row["snd"] = [t.read(a, 32) for a in SND_INFO] + [t.read(a + 4, 32) for a in SND_INFO]
    return row


DBL_B = int(os.environ.get("BDC_B", "3"))


def main():
    wid, stance, k0, k1 = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    tag = sys.argv[5] if len(sys.argv) > 5 else "w%d-%s-%d-%d" % (wid, stance, k0, k1)
    lab = L.Lab("bdc-" + tag, None, variant="lab-bdc")
    t = lab.t
    res = {"weapon": wid, "stance": stance, "trials": {}}
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        calm = 0
        for _ in range(1500):
            calm = calm + 1 if t.read(L.F.A_GS, 8) == 4 and t.mem(L.ENT, 0x84)[0x0A] == 0 else 0
            if calm >= 90:
                break
            t.run(1)
        t.write(ABIL_OWN, 8, (t.read(ABIL_OWN, 8) & 0xF0) | 1)
        t.write(ABIL_ON, 8, t.read(ABIL_ON, 8) | 1)
        x_arr = frame(t, lab.ptrs)["x"]
        res["arrival_x"] = x_arr
        x0 = x_arr - 100

        def goto(xt):
            t.keys("LEFT")
            for _ in range(300):
                if frame(t, lab.ptrs)["x"] <= xt:
                    break
                t.run(1)
            t.keys("RIGHT")
            for _ in range(300):
                if frame(t, lab.ptrs)["x"] >= xt - 2:
                    break
                t.run(1)
            t.keys("none")
            t.run(20)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(45)

        # warm-up swings (the first weapon written after the hand-over is often not taken: lane W's finding)
        for warm in range(2):
            for _ in range(10):
                lab.equip(wid)
                if t.read(L.A_WEAPON, 8) == wid:
                    break
            goto(x0)
            t.keys("B")
            t.run(2)
            t.keys("none")
            t.run(70)
        res["weapon_now"] = t.read(L.A_WEAPON, 8)
        res["abil"] = [t.read(ABIL_OWN, 8), t.read(ABIL_ON, 8)]
        for k in range(k0, k1 + 1):
            goto(x0)
            if stance == "crouch":
                t.keys("DOWN")
                t.run(30)
            elif stance == "air":
                t.keys("A")
                t.run(6)
            press = {"ground": "B", "crouch": "DOWN+B", "air": "A+B", "throw": "UP+B", "dash": "L", "bdl": "B",
                     "upl": "B", "dbl": "L", "dashup": "L"}[stance]
            hold = {"crouch": "DOWN"}.get(stance, "")
            second = {"dash": "B", "upl": "UP+L", "dashup": "UP+B"}.get(stance, "L")
            rows = []
            n = max(56, k + 34)
            for f in range(n):
                keys = [press] if f < 2 else ([hold] if hold else [])
                if f == 0 and stance == "bdl":
                    keys.append("L")        # B and L on the same frame, then L again on frame K
                if f == DBL_B and stance == "dbl":
                    keys.append("B")        # a back-dash, B on frame DBL_B of it, then L again on frame K
                if f == k:
                    keys.append(second)
                ks = "+".join(sorted(set("+".join(keys).split("+")) - {""}))
                t.keys(ks or "none")
                t.run(1)
                r = frame(t, lab.ptrs)
                r["f"] = f
                r["keys"] = ks
                rows.append(r)
            t.keys("none")
            t.run(50)
            res["trials"][k] = rows
            # a one-line summary: the attack state's frames, the back-dash animation's first frame, the weapon
            # entity's, box's and OAM entries' last frames, his travel by frame K + 3
            st1 = [r["f"] for r in rows if r["state"] == 1]
            bd = next((r["f"] for r in rows if r["anim"] == 21), None)
            went = [r["f"] for r in rows if r["went"]]
            box = [r["f"] for r in rows if r["box"]]
            oam = [r["f"] for r in rows if r["oam"]]
            j = min(max(k, 0) + 3, n - 1)
            print("K %3d: state1 %s..%s  anim21 from %s  weapon entity ..%s  box %s..%s  oam ..%s  x0 %.2f "
                  "dx(f%d) %.3f" % (k, st1[0] if st1 else None, st1[-1] if st1 else None, bd,
                                    went[-1] if went else None, box[0] if box else None, box[-1] if box else None,
                                    oam[-1] if oam else None, rows[0]["x"], j, rows[j]["x"] - rows[0]["x"]),
                  flush=True)
    finally:
        lab.close()
    img = open(lab.img, "rb").read()
    tab = 0x0827CD38 + lab.delta - 0x08000000            # Aria's song table (sound_probe.py SONGS)
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    for rows in res["trials"].values():
        for r in rows:
            r["snd"] = [ids.get(h, h) for h in r["snd"][:5]] + r["snd"][5:]
    out = os.path.join(L.OUT, "bdc-" + tag)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "bdc.json"), "w") as fh:
        json.dump(res, fh, indent=0)
    print("wrote", os.path.join(out, "bdc.json"))


if __name__ == "__main__":
    main()
