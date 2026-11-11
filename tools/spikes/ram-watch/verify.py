#!/usr/bin/env python3
"""Independent verification of docs/design/port-ram-watch.md: six more page-watch sessions in states the first pass
did not cover (research only). Same Watch class as watch.py; outputs in build/verify-ram-watch/.

    python3 tools/spikes/ram-watch/verify.py SESSION      # one session, < 60 s wall time
    python3 tools/spikes/ram-watch/verify.py check         # do the doc's recommended ranges hold in these sessions?

Sessions
  fusion-intro   vanilla Fusion, filled on the title (frame 900) from 0x02010000 up, then file select, the new-file
                 intro cutscene and the first walk (the doc filled after the intro, so it never watched it)
  fusion-combat  vanilla Fusion, filled in play (all zero pages), then beam fire, crouch, morph ball, diagonal aim
  fusion-reset   vanilla Fusion, filled in play, then a soft reset (A+B+START+SELECT) back to the title
  aria-title     vanilla Aria, filled at frame 30 from 0x02025600 up, then title, file select, the opening
                 cutscene with portraits, into control (the doc filled after the new game)
  aria-reset     vanilla Aria, filled in play from 0x02025600, statue save, soft reset (keys staggered as cvaos
                 SoftResetCheck needs), title and file select, continue, a walk
  aria-rooms     vanilla Aria, filled in play from 0x02025600, rooms of sectors 3-5, 9, 10 not loaded before, with
                 attacks, then the pause menu pages
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import watch as W  # noqa: E402

W.OUT = os.path.join(W.ROOT, "build", "verify-ram-watch")
T = W.T

CLAIMS = {   # the doc's recommendations, by engine
    "aria": [("Samus block", 0x02030000, 0x02031FFF), ("kernel", 0x0203E000, 0x0203EFFF),
             ("front end", 0x0203F000, 0x0203FFFF), ("samus-proto buffers", 0x02030000, 0x0203D2FF)],
    "fusion": [("Soma block", 0x02018000, 0x0201AFFF), ("kernel slice", 0x02033000, 0x020334FF),
               ("fallback", 0x02033500, 0x02033FFF), ("soma-proto state", 0x03006000, 0x0300603F)],
}


def fusion(t, w, which):
    rooms = []
    if which == "intro":
        t.run(900)
        w.fill()
        ok = W.f_new_game(t, limit=45000)
        w.step("new-game-through-intro", ok)
        rooms += W.f_walk(t, "RIGHT", 600)
        w.step("walk-right", W.f_in_play(t))
        return {"rooms": sorted(set("%d-%d" % r for r in rooms))}
    ok = W.f_new_game(t)
    w.fill()
    w.step("new-game-in-play", ok)
    if which == "combat":
        for k, n in (("B", 20), ("DOWN", 3), ("DOWN", 3), ("B", 10), ("UP", 3)):
            for _ in range(n):
                t.press(k, 3, 12)
            w.step("press-%s" % k.lower(), W.f_in_play(t))
        for k in ("RIGHT+L+B", "LEFT+R+B", "UP+B", "RIGHT+DOWN+B"):
            for _ in range(15):
                t.keys(k)
                t.run(6)
                t.keys("none")
                t.run(6)
        w.step("aim-fire", W.f_in_play(t))
        rooms += W.f_walk(t, "RIGHT", 900)
        w.step("walk-right", W.f_in_play(t))
    elif which == "reset":
        t.keys("A+B+START+SELECT")
        t.run(10)
        t.keys("none")
        t.run(600)
        w.step("soft-reset", not W.f_in_play(t))
    return {"rooms": sorted(set("%d-%d" % r for r in rooms))}


def aria(t, w, which):
    rooms = set()
    if which == "title":
        t.run(30)
        w.fill()
        ok = W.a_new_game(t)
        w.step("title-file-select-intro", ok)
        rooms |= W.a_walk(t, "RIGHT", 600)
        w.step("walk-right", W.a_in_control(t))
        return {"rooms": sorted("0x%08X" % r for r in rooms)}
    ok = W.a_new_game(t)
    w.fill()
    w.step("new-game-in-control", ok)
    if which == "reset":
        w.step("statue-save", W.a_statue_save(t))
        # cvaos SoftResetCheck: all four held, but not all four new in the same frame
        for k in ("A+B", "A+B+START+SELECT"):
            t.keys(k)
            t.run(3)
        t.keys("none")
        t.run(300)
        w.step("soft-reset", t.read(W.A_GS, 8) != 4)
        ok = W.a_new_game(t)   # title -> file select; A picks the saved file (continue)
        w.step("continue", ok)
        rooms |= W.a_walk(t, "LEFT", 300)
        w.step("walk", W.a_in_control(t))
    elif which == "rooms":
        for sec, rm in ((3, 5), (4, 5), (5, 5), (9, 3), (10, 3), (1, 10)):
            w.step("room-%d-%d" % (sec, rm), W.a_goto(t, sec, rm))
            rooms |= W.a_walk(t, "RIGHT", 250)
        t.press("START", 4, 90)
        for k in ("A", "RIGHT", "RIGHT", "DOWN", "A", "B", "B", "DOWN", "DOWN", "A", "B", "B"):
            t.press(k, 4, 40)
        t.press("START", 4, 60)
        w.step("pause-pages", W.a_wait_control(t, 600))
    return {"rooms": sorted("0x%08X" % r for r in rooms)}


SESS = {"fusion-intro": ("fusion", "intro", "ewram=0x02010000,iwram=0x03008000"),
        "fusion-combat": ("fusion", "combat", ""), "fusion-reset": ("fusion", "reset", ""),
        "aria-title": ("aria", "title", "ewram=0x02025600,iwram=0x03008000"),
        "aria-reset": ("aria", "reset", "ewram=0x02025600,iwram=0x03008000"),
        "aria-rooms": ("aria", "rooms", "ewram=0x02025600,iwram=0x03008000")}


def run(name):
    kind, which, ff = SESS[name]
    os.makedirs(W.OUT, exist_ok=True)
    t = T.Tracer(W.rom_for(kind), os.path.join(W.OUT, "scratch-" + name), timeout=58)
    fmap = {k: int(v, 16) for k, v in (x.split("=") for x in ff.split(",") if x)}
    w = W.Watch(t, name, write=True, fill_from=fmap)
    t0 = time.time()
    extra, err = {}, None
    try:
        t.cmd("sram fill 255 0 32768")
        extra = (aria if kind == "aria" else fusion)(t, w, which)
    except Exception as e:  # noqa: BLE001
        err = repr(e)
    finally:
        try:
            t.close()
        except Exception:  # noqa: BLE001
            pass
    res = w.result(extra)
    res.update({"fill_from": ff, "patterned_pages": len(w.patterned), "engine": kind, "error": err,
                "wall_s": round(time.time() - t0, 1)})
    with open(os.path.join(W.OUT, name + ".json"), "w") as f:
        json.dump(res, f, indent=1)
    print("wrote", name, "error:", err)


def check():
    for name in SESS:
        p = os.path.join(W.OUT, name + ".json")
        if not os.path.exists(p):
            continue
        r = json.load(open(p))
        eng = r["engine"]
        print("==", name, "error:", r["error"], "steps:", [(s["step"], s["ok"], s["frame"]) for s in r["steps"]])
        for label, lo, hi in CLAIMS[eng]:
            bad = {}
            for a, v in r["pages"].items():
                a = int(a, 16)
                if lo <= a <= hi and v != "intact":
                    bad.setdefault(v, []).append(a)
            print("   %-20s 0x%08X-0x%08X %s" % (label, lo, hi, "intact" if not bad else
                  "; ".join("%s: %d pages 0x%08X-0x%08X" % (k, len(v), min(v), max(v) + 0xFF) for k, v in bad.items())))


if __name__ == "__main__":
    check() if sys.argv[1] == "check" else run(sys.argv[1])
