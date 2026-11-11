"""samus-hero driver (docs/design/port-samus-hero.md). Builds a test image (Aria unit, cold-boot arrival, test unit
samus-hero) under build/samus-hero/, runs it in the tracer (one session, < 60 s), samples Samus and slot 0, and takes
screenshots under build/samus-hero/<arrival>/.

    python3 tools/spikes/samus-hero/run_hero.py [--arrival dance-hall-03-20] [--script door|idle]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-hero")
CTL = 0x0203B000
SD = 0x02035800 + 0x1244
P = 0x020004E4
A_MENU, A_FRAME, HERO, HP = 0x02000064, 0x02000000, 0x02013266, 0x0201327A


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def sample(t, tag):
    return {"tag": tag, "frame": t.frame(), "aria_frame": t.read(A_FRAME), "menu": t.read(A_MENU, 8),
            "hero": t.read(HERO, 8), "hp": t.read(HP, 16), "upd": t.read(CTL + 4), "resync": t.read(CTL + 0x10),
            "creates": t.read(CTL + 0x28), "cost": t.read(CTL + 8, 16), "max_cost": t.read(CTL + 0xA, 16),
            "crumb": t.read(CTL + 0x16, 8), "oam": t.read(CTL + 0x14, 8),
            "p_update": hex(t.read(P)), "p_flags": hex(t.read(P + 0x58, 8)),
            "slot0_scr": [s16(t.read(P + 0x42, 16)), s16(t.read(P + 0x46, 16))],
            "cam": [t.read(0x0200A09A, 16), t.read(0x0200A09E, 16)],
            "samus_xy_px": [t.read(SD + 0x16, 16) // 4, t.read(SD + 0x18, 16) // 4], "pose": t.read(SD + 1, 8),
            "room_ptr": hex(t.read(0x02000088)), "hurts": t.read(CTL + 0x38), "inv": t.read(SD + 5, 8), "dispcnt": hex(t.read(0x04000000, 16)), "save_sr": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arrival", default="dance-hall-03-20")
    ap.add_argument("--script", default="door")
    ap.add_argument("--right", type=int, default=240)
    ap.add_argument("--left", type=int, default=240)
    ap.add_argument("--apresses", type=int, default=3)
    ap.add_argument("--units", default="aria")
    ap.add_argument("--hp", type=int, default=0, help="write Aria's HP word before the script (rung 3: death)")
    ap.add_argument("--links", default=None, help="e.g. crossings/links-world.json (with --units all)")
    a = ap.parse_args()
    d = os.path.join(OUT, "img-" + a.arrival + ("-" + a.units.replace(",", "") if a.units != "aria" else ""))
    build_combined.build(units=a.units, out_dir=d, cold_boot_arrival="aria:" + a.arrival, test_hooks=("samus-hero",),
                         links=os.path.join(ROOT, a.links) if a.links else None)
    od = os.path.join(OUT, a.arrival + "-" + a.script + ("-hp%d" % a.hp if a.hp else ""))
    os.makedirs(od, exist_ok=True)
    res = {"samples": []}
    t = T.Tracer(os.path.join(d, "combined.gba"), os.path.join(OUT, "scratch"), timeout=58)
    S = lambda tag: res["samples"].append(sample(t, tag))
    try:
        met, fr = t.until(1500, A_MENU, 8, "==", 1)
        res["in_play_frame"] = fr if met else None
        t.run(60)
        if a.hp:
            t.write(HP, 16, a.hp)
        S("start")
        t.shot(os.path.join(od, "1-start.png"))
        if a.script == "door":
            t.keys("RIGHT")
            for i in range(a.right // 30):
                t.run(30)
                S("right")
            t.keys("none")
            t.run(60)
            S("far")
            t.shot(os.path.join(od, "2-far.png"))
            t.keys("LEFT")
            for i in range(a.left // 30):
                t.run(30)
                S("left")
            t.keys("none")
            t.run(60)
            S("back")
            t.shot(os.path.join(od, "3-back.png"))
            t.press("A", 4, 30)
            t.run(20)
            S("jump")
        elif a.script == "full":
            r0 = t.read(0x02000088)
            t.keys("RIGHT")                       # rung 2: through the right door of 03-20 into the save room 03-21
            for _ in range(20):
                t.run(10)
                if t.read(0x02000088) != r0 and t.read(A_MENU, 8) == 1:
                    break
            S("door-in")
            for _ in range(60):                   # to the statue (room centre)
                t.run(4)
                if t.read(SD + 0x16, 16) // 4 - 64 >= 112:
                    break
            t.keys("none")
            t.run(30)
            S("at-statue")
            t.shot(os.path.join(od, "2-at-statue.png"))
            if a.apresses == 0:
                t.press("START", 4, 60)
                S("paused-nosave")
                t.shot(os.path.join(od, "3b-paused-nosave.png"))
                t.press("START", 4, 60)
                t.run(30)
                S("unpaused-nosave")
            t.press("UP", 6, 60)                  # rung 4: statue save
            S("up")
            t.shot(os.path.join(od, "3-save-prompt.png"))
            for _ in range(a.apresses):
                t.press("A", 4, 40)
                S("a")
            S("saved")
            t.shot(os.path.join(od, "4-after-save.png"))
            t.press("START", 4, 60)               # rung 4: pause
            S("paused")
            t.shot(os.path.join(od, "5-paused.png"))
            t.press("START", 4, 60)
            t.run(30)
            S("unpaused")
            t.shot(os.path.join(od, "6-unpaused.png"))
            r1 = t.read(0x02000088)
            for i in range(16):                   # rung 2 back: left, jumping onto the step, through the left door
                t.keys("LEFT+A" if i % 2 == 0 else "LEFT")
                t.run(15)
                S("left")
                if t.read(0x02000088) != r1 and t.read(A_MENU, 8) == 1:
                    break
            t.keys("none")
            t.run(60)
            S("back")
            t.shot(os.path.join(od, "7-back.png"))
        elif a.script == "cross":
            t.keys("RIGHT")                       # rung 5: arrived through a boundary end; walk in, then back out
            t.run(40)
            t.keys("none")
            t.run(20)
            S("in")
            t.shot(os.path.join(od, "2-in.png"))
            t.keys("LEFT")
            for i in range(12):
                t.run(15)
                S("left")
                if i == 3:
                    t.shot(os.path.join(od, "3-leaving.png"))
            t.keys("none")
            t.run(120)
            S("after")
            res["fusion_samus_xy"] = [t.read(0x03001244 + 0x16, 16), t.read(0x03001244 + 0x18, 16)]
            t.shot(os.path.join(od, "4-after.png"))
            t.keys("RIGHT")
            t.run(60)
            t.keys("none")
            res["fusion_samus_xy_after_walk"] = [t.read(0x03001244 + 0x16, 16), t.read(0x03001244 + 0x18, 16)]
            t.shot(os.path.join(od, "5-after-walk.png"))
        elif a.script == "pause":
            t.press("START", 4, 40)
            S("paused")
            t.shot(os.path.join(od, "2-paused.png"))
            t.press("START", 4, 40)
            t.run(30)
            S("unpaused")
            t.shot(os.path.join(od, "3-unpaused.png"))
            t.keys("RIGHT")
            t.run(40)
            t.keys("none")
            t.run(20)
            S("walk")
        elif a.script == "idle":
            for i in range(5):
                t.run(60)
                S("idle")
        t.shot(os.path.join(od, "9-end.png"))
    except Exception as e:  # noqa: BLE001
        res["error"] = repr(e)
    finally:
        t.close()
    with open(os.path.join(od, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    for s in res["samples"]:
        print(s)
    print({k: v for k, v in res.items() if k != "samples"})


if __name__ == "__main__":
    main()
