"""Spike (lane PA; docs/design/m15-playtest-castle.md 2): Samus's Screw Attack against an Aria entity.

The lead (2026-11-22): "The game crashed when I killed an Arc demon in the top galamoth room with Screw Attack", and
"Tried to screw attack the spinning disc in the manticore room and crashed the game".

On the demo image: New as Soma, 00-14's statue, Swap: Samus. Then Aria's room request into ROOM (sector-room) at
(X, Y), the Screw Attack bit given (gEquipment+0x0C bit 3), and spin jumps toward the first entity whose Aria enemy id
(type 1, +0x36) or update address matches TARGET; HP=n sets the target's HP after it appears. Prints each frame
where Aria's frame counter stops, the entity, and screenshots.

    cd tools && ROOM=04-00 X=150 Y=150 TARGET=enemy:0x48 HP=1 python3 spikes/pa-castle/screw.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_statue as S  # noqa: E402
from emu_checks import statue_twice as ST  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

SB = 0x02035800
EQ = SB + 0x1310
POSE = SB + 0x1245
A_FRAME = 0x02000000
ENT = 0x020004E4


def ents(t):
    out = []
    for i in range(0x1B, 0xD0):
        e = ENT + 0x84 * i
        u = t.read(e, 32)
        if u:
            out.append({"slot": i, "upd": "0x%08X" % u, "id": t.read(e + 0x36, 8), "hp": t.read(e + 0x34, 16),
                        "x": ST._sx(t.read(e + 0x42, 16)) + t.read(0x0200A09A, 16),
                        "y": ST._sx(t.read(e + 0x46, 16)) + t.read(0x0200A09E, 16),
                        "hand": "0x%08X" % t.read(e + 0x80, 32), "b72": t.read(e + 0x72, 8)})
    return out


def main():
    sec, rm = (int(v) for v in os.environ.get("ROOM", "04-00").split("-"))
    x0, y0 = int(os.environ.get("X", "150")), int(os.environ.get("Y", "150"))
    target = os.environ.get("TARGET", "enemy:0x48")
    hp = os.environ.get("HP")
    tag = os.environ.get("TAG", "%02d-%02d" % (sec, rm))
    C.set_out(os.path.join(projconfig.BUILD, "pa-castle", "spike"))
    P = []
    if os.environ.get("DEFINE"):
        opts = dict(W.starts())
        opts["defines"] = {os.environ["DEFINE"]: 1}
        img, info = C.build_variant("screw-" + os.environ["DEFINE"], units="all", front_end=True, hero_screen=True,
                                    hero_units=True, links=W.LINKS, **opts)
    else:
        img, info = S.image()
    if os.environ.get("IMG"):           # another image (a seed's), with the build info of the bundle it came from
        img = os.environ["IMG"]
        info = json.load(open(os.environ["IMG_INFO"]))
    out = C.out_dir("screw-" + tag)
    s = Session(out, "X", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {"target": target}
    L = C.layout.load()

    def is_target(e):
        k, v = target.split(":")
        if k == "enemy":
            return e["id"] == int(v, 0) and int(e["hp"]) > 0 and e["upd"] != "0x00000000"
        return (int(e["upd"], 16) & ~1) == (L.to_combined("aria", int(v, 0)) & ~1)

    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(30)
        ST.walk_to_statue(p)
        S.open_dialogue(p)
        if os.environ.get("START_WATCH"):
            t.cmd("watch " + os.environ["START_WATCH"] + " " + os.path.join(out, "start.txt"))
        S.swap(p, "swap", P)
        p.run(30)
        t.write(EQ + 0x0C, 8, t.read(EQ + 0x0C, 8) | 0x08 | 0x04)
        t.write(EQ + 2, 16, 900)
        t.write(EQ, 16, 900)
        cy = max(0, y0 - 100)
        ptr = aria_room_request(t, sec, rm, x0, y0 - cy)
        t.write(0x020003FC, 32, cy << 16)
        p.until(lambda r: r["a_room"] == ptr, 600)
        res["room_in"] = W.a_room(t)
        p.aria_ctl(1200)
        t.shot(os.path.join(out, "0-arrive.png"))
        p.run(int(os.environ.get("SETTLE", "40")))
        res["room_40"] = W.a_room(t)
        res["ents0"] = ents(t)
        if os.environ.get("START_WATCH"):
            t.cmd("watch off")
        with open(os.path.join(out, "iwram0.bin"), "wb") as fh:
            fh.write(t.mem(0x03000000, 0x8000))
        if os.environ.get("EARLY_WATCH"):
            t.cmd("watch " + os.environ["EARLY_WATCH"] + " " + os.path.join(out, "early.txt"))
        t.shot(os.path.join(out, "0-room.png"))
        stalls, f0, hits = [], t.read(A_FRAME, 32), 0
        for k in range(int(os.environ.get("TRIES", "12"))):
            es = [e for e in ents(t) if is_target(e)]
            if not es:
                res["gone_after_try"] = k
                break
            e = es[0]
            if hp:
                t.write(ENT + 0x84 * e["slot"] + 0x34, 16, int(hp))
            hx = W.a_x(t)
            d = "RIGHT" if e["x"] > hx else "LEFT"
            p.keys(d)
            p.run(6)
            p.keys(d + "+A")
            poses = set()
            for i in range(40):
                p.run(1)
                poses.add(t.read(POSE, 8))
                f1 = t.read(A_FRAME, 32)
                if f1 == f0:
                    stalls.append(p.frame())
                f0 = f1
            p.keys("none")
            p.run(30)
            res.setdefault("tries", []).append({"target": e, "hero_x": hx, "poses": sorted(poses)})
            t.shot(os.path.join(out, "try-%d.png" % k))
        if os.environ.get("EARLY_WATCH"):
            t.cmd("watch off")
        samp = []
        for k in range(12):
            p.run(10)
            samp.append([t.read(A_FRAME, 32), t.read(0x02000064, 8), t.read(POSE, 8), t.read(SB + 0x11EE, 8),
                         t.read(ENT + 0x84 * 28 + 0x34, 16), t.read(ENT + 0x84 * 28 + 0xA, 8),
                         "0x%08X" % t.read(ENT + 0x84 * 28, 32), t.read(0x0203B000 + 0xCC, 8), t.read(0x0203B000 + 0xCD, 8)])
        res["samples"] = samp
        with open(os.path.join(out, "iwram.bin"), "wb") as fh:
            fh.write(t.mem(0x03000000, 0x8000))
        if os.environ.get("WATCH"):
            t.cmd("watch " + os.environ.get("WATCH_RANGE", "0x02000000 0x04000000") + " " + os.path.join(out, "watch.txt"))
            p.run(3)
            t.cmd("watch off")
        res["stalls"] = stalls[:40]
        res["n_stalls"] = len(stalls)
        res["ents1"] = ents(t)
        res["weapons"] = {"contact_hits": t.read(0x0203DD14, 32), "last_type": "0x%X" % t.read(0x0203DD30, 16)}
        res["vec"] = "0x%08X" % t.read(0x03007FFC, 32)
        t.shot(os.path.join(out, "end.png"))
    finally:
        res["problems"] = P
        try:
            r = s.close()
            res["violations"] = r["violations"]
        except Exception as ex:  # noqa: BLE001
            res["close_error"] = repr(ex)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
