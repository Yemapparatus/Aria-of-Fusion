"""The Clock Tower's breakable floors break under her (the lead's play report of 2026-11-14, "Breakable floors are
now solid, but they don't break like they should when Soma stands on them"; docs/design/m5-samus-castle.md 24).

Read from the ROM (vanilla addresses). Object32Update (0x080597DC) registers itself in Aria's standable list
while the hero is within 32 px and, while its +0x0A is 0, runs its own state machine (sub_08059580, a table of
five at 0x080595BC). **State 0 (0x080595D0) advances only while the word at 0x02013190 is this object** -- then
it plays its sound and the later states count down and delete it. Aria's own hero writes that word in its
standable loop (0x08014CD6) for the one entry it stands on. Nothing of ours wrote it, so under her a breakable
floor did not change a single byte.

The unit now names that entity itself, by Aria's own window (0x08014C62-0x08014CDA): her x between the box's
edges, her feet from one pixel above the box's top to eight below it, widened by the entry's kind byte. The same
reading fixed the boxes themselves: the four bytes at +4 of a hitbox entry are an x offset, a y offset, a WIDTH
and a HEIGHT, and the unit had read the last two as a right and a bottom, which made every box 16 px too wide.

samus-floor-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, in room
06-14 next to the Clock Tower's lower save (reached by Aria's room request), each hero stood on the middle one of
its three breakable floors:
  N  New as SOMA, Aria's own hero: the yardstick -- that this really is a floor that breaks when stood on.
  S  New as SAMUS: the same floor.
Judged:
  - the room holds three of them, at room y 416 (else the room proves nothing);
  - N: under Aria's own hero the floor runs through its states and its slot empties;
  - S: under her it does the same;
  - S: the unit named that entity to Aria (0x02013190 and its own record at 0x0203F670) while she stood there;
  - S: every box the unit kept is exactly as wide as the registering entity's own hitbox width, and no wider --
    the 16 px too wide of before would hold her a tile past a platform's right edge.
Mutation (SAMUS_FLOOR_MUTATE=nostanding, the build defines SM_MUT_NO_STANDING): the unit names nothing, as
before, and under her the floor never leaves state 0: S fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import layout  # noqa: E402
import sram_trace as T  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
OBJ32 = 0x080597DC                 # Object32Update: the breakable floor (and the gear) special object 0x32
STAND_ON = 0x02013190              # cvaos: the standable entity the hero stands on
PLAT_HITBOX = 0x03001A58           # Aria's hitbox table, 8 bytes an entry; its +4 is (x, y, width, height)
PLATS, PLATS_N = 0x0203F640, 0x0203F660     # samus.c: the unit's own boxes
PLAT_ON = 0x0203F670                        # samus.c: the entity the unit says she stands on
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
SD = 0x02035800 + 0x1244
ROOM, ENTRY, FLOOR_Y = (6, 14), (160, 380), 416
WATCH = 150


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s8(v):
    return v - 0x100 if v & 0x80 else v


def floors(t, delta):
    """Every slot whose update is Object32Update, with its room position."""
    out = []
    cx, cy = t.read(CAM_X, 16), t.read(CAM_Y, 16)
    for e in range(0xE0):
        a = P0 + e * SLOT
        fn = t.read(a, 32)
        if fn and (fn & ~1) - delta == OBJ32:
            out.append({"slot": e, "at": a, "x": s16(t.read(a + 0x42, 16)) + cx,
                        "y": s16(t.read(a + 0x46, 16)) + cy})
    return out


def kept_boxes(t):
    """Each box the unit kept: left, top, right, bottom, in Aria room pixels."""
    out = []
    for i in range(t.read(PLATS_N, 8)):
        b = [s16(t.read(PLATS + i * 8 + j * 2, 16)) for j in range(4)]
        out.append({"box": b, "width": b[2] - b[0]})
    return out


def own_boxes(t, fl):
    """Each floor's own box by Aria's own arithmetic (cvaos 0x08014BE6-0x08014C4C): the four bytes at +4 of its
    hitbox entry are an x offset, a y offset, a WIDTH and a HEIGHT, mirrored when +0x58 bit 6 is set."""
    cx, cy = t.read(CAM_X, 16), t.read(CAM_Y, 16)
    out = []
    for f in fl:
        a = f["at"]
        row = t.mem(PLAT_HITBOX + 8 * t.read(a + 0x73, 8), 8)
        x, y = s16(t.read(a + 0x42, 16)) + cx, s16(t.read(a + 0x46, 16)) + cy
        if t.read(a + 0x58, 8) & 0x40:
            right = x - s8(row[4])
            left = right - row[6]
        else:
            left = x + s8(row[4])
            right = left + row[6]
        out.append({"slot": "0x%02X" % f["slot"], "left": left, "right": right, "width": row[6]})
    return out


def box_widths(kept, own):
    """Each kept box beside the floor its left edge names, and that floor's own width."""
    out = []
    for b in kept:
        near = [o for o in own if abs(o["left"] - b["box"][0]) <= 4]
        out.append({"kept": b["box"], "width": b["width"],
                    "its floor": near[0]["slot"] if near else None,
                    "that floor's width": near[0]["width"] if near else None})
    return out


