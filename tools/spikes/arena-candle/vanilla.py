"""Lane D2, batch 14: the same walk as probe.py's door2 in VANILLA Aria (the user's ROM, the runner in AoS mode): the
title, file select, New, Soma in control (aria_route's route), then Aria's room request into 08-02 with the camera
where 08-06's door sets it (272, 0) and the hero on the ledge by its door into 08-06; RIGHT held, Soma's
invulnerability timer rewritten every 20 frames (test-only). Prints, every 60 frames: the room, the camera (BG1
scroll), the hero's room position. Pictures into build/spikes/arena-candle/vanilla/.

    python3 tools/spikes/arena-candle/vanilla.py

Spike code: evidence, not the build (CLAUDE.md)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)

from emu_checks import _common as C  # noqa: E402
import aria_doors  # noqa: E402

OUT = os.path.join(ROOT, "build", "spikes", "arena-candle", "vanilla")
SCROLL = (0x0200A098, 0x0200A09C)
HERO = 0x020004E4


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def main():
    os.makedirs(OUT, exist_ok=True)
    rooms = aria_doors.Aria().rooms()
    r = C.Runner(C.rom("aria"), aos=True)
    log = []

    def in_control():
        return (r.read(C.A_GS, 8) == 4 and r.read(C.A_MENU, 8) == 1 and r.read(C.A_LOCK, 8) == 0
                and r.read(C.A_PUPD) != 0 and r.read(C.A_HP, 16) > 0)

    def state(tag):
        cx, cy = r.read(SCROLL[0]) >> 16, r.read(SCROLL[1]) >> 16
        row = {"frame": r.frame(), "room": "0x%08X" % r.read(C.A_ROOM), "cam": [cx, cy],
               "hero": [s16(r.read(HERO + 0x42, 16)) + cx, s16(r.read(HERO + 0x46, 16)) + cy],
               "cam_lock": r.read(0x02000427, 8)}
        r.shot(os.path.join(OUT, tag + ".png"))
        row["shot"] = tag
        log.append(row)
        print(json.dumps(row))

    try:
        r.until(3000, C.A_GS, 8, "==", 1)
        r.until(3000, C.A_LOCK, 8, "==", 0)
        r.cmd("run 120")
        for _ in range(40):
            if r.read(C.A_GS, 8) == 2:
                break
            r.press("A", 4, 30)
        r.press("A", 4, 40)
        r.press("A", 4, 40)
        for _ in range(6):
            r.press("START", 4, 40)
            if r.until(300, C.A_GS, 8, "==", 4)[0]:
                break
            r.press("A", 4, 40)
        spent = 0
        while spent < 12000:
            if in_control():
                r.cmd("run 60")
                if in_control():
                    break
                continue
            r.press("B", 4, 30) if r.read(C.A_MENU, 8) == 6 else r.press("A", 2, 10)
            spent += 12
        print(json.dumps({"control": in_control(), "frame": r.frame(), "cam_lock": r.read(0x02000427, 8)}))
        r.cmd("write 0x020003F8 32 %d" % rooms[(8, 2)])
        r.cmd("write 0x020003FC 32 %d" % 272)
        r.cmd("write 0x02000400 32 %d" % (216 | (90 << 16)))
        r.cmd("write 0x%X 8 0" % (C.A_MENU + 1))
        r.cmd("write 0x%X 8 8" % C.A_MENU)
        r.until(600, C.A_ROOM, 32, "==", rooms[(8, 2)])
        r.run(40)
        state("v-0")
        r.keys("RIGHT")
        for n in range(1, 46):
            r.cmd("write 0x%X 16 60" % (HERO + 0x1E))
            r.run(20)
            if n % 3 == 0:
                state("v-%d" % (n * 20))
        r.keys("0x0")
    finally:
        rep = r.close()
    print(json.dumps({"rooms": {"08-02": "0x%08X" % rooms[(8, 2)], "08-06": "0x%08X" % rooms[(8, 6)]},
                      "fail": r.fail, "result": rep.get("result")}))


if __name__ == "__main__":
    main()
