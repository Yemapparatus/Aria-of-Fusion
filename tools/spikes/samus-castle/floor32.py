#!/usr/bin/env python3
"""samus-castle spike: why a breakable floor (special object 0x32) never breaks under her.

Read from the ROM (vanilla addresses):

  Object32Update 0x080597DC   registers itself standable while the hero is within 32 px (sub_08021278) and, while
                              its +0x0A is 0, runs its own state machine sub_08059580.
  sub_08059580                switches on +0x0B through a table of five at 0x080595BC. **State 0 (0x080595D0)
                              advances only when the word at 0x02013190 is this object**; then it plays a sound
                              and the later states count down and crumble it.
  0x08014CD6                  inside Aria's own hero's standable loop: `*(0x02013190) = entity` for the entry the
                              hero is standing on, and bit 3 of 0x020131AC+i if bit 0 is already set.

So the word at 0x02013190 is "the standable object the hero is standing on", and nothing of ours wrote it.

This stands each hero on one of 06-14's three objects and watches the object, the word and the flags.

    python3 tools/spikes/samus-castle/floor32.py [frames]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402
import layout  # noqa: E402

OBJ32 = 0x080597DC                 # Object32Update
STAND_ON = 0x02013190              # the standable object the hero is standing on
PLAT_COUNT, PLAT_LIST, PLAT_KIND = 0x020131B4, 0x02013170, 0x020131AC
ROOM = (6, 14)
OUT = os.path.join(L.OUT, "floor32")


def delta():
    return layout.load().delta("aria")


def objects(t, d):
    out = []
    for e in range(0xE0):
        a = L.P0 + e * 0x84
        fn = t.read(a, 32)
        if fn and (fn & ~1) - d == OBJ32:
            out.append((e, a))
    return out


def watch(s, samus, a, obj, frames):
    t = s.t
    rows = []
    for _ in range(frames):
        t.run(1)
        rows.append({"0A": t.read(a + 0x0A, 8), "0B": t.read(a + 0x0B, 8), "0D": t.read(a + 0x0D, 8),
                     "58": t.read(a + 0x58, 8), "alive": bool(t.read(a, 32)),
                     "standing_on": "0x%08X" % t.read(STAND_ON, 32),
                     "count": t.read(PLAT_COUNT, 8),
                     "kinds": [t.read(PLAT_KIND + i, 8) for i in range(4)],
                     "list": ["0x%08X" % t.read(PLAT_LIST + 4 * i, 32) for i in range(4)],
                     "on": "0x%08X" % t.read(0x0203F670, 32),
                     "hero_y": (t.read(L.SD + 0x18, 16) / 4.0 if samus else L.hero_xy(t)[1])})
    return rows


def one(hero, frames, poke):
    samus = hero == "samus"
    img, info = L.build("floor32-" + hero, hero, defines=None)
    d = delta()
    s = L.Sess(img, OUT, hero + ("-poke" if poke else ""))
    res = {"hero": hero, "poke": poke}
    try:
        if not L.wait_play(s.t, samus):
            res["error"] = "never reached play"
            return res
        if not L.goto(s, samus, ROOM[0], ROOM[1], 160, 380):
            res["error"] = "never reached %02d-%02d" % ROOM
            return res
        t = s.t
        cam = (t.read(L.CAM_X, 16), t.read(L.CAM_Y, 16))
        objs = objects(t, d)
        res["camera"] = cam
        res["objects"] = [{"slot": "0x%02X" % e, "at": "0x%08X" % a,
                           "x": L.sx(t.read(a + 0x42, 16)) + cam[0], "y": L.sx(t.read(a + 0x46, 16)) + cam[1],
                           "0A": t.read(a + 0x0A, 8), "0B": t.read(a + 0x0B, 8), "58": t.read(a + 0x58, 8),
                           "72": t.read(a + 0x72, 8), "73": t.read(a + 0x73, 8),
                           "hitbox row": list(t.mem(0x03001A58 + 8 * t.read(a + 0x73, 8), 8))}
                          for e, a in objs]
        if not objs:
            res["error"] = "no 0x32 object in the room"
            return res
        e, a = objs[len(objs) // 2]
        ox = L.sx(t.read(a + 0x42, 16)) + cam[0]
        oy = L.sx(t.read(a + 0x46, 16)) + cam[1]
        res["chosen"] = {"slot": "0x%02X" % e, "at": "0x%08X" % a, "x": ox, "y": oy}
        for _ in range(6):
            if samus:
                t.write(L.SD + 0x16, 16, (ox + 64) * 4)
                t.write(L.SD + 0x18, 16, (oy - 10) * 4)
            else:
                t.write(L.P0 + 0x42, 16, (ox - t.read(L.CAM_X, 16)) & 0xFFFF)
                t.write(L.P0 + 0x46, 16, (oy - 10 - t.read(L.CAM_Y, 16)) & 0xFFFF)
            t.run(1)
        t.run(20)
        if poke:
            # the one word state 0 of sub_08059580 waits for
            rows = []
            for _ in range(frames):
                t.write(STAND_ON, 32, a)
                t.run(1)
                rows.append({"0A": t.read(a + 0x0A, 8), "0B": t.read(a + 0x0B, 8), "0D": t.read(a + 0x0D, 8),
                             "58": t.read(a + 0x58, 8), "alive": bool(t.read(a, 32)),
                             "hero_y": (t.read(L.SD + 0x18, 16) / 4.0 if samus else L.hero_xy(t)[1])})
            res["rows"] = rows
        else:
            res["rows"] = watch(s, samus, a, (e, a), frames)
        res["boxes"] = [[L.sx(t.read(0x0203F640 + i * 8 + j * 2, 16)) for j in range(4)]
                        for i in range(t.read(0x0203F660, 8))]
        res["changed"] = sorted({k for r in res["rows"] for k in ("0A", "0B", "0D", "58", "alive")
                                 if r[k] != res["rows"][0][k]})
        res["last"] = res["rows"][-1]
        s.shot("on-it")
    finally:
        s.close()
    return res


def main():
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 90
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[2].split(",") if len(sys.argv) > 2 else ["soma", "samus", "samus-poked"]
    out = {}
    for k in which:
        out[k] = one(k.split("-")[0], frames, k.endswith("-poked"))
    L.dump(os.path.join(OUT, "floor32.json"), out)
    for k, r in out.items():
        print("== %s ==" % k)
        if r.get("error"):
            print("  ERROR", r["error"])
            continue
        print("  camera", r["camera"], " objects:", [(o["slot"], o["x"], o["y"]) for o in r["objects"]])
        print("  chosen", r["chosen"], " boxes", r.get("boxes"))
        print("  fields that changed over %d frames: %s" % (frames, r["changed"] or "NONE"))
        print("  last", r["last"])
        for row in r["rows"][::15]:
            print("   ", row)
    print("json:", os.path.join(OUT, "floor32.json"))


if __name__ == "__main__":
    main()
