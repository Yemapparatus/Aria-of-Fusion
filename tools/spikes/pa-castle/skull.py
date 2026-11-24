"""Spike (lane PA; docs/design/m15-playtest-castle.md 2.3): what Samus's shots hit after the Creaking Skull dies (the
lead, 2026-11-24: "Creaking Skull's head is still shootable after death").

The demo image: New as Soma, 00-14's statue, Swap; Aria's room request into 00-10 (the Creaking Skull's room) at x 60;
the fight's start; the skull's body (enemy 0x21 with HP) left 1 HP; then B tapped at it (facing right) for FRAMES
frames. Every frame her shot hits (weapons.c W32(0x1C)) and the slot her pass hit last (CTL+0x47) are read; each hit
after the body's HP reached 0 is printed with that entity's id, HP, update, hit handler, +0x1C and +0x72.

    python3 tools/spikes/pa-castle/skull.py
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

ENT = 0x020004E4
SHOT_HITS = 0x0203DD1C
LAST = 0x0203B047


def ent(t, sl):
    e = ENT + 0x84 * sl
    return {"slot": sl, "id": t.read(e + 0x36, 8), "hp": ST._sx(t.read(e + 0x34, 16)), "upd": "0x%08X" % t.read(e, 32),
            "hand": "0x%08X" % t.read(e + 0x80, 32), "p1c": "0x%08X" % t.read(e + 0x1C, 32), "b72": t.read(e + 0x72, 8)}


def main():
    C.set_out(os.path.join(projconfig.BUILD, "pa-castle", "spike"))
    P = []
    img, info = S.image()
    s = Session(C.out_dir("skull"), "X", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {"after": []}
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
        aria_room_request(t, 0, 10, 60, 150)
        p.run(int(os.environ.get("SETTLE", "240")))
        res["ents"] = [ent(t, i) for i in range(0x1B, 0xD0) if t.read(ENT + 0x84 * i, 32)]
        body = next((e["slot"] for e in res["ents"] if e["id"] == 0x21 and e["hp"] > 0), None)
        res["body"] = body
        if body is not None:
            t.write(ENT + 0x84 * body + 0x34, 16, 1)
        dead_at = None
        h0 = t.read(SHOT_HITS, 32)
        for k in range(int(os.environ.get("FRAMES", "400"))):
            t.keys("RIGHT+B" if k % 12 < 2 else "RIGHT" if k < 6 else "none")
            p.run(1)
            if dead_at is None and body is not None and ST._sx(t.read(ENT + 0x84 * body + 0x34, 16)) <= 0:
                dead_at = k
            h1 = t.read(SHOT_HITS, 32)
            if h1 != h0 and dead_at is not None and k > dead_at:
                res["after"].append(dict(ent(t, t.read(LAST, 8)), frame=k))
            h0 = h1
        res["dead_at"] = dead_at
        res["body_now"] = body is not None and ent(t, body)
    finally:
        res["problems"] = P
        s.close()
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
