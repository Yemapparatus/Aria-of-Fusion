"""Spike (lane PA, the playtest batch after R2; docs/design/m15-playtest-castle.md 1): saving twice at a castle statue.

The lead (2026-11-22): "I saved as Samus in the post creaking skull save, and the graphics broke. I then saved again
with the broken graphics and it crashed", and "I saved as Soma in the final save in the corridor and graphics broke".
The Castle Corridor's save rooms are 00-36, 00-14 (beyond the Creaking Skull's 00-10 and 00-35) and 00-31 (the last)
(tools/rando/logic/data/aria-saves.json).

On the demo image (what `make demo` builds): New as Soma, Aria's room request into the save room, the walk to the
statue, UP, A (Save) twice; screenshots and VRAM/register facts after each. HERO=samus first swaps to Samus at the
statue (the statue's dialogue, Swap), then saves twice as her.

    cd tools && ROOM=14 HERO=samus python3 spikes/pa-castle/statue_twice.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_statue as S  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

A_CAM_X, A_CAM_Y = 0x0200A09A, 0x0200A09E


def statue_x(t):
    st, _ = S.statue(t)
    if st is None:
        return None
    return C_sx(t.read(st + 0x42, 16)) + t.read(A_CAM_X, 16)


def C_sx(v):
    return v - 0x10000 if v & 0x8000 else v


def regs(t):
    return {"dispcnt": "0x%04X" % t.read(0x04000000, 16),
            "bgcnt": ["0x%04X" % t.read(0x04000008 + 2 * i, 16) for i in range(4)],
            "bldcnt": "0x%04X" % t.read(0x04000050, 16), "gs": t.read(C.A_GS, 8),
            "phase": t.read(S.STATE, 8), "statue": S.statue(t)[0] and "0x%08X" % S.statue(t)[0],
            "statue_state": S.statue(t)[0] and t.read(S.statue(t)[0] + 0xA, 8),
            "lock": t.read(C.A_LOCK, 8), "pc_vec": "0x%08X" % t.read(0x03007FFC, 32)}


def children(t):
    L = C.layout.load()
    ups = {L.to_combined("aria", a) | 1: n for a, n in ((0x08055070, "kid"), (0x0805514C, "light"))}
    out = []
    for i in range(0x80):
        e = S.A_ENT + S.A_ENT_SIZE * i
        u = t.read(e, 32)
        if u in ups:
            out.append("%d:%s st%d k%d a%d p%08X" % (i, ups[u], t.read(e + 0xA, 8), t.read(e + 0x6D, 8),
                                                 t.read(e + 0x6E, 8), t.read(e + 0x1C, 32)))
    used = sum(1 for i in range(0x80) if t.read(S.A_ENT + S.A_ENT_SIZE * i, 32))
    return {"kids": out, "used": used}


def walk_to_statue(p):
    t = p.t
    for _ in range(400):
        sx = statue_x(t)
        if sx is None:
            p.run(1)
            continue
        d = sx - W.a_x(t)
        if abs(d) <= 3:
            break
        p.keys("RIGHT" if d > 0 else "LEFT")
        p.run(1)
    p.keys("none")
    p.run(20)
    return {"hero_x": W.a_x(t), "statue_x": statue_x(t)}


def main():
    room = int(os.environ.get("ROOM", "14"))
    hero = os.environ.get("HERO", "soma")
    C.set_out(os.path.join(projconfig.BUILD, "pa-castle", "spike"))
    P = []
    rule = os.environ.get("RULE", "save-rooms")
    img, info = S.image(rule)
    if os.environ.get("IMG"):           # another image (a seed's), with the build info of the bundle it came from
        img = os.environ["IMG"]
        info = json.load(open(os.environ["IMG_INFO"]))
    out = C.out_dir("statue-twice-%02d-%s-%s" % (room, hero, rule))
    s = Session(out, "X", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {}

    def shot(tag):
        t.shot(os.path.join(out, tag + ".png"))

    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        ptr = aria_room_request(t, 0, room, 0x60, 0x80)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(30)
        res["walk"] = walk_to_statue(p)
        res["text_state_room"] = t.mem(0x02011598, 0x30).hex()
        st0 = S.statue(t)[0]
        res["statue_fresh"] = st0 and t.mem(st0, 0x84).hex()
        res["kids_fresh"] = children(t)
        shot("0-room")
        if hero == "samus":
            res["open0"] = S.open_dialogue(p)
            res["swap"] = S.swap(p, "swap to Samus", P)
            p.run(30)
            shot("0b-samus")
        for k in (1, 2, 3):
            res["open%d" % k] = S.open_dialogue(p)
            res["text_state_open%d" % k] = t.mem(0x02011598, 0x30).hex()
            if os.environ.get("WATCH") and k == 1:
                t.cmd("watch 0x06008800 0x06008840 " + os.path.join(out, "watch.txt"))
            shot("%d-a-dialogue" % k)
            S.save_here(p)
            p.run(60)
            if os.environ.get("WATCH") and k == 1:
                t.cmd("watch off")
            res["after%d" % k] = dict(regs(t), facts=S.facts(t.sram()), at=S.at(t))
            stk = S.statue(t)[0]
            res["statue_after%d" % k] = stk and t.mem(stk, 0x84).hex()
            res["kids_after%d" % k] = children(t)
            if os.environ.get("DUMP"):
                with open(os.path.join(out, "dump%d.bin" % k), "wb") as fh:
                    fh.write(t.mem(0x05000000, 0x400) + t.mem(0x06000000, 0x10000) + t.mem(0x04000000, 0x60)
                             + t.mem(0x07000000, 0x400))
                if os.environ.get("ONE"):
                    break
            shot("%d-b-saved" % k)
    finally:
        res["problems"] = P
        try:
            r = s.close()
            res["violations"] = r["violations"]
        except Exception as e:  # noqa: BLE001
            res["close_error"] = repr(e)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
