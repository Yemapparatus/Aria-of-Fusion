"""Spike (lane C, batch 16; m15-compass.md 9): the lead's "I lost my soul compass in Stormy Towers" (2026-11-27).

On IMG (default: the lead's seed image, build/leadseed/lead.gba, `python3 -m tools.rando patch --code ...`): New as
Soma; HERO=samus swaps to her at 00-14's statue. Then for every room of ROOMS ("all", a sector "4", or rooms
"4-0,4-1") Aria's room request at (X, Y), until he (she) is controllable, then FRAMES more, and the facts read: the
room, DISPCNT, BG0CNT-BG3CNT, gEwramData+0x64, the HP display's flag, BG0's cells (4, 3) (the mark), (6, 3) and (7, 3)
(the compass), and whether the compass's tiles hold ink. One JSON line a room into build/c16-compass/<TAG>.jsonl;
SHOT=1 a screenshot a room.

    HERO=soma ROOMS=4 TAG=soma-4 python3 tools/spikes/c16-compass/sweep.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import statue_twice as ST  # noqa: E402
from emu_checks import swap_statue as S  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks.adventure_play import Play, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import aria_doors  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

MAP = 0x0600E000


def cell(t, x, y):
    return t.read(MAP + (y * 32 + x) * 2, 16)


def facts(t):
    d = t.read(0x04000000, 16)
    bg = [t.read(0x04000008 + 2 * i, 16) for i in range(4)]
    tiles = t.mem(0x06000720, 64)
    return {"room": list(ST.W.a_room(t)), "dispcnt": "0x%04X" % d, "bgcnt": ["0x%04X" % v for v in bg],
            "e64": t.read(0x02000064, 8), "hud_hidden": bool(t.read(0x0200042C) & 0x20),
            "mark": "0x%04X" % cell(t, 4, 3), "c0": "0x%04X" % cell(t, 6, 3), "c1": "0x%04X" % cell(t, 7, 3),
            "ink": any(tiles), "cb0_layers": [i for i in range(1, 4) if ((bg[i] >> 2) & 3) == 0
                                              and ((d & (0x100 << i)) or bg[i])],
            "ctl": AS.controllable(t), "pal13_15": t.mem(0x05000000 + 13 * 32, 96).hex()}


def rooms(spec):
    if spec == "all":
        return [(s, r) for s, n in enumerate(aria_doors.ROOM_COUNTS) for r in range(n)]
    out = []
    for part in spec.split(","):
        if "-" in part:
            s, r = part.split("-")
            out.append((int(s), int(r)))
        else:
            s = int(part)
            out += [(s, r) for r in range(aria_doors.ROOM_COUNTS[s])]
    return out


def main():
    hero, tag = os.environ.get("HERO", "soma"), os.environ.get("TAG", "x")
    img = os.environ.get("IMG", os.path.join(projconfig.BUILD, "leadseed", "lead.gba"))
    x, y = int(os.environ.get("X", "0x80"), 0), int(os.environ.get("Y", "0x60"), 0)
    frames = int(os.environ.get("FRAMES", "40"))
    out = os.path.join(projconfig.BUILD, "c16-compass")
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(out, "spike"))
    P = []
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=int(os.environ.get("TIMEOUT", "60")))
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    p = Play(t, P)
    lines = []
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        for _ in range(120):                          # the opening scene (the lead's seed has it): START through it
            if AS.controllable(t):
                break
            p.press("START", 2, 8)
        p.run(30)
        if hero == "samus":
            ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
            p.until(lambda r: r["a_room"] == ptr, 600)
            p.aria_ctl(1200)
            p.run(30)
            ST.walk_to_statue(p)
            S.open_dialogue(p)
            S.swap(p, "swap", P)
            p.run(30)
        f = facts(t)
        f["what"] = "start"
        lines.append(f)
        print(json.dumps(f), flush=True)
        for s, r in rooms(os.environ.get("ROOMS", "4")):
            for _ in range(30):                       # no request while a door's transition runs (one there
                if t.read(0x02000064, 8) == 1 and AS.controllable(t):   # lost the HP display's entity in a
                    break                             # first run: a test artefact)
                t.run(10)
            if hero == "soma":                          # no death in the sweep: his HP full before each room
                t.write(AS.MAXHP, 16, 999)
                t.write(AS.HP, 16, 999)
            aria_room_request(t, s, r, x, y)
            t.write(0x020003FC, 32, 0)
            t.run(20)
            for _ in range(30):
                if AS.controllable(t):
                    break
                t.run(10)
            scene = 0
            for _ in range(60):                       # a room's scene: START through it, as the lead would (only
                if AS.controllable(t):                # in play: START during a door's transition, gEwramData+0x64
                    break                             # 3, broke the HUD's entity in a first run)
                if t.read(0x02000064, 8) == 1:
                    p.press("START", 2, 8)
                    scene += 1
                else:
                    t.run(10)
            t.run(frames)
            f = facts(t)
            f["want"] = [s, r]
            f["scene"] = scene
            if f["hud_hidden"] and f["ctl"] and os.environ.get("RECOVER", "1") == "1":
                t.write(0x0200042C, 32, t.read(0x0200042C) & ~0x20)    # a scene's hold left behind: recovered
                f["recovered"] = True
            lines.append(f)
            print(json.dumps(f), flush=True)
            if os.environ.get("SHOT"):
                t.shot(os.path.join(out, "%s-%02d-%02d.png" % (tag, s, r)))
    finally:
        with open(os.path.join(out, tag + ".jsonl"), "w") as fh:
            for f in lines:
                fh.write(json.dumps(f) + "\n")
        t.close()
    if P:
        print("problems", P)


if __name__ == "__main__":
    main()