def session(img, out, tag, samus, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {}
    delta = layout.load().delta("aria")
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        if samus:
            H.new_game(p, 0, P, tag + ": New as SAMUS")
            W.ride_in(p, P, tag + ": New")
            W.step_off_and_board(p, 0, P, tag + ": board")
            W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
        else:
            H.new_game(p, 1, P, tag + ": New as SOMA")
            p.run(120)
        aria_room_request(t, ROOM[0], ROOM[1], ENTRY[0], ENTRY[1])
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
                break
        t.run(40)
        fl = floors(t, delta)
        res["floors"] = [{"slot": "0x%02X" % f["slot"], "x": f["x"], "y": f["y"]} for f in fl]
        if not fl:
            return res
        f = fl[len(fl) // 2]
        a, ox, oy = f["at"], f["x"], f["y"]
        res["chosen"] = {"slot": "0x%02X" % f["slot"], "x": ox, "y": oy}
        row = t.mem(PLAT_HITBOX + 8 * t.read(a + 0x73, 8), 8)
        res["its hitbox"] = {"x": s8(row[4]), "y": s8(row[5]), "width": row[6], "height": row[7]}
        for _ in range(6):
            if samus:
                t.write(SD + 0x16, 16, (ox + 64) * 4)
                t.write(SD + 0x18, 16, (oy - 10) * 4)
            else:
                t.write(P0 + 0x42, 16, (ox - t.read(CAM_X, 16)) & 0xFFFF)
                t.write(P0 + 0x46, 16, (oy - 10 - t.read(CAM_Y, 16)) & 0xFFFF)
            t.run(1)
        t.run(20)
        if samus:
            res["boxes while she stands on it"] = box_widths(kept_boxes(t), own_boxes(t, floors(t, delta)))
        rows = []
        for _ in range(WATCH):
            t.run(1)
            rows.append({"state": t.read(a + 0x0B, 8), "alive": bool(t.read(a, 32)),
                         "named": t.read(STAND_ON, 32), "ours": t.read(PLAT_ON, 32)})
        res["states seen"] = sorted({r["state"] for r in rows})
        res["emptied"] = not rows[-1]["alive"]
        res["named it"] = sum(1 for r in rows if r["named"] == a)
        res["our record named it"] = sum(1 for r in rows if r["ours"] == a)
        res["every 20 frames"] = rows[::20]
        t.shot(os.path.join(out, "%s.png" % tag))
    finally:
        t.close()
    return res


def samus_floor(check="samus-floor-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_FLOOR_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "nostanding":
        opts["defines"] = {"SM_MUT_NO_STANDING": 1}
    img, _ = C.build_variant("floor-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    want(len(n.get("floors") or []) == 3 and all(f["y"] == FLOOR_Y for f in n["floors"]),
         "%02d-%02d does not hold its three breakable floors at room y %d (%r), so the room proves nothing",
         ROOM[0], ROOM[1], FLOOR_Y, n.get("floors"))
    want((n.get("states seen") or [0]) != [0] and n.get("emptied"),
         "N: the floor does not break under Aria's own hero (states %r, slot emptied %r), so the room proves "
         "nothing", n.get("states seen"), n.get("emptied"))
    want((s.get("states seen") or [0]) != [0],
         "S: the floor never leaves state 0 under her (states %r): it does not break", s.get("states seen"))
    want(s.get("emptied"), "S: the floor's slot is still filled after %d frames under her: it did not break away",
         WATCH)
    want((s.get("named it") or 0) > 0 and (s.get("our record named it") or 0) > 0,
         "S: the unit never named that entity to Aria (0x02013190 on %r frames, its own record on %r)",
         s.get("named it"), s.get("our record named it"))
    bw = s.get("boxes while she stands on it") or []
    want(bw and all(b["its floor"] and b["width"] == b["that floor's width"] for b in bw),
         "S: a box the unit kept is not the width its own floor's hitbox entry gives: %r", bw)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-floor-mars-demo": samus_floor}
