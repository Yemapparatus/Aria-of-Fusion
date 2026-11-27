"""Spike (lane PA; docs/design/m15-playtest-castle.md 2.1): Samus's Screw Attack through rooms full of enemies, for
the lead's "Many Screw Attack multi hit kills in the castle causing crashes" (2026-11-23).

On the image IMG (default: the demo image; a seed's with IMG and IMG_INFO): New as Soma, 00-14's statue, Swap; her
Screw Attack bit and 900 energy; then for each room of ROOMS (sector-room:x:y) Aria's room request with the camera on
the spot, and FRAMES frames of spin jumps right and left (46 frames each way). Per room: Aria's frames against
emulated ones, the longest run of emulated frames with Aria's frame counter standing still, the enemies alive before
and after, her contact hits, lane D's drop rolls and things made, entity slots in use, and whether her IWRAM code is
still the image's copy. A stall of 60 frames ends the room (a freeze).

    IMG=build/rando/1/seed1.gba IMG_INFO=build/rando/bundle/combined.json python3 tools/spikes/pa-castle/spree.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import statue_twice as ST  # noqa: E402
from emu_checks import swap_statue as S  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

SB = 0x02035800
EQ = SB + 0x1310
A_FRAME = 0x02000000
ENT = 0x020004E4
DEFAULT = "4-0:170:120,8-9:100:100,4-1:300:640,10-5:100:100,7-25:100:100,0-3:60:159"


def alive(t):
    n = 0
    for i in range(0x1B, 0xD0):
        e = ENT + 0x84 * i
        if t.read(e, 32) and ST._sx(t.read(e + 0x34, 16)) > 0 and t.read(e + 0x80, 32):
            n += 1
    return n


def used(t):
    return sum(1 for i in range(0xD0) if t.read(ENT + 0x84 * i, 32))


def main():
    C.set_out(os.path.join(projconfig.BUILD, "pa-castle", "spike"))
    P = []
    if os.environ.get("IMG"):
        img, info = os.environ["IMG"], json.load(open(os.environ["IMG_INFO"]))
    else:
        img, info = S.image()
    iw = info["units"]["samus"]["iwram"]
    iw0, iw1, load = int(iw["start"], 16), int(iw["end"], 16), int(iw["load"], 16)
    out = C.out_dir("spree-" + os.environ.get("TAG", "x"))
    s = Session(out, "X", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {"rooms": []}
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
        S.swap(p, "swap", P)
        p.run(30)
        for spec in os.environ.get("ROOMS", DEFAULT).split(","):
            rm, x, y = spec.split(":")
            sec, r = (int(v) for v in rm.split("-"))
            x, y = int(x), int(y)
            t.write(EQ + 0x0C, 8, t.read(EQ + 0x0C, 8) | 0x08 | (0x04 if os.environ.get("SPACE") else 0))
            t.write(EQ + 2, 16, 900)
            t.write(EQ, 16, 900)
            if os.environ.get("LUCK"):                 # Aria's luck (u16 0x020131F8): her kills drop far more often
                t.write(0x020131F8, 16, int(os.environ["LUCK"], 0))
            cy = max(0, y - 100)
            aria_room_request(t, sec, r, x, y - cy)
            t.write(0x020003FC, 32, cy << 16)
            p.run(30)
            p.aria_ctl(600)
            p.run(30)
            row = {"room": rm, "alive0": alive(t), "used0": used(t), "hits0": t.read(0x0203DD14, 32),
                   "rolls0": t.read(0x0203DCF4, 16), "made0": t.read(0x0203DCF6, 16)}
            f0, a0 = t.frame(), t.read(A_FRAME, 32)
            last, still, worst, n = a0, 0, 0, int(os.environ.get("FRAMES", "600"))
            for k in range(n):
                if os.environ.get("SPACE"):           # space-jumping screw across the room: A every 12 frames
                    d = "RIGHT" if (k // 150) % 2 == 0 else "LEFT"
                    p.keys(d + ("+A" if k % 12 < 6 else ""))
                else:
                    d = "RIGHT" if (k // 46) % 2 == 0 else "LEFT"
                    p.keys(d + ("+A" if k % 46 > 5 else ""))
                p.run(1)
                a = t.read(A_FRAME, 32)
                still = still + 1 if a == last else 0
                worst = max(worst, still)
                last = a
                if still >= 60:
                    break
            p.keys("none")
            p.run(30)
            row.update({"frames": t.frame() - f0, "aria": (t.read(A_FRAME, 32) - a0) & 0xFFFFFFFF,
                        "longest_still": worst, "froze": worst >= 60, "alive1": alive(t), "used1": used(t),
                        "hits": t.read(0x0203DD14, 32) - row.pop("hits0"),
                        "rolls": t.read(0x0203DCF4, 16) - row.pop("rolls0"),
                        "made": t.read(0x0203DCF6, 16) - row.pop("made0"),
                        "iwram_intact": t.mem(iw0, iw1 - iw0) == t.mem(load, iw1 - iw0),
                        "energy": t.read(EQ, 16), "game_room": list(ST.W.a_room(t))})
            t.shot(os.path.join(out, "%s.png" % rm))
            res["rooms"].append(row)
            print(json.dumps(row), flush=True)
            if row["froze"]:
                break
    finally:
        res["problems"] = P
        try:
            res["violations"] = s.close()["violations"]
        except Exception as ex:  # noqa: BLE001
            res["close_error"] = repr(ex)
        with open(os.path.join(out, "result.json"), "w") as fh:
            json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
