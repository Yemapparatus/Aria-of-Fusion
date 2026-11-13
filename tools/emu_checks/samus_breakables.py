"""Samus breaks the castle's other breakables: soul canisters, wall torches and the Top Floor's large candles (the
lead's third and fourth play reports of 2026-11-13; src/samus/candles.c; docs/design/m5-samus-walls.md sections 6
and 7).

samus-breakables-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, each in
the two rooms the lead named, entered by Aria's room request:
  N  New as SOMA (Aria's own hero, the yardstick).
  S  New as SAMUS, the real ride and crossing, then the same two rooms.
  00-05, "the merman room with the water": the grey soul canister (a room entity of type 4, a pickup, whose update is
     cvaos 0x08044840, so it lives in Aria's pickup pool: the unit gates that update) and the two wall torches
     (special object 15, update 0x08050E3C, "flames in merman room by canister still not breakable").
  09-10, the Top Floor's bottom room: its row of five large candles (special object 14, update 0x08050CC0).
Recorded per frame for every one of those entities: its state (+0x0A, 1 once it is broken), its hidden bit (+0x58
bit 5) and whether its slot is still filled; and, before and after, which slots of Aria's pickup pool hold what, so
that the entities a break creates (the soul, the drop) can be compared between the heroes.
Judged: in N each of the three kinds is broken by Aria's own hero (the yardstick); in S the same kinds are broken,
the pool entities her breaks create are the same kinds his create, and the unit counted them (BRK+5 canisters,
BRK+6 torches and large candles).
Mutation (SAMUS_BREAKABLES_MUTATE=none, the build defines SM_MUT_NO_CANISTERS and SM_MUT_NO_CANDLES): her weapons
break none of them: S fails.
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
POOL_FIRST, POOL_LAST = 0x49, 0xCF         # Aria's pickup and effect pool (its own allocator call names the range)
CANISTER, BIGCANDLE, TORCH = 0x08044840, 0x08050CC0, 0x08050E3C
CAN = 0x0203F7A0                           # candles.c: +0 test switches, +4 candles broken
BRK = 0x0203F7D8                           # candles.c: +5 canisters broken, +6 torches and large candles broken

# the rooms, where the hero is put in each, and what is broken there (the tries are frames per target)
ROOMS = [
    {"room": (0, 5), "at": (215, 300), "kinds": [("canister", CANISTER, 1), ("torch", TORCH, 1)], "tries": 90},
    {"room": (9, 10), "at": (160, 170), "kinds": [("bigcandle", BIGCANDLE, 1)], "tries": 70},
]


def slots_of(t, update, delta):
    """Every entity slot (room entities and the pool) whose update is the vanilla address given."""
    return [e for e in range(0x1B, POOL_LAST + 1)
            if t.read(P0 + e * SLOT, 32) and (t.read(P0 + e * SLOT, 32) & ~1) - delta == update]


def pool(t, delta):
    out = {}
    for e in range(POOL_FIRST, POOL_LAST + 1):
        fn = t.read(P0 + e * SLOT, 32)
        if fn:
            out["0x%02X" % e] = "0x%08X" % ((fn & ~1) - delta)
    return out


def to_room(p, t, samus, room, at):
    """Aria's room request, waited out until the room itself has changed (the game mode is already 1 from the room
    the hero is leaving, so that alone says nothing)."""
    for _ in range(3):
        aria_room_request(t, room[0], room[1], at[0], at[1])
        p.run(30)
        for _ in range(150):
            p.run(2)
            if W.a_room(t) == room and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
                break
        p.run(40)
        if W.a_room(t) == room:
            return True
    return False


def hit_one(t, a, samus, tries):
    """Walk to the entity at slot address `a` and attack it until its state says it is broken (or its slot empties).
    Both the hero's +0x42 and the entity's are positions on the screen, so their difference is the real one; she
    fires along the ground or straight up, he swings or jumps and swings."""
    for k in range(tries):
        if not t.read(a, 32):
            return k
        if t.read(a + 0x0A, 8):
            return k
        dx = AP.AC.sx(t.read(a + 0x42, 16)) - AP.AC.sx(t.read(P0 + 0x42, 16))
        dy = AP.AC.sx(t.read(a + 0x46, 16)) - AP.AC.sx(t.read(P0 + 0x46, 16))
        side = "RIGHT" if dx > 0 else "LEFT"
        fire = (k % 8) < 2
        if samus:
            if dy < -16:                                      # above her: walk under it, then shoot straight up
                t.keys((side + "+B" if fire else side) if abs(dx) > 10 else ("UP+B" if fire else "UP"))
            elif abs(dx) > 8:
                t.keys(side + "+B" if fire else side)
            else:
                t.keys("B" if fire else "none")
        else:
            if abs(dx) > 14:
                t.keys(side + "+B" if fire else side)
            elif dy < -16:
                t.keys("A+B" if (k % 16) >= 10 else "A")      # a jump, then a swing near its top
            else:
                t.keys(side + "+B" if fire else side)
        t.run(1)
    t.keys("none")
    return tries


def do_room(t, p, samus, spec, tag, P):
    """One room: who is there, what breaks, and what the breaks leave in Aria's pickup pool."""
    delta = layout.load().aria_delta
    if not to_room(p, t, samus, spec["room"], spec["at"]):
        P.append("%s: room %02d-%02d was not entered (in %r)" % ((tag,) + spec["room"] + (W.a_room(t),)))
        return {"room": W.a_room(t)}
    res = {"room": W.a_room(t), "hero_x": W.a_x(t), "pool_before": pool(t, delta)}
    for name, upd, want in spec["kinds"]:
        slots = slots_of(t, upd, delta)
        res[name] = {"slots": ["0x%02X" % e for e in slots], "broken": [], "frames": []}
        if not slots:
            P.append("%s: no %s in room %02d-%02d" % ((tag, name) + spec["room"]))
            continue
        for e in slots[:want]:
            a = P0 + e * SLOT
            k = hit_one(t, a, samus, spec["tries"])
            if not t.read(a, 32) or t.read(a + 0x0A, 8):
                res[name]["broken"].append("0x%02X" % e)
            res[name]["frames"].append(k)
        t.keys("none")
        p.run(20)
    res["pool_after"] = pool(t, delta)
    res["pool_new"] = sorted({v for s, v in res["pool_after"].items() if res["pool_before"].get(s) != v})
    return res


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
            p.run(90)
        for spec in ROOMS:
            res["%02d-%02d" % spec["room"]] = do_room(t, p, samus, spec, tag, P)
            t.shot(os.path.join(out, "%s-%02d-%02d.png" % ((tag,) + spec["room"])))
        res["counters"] = {"canisters": t.read(BRK + 5, 8), "torches_and_large": t.read(BRK + 6, 8),
                           "candles": t.read(CAN + 4, 32)}
    finally:
        t.close()
    return res


