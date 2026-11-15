"""She writes none of Aria's OBJ tiles (the lead's play report of 2026-11-14, "there are broken graphics all over
now. The boss doors, many parts of enemy sprites, canisters, breakable objects"; docs/design/m5-samus-castle.md
25).

An Aria OBJ slot is sixteen tiles wide and four rows tall in the 32-tile-wide OBJ grid: read from the ROM, the
base of slot n is the u16 at vanilla 0x080E2B04 + 2n (cvaos GetVRAMOffset 0x0803D8B4, with the flags halfword at
0x02012FEC, 0x0001 in every castle room measured), which gives 0x000, 0x080, 0x100, 0x180, 0x010, 0x090, 0x110,
0x190, 0x200, 0x280, 0x300, 0x380, 0x210, 0x290, 0x310, 0x390. A slot's tiles are therefore four strips of
sixteen, not sixty-four in a row, and a window of hers that is sixty-four in a row straddles two slots. Her
projectile window was 0x0C0-0x0FF, whose right-hand half (0x0D0-0x0DF, 0x0F0-0x0FF) is slot 5's -- which Aria
hands out in every castle room measured.

It is now one whole slot (14) that the unit claims from Aria's allocator, laid out as four strips of sixteen.

samus-slots-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, in the two
castle rooms the lead's report named, entered by Aria's room request:
  N  New as SOMA, Aria's own hero: the yardstick -- what Aria's OBJ tiles hold with nothing of hers in the way.
  S  New as SAMUS: the same rooms.
Judged:
  - S: Aria's allocator marks her projectile slot in use and the unit's own claim bit is set, in both rooms;
  - S: no OAM entry draws from that slot's four strips but hers;
  - S: **every OBJ tile outside her two windows is byte-identical to what it holds for Aria's own hero** in the
    same room -- she writes none of Aria's;
  - S: no sprite of hers crosses a strip's right edge (the unit's own count at the weapons block +0x80 is 0),
    which a window of four strips of sixteen would tear.
Mutation (SAMUS_SLOTS_MUTATE=inpool, the build defines SM_MUT_PROJ_TILES_IN_POOL): the window goes back to
sixty-four tiles in a row at 0x0C0, half of it Aria's slot 5, and the tile comparison fails on exactly those
strips: S fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

OBJ = 0x06010000
OBJ_TAB = 0x02012FF0               # cvaos: 17 slot entries of 8 bytes, bit 0 of byte 0 in use
CTL = 0x0203B000
WPN = 0x0203DD00
PROJ_SLOT = 14                     # samus.c PROJ_SLOT
BODY_SLOTS = (12, 13)              # samus.c BODY_SLOT_L / BODY_SLOT_R
BASES = [0x000, 0x080, 0x100, 0x180, 0x010, 0x090, 0x110, 0x190,
         0x200, 0x280, 0x300, 0x380, 0x210, 0x290, 0x310, 0x390]
# her own windows: the projectile slot, her body's two slots, and the weapon cells at 0x3D0/0x3F0
ROOMS = [((6, 14), (160, 380)), ((0, 5), (215, 300))]
SETTLE = 60


def strips(slot):
    b = BASES[slot]
    return [(b + r * 32, b + r * 32 + 15) for r in range(4)]


def hers(tile):
    for sl in (PROJ_SLOT,) + BODY_SLOTS:
        if any(a <= tile <= b for a, b in strips(sl)):
            return True
    return 0x3D0 <= tile <= 0x3DF or 0x3F0 <= tile <= 0x3FF


def oam_tiles(t):
    d = t.mem(0x07000000, 0x400)
    out = []
    for i in range(128):
        a0 = d[i * 8] | d[i * 8 + 1] << 8
        a2 = d[i * 8 + 4] | d[i * 8 + 5] << 8
        if (a0 & 0x300) != 0x200:
            out.append((i, a2 & 0x3FF))
    return out


def session(img, out, tag, samus, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {}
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
        for room, at in ROOMS:
            aria_room_request(t, room[0], room[1], at[0], at[1])
            p.run(30)
            for _ in range(300):
                p.run(2)
                if t.read(0x02000064, 8) == 1 and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
                    break
            t.run(SETTLE)
            key = "%02d-%02d" % room
            res[key] = {
                "vram": t.mem(OBJ, 0x4000).hex(),
                "slots Aria holds": [i for i in range(17) if t.read(OBJ_TAB + i * 8, 8) & 1],
                "her claim bits": t.read(CTL + 0x4D, 8),
                "entries in her projectile slot": [(i, "0x%03X" % v) for i, v in oam_tiles(t)
                                                   if any(a <= v <= b for a, b in strips(PROJ_SLOT))],
                "crossings": t.read(WPN + 0x80, 32) if samus else None,
            }
            t.shot(os.path.join(out, "%s-%s.png" % (tag, key)))
    finally:
        t.close()
    return res


def samus_slots(check="samus-slots-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SLOTS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "inpool":
        opts["defines"] = {"SM_MUT_PROJ_TILES_IN_POOL": 1}
    img, _ = C.build_variant("slots-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res["rooms"] = {}
    for room, _ in ROOMS:
        key = "%02d-%02d" % room
        rn, rs = n.get(key), s.get(key)
        if not rn or not rs:
            want(False, "%s: one of the heroes never reached it (N %r, S %r)", key, bool(rn), bool(rs))
            continue
        want(PROJ_SLOT in (rs["slots Aria holds"] or []) and (rs["her claim bits"] & 2),
             "%s: her projectile slot %d is not claimed (Aria holds %r, her claim bits 0x%02X)",
             key, PROJ_SLOT, rs["slots Aria holds"], rs["her claim bits"])
        vn, vs = bytes.fromhex(rn["vram"]), bytes.fromhex(rs["vram"])
        bad = [i for i in range(1024) if not hers(i) and vn[i * 32:(i + 1) * 32] != vs[i * 32:(i + 1) * 32]]
        res["rooms"][key] = {
            "slots Aria holds (N)": rn["slots Aria holds"], "slots Aria holds (S)": rs["slots Aria holds"],
            "her claim bits": "0x%02X" % rs["her claim bits"],
            "entries in her projectile slot": rs["entries in her projectile slot"],
            "crossings": rs["crossings"],
            "tiles of Aria's that differ": ["0x%03X" % i for i in bad[:40]], "how many": len(bad),
        }
        want(not bad, "%s: %d OBJ tiles outside her own windows differ from what Aria's own hero has there: %s",
             key, len(bad), " ".join("0x%03X" % i for i in bad[:16]))
        want(rs["crossings"] == 0,
             "%s: %r of her sprites crossed a strip's right edge, which tears them", key, rs["crossings"])
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-slots-mars-demo": samus_slots}
