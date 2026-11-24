"""Spike (lane PA; docs/design/m15-playtest-castle.md 2.2): what an Aria enemy's slot looks like once its HP reaches 0,
and whether Samus's contact hits it again then.

The demo image (or IMG and IMG_INFO): New as Soma, 00-14's statue, Swap; her Screw Attack and Space Jump; for each
room of ROOMS (sector-room:x:y) Aria's room request with the camera on the spot, then FRAMES frames of space-jumping
Screw Attacks across it. Every frame each slot 0x1B-0xCF is read; a slot whose HP goes from above 0 to 0 or below is
followed: its update, hit handler, +0x0A state, +0x72 and +0x59 at that frame and 40 frames on, and every frame after
it in which her hit pass's last slot (CTL+0x47) is that slot and her contact hits (W32(0x14)) went up: a hit on a
dying entity.

    ROOMS=4-0:170:120 python3 tools/spikes/pa-castle/dying.py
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
ENT = 0x020004E4
HITS = 0x0203DD14
LAST = 0x0203B047


def snap(t, slot):
    e = ENT + 0x84 * slot
    return {"upd": "0x%08X" % t.read(e, 32), "hp": ST._sx(t.read(e + 0x34, 16)), "id": t.read(e + 0x36, 8),
            "hand": "0x%08X" % t.read(e + 0x80, 32), "st": t.read(e + 0x0A, 8), "b72": t.read(e + 0x72, 8),
            "b59": t.read(e + 0x59, 8), "b2d": t.read(e + 0x2D, 8)}


def main():
    C.set_out(os.path.join(projconfig.BUILD, "pa-castle", "spike"))
    P = []
    if os.environ.get("IMG"):
        img, info = os.environ["IMG"], json.load(open(os.environ["IMG_INFO"]))
    else:
        img, info = S.image()
    out = C.out_dir("dying-" + os.environ.get("TAG", "x"))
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
        for spec in os.environ.get("ROOMS", "4-0:170:120").split(","):
            rm, x, y = spec.split(":")
            sec, r = (int(v) for v in rm.split("-"))
            x, y = int(x), int(y)
            t.write(EQ + 0x0C, 8, t.read(EQ + 0x0C, 8) | (0x0C if os.environ.get("SPACE") else 0x08))
            t.write(EQ + 2, 16, 900)
            t.write(EQ, 16, 900)
            cy = max(0, y - 100)
            aria_room_request(t, sec, r, x, y - cy)
            t.write(0x020003FC, 32, cy << 16)
            p.run(30)
            p.aria_ctl(600)
            p.run(30)
            hp = {}
            dying, follow, again = {}, {}, []
            h0 = t.read(HITS, 32)
            for k in range(int(os.environ.get("FRAMES", "600"))):
                if os.environ.get("SPACE"):
                    p.keys(("RIGHT" if (k // 150) % 2 == 0 else "LEFT") + ("+A" if k % 12 < 6 else ""))
                else:
                    p.keys(("RIGHT" if (k // 46) % 2 == 0 else "LEFT") + ("+A" if k % 46 > 5 else ""))
                p.run(1)
                h1 = t.read(HITS, 32)
                last = t.read(LAST, 8)
                if h1 != h0 and last in dying and dying[last]["frame"] < k:
                    again.append({"slot": last, "frame": k, "after": k - dying[last]["frame"], "now": snap(t, last)})
                h0 = h1
                d = t.mem(ENT, 0x84 * 0xD0)
                for i in range(0x1B, 0xD0):
                    o = 0x84 * i
                    upd = int.from_bytes(d[o:o + 4], "little")
                    v = int.from_bytes(d[o + 0x34:o + 0x36], "little", signed=True)
                    if not upd:
                        hp.pop(i, None)
                        dying.pop(i, None)
                        continue
                    if hp.get(i, 0) > 0 and v <= 0 and i not in dying:
                        dying[i] = {"frame": k, "at": snap(t, i), "was": hp[i]}
                        follow[i] = k + 40
                    hp[i] = v
                    if i in follow and k == follow[i]:
                        dying[i]["later"] = snap(t, i)
            row = {"room": rm, "died": [dict(slot=i, **v) for i, v in dying.items()], "hit_again": again[:20],
                   "n_again": len(again)}
            res["rooms"].append(row)
            print(json.dumps(row), flush=True)
    finally:
        res["problems"] = P
        try:
            s.close()
        except Exception as ex:  # noqa: BLE001
            res["close_error"] = repr(ex)
        with open(os.path.join(out, "result.json"), "w") as fh:
            json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
