"""Samus is not hurt by a castle room change (the lead's play report of 2026-11-12: "Samus seems to take damage and be
knocked back immediately upon entering the transition, even though there's no enemy there. This happened at multiple
horizontal screen transitions"; docs/design/m3-heroes.md section 5).

samus-door-hit-mars-demo   The demo image of `make demo-mars` (front end, hero units, the demo's links), MARS demo base.
  S  New as SAMUS, the real ride and crossing into 00-04, then 00-06 near its right-hand door by Aria's room-change
     request (as tools/spikes/samus-speed); RIGHT into 00-09 (the room before the Creaking Skull's, the lead's case),
     then LEFT back into 00-06. Per frame: the room, her slot, her energy, Aria's HP word, her unit's hit counter and
     the player hurtbox Aria's enemies test (IWRAM 0x03001A50, screen pixels).
  N  New as SOMA in the same image, the same request and RIGHT into 00-09: the native player, the yardstick.
Judged: through both room changes and 60 frames after each, no hit of hers (counter and energy unchanged) and she stays
in the room she entered; on the first frame of each new room her hurtbox is on her slot as Soma's is on his (the box's
place relative to the slot equal to his, within 1 px); Soma is not hit either.
Before the repair (measured 2026-11-12): on the first frame in 00-09 her box was still where she had stood at the right
edge of 00-06 (screen x 237 to 249) while Soma's had moved with him (x -3 to 9); Aria's HP word fell 99 to 90 and her
unit gave Fusion's knockback the next frame.
Mutation (SAMUS_DOOR_HIT_MUTATE=stale, the build define SM_MUT_STALE_HURTBOX, never in a shipping build): the box is
left where it was during a room change: S fails.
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

MUT_DEFINES = {"stale": "SM_MUT_STALE_HURTBOX"}
P0 = 0x020004E4                   # Aria's player slot 0
EQ = 0x02035800 + 0x1310          # her gEquipment in her swap buffer
VIS = 0x0203F400 + 0x1C0          # her unit's visitor words: +4 in play, +0x10 hits taken
HOOK = 0x0203F7F0                 # her unit's mark while she is the player ("VIS1")
HURTBOX = 0x03001A50              # the player hurtbox Aria's enemies test: left, top, right, bottom (screen px)
A_HP, A_ROOM, A_MENU, A_CAM = 0x0201327A, 0x0200009E, 0x02000064, (0x0200A09A, 0x0200A09E)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def row(t):
    v = t.read(A_ROOM, 16)
    cam = (t.read(A_CAM[0], 16), t.read(A_CAM[1], 16))
    sx, sy = s16(t.read(P0 + 0x42, 16)), s16(t.read(P0 + 0x46, 16))
    hb = [s16(t.read(HURTBOX + 2 * i, 16)) for i in range(4)]
    return {"room": "%02d-%02d" % (v & 0xFF, v >> 8), "menu": t.read(A_MENU, 8), "sx": sx, "sy": sy,
            "x": sx + cam[0], "y": sy + cam[1], "energy": t.read(EQ, 16), "hpw": t.read(A_HP, 16),
            "hits": t.read(VIS + 0x10, 32), "hb": hb, "rel": [hb[0] - sx, hb[1] - sy, hb[2] - sx, hb[3] - sy]}


def session(img, out, tag, hero, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {"tag": tag}
    rows = []
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, hero, P, "%s: New" % tag)
        if hero == 0:
            W.ride_in(p, P, tag + ": New")
            W.step_off_and_board(p, 0, P, tag + ": board")
            W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
        else:
            p.run(120)
        aria_room_request(t, 0, 6, 700, 150)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(A_MENU, 8) == 1 and (hero == 1 or (t.read(VIS + 4, 8) == 1 and t.read(HOOK, 32) == 0x56495331)):
                break
        p.run(30)
        r0 = row(t)
        res["start"] = r0
        if r0["room"] != "00-06":
            P.append("%s: not in 00-06 after the room request (%s)" % (tag, r0["room"]))
            return res
        legs = [("RIGHT", "00-09")] + ([("LEFT", "00-06")] if hero == 0 else [])
        for keys, room in legs:
            t.keys(keys)
            leg = []
            for _ in range(240):
                t.run(1)
                leg.append(row(t))
                if leg[-1]["room"] == room and leg[-1]["menu"] == 1:
                    break
            t.keys("none")
            first = next((r for r in leg if r["room"] == room), None)
            if first is not None:
                t.shot(os.path.join(out, "%s-%s.png" % (tag, room)))
            for _ in range(60):
                t.run(1)
                leg.append(row(t))
            rows += leg
            res[room] = {"first": first, "end": leg[-1], "hits": [leg[0]["hits"], leg[-1]["hits"]],
                         "energy": [leg[0]["energy"], leg[-1]["energy"]], "hpw": [leg[0]["hpw"], leg[-1]["hpw"]],
                         "rooms": sorted(set(r["room"] for r in leg))}
    finally:
        t.close()
    with open(os.path.join(out, "%s-rows.json" % tag), "w") as f:
        json.dump(rows, f)
    return res


def door_hit(check="samus-door-hit-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_DOOR_HIT_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut in MUT_DEFINES:
        opts["defines"] = {MUT_DEFINES[mut]: 1}
    img, info = C.build_variant("door-hit-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                                front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    s = session(img, out, "S", 0, P)
    n = session(img, out, "N", 1, P)
    res["S"], res["N"] = s, n
    for room in ("00-09", "00-06"):
        leg = s.get(room)
        want(leg is not None, "S: the room change into %s was not made", room)
        if not leg:
            continue
        want(leg["hits"][0] == leg["hits"][1] and leg["energy"][0] == leg["energy"][1],
             "S: hurt entering %s (hits %r, energy %r, Aria's HP word %r)", room, leg["hits"], leg["energy"], leg["hpw"])
        want(leg["end"]["room"] == room, "S: thrown back out of %s (last room %s)", room, leg["end"]["room"])
    nl = n.get("00-09")
    want(nl is not None and nl["hpw"][0] == nl["hpw"][1], "N: Soma hurt entering 00-09 (HP %r)",
         nl and nl["hpw"])
    sf, nf = (s.get("00-09") or {}).get("first"), (nl or {}).get("first")
    want(sf is not None and nf is not None and all(abs(a - b) <= 1 for a, b in zip(sf["rel"], nf["rel"])),
         "S/N: on the first frame in 00-09 her hurtbox relative to her slot is %r, Soma's %r (boxes %r, %r)",
         sf and sf["rel"], nf and nf["rel"], sf and sf["hb"], nf and nf["hb"])
    bf = (s.get("00-06") or {}).get("first")
    want(bf is not None and nf is not None and all(abs(a - b) <= 1 for a, b in zip(bf["rel"], nf["rel"])),
         "S: on the first frame back in 00-06 her hurtbox relative to her slot is %r (Soma's rule %r)",
         bf and bf["rel"], nf and nf["rel"])
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-door-hit-mars-demo": door_hit}
