#!/usr/bin/env python3
"""soma-pickups spike (research only; docs/design/m8-soma-pickups.md 11): the first slice's spots taken by Soma in the
built playtest image (`make samus-mode`: build/samus-mode/aria-of-fusion-samus-mode.gba), and his page afterwards.

    python3 tools/spikes/soma-pickups/slice.py AREA [AREA...]     # Fusion areas: 0 Main Deck, 1 Sector 1, 2 Sector 2

New as SOMA on a blank chip, the castle's opening skipped as a player does (A, START), Mina's "Go to the station?",
Yes: Fusion's release under the ship. Then, for each spot of those areas the seed names (seeds/soma-pickups.json):
Fusion's own room load from a door of the spot's room (gCurrentArea, gLastDoorUsed, gSubGameMode1 = 0), and
  - a tank spot: his position written into the tank's block (as the soma-pickups check does), the box waited for;
  - a data room: his position written onto the data pad sprite (0x1E), the download and the box waited for;
  - a boss's spot of the slice (Arachnus, the Charge Core-X, Zazabi): no boss fought (lane B's); its Core-X written
    into sprite slot 20 at him in the Main Deck's data room (where the soma-pickups-major check does it; in Arachnus's
    own room the poke was not taken up in a first run), the absorption and the box waited for.
MARS's two metroid spots are skipped (in a first run he died at Main Deck room 46's).
Each spot's box is pictured (build/soma-pickups/slice/<area>-<n>-box.png). Then his page (START, R): pictured, and
every row's choices read back from the page's map (RIGHT stepped round each choosing row), into
build/soma-pickups/slice/page-<areas>.json. The event spots (the auxiliary power, the animals) are not taken: their
consoles run a story event first.
"""
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as M  # noqa: E402
from emu_checks.soma_pickups import decode  # noqa: E402
from emu_checks.soma_pickups_major import core_x, MISC_MAJORS  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

F_X, F_Y = 0x0300125A, 0x0300125C
SPRITES, SPR = 0x03000140, 0x38
LAST_TANK = 0x03004FA4
PK = 0x03006400
AREA_DOORS = 0x0879B894
CORE_IDS = {"Arachnus": 0x3F, "Charge Core-X": 0x56, "Zazabi": 0x44}
PADS = {"Main Deck data room", "Sector 2 data room"}
SLICE_STOP = {"Ridley", "Nettori", "Yakuza", "Auxiliary power", "Animals"}   # not in the slice, or an event console


def door_of(rom, area, room):
    p = struct.unpack_from("<I", rom, AREA_DOORS - 0x08000000 + 4 * area)[0] - 0x08000000
    for i in range(256):
        d = rom[p + 12 * i:p + 12 * i + 12]
        if d[0] == 0:
            return None
        if d[1] == room and d[0] & 0x0F >= 2:
            return i
    return None


def load_room(t, area, door):
    t.write(0x0300002C, 8, area)
    t.write(0x0300002E, 8, door)
    t.write(0x03000BE0, 16, 0)
    for f in range(240):
        t.run(1)
        if f > 10 and t.read(0x03000BE0, 16) == 2:
            break
    t.run(10)
    return t.read(0x0300002C, 8), t.read(0x0300002D, 8)


def sprite(t, sid):
    for i in range(24):
        b = bytes(t.mem(SPRITES + i * SPR, SPR))
        if b[0] & 1 and b[0x1D] == sid and not b[0x34] & 0x80:
            return b[4] | b[5] << 8, b[2] | b[3] << 8
    return None


def banner_up(t):
    return any(t.read(SPRITES + i * SPR, 16) & 1 and t.read(SPRITES + i * SPR + 0x1D, 8) == 0x21 for i in range(24))