def samus_breakables(check="samus-breakables-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_BREAKABLES_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "none":
        opts["defines"] = {"SM_MUT_NO_CANISTERS": 1, "SM_MUT_NO_CANDLES": 1}
    img, _ = C.build_variant("breakables-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    for room, kinds in (("00-05", ("canister", "torch")), ("09-10", ("bigcandle",))):
        for kind in kinds:
            nk = (n.get(room) or {}).get(kind) or {}
            sk = (s.get(room) or {}).get(kind) or {}
            want(nk.get("broken"), "N: Aria's own Soma broke no %s in %s (its slots %r, %r frames: the "
                 "yardstick)", kind, room, nk.get("slots"), nk.get("frames"))
            want(sk.get("broken"), "S: her weapons broke no %s in %s (its slots %r, %r frames)",
                 kind, room, sk.get("slots"), sk.get("frames"))
        # what a break leaves in Aria's pickup pool (the soul a canister holds, the drop a candle makes) must be the
        # same kinds for her as for Aria's own hero, which is what says her break ran Aria's own routines
        nn, sn = set((n.get(room) or {}).get("pool_new") or []), set((s.get(room) or {}).get("pool_new") or [])
        want(nn and sn and sn & nn, "%s: the entities her breaks created are %r, Soma's %r (some of the same kinds "
             "wanted)", room, sorted(sn), sorted(nn))
    cnt = s.get("counters") or {}
    want(cnt.get("canisters") == 1, "S: the unit counted %r canisters broken (1 wanted)", cnt.get("canisters"))
    want(cnt.get("torches_and_large") and cnt["torches_and_large"] >= 2,
         "S: the unit counted %r torches and large candles broken (at least 2 wanted: one of each)",
         cnt.get("torches_and_large"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-breakables-mars-demo": samus_breakables}
