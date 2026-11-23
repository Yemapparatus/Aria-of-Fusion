"""Lane PB (m15-playtest-station.md 3; the lead, 2026-11-22: "Between a save and navigation room I think sector 2,
Soma"). Sector 2's navigation room (room 2) and save room (room 1) are joined by one hatch door (door 8 on room 2's
right, block x 16; door 7 on room 1's left, block x 2; both HATCH_CAN_LOCK; s2_hatches.py). Soma (his record from New
with Skeleton Blaze, Grave Keeper and the blue soul named) comes to Sector 2's elevator room (arrival md-s2-elev-s2, room
29) by the probe, walks right into room 2 and on to its right door. Then attempt after attempt, through the door
and back: each time the room changes, the way back is pressed `delay` frames later (the method's keys), and what
follows is recorded (room, x, y, the hatch's state, his move); then he goes back through the door the ordinary way
(a swing at the hatch, the direction held) for the next attempt the other way.

    python3 tools/spikes/m15-playtest-station/hatch_s2.py BASE BLUE [method:delay ...]
    BASE vanilla|mars|mars-demo; BLUE panther|bat|none; methods walk, slide, backdash, jump, bat, panther

Output build/m15-s2/<base>-<blue>.json and a line per attempt.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_life import F_X, F_Y, Play  # noqa: E402
import projconfig  # noqa: E402

ELEV_S2 = 0x001A                 # crossings/fusion.json arrival 26, md-s2-elev-s2 (room 29)
HATCH = 0x03004DEC               # gHatchData, 6 x 4 bytes
SOMA_MOVE = 0x03006023
BLUE = {"panther": 3, "bat": 2, "none": None}
NAV, SAVE = 2, 1


def hatch_states(t):
    h = bytes(t.mem(HATCH, 24))
    return [(h[4 * i + 2], h[4 * i + 3], h[4 * i + 1] & 3) for i in range(6) if h[4 * i] & 1]


def back_keys(method, back):
    """The keys of a way back (back: the direction back through the door), each (keys, frames)."""
    if method == "walk":
        return ((back, 90),)
    if method == "slide":
        return ((back, 2), ("DOWN", 1), ("DOWN+A", 2), ("none", 60))
    if method == "backdash":
        return (("L", 2), ("none", 60))                 # he faces into the room: the back-dash goes back
    if method == "jump":
        return ((back + "+A", 20), (back, 60))
    if method == "bat":
        return (("R", 2), (back, 80))
    if method == "panther":
        return (("R+" + back, 80),)
    raise ValueError(method)


def main(argv):
    base, blue = argv[1], argv[2]
    plan = [(m.split(":")[0], int(m.split(":")[1], 0)) for m in argv[3:]]
    out = os.path.join(projconfig.BUILD, "m15-s2")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img = os.environ.get("M15_IMAGE")
    if not img:
        img, _ = C.build_variant("m15-s2" + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                                 hero_units=True, test_hooks="hero-probe", **C.base_opts(base))
    p = Play(img, out, "tmp-%s-%s-%d" % (base, blue, os.getpid()))
    t = p.t
    log = {"base": base, "blue": blue, "attempts": []}

    def room():
        return t.read(F.F_ROOM, 8)

    def row(k):
        return {"k": k, "area": t.read(0x0300002C, 8), "room": room(), "x": t.read(F_X, 16), "y": t.read(F_Y, 16), "move": t.read(SOMA_MOVE, 8),
                "hatches": hatch_states(t)}

    def hold_until_room_change(k, maxf):
        r0 = room()
        t.keys(k)
        for f in range(maxf):
            t.run(1)
            if room() != r0:
                return f
        return None

    def go_through(k):
        """Walk `k` to the door: up to the shut hatch (x stops), a swing at it, then on until the room changes."""
        r0, last, still = room(), None, 0
        t.keys(k)
        for _ in range(600):
            t.run(1)
            if room() != r0:
                print("  through %s: %d -> %d (walking)" % (k, r0, room()), flush=True)
                return True
            x = t.read(F_X, 16)
            still = still + 1 if x == last else 0
            last = x
            if still >= 8:
                break
        t.keys("none")
        for _ in range(60):                          # (x stands still through a door's fade too)
            t.run(1)
            if room() != r0:
                print("  through %s: %d -> %d (walking)" % (k, r0, room()), flush=True)
                return True
        for _ in range(4):
            t.keys("none")
            t.run(10)
            t.keys("B")
            t.run(4)
            t.keys("none")
            t.run(30)
            if hold_until_room_change(k, 120) is not None:
                print("  through %s: %d -> %d (after a swing)" % (k, r0, room()), flush=True)
                return True
        return False

    try:
        p.new(soma=True)
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x136] |= 0x10                        # Skeleton Blaze owned and switched on (the slide)
        block[0x13A] |= 0x02
        b = BLUE[blue]
        if b is not None:
            block[0x0E] = b
            block[0xF8 + b // 2] |= 1 << (4 * (b & 1))
        log["record"] = p.put_record(bytes(block), 300, 80) is not None
        log["arrival"] = p.exit_to(ELEV_S2)
        log["lit"] = p.fusion_lit(900)
        t.run(120)
        log["at_elevator"] = row("none")
        f = go_through("RIGHT")
        log["to_nav"] = (f, row("RIGHT"))
        t.keys("none")
        t.run(60)
        side = "RIGHT"                               # in room 2, its right door leads to the save room
        for method, delay in plan:
            if method == "event":                    # gEventCounter set (a navigation room's lock events)
                t.write(0x03000B87, 8, delay)
                print("event", hex(delay), flush=True)
                continue
            if method == "nav":                      # to the navigation pad (block x 9) and stand there; A through
                rows = []                            # whatever talks; then to the door the way `side` says
                for _ in range(400):
                    x = t.read(F_X, 16)
                    if abs(x - 608) <= 8:
                        break
                    t.keys("RIGHT" if x < 608 else "LEFT")
                    t.run(1)
                    if abs(x - 608) <= 40:
                        t.keys("none")
                        t.run(6)
                t.keys("none")
                for f in range(delay):
                    t.keys("A" if f % 20 < 3 else "none")
                    t.run(1)
                    if f % 10 == 0:
                        rows.append(dict(row("nav"), pose=t.read(0x03001245, 8), event=t.read(0x03000B87, 8)))
                log["attempts"].append({"method": "nav", "rows": rows})
                print("nav end", {k: rows[-1][k] for k in ("room", "x", "y", "hatches", "pose", "event")},
                      "poses", sorted({r["pose"] for r in rows}), flush=True)
                t.shot(os.path.join(out, "%s-%s-nav.png" % (base, blue)))
                ok = go_through(side)
                print("after nav through %s: %r room %d" % (side, ok, room()), flush=True)
                continue
            if method == "wait":                     # stand still, walk away from the door, then back to it
                rows = []
                away = "LEFT" if side == "RIGHT" else "RIGHT"
                for k, n in (("none", delay), (away, 120), ("none", 60), (side, 240)):
                    t.keys(k)
                    for _ in range(n):
                        t.run(1)
                        rows.append(row(k))
                log["attempts"].append({"method": "wait", "rows": rows})
                print("wait end", {k: rows[-1][k] for k in ("room", "x", "y", "hatches")}, flush=True)
                t.shot(os.path.join(out, "%s-%s-wait.png" % (base, blue)))
                continue
            fwd, back = side, ("LEFT" if side == "RIGHT" else "RIGHT")
            r0 = room()
            f = go_through(fwd)                      # to the door: a swing opens its hatch when shut
            a = {"method": method, "delay": delay, "from": r0, "to": room(), "frames_to_door": f, "rows": []}
            t.keys("none")
            for _ in range(delay):
                t.run(1)
                a["rows"].append(row("none"))
            for k, n in back_keys(method, back):
                t.keys(k)
                for _ in range(n):
                    t.run(1)
                    a["rows"].append(row(k))
            t.keys("none")
            for _ in range(40):
                t.run(1)
                a["rows"].append(row("none"))
            last = a["rows"][-1]
            a["end"] = last
            log["attempts"].append(a)
            print(method, delay, "from", r0, "to", a["to"], "end", {k: last[k] for k in ("room", "x", "y", "move")},
                  flush=True)
            if last["room"] == a["to"]:
                side = back                          # still in the room it entered: the door is behind him now
            # (back through it: the side stays, he is in the room he came from)
        t.shot(os.path.join(out, "%s-%s-end.png" % (base, blue)))
    finally:
        t.close()
        with open(os.path.join(out, "%s-%s.json" % (base, blue)), "w") as fh:
            json.dump(log, fh)
    print("elevator", log.get("at_elevator"), "to nav", log.get("to_nav"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