def wait_tank(t, shot):
    touched = None
    for f in range(700):
        lt = t.read(LAST_TANK, 16)
        if touched is None and lt:
            touched = f
        if touched is not None and f == touched + 40:
            t.shot(shot)
        if touched is not None and not lt and f > touched:
            t.keys("none")
            return touched, f
        t.keys("A" if touched is not None and f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    return touched, None


def wait_major(t, bit, shot):
    given = seen = None
    for f in range(1100):
        if given is None and t.read(MISC_MAJORS, 32) >> bit & 1:
            given = f
        up = banner_up(t)
        if given is not None and up and seen is None:
            seen = f
        if seen is not None and f == seen + 60:
            t.shot(shot)
        if seen is not None and not up:
            t.keys("none")
            return given, f
        t.keys("A" if seen is not None and f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    return given, None


def text(t):
    pk = bytes(t.mem(PK + 0x10, 112))
    return decode([int.from_bytes(pk[2 * i:2 * i + 2], "little") for i in range(56)])


def page_survey(p, out, tag):
    t = p.t
    p.press("START", 4, 90)
    p.press("R", 4, 60)
    t.shot(os.path.join(out, "page-%s.png" % tag))
    rows = {"hp_mp": M.page_text(t, 4), "level": M.page_text(t, 3), "exp": M.page_text(t, 5)}
    for k, name in enumerate(("red", "blue", "yellow", "weapon", "armor", "accessory", "item")):
        first = M.page_text(t, 6 + k)
        seen = [first]
        for _ in range(60):
            p.press("RIGHT", 4, 8)
            s = M.page_text(t, 6 + k)
            if s == first:
                break
            seen.append(s)
        rows[name] = seen
        p.press("DOWN", 4, 6)
    rows["ability"] = [M.page_text(t, 13 + k) for k in range(6)]
    p.press("B", 4, 60)
    p.press("START", 4, 90)
    return rows


def main():
    areas = [int(a) for a in sys.argv[1:]] or [0]
    img = os.environ.get("IMG") or os.path.join(ROOT, "build", "samus-mode", "aria-of-fusion-samus-mode.gba")
    out = os.path.join(ROOT, "build", "soma-pickups", "slice")
    os.makedirs(out, exist_ok=True)
    rom = open(img, "rb").read()
    seed = SP.load()
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    nm = SP.names(aria)
    spots = [(k, s) for k, s in enumerate(seed["spots"]) if s["area"] in areas and s.get("spot") not in SLICE_STOP]
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=100)
    P = []
    p = AP.Play(t, P)
    log = {"areas": areas, "spots": []}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "New as SOMA")
        for _ in range(200):
            t.run(1)
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        q = M.talk(p, M.MINA_X)
        if q["presses"] is None:
            print("no question", q)
            return
        M.go_yes(p, P, "yes")
        M.release(t)
        t.keys("RIGHT")                               # the facing pose the release leaves him in waits for a direction
        t.run(2)
        t.keys("none")
        t.run(20)
        print("station", t.read(0x0300002C, 8), t.read(0x0300002D, 8), "soma", t.read(0x03006000, 8))
        for n, (k, s) in enumerate(spots):
            want = [nm[kind][i] for kind, i in gets[k]]
            if s.get("fusion") == "Infant Metroid" and "x" in s:
                log["spots"].append({"row": k + 1, "area": s["area"], "room": s["room"], "gets": want,
                                     "result": "skipped: MARS's metroid spot (he died at room 46's in a first run)"})
                continue
            core = s.get("spot") in CORE_IDS          # its Core-X poked in the Main Deck's data room (see below)
            ar, rm = (0, 39) if core else (s["area"], s["room"])
            door = door_of(rom, ar, rm)
            room = load_room(t, ar, door) if door is not None else None
            if core and room == (0, 39):
                room = (s["area"], s["room"])
            shot = os.path.join(out, "%d-%03d-box.png" % (s["area"], n))
            e = {"row": k + 1, "area": s["area"], "room": s["room"], "spot": s.get("spot") or [s["x"], s["y"]],
                 "gets": want, "door": door, "loaded": room}
            if room != (s["area"], s["room"]):
                e["result"] = "room not loaded"
            elif "x" in s:
                for _ in range(3):
                    t.write(F_X, 16, s["x"] * 64 + 32)
                    t.write(F_Y, 16, (s["y"] + 1) * 64 - 1)
                    t.run(1)
                e["touch_close"] = wait_tank(t, shot)
            elif s["spot"] in PADS:
                pos = sprite(t, 0x1E)
                e["pad"] = pos
                if pos:
                    for _ in range(3):
                        t.write(F_X, 16, pos[0])
                        t.write(F_Y, 16, pos[1] - 1)
                        t.run(1)
                    bit = [i for i, m in enumerate(SP.MAJOR_IDS) if m and m[2] == s["spot"]][0]
                    e["given_close"] = wait_major(t, bit, shot)
            elif s["spot"] in CORE_IDS:
                bit = [i for i, m in enumerate(SP.MAJOR_IDS) if m and m[2] == s["spot"]][0]
                core_x(t, CORE_IDS[s["spot"]])
                e["given_close"] = wait_major(t, bit, shot)
            e["text"] = text(t)
            e["pk"] = bytes(t.mem(PK, 12)).hex()
            e["after"] = {"mode": t.read(0x03000BDE, 16), "sub1": t.read(0x03000BE0, 16), "stop": t.read(0x03001348, 16),
                          "room": [t.read(0x0300002C, 8), t.read(0x0300002D, 8)], "xy": [t.read(F_X, 16), t.read(F_Y, 16)]}
            t.shot(os.path.join(out, "%d-%03d-after.png" % (s["area"], n)))
            print(json.dumps(e))
            log["spots"].append(e)
            t.run(20)
            if t.read(0x03000BE0, 16) != 2:
                log["stopped"] = "not in play after row %d" % (k + 1)
                break
        log["page"] = page_survey(p, out, "-".join(map(str, areas)))
        print(json.dumps(log["page"], indent=1))
        log["problems"] = P
    finally:
        t.close()
        with open(os.path.join(out, "page-%s.json" % "-".join(map(str, areas))), "w") as f:
            json.dump(log, f, indent=1)


if __name__ == "__main__":
    main()
