"""Lane PB, batch 15 (m15-playtest-station.md 12; the lead, 2026-11-26: "Logic should count bat"). Every one-block
passage the station's walker (tools/soma_logic.py, its low form: the slide's kit, which holds the Giant Bat) passes
with every soul, flown by the bat.

  list   python3 tools/spikes/m15-playtest-station/bat_passages.py list
         The passages (tools/soma_logic.py passages: the cells the walker reaches only in its low form, every soul,
         whose neighbours across are solid clipdata; the MARS base's rooms read at run time), grouped into straight
         runs, across (one block high) and shafts (one block wide, two blocks or more), each marked wet when it lies in
         its room's liquid (room_liquids). Writes build/m15-bat/runs.json.
  fly    python3 tools/spikes/m15-playtest-station/bat_passages.py fly AREA     # M15_IMAGE: a prebuilt MARS image
         For each room of the area with runs: loaded through one of its doors (the soma-boss warp), the bat made (R,
         MP refilled; Skula equipped, as the logic asks for a wet passage, and Galamoth, as it asks for a cold room;
         HP refilled), and for each run: the bat put at one end, its body in the passage's line (across: its feet on
         the row's lowest pixel, its middle on the first block's; shafts: its middle on the column's, its feet on the
         top block's lowest pixel), then the key along it held until its middle is in the run's far block or it has
         not moved for 12 frames; then back the other way. Writes build/m15-bat/fly-AREA.json and one line per run.

The bat's own movement and the small body (soma.c bat_frame, bat_passage) decide; nothing is poked but its place,
MP and HP, Fusion's invincibility timer kept up (an enemy's hit ends the flight: not the passage's doing), and the
room's Powamps (the walker's walls until killed) and tanks cleared from its clipdata in RAM (a touched tank's message stops the game). A door's
cells (soma_logic.door_cells) are left out of the runs: a run ends before a door, through which the
bat goes as it goes through any (VERIFIED by hand once: Main Deck room 20's tunnel into room 72).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "m15-bat")
POWAMP = 0xBD                               # mf PSPRITE_POWAMP
INVINC = 0x03001249                         # mf gSamusData.invincibilityTimer (soma_life INVINC): kept up while flown


def runs_list():
    import fusion_base
    import soma_logic as L
    rom = fusion_base.rom("mars")
    W = L.station(rom)
    liq = L.room_liquids(rom)
    out = []
    for (a, r), cells in sorted(L.passages(W).items()):
        rm = W["rooms"][(a, r)]
        w, h, k = rm["w"], rm["h"], rm["k"]
        doors = [i for i, d in enumerate(W["doors"][a]) if d["room"] == r]
        dcells = set()
        for i in doors:
            dcells |= L.door_cells(W["doors"][a][i], rm)
        cells = cells - dcells                  # a door's cells are its transition: the run ends before them

        def so(x, y):
            return not (0 <= x < w and 0 <= y < h) or k[y * w + x] in ("solid", "elev")
        across = {(x, y) for (x, y) in cells if so(x, y - 1) and so(x, y + 1)}
        shaft = {(x, y) for (x, y) in cells if so(x - 1, y) and so(x + 1, y)}
        seen = set()
        for (x, y) in sorted(across, key=lambda c: (c[1], c[0])):
            if (x, y) in seen:
                continue
            x1 = x
            while (x1 + 1, y) in across:
                x1 += 1
            seen |= {(xx, y) for xx in range(x, x1 + 1)}
            out.append({"area": a, "room": r, "doors": doors, "kind": "across", "row": y, "a": x, "b": x1,
                        "wet": (a, r) in liq and y >= liq[(a, r)]})
        seen = set()
        for (x, y) in sorted(shaft):
            if (x, y) in seen:
                continue
            y1 = y
            while (x, y1 + 1) in shaft:
                y1 += 1
            seen |= {(x, yy) for yy in range(y, y1 + 1)}
            if y1 > y:
                out.append({"area": a, "room": r, "doors": doors, "kind": "shaft", "col": x, "a": y, "b": y1,
                            "wet": (a, r) in liq and y1 >= liq[(a, r)]})
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "runs.json"), "w") as f:
        json.dump(out, f, indent=0)
    print(len(out), "runs:", sum(1 for q in out if q["kind"] == "across"), "across,",
          sum(1 for q in out if q["kind"] == "shaft"), "shafts,", sum(1 for q in out if q["wet"]), "wet; rooms",
          len({(q["area"], q["room"]) for q in out}), "; longest",
          max(q["b"] - q["a"] + 1 for q in out))
    return out


def tank_cells(area, room):
    """The cells of the room's tanks (clip values named ..._TANK), from the MARS base: a tank in a passage is taken by
    the bat's touch and its message stops the game, so the survey clears them in RAM first."""
    import fusion_base
    import soma_logic as L
    import soma_pickups as SP
    names = L.clip_names()
    _, _, (w, h, grid) = SP.room_layer(fusion_base.rom("mars"), area, room, 0x14)
    return [(i % w, i // w) for i, v in enumerate(grid) if "TANK" in (names.get(v) or "")]


def clip_addr(t, bx, by):
    return t.read(0x0300009C, 32) + 2 * (by * t.read(0x030000A0, 16) + bx)


def banner_close(t):
    """MARS's message banner (sprite 0x21) up: A every 40 frames until it is gone."""
    for f in range(900):
        up = any(t.read(0x03000140 + i * 0x38, 16) & 1 and t.read(0x03000140 + i * 0x38 + 0x1D, 8) == 0x21
                 for i in range(24))
        if not up:
            return f
        t.keys("A" if f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    return None


def fly(area):
    from emu_checks import _common as C
    from emu_checks import soma_visitor as V
    from emu_checks.soma_boss import warp
    from emu_checks.soma_life import Play
    from emu_checks.soma_bat import set_at, pos, BAT, SOMA_MP, GIANT_BAT, GUARD
    runs = [q for q in json.load(open(os.path.join(OUT, "runs.json"))) if q["area"] == area]
    C.set_out(OUT)
    img = os.environ["M15_IMAGE"]
    p = Play(img, OUT, "tmp-fly-%d-%d" % (area, os.getpid()))
    t = p.t
    res = []
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = GIANT_BAT
        block[0xF8 + GIANT_BAT // 2] |= 1 << (4 * (GIANT_BAT & 1))
        block[0x0F] = 2                                   # Skula equipped (the bat flies in a liquid with it)
        block[0x112] |= 1 << 4
        block[0x136 + 5 // 2] |= 1 << 4                   # Galamoth owned and on (the Varia Suit to him: the cold's
        block[0x13A] |= 1 << 5                            # push, which ends a flight, is gone, as the logic asks)
        p.put_record(bytes(block), 999, 400)
        p.exit_to(0x0001)
        p.fusion_lit()
        for room in sorted({q["room"] for q in runs}):
            rr = [q for q in runs if q["room"] == room]
            for _ in range(400):
                if t.read(0x03000BE0, 16) == 2:
                    break
                t.run(1)
            got = None
            for door in rr[0]["doors"][:3]:
                got = warp(t, area, door)
                if got == [area, room]:
                    break
            if got != [area, room]:
                for q in rr:
                    res.append(dict(q, ok=None, why="room not loaded: %r" % (got,)))
                    print(area, room, q["kind"], "NOT LOADED", got, flush=True)
                continue
            tanks = tank_cells(area, room)
            for q in rr:
                for _ in range(400):                    # a door the last leg went through: its transition ends first
                    if t.read(0x03000BE0, 16) == 2:
                        break
                    t.run(1)
                if t.read(0x0300002C, 8) != area or t.read(0x0300002D, 8) != room:
                    for door in rr[0]["doors"][:3]:     # a door at a run's end took the bat out: back again
                        if warp(t, area, door) == [area, room]:
                            break
                banner_close(t)
                for (cx, cy) in tanks:
                    t.write(clip_addr(t, cx, cy), 16, 0)
                for i in range(24):                     # the Powamps: a wall until killed (soma_logic's walker counts
                    sa = 0x03000140 + i * 0x38          # them so: powamp_killed), killed here (status 0)
                    if t.read(sa, 16) & 1 and t.read(sa + 0x1D, 8) == POWAMP and not t.read(sa + 0x34, 8) & 0x80:
                        t.write(sa, 16, 0)
                t.write(SOMA_MP, 16, 400)
                t.write(0x03006030, 16, 999)                  # his HP (a lava passage's burns)
                t.write(INVINC, 8, 60)
                for _ in range(3):                      # the bat: its soul on (struct Guard +0) and flying
                    if t.read(GUARD, 8) == 1 and t.read(BAT, 8) == 2:
                        break
                    if t.read(GUARD, 8) == 1:           # on but not flying (a room change ended it): off first
                        t.keys("R")
                        t.run(3)
                        t.keys("none")
                        t.run(20)
                    t.keys("R")
                    t.run(3)
                    t.keys("none")
                    t.run(12)
                legs = []
                for leg in ((q["a"], q["b"]), (q["b"], q["a"])):
                    s0, s1 = leg
                    if q["kind"] == "across":
                        set_at(t, s0 * 16 + 8, (q["row"] + 1) * 16 - 1)
                        key = "RIGHT" if s1 > s0 else "LEFT"
                        goal = lambda x, y: (x >= s1 * 16 + 4) if s1 > s0 else (x <= s1 * 16 + 12)  # noqa: E731
                    else:
                        set_at(t, q["col"] * 16 + 8, (s0 + 1) * 16 - 1 if s1 > s0 else (s0 + 1) * 16 - 1)
                        key = "DOWN" if s1 > s0 else "UP"
                        goal = lambda x, y: ((y - 8) >= s1 * 16 + 4) if s1 > s0 else ((y - 8) <= s1 * 16 + 12)  # noqa: E731
                    t.run(2)
                    if t.read(BAT, 8) != 2 or t.read(GUARD, 8) != 1:
                        legs.append({"ok": None, "why": "no bat"})
                        continue
                    mp0 = t.read(SOMA_MP, 16)
                    t.keys(key)
                    last, still, ok, f = None, 0, False, 0
                    for f in range(abs(s1 - s0) * 8 + 60):
                        t.write(INVINC, 8, 60)          # no enemy's hit ends the flight (geometry only)
                        t.run(1)
                        x, y = pos(t)
                        if goal(x, y):
                            ok = True
                            break
                        still = still + 1 if (x, y) == last else 0
                        last = (x, y)
                        if still >= 12:
                            break
                    t.keys("none")
                    legs.append({"ok": ok, "frames": f + 1, "at": pos(t), "mp": mp0 - t.read(SOMA_MP, 16), "key": key,
                                 "room": [t.read(0x0300002C, 8), t.read(0x0300002D, 8)],
                                 "mode": [t.read(0x03000BDE, 16), t.read(0x03000BE0, 16)],
                                 "soma": bytes(t.mem(0x03006000, 0x40)).hex(), "pose": t.read(0x03001245, 8)})
                    if legs[-1]["room"] != [area, room]:
                        legs[-1]["ok"] = None           # left the room: not a verdict on the run
                        break
                q2 = dict(q, legs=legs, ok=all(lg.get("ok") for lg in legs))
                res.append(q2)
                print(area, room, q["kind"], q.get("row", q.get("col")), q["a"], q["b"],
                      ["%s:%s" % (lg.get("key"), lg.get("ok")) for lg in legs], flush=True)
    finally:
        t.close()
    with open(os.path.join(OUT, "fly-%d.json" % area), "w") as f:
        json.dump(res, f, indent=0, default=str)
    return res


def main(argv):
    if argv[1] == "list":
        runs_list()
    else:
        fly(int(argv[2]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
