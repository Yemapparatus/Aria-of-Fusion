#!/usr/bin/env python3
"""soma-souls spike (research only, round 6's playtest batch, lane O-c): the Waiter Skeleton's dish on Aria's breakable
floor, as Aria runs it (docs/design/m8-soma-souls.md 42). The soma-combat lab's image: New as Soma, a room by Aria's
room request (default 04-04, whose floor at room (112, 976) is breakable wall entry 11, 80 x 32 px), the soul worn
(byte 19), UP+B; per frame the wall entity's HP (+0x34), state (+0x0A), flags (+0x59) and update, the dish's entity
(place, speed, state, count +0x0D), the red souls' hit wait (gEwramData + 0x1307D) and how many bytes of Aria's box
bitmap are solid. Writes build/soma-combat/curry-<tag>/curry.json (numbers and pointers only, no ROM bytes).
The defaults are 42.10's run (`r40`): he lands on the ledge left of the floor and throws right, the dish lands on the
breakable floor; `--hp 0` the same with the wall's HP 0 first (it breaks on the landing frame).

    python3 tools/spikes/soma-souls/curry_aria.py TAG [--room 4,4] [--at 40,900] [--dir RIGHT] [--frames 240]
                                                      [--hp N] [--soul 19] [--swing]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

WALL_UPDATE = 0x0805008C        # special object 8 (m5-samus-walls.md 1)
DISH_UPDATE = 0x08025784        # the shared thrower (Skill_Skeleton_..._BomberArmor_Use, 7.7)
RED_WAIT = 0x02000000 + 0x1307D  # the red souls' hit wait (42.8)
BITMAP, BITMAP_LEN = 0x0200F0C0, 0x400
HITBOXES = 0x03001A58
A_SECTOR_ROOM, A_CAM_X, A_CAM_Y = 0x0200009E, 0x0200A09A, 0x0200A09E   # (demo_world.py, aria_crossing.py)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--room", default="4,4")
    ap.add_argument("--at", default="40,900")
    ap.add_argument("--dir", default="RIGHT")
    ap.add_argument("--face", type=int, default=2, help="frames of DIR before standing still")
    ap.add_argument("--frames", type=int, default=240)
    ap.add_argument("--hp", type=int, default=-1, help="the wall's HP set to this before the throw (-1: as is)")
    ap.add_argument("--soul", type=int, default=19)
    ap.add_argument("--swing", action="store_true", help="B (his weapon) instead of UP+B, every 30 frames")
    ap.add_argument("--settle", type=int, default=60)
    a = ap.parse_args()
    sec, rm = (int(v) for v in a.room.split(","))
    x, y = (int(v) for v in a.at.split(","))
    lab = L.Lab("curry-" + a.tag, None, variant="lab-spear")
    t = lab.t
    delta = lab.delta
    out = {"room": [sec, rm], "at": [x, y], "dir": a.dir, "soul": a.soul, "rows": []}
    try:
        lab.new_soma()
        aria_room_request(t, sec, rm, x, y)
        t.run(30)
        for _ in range(150):
            t.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        t.run(a.settle)
        lab.equip(red=a.soul)
        t.write(L.ARIA_PLAYER + 0x24, 16, 200)
        t.write(L.A_MP, 16, 200)
        wall = None
        for e in range(0x1B, 0x49):
            if (t.read(L.ENT + e * 0x84, 32) & ~1) - delta == WALL_UPDATE:
                wall = L.ENT + e * 0x84
                out["wall_slot"] = e
                break
        if wall is not None:
            hb = t.read(wall + 0x73, 8)
            tab = t.read(HITBOXES, 32)
            out["wall"] = {"hp": t.read(wall + 0x34, 16), "x": t.read(wall + 0x42, 16), "y": t.read(wall + 0x46, 16),
                           "var30": t.read(wall + 0x30, 16), "id32": t.read(wall + 0x32, 16), "box_index": hb,
                           "box": [t.read(tab + hb * 8 + k * 2, 16) for k in range(4)] if tab else None}
            if a.hp >= 0:
                t.write(wall + 0x34, 16, a.hp)
        r = lab.aria_row()
        out["soma"] = [r["x"], r["y"]]
        sr = t.read(A_SECTOR_ROOM, 16)
        out["in_room"] = [sr & 0xFF, sr >> 8]
        out["cam"] = [t.read(A_CAM_X, 16), t.read(A_CAM_Y, 16)]
        t.keys(a.dir)
        t.run(a.face)
        t.keys("none")
        t.run(20)
        t.shot(os.path.join(lab.out, "before.png"))
        r = lab.aria_row()
        out["soma_throw"] = [r["x"], r["y"]]
        press = "B" if a.swing else "UP+B"
        for f in range(a.frames):
            k = press if (f % 30 < 3 if a.swing else f < 3) else "none"
            t.keys(k)
            t.run(1)
            row = {"f": f, "keys": k, "red_wait": t.read(RED_WAIT, 8)}
            if wall is not None:
                row["wall"] = {"upd": t.read(wall, 32) != 0, "hp": t.read(wall + 0x34, 16),
                               "st": t.read(wall + 0x0A, 8), "f59": t.read(wall + 0x59, 8),
                               "d": t.read(wall + 0x0D, 8), "x": t.read(wall + 0x42, 16),
                               "y": t.read(wall + 0x46, 16)}
            dish = []
            for i in range(1, 64):
                b = t.mem(L.ENT + i * 0x84, 0x84)
                upd = int.from_bytes(b[0:4], "little")
                if upd and (upd & ~1) - delta == DISH_UPDATE:
                    rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0  # noqa: E731
                    dish.append({"slot": i, "x": rd(0x40), "y": rd(0x44), "vx": rd(0x48), "vy": rd(0x4C),
                                 "st": b[0x0A], "b": b[0x0B], "d": b[0x0D], "f59": b[0x59], "box": b[0x73]})
            row["dish"] = dish
            bm = bytes(t.mem(BITMAP, BITMAP_LEN))
            row["bitmap_solid"] = sum(1 for v in bm if v)
            r = lab.aria_row()
            row["soma"] = [r["x"], r["y"]]
            out["rows"].append(row)
            if f in (5, 40, 120, 160):
                t.shot(os.path.join(lab.out, "f%03d.png" % f))
    finally:
        lab.close()
    lab.save("curry.json", out)
    print("room", out.get("in_room"), "cam", out.get("cam"))
    print("wall", out.get("wall_slot"), out.get("wall"), "soma", out.get("soma"), "at throw", out.get("soma_throw"))
    prev = None
    for row in out["rows"]:
        w = row.get("wall") or {}
        key = (w.get("hp"), w.get("st"), w.get("f59"), w.get("upd"), row["bitmap_solid"],
               tuple((d["st"], d["b"], round(d["vx"], 2), round(d["vy"], 2)) for d in row["dish"]))
        if key != prev:
            print(row["f"], "wall", w, "wait", row["red_wait"], "solid", row["bitmap_solid"],
                  [(d["slot"], round(d["x"], 2), round(d["y"], 2), d["vx"], d["vy"], d["st"], d["b"], d["d"])
                   for d in row["dish"]], "soma", row["soma"])
        prev = key


if __name__ == "__main__":
    main()
