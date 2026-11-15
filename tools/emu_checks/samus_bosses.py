"""Aria's bosses under Samus (the lead's play report of 2026-11-13: "when I tried to fight Death in the Clock
Tower, he didn't spawn"; src/samus/samus.c obj_slots; docs/design/m5-samus-castle.md 11).

Aria's OBJ VRAM allocator hands out runs of consecutive slots from a table of 17 (cvaos sub_0803D580, slot table
0x02012FF0). A boss asks for eight in a row and deletes itself when the run is not there: with Soma's four slots
held for graphics she never draws, and her body's slot claimed, the longest free run is seven, so Death is created
and deleted in the same frame and the Clock Tower stays empty for her.

The repair is that the unit claims no slot of Aria's any more (m5-samus-castle.md 11.2): the claim it used to
make on her body's own slot was the one thing standing between a boss and its eight, and her sprite does not need
it, because her parts are copied into the window every frame.

samus-bosses-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, each
reaching the room by its header pointer (the room list at vanilla 0x0850E9AC) rather than by a route:
  N  New as SOMA, Aria's own hero: the yardstick, in the Clock Tower (room 157) and in an ordinary room (251).
  S  New as SAMUS, the same two rooms.
Judged, against what Aria does for its own hero in the same image and never against a figure of ours:
  - in room 157 both heroes have Death's update (vanilla 0x080BF5FC) in a slot, with the same HP;
  - the rest of Death (its parts' updates) is there for her as it is for him: every update pointer his run has,
    hers has;
  - in room 251 the two heroes' entity sets match, so ordinary enemies are made for her as they are for him;
  - firing up at Death in his first phase takes HP off his **scythe**, the part Aria holds in her reach, which
    is 16 x 16 at its own place and not the one box her pass used to give every entity (m5 36);
  - Death's update is in a slot for both heroes, with the same HP, and every entity Aria made for him it made
    for her;
  - the longest free run she leaves Aria is at least eight, which is what a boss asks for.
Her projectile window is read here too, with Death in the room: it must already be what loading it again would
give. **No mutation of this check fails that judgment**, including putting the window back inside Aria's pool:
Death does not write over those tiles in the frames after the room loads, only once the fight is under way,
which this check does not drive. It is an invariant worth holding, not a reproduction of the lead's report.
A third part drives **his first phase** (session S only): she is stood under his body and fires upward for 240
frames. Judged, against Aria's own data in the same frames:
  - his body holds +0x72 bit 2 (Aria's "the player's attack cannot reach me", vanilla 0x080421AC) through every
    round and his scythe does not, else the room proves nothing about what she may hit;
  - her projectile step ran and she landed at least one hit, else his HP standing still proves nothing;
  - his HP does not move.
Mutations:
  SAMUS_BOSSES_MUTATE=claim (SM_MUT_CLAIM_SLOT)  the unit claims her body's slot again, the run falls to seven
                                                 and she loses Death.
  SAMUS_BOSSES_MUTATE=box16 (SM_MUT_BOX_16x32)   every enemy gets the same 16 x 32 box again, as before
                                                 2026-11-15: her shots never reach the scythe she is firing at.
  SAMUS_BOSSES_MUTATE=any   (SM_MUT_HIT_ANY)     the hit pass ignores Aria's bit, as it did until 2026-11-15:
                                                 45 hits land on his body in those frames and his 2444 falls.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .save_survival import aria_wait_control

import layout  # noqa: E402
import sram_trace as T  # noqa: E402

A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
ROOM_LIST = 0x0850E9AC             # vanilla: the room header pointers, one per room index
P0, SLOT = 0x020004E4, 0x84        # Aria's entity array and the size of a slot
TAB = 0x02012FF0                   # Aria's OBJ VRAM slot table, 17 entries of 8 bytes, bit 0 = in use
DEATH_UPD = 0x080BF5FC             # cvaos: Death's update (the boss of room 157)
# m5 36: room 251 is visited **first**. Since her weapons reach each enemy's own box, the probe below is a real
# fight -- she takes the scythe's HP down -- and Aria holds the player while a boss fight is engaged, so a room
# change asked for afterwards faded out and never arrived (measured: black screen, no entities, no slots).
ROOMS = ((251, 160, 128), (157, 256, 128))
FRAMES = 90


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def slot_use(t):
    return "".join("X" if t.read(TAB + i * 8, 8) & 1 else "." for i in range(17))


def longest_free(use):
    return max((len(s) for s in use.split("X")), default=0)


PROJ_TILE = 0x0C0                  # src/samus/weapons.c PROJ_TILE: her projectile window (m5 section 22)
PROJ_BYTES = 0x800


def her_window(t, samus):
    """Her projectile window against what loading it again gives. A boss holds a run of eight slots and streams
    its own frames into them every frame, so a window inside Aria's pool is overwritten while the boss lives
    (the lead, 2026-11-14: her beam gone in the Clock Tower, Death's scythe corrupted, both back when he died).
    Hers is in Soma's own slot 1, which Aria hands to nobody while she plays."""
    if not samus:
        return None
    import hashlib
    base = 0x06010000 + PROJ_TILE * 32
    before = hashlib.sha1(bytes(t.mem(base, PROJ_BYTES))).hexdigest()
    t.write(0x0203B040, 8, t.read(0x0203B040, 8) | 2)
    t.run(3)
    return {"window": before,
            "window after loading it again": hashlib.sha1(bytes(t.mem(base, PROJ_BYTES))).hexdigest()}


def visit(t, delta, room, x, y, samus=False):
    """Put the hero in the room by its header pointer and report what Aria created there."""
    hdr = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + room * 4)
    t.write(C.A_ROOM, 32, 0)                       # so the wait below is for a real re-entry
    t.write(A_ROOM_REQ[0], 32, hdr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, (x & 0xFFFF) | ((y & 0xFFFF) << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    entered = t.until(600, C.A_ROOM, 32, "==", hdr)[0]
    aria_wait_control(t, 900)
    t.run(FRAMES)
    ents, hp, parts, own = [], 0, {}, None
    for e in range(0x1B, 0x49):
        fn = t.read(P0 + e * SLOT, 32)
        if not fn:
            continue
        ents.append("0x%08X" % ((fn & ~1) - delta))
        h, idn = t.read(P0 + e * SLOT + 0x34, 16), t.read(P0 + e * SLOT + 0x36, 8)
        hp = max(hp, h)
        if h:
            parts.setdefault(idn, []).append(h)
        if (fn & ~1) - delta == DEATH_UPD:
            own = {"slot": "0x%02X" % e, "dna id": idn, "its own HP": h}
    # Aria splits a boss's HP across the entities that share its DNA id: Death's body carries 2444 and his
    # scythe 2000, which is the 4444 the DNA table gives id 107 (m5 28.3). "biggest HP" is the body alone, so
    # the total is reported beside it.
    return {"entered": entered, "updates": sorted(ents), "biggest HP": hp,
            "Death's own entity": own,
            "HP by DNA id": {str(k): {"parts": v, "total": sum(v)} for k, v in sorted(parts.items())},
            "death": "0x%08X" % DEATH_UPD in ents, "slots": slot_use(t),
            "her graphics": her_window(t, samus)}


SCYTHE_UPD = 0x080BD358            # cvaos: the scythe Death fights with in his first phase (m5 28.3, 30)
HITS = 0x0203B042                  # samus.c CTL+0x42: hits her pass has landed
STEPS = 0x0203DD00 + 0x34          # weapons.c W32(0x34): her projectile step's runs, so a shot was alive
HER_SD = 0x02035800 + 0x1244
CAM_X = 0x0200A09A                  # Aria's camera x in whole pixels


def fight_death(t, delta, out, tag):
    """m5 30 (the lead, 2026-11-15: "It seemed that his body was vulnerable during phase 1 when only the scythe
    should be vulnerable until phase 2").

    Aria keeps a bit for this: every enemy update ends by calling Aria's collision step (vanilla 0x080421AC),
    which skips an entity entirely, before any box is tested, when its byte +0x72 has bit 2 set. Measured here
    over the whole session: Death's body holds that bit for the whole of his first phase while his scythe drops
    it once his entrance is over. She is stood under his body and fires upward; his HP must not move."""
    body = scythe = 0
    for e in range(0x1B, 0x49):
        fn = t.read(P0 + e * SLOT, 32)
        if not fn:
            continue
        v = (fn & ~1) - delta
        if v == DEATH_UPD:
            body = P0 + e * SLOT
        elif v == SCYTHE_UPD:
            scythe = P0 + e * SLOT
    if not body or not scythe:
        return {"error": "Death's body (0x%08X) or his scythe (0x%08X) is not in a slot"
                         % (DEATH_UPD, SCYTHE_UPD)}
    t.run(150)                                         # his entrance: the scythe's own bit clears in it
    res = {"his body": {"HP": t.read(body + 0x34, 16), "+0x72": t.read(body + 0x72, 8)},
           "his scythe": {"HP": t.read(scythe + 0x34, 16), "+0x72": t.read(scythe + 0x72, 8)},
           "hits before": t.read(HITS, 16), "steps before": t.read(STEPS, 32)}
    rows, flags = [], []
    for _ in range(12):
        bx = s16(t.read(body + 0x42, 16)) + t.read(CAM_X, 16)
        t.write(HER_SD + 0x16, 16, (bx + 64) * 4)      # under him, where her shots go up through his box
        for _ in range(5):
            t.cmd("keys UP+B")
            t.run(2)
            t.cmd("keys UP")
            t.run(2)
        t.cmd("keys none")
        flags.append((t.read(body + 0x72, 8), t.read(scythe + 0x72, 8)))
        rows.append((t.read(body + 0x34, 16), t.read(scythe + 0x34, 16), t.read(HITS, 16),
                     t.read(body + 0x0A, 8), bx))
    res.update({"hits after": t.read(HITS, 16), "steps after": t.read(STEPS, 32),
                "his HP while she fired": [r[0] for r in rows],
                "the scythe's HP while she fired": [r[1] for r in rows],
                "+0x72 of each (body, scythe)": flags, "every round": rows,
                "his HP at the end": t.read(body + 0x34, 16),
                "his states": sorted(set(r[3] for r in rows))})
    t.shot(os.path.join(out, "%s-death-fight.png" % tag))
    return res


def session(img, out, tag, samus, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    delta = C.layout.load().aria_delta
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
        res["before"] = {"slots": slot_use(t), "longest free run": longest_free(slot_use(t))}
        for room, x, y in ROOMS:
            res["room %d" % room] = visit(t, delta, room, x, y, samus)
            t.shot(os.path.join(out, "%s-%d.png" % (tag, room)))
            if room == 157 and samus:
                res["his first phase"] = fight_death(t, delta, out, tag)
    finally:
        t.close()
    return res


def samus_bosses(check="samus-bosses-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_BOSSES_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    defines = {"claim": {"SM_MUT_CLAIM_SLOT": 1}, "any": {"SM_MUT_HIT_ANY": 1},
               "box16": {"SM_MUT_BOX_16x32": 1}}.get(mut)
    if defines:
        opts["defines"] = defines
    img, _ = C.build_variant("bosses-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    for room, _, _ in ROOMS:
        key = "room %d" % room
        his, hers = n.get(key) or {}, s.get(key) or {}
        want(his.get("entered") and hers.get("entered"),
             "%s: a hero did not reach it (N %r, S %r)", key, his.get("entered"), hers.get("entered"))
        if room == 157:
            continue                            # the boss gap is judged on its own below
        missing = [u for u in (his.get("updates") or []) if u not in (hers.get("updates") or [])]
        want(not missing, "S, %s: Aria made %r for its own hero and not for her; his set %r, hers %r",
             key, missing, his.get("updates"), hers.get("updates"))
        want(his.get("biggest HP") == hers.get("biggest HP"),
             "S, %s: the biggest HP in the room is %r for her and %r for Aria's own hero",
             key, hers.get("biggest HP"), his.get("biggest HP"))
    want((n.get("room 157") or {}).get("death"),
         "N: Death is not in the Clock Tower for Aria's own hero, so the room is not a fair test: %r",
         n.get("room 157"))
    want((s.get("room 157") or {}).get("death"),
         "S: Death is not in the Clock Tower for her: %r", s.get("room 157"))
    want((n.get("room 157") or {}).get("biggest HP") == (s.get("room 157") or {}).get("biggest HP"),
         "S: the biggest HP in the Clock Tower is %r for her and %r for Aria's own hero",
         (s.get("room 157") or {}).get("biggest HP"), (n.get("room 157") or {}).get("biggest HP"))
    want((n.get("room 157") or {}).get("HP by DNA id") == (s.get("room 157") or {}).get("HP by DNA id"),
         "S: the Clock Tower's bosses do not carry the same HP for her as for Aria's own hero: hers %r, his %r",
         (s.get("room 157") or {}).get("HP by DNA id"), (n.get("room 157") or {}).get("HP by DNA id"))
    missing = [u for u in ((n.get("room 157") or {}).get("updates") or [])
               if u not in ((s.get("room 157") or {}).get("updates") or [])]
    want(not missing, "S, the Clock Tower: Aria made %r for its own hero and not for her", missing)
    run = longest_free((s.get("before") or {}).get("slots") or "")
    want(run >= 8,
         "S: the longest free run of OBJ slots she leaves Aria is %r; a boss asks for eight", run)
    g = (s.get("room 157") or {}).get("her graphics") or {}
    want((s.get("room 157") or {}).get("death"),
         "S: Death is not in a slot in room 157, so her graphics cannot be judged against a boss")
    want(g.get("window") and g["window"] == g.get("window after loading it again"),
         "S: with Death alive, her projectile window is not what loading it again gives (%r -> %r): the boss is "
         "streaming its own frames over her beam, missile and flare graphics (m5 section 22)",
         g.get("window"), g.get("window after loading it again"))
    f = s.get("his first phase") or {}
    want(not f.get("error") and f.get("his body") and f.get("his scythe"),
         "S: Death's first phase was not reached (%r)", f)
    if f.get("his body"):
        flags = f.get("+0x72 of each (body, scythe)") or []
        want(flags and all(b & 4 for b, _ in flags) and all(not (c & 4) for _, c in flags),
             "S: Aria does not hold his body out of reach and his scythe in it through his first phase "
             "(body, scythe) +0x72 by round: %r -- so the room proves nothing about what she may hit", flags)
        want(f.get("steps after", 0) > f.get("steps before", 0) and f.get("hits after", 0) >= 1,
             "S: she did not fire at him at all (her projectile step ran %r -> %r, her hits %r -> %r), so his "
             "HP standing still proves nothing", f.get("steps before"), f.get("steps after"),
             f.get("hits before"), f.get("hits after"))
        scythe = f.get("the scythe's HP while she fired") or []
        want(scythe and min(scythe) < f["his scythe"]["HP"],
             "S: firing up at Death in his first phase took nothing off the scythe, which is the part Aria "
             "holds in her reach: it is 16 x 16 at its own place, and her pass gave every entity the same "
             "16 x 32 box about its position until 2026-11-15 (m5 36). Its HP was %r and it went %r",
             f["his scythe"]["HP"], scythe)
        want(f["his body"]["HP"] == f.get("his HP at the end"),
             "S: firing up into Death's body in his first phase took his HP from %r to %r: Aria holds that "
             "entity out of the player's reach (its +0x72 bit 2, m5 30) and her hit pass does not read it, so "
             "he can be killed before his second phase -- %r",
             f["his body"]["HP"], f.get("his HP at the end"), f.get("his HP while she fired"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-bosses-mars-demo": samus_bosses}
