"""Lane PB (m15-playtest-station.md 3.3; the lead, 2026-11-23: "From the navigation room into the save room, then turned
around in the save room and got stuck. Fairly early in the seed."). On a randomizer image (the lead's own,
AOF1-Q3qLNtSprtVRMjewNFKKBQA, 00b57066, or the current tree's): New as SOMA, through the opening, Mina's "Go to the
station?" and Yes (the image's own way to the station, no test unit), Fusion's release under the ship. Then for each
sector's save room 1 the room is loaded through its door from navigation room 2, as Fusion's own door does it
(gCurrentArea, gLastDoorUsed: the save room's door, a black fade started, gSubGameMode1 3: the area connection's
own writes, mf connection.c), and the way back is pressed; then LEFT and RIGHT to see whether he can still move.
Rows: room, x, y, the hatches, his move and pose, Fusion's sub-mode, the swap state.

    python3 tools/spikes/m15-playtest-station/lead_save_room.py IMAGE [method:delay ...]   # methods walk, slide,
                                                                                         # backdash, jump, still
Output build/m15-lead/<image stem>.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
import fusion_doors  # noqa: E402
import fusion_base  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

AREA, ROOM, LAST_DOOR = 0x0300002C, 0x0300002D, 0x0300002E
SUBMODE, FADE = 0x03000BE0, 0x03004E58
X, Y, POSE = 0x0300125A, 0x0300125C, 0x03001245
SOMA_ON, SOMA_MOVE = 0x03006000, 0x03006023
HATCH = 0x03004DEC
NAV, SAVE = 2, 1


def hatches(t):
    h = bytes(t.mem(HATCH, 24))
    return [(h[4 * i + 2], h[4 * i + 3], h[4 * i + 1]) for i in range(6) if h[4 * i] & 1]


def save_doors():
    """{area: (the save room's door from the navigation room, its block x)} for sectors 1-6 (the MARS base's lists)."""
    rom = fusion_base.rom("mars")
    out = {}
    for a in range(1, 7):
        ds = fusion_doors.doors(rom, a)
        for d in ds:
            if d["room"] == SAVE and ds[d["dst_door"]]["room"] == NAV:
                out[a] = (d["index"], d["x"][0])
    return out


def back_keys(method, back, delay=0):
    fwd = "RIGHT" if back == "LEFT" else "LEFT"
    if method == "pad":                              # into the room toward its save pad, then turned round on it
        return ((fwd, delay), (back, 60))
    if method == "padwait":                          # onto the pad and still: its prompt; B (No), then the way back
        return ((fwd, delay), ("none", 150), ("B", 4), ("none", 60), (back, 60))
    if method == "padyes":                           # the same, A on the prompt's first option
        return ((fwd, delay), ("none", 150), ("A", 4), ("none", 200), (back, 60))
    return {"walk": ((back, 90),), "slide": ((back, 2), ("DOWN", 1), ("DOWN+A", 2), ("none", 60)),
            "backdash": (("L", 2), ("none", 60)), "jump": ((back + "+A", 20), (back, 60)),
            "still": (("none", 90),)}[method]


def main(argv):
    img = argv[1]
    plan = [(m.split(":")[0], int(m.split(":")[1])) for m in argv[2:]] or [("walk", 0)]
    out = os.path.join(projconfig.BUILD, "m15-lead")
    os.makedirs(out, exist_ok=True)
    stem = os.path.splitext(os.path.basename(img))[0]
    P = []
    t = T.Tracer(img, os.path.join(out, "tmp-" + stem), timeout=100)
    p = AP.Play(t, P)
    log = {"image": img, "attempts": []}

    def row(k):
        return {"k": k, "area": t.read(AREA, 8), "room": t.read(ROOM, 8), "x": t.read(X, 16), "y": t.read(Y, 16),
                "move": t.read(SOMA_MOVE, 8), "pose": t.read(POSE, 8), "sub": t.read(SUBMODE, 16),
                "soma": t.read(SOMA_ON, 8), "hatches": hatches(t)}

    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        log["new"] = H.new_game(p, 1, P, "New as SOMA")
        hold = None
        for i in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
                hold = i
                break
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        log["talk"] = SM.talk(p, SM.MINA_X)
        log["yes"] = SM.go_yes(p, P, "yes")
        log["release"] = SM.release(t)
        t.run(60)
        log["station"] = row("none")
        print("station", log["station"], "problems", P, flush=True)
        doors = save_doors()
        for a, (door, bx) in sorted(doors.items()):
            back = "LEFT" if bx < 8 else "RIGHT"
            for method, delay in plan:
                t.write(AREA, 8, a)
                t.write(LAST_DOOR, 8, door)
                for i, v in enumerate((6, 0, 0, 0, 0)):          # ColorFadingStart(COLOR_FADING_BLACK_KEEP_HUD)
                    t.write(FADE + i, 8, v)
                t.write(SUBMODE, 16, 3)                          # SUB_GAME_MODE_LOADING_ROOM
                rows = []
                for f in range(200):
                    t.run(1)
                    if t.read(SUBMODE, 16) == 2 and t.read(ROOM, 8) == SAVE and t.read(AREA, 8) == a:
                        break
                arrived = row("arrived")
                pad = method.startswith("pad")
                t.keys("none" if pad else back)                  # held from the room's first frame of play
                for _ in range(0 if pad else delay):
                    t.run(1)
                    rows.append(row(back))
                for k, n in back_keys(method, back, delay):
                    t.keys(k)
                    for _ in range(n):
                        t.run(1)
                        rows.append(row(k))
                t.keys("none")
                t.run(40)
                end = row("none")
                tries = []
                for k in ("LEFT", "RIGHT"):
                    x0, r0 = t.read(X, 16), t.read(ROOM, 8)
                    t.keys(k)
                    t.run(30)
                    tries.append((k, t.read(X, 16) - x0, t.read(ROOM, 8) != r0))
                    t.keys("none")
                    t.run(10)
                stuck = all(dx == 0 and not ch for _, dx, ch in tries)
                a_log = {"area": a, "door": door, "method": method, "delay": delay, "arrived": arrived, "end": end,
                         "tries": tries, "stuck": stuck, "rows": rows}
                log["attempts"].append(a_log)
                print("sector", a, method, delay, "arrived", {k: arrived[k] for k in ("room", "x", "y", "sub")},
                      "end", {k: end[k] for k in ("room", "x", "y", "move", "pose", "sub", "hatches")}, "tries", tries,
                      "STUCK" if stuck else "", flush=True)
                if stuck:
                    t.shot(os.path.join(out, "%s-stuck-%d-%s-%d.png" % (stem, a, method, delay)))
    finally:
        t.close()
        with open(os.path.join(out, stem + ".json"), "w") as fh:
            json.dump(log, fh, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
