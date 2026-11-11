#!/usr/bin/env python3 -I
"""E2: the Aria half of the lead's example, measured in vanilla Aria.

Teleports Soma into Inner Quarters room 04-03 (the room on the far side of the Dance Hall transition room
03-23), walks left through door 04-03/d1 into transition room 03-23, then on into Dance Hall room 03-13.
Records what a cross-game arrival "as if through 04-03/d1" must reproduce: frames spent in the door
transition (MenuState 3), the player's screen position and the camera after arrival, sector bytes, and
screenshots. Uses the control savestate made by tools/spikes/soma-in-fusion/boot_aria.py. About 5 s.
Usage: python3 -I aria_dance_hall_arrival.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "soma-in-fusion"))
from emu import Emu, AOS_ROM, ROOT, PLAYER  # noqa: E402

OUT = ROOT + "/build/world-interleave"
STATE = ROOT + "/build/soma-in-fusion/aria-control.state"
ROOM, MENU, SUB = 0x02000088, 0x02000064, 0x02000065
R_0403, R_0323, R_0313 = 0x08515CD0, 0x08514D70, 0x085147D0


def main():
    os.makedirs(OUT, exist_ok=True)
    e = Emu(AOS_ROM)
    e.cmd('loadstate "%s"' % STATE)
    log = {}

    def snap(tag):
        return {"frame": e.cmd("status")["frame"], "room": hex(e.rd(ROOM)), "menu": e.rd(MENU, 8),
                "sector_room_bytes": [e.rd(0x0200009E, 8), e.rd(0x0200009F, 8)],
                "player_screen_px": [e.rds(PLAYER + 0x42, 16), e.rds(PLAYER + 0x46, 16)],
                "camera_px": [e.rds(0x0200A09A, 16), e.rds(0x0200A09E, 16)], "tag": tag}

    def cross(keys, target, tag, shot):
        """hold keys until the room pointer becomes target; time MenuState 3 -> 1."""
        e.keys(keys)
        r = e.until(900, MENU, 8, "==", 3)
        t0 = e.cmd("status")["frame"]
        trig = snap("trigger " + tag)
        e.until(300, MENU, 8, "==", 1)
        t1 = e.cmd("status")["frame"]
        arr = snap("arrived " + tag)
        e.keys("none")
        e.run(1)
        e.shot("../world-interleave/" + shot)
        return {"door_triggered": r["met"], "trigger": trig, "arrival": arr,
                "menu3_frames": t1 - t0, "room_ok": arr["room"] == hex(target)}

    # teleport into transition room 03-23 (1x1, enemy-free), mid-screen; let Soma land
    e.wr(0x020003F8, 32, R_0323)
    e.wr(0x020003FC, 32, 0)
    e.wr(0x02000400, 32, 120 | (100 << 16))
    e.wr(SUB, 8, 0)
    e.wr(MENU, 8, 8)
    log["teleport_entered"] = e.until(600, ROOM, 32, "==", R_0323)["met"]
    e.run(60)
    log["in_0323"] = snap("in 03-23 after teleport")
    # 1) right through 03-23/d1 into Inner Quarters 04-03 (what a Fusion->IQ arrival must reproduce)
    log["to_0403"] = cross("RIGHT", R_0403, "04-03 via 03-23/d1", "e2-0403-arrival.png")
    # 2) back left through 04-03/d1 into 03-23 (what a Fusion->Dance Hall arrival must reproduce)
    log["to_0323"] = cross("LEFT", R_0323, "03-23 via 04-03/d1", "e2-0323-arrival.png")
    # 3) on left through 03-23/d0 into Dance Hall 03-13
    log["to_0313"] = cross("LEFT", R_0313, "03-13 via 03-23/d0", "e2-0313-arrival.png")
    e.run(60)
    log["settled_0313"] = snap("03-13 + 60 frames")
    e.shot("../world-interleave/e2-0313-settled.png")
    e.close()
    with open(OUT + "/e2-aria-dance-hall-arrival.json", "w") as f:
        json.dump(log, f, indent=1)
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
