"""A 100% Soma in the demos, and his ability souls on the station (the lead, 2026-11-12: "We'll test the rest of Soma's
movement abilities once we get a 100% Soma to test"; docs/design/m3-heroes.md section 5).

soma-abilities-mars-demo   MARS demo base. Three tracer sessions, each under a minute.
  C  The demo image (as `make demo-mars` builds it: the demo's starts and seeds/soma-demo-100.json). New as SOMA, in
     control in 00-00: every byte the data file names is in his player block (each soul owned, ability souls switched
     on); Aria's own engine honours them: L back-dashes him (Aria needs ability soul 0 for it; a new game of vanilla
     Aria does not move, tools/spikes/backdash) and A twice in the air rises twice (Malphas).
  Y  The same image, New as SAMUS, the real ride and crossing into 00-04: Soma's block (the host's) keeps Aria's own new
     game (no soul but the opening's red soul 0, no ability switched on): New as Samus is unchanged.
  S  The probe image with the same starts (hero-probe): New as SOMA, his live block written as his record, the
     hand-over to the test arrival s1-room0-ledge-test (Sector 1 room 0, the ledge by its upper-left hatch). His
     station abilities are read from the record (back-dash, slide, double jump, ability 3 (no move on the
     station), Hippogryph: 0x1F since 2026-11-12). Real keys: RIGHT off the ledge onto
     the platform 4 blocks below (where a Soma without the double jump is caught: m4-demo-world.md 10.3), then LEFT, a
     jump, A again near the top, onto the ledge, a swing at the hatch, LEFT out into room 11.
Mutations (SOMA_ABIL_MUTATE): grant-only (the build define SOMA_MUT_ABIL_GRANT_ONLY: the station ignores the record, as
before): S fails; no-start (the image built without the data file): C fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import frontend_common as F
from . import heroes_play as H
from . import soma_visitor as V
from .soma_life import F_X, F_Y, Play

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402

MUTATIONS = {"grant-only": {"SOMA_MUT_ABIL_GRANT_ONLY": 1}, "no-start": None}
BLOCK = 0x0201325C
P0, A_CAM_X, A_MENU, A_LOCK, A_GS, A_HP = 0x020004E4, 0x0200A09A, 0x02000064, 0x0200001B, 0x02000010, 0x0201327A
SOMA_ABIL, SOMA_GROUNDED = 0x03006022, 0x03006002
LEDGE_ARRIVAL = "s1-room0-ledge-test"
CLIMB = (("RIGHT", 60), ("none", 30), ("LEFT", 20), ("LEFT+A", 20), ("LEFT", 2), ("LEFT+A", 24), ("LEFT", 30),
         ("B", 4), ("none", 20), ("LEFT", 90))


def arrival_id(name):
    with open(os.path.join(C.projconfig.ROOT, "crossings", "fusion.json"), encoding="utf-8") as f:
        arr = json.load(f)["arrivals"]
    return next(i + 1 for i, a in enumerate(arr) if a["name"] == name)


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def in_control(t):
    return (t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0 and t.read(P0) != 0
            and t.read(A_HP, 16) > 0)


def session_c(img, out, writes, P):
    t = T.Tracer(img, os.path.join(out, "tmp-c"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "C: New as SOMA")
        for _ in range(600):
            t.run(2)
            if in_control(t):
                break
        t.run(60)
        blk = bytes(t.mem(BLOCK, 0x190))
        res["wrong_bytes"] = [(o, v, blk[o]) for o, v in writes if blk[o] != v]
        res["abilities"] = blk[0x136:0x13B].hex()

        def x():
            return s32(t.read(P0 + 0x40, 32)) / 65536.0 + t.read(A_CAM_X, 16)
        t.keys("LEFT")                      # away from 00-00's door (he arrives at it facing left)
        t.run(40)
        t.keys("none")
        t.run(40)
        x0 = x()
        t.keys("L")
        t.run(2)
        t.keys("none")
        t.run(30)
        res["backdash_dx"] = round(x() - x0, 2)
        t.run(30)
        rises, prev, vys = 0, 0.0, []
        for k, n in (("A", 24), ("none", 2), ("A", 16), ("none", 50)):
            t.keys(k)
            for _ in range(n):
                t.run(1)
                vy = s32(t.read(P0 + 0x4C, 32)) / 65536.0
                if vy < 0 and prev >= 0:
                    rises += 1
                prev = vy
                vys.append(round(vy, 2))
        res["rises"] = rises
        t.shot(os.path.join(out, "C-castle.png"))
    finally:
        t.close()
    return res


def session_y(img, out, P):
    t = T.Tracer(img, os.path.join(out, "tmp-y"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "Y: New as SAMUS")
        W.ride_in(p, P, "Y: New")
        W.step_off_and_board(p, 0, P, "Y: board")
        W.elevator_to_castle(p, P, "Y: elevator -> 00-04")
        p.run(60)
        blk = bytes(t.mem(BLOCK, 0x190))
        res["souls"] = blk[0xC0:0x139].hex()
        res["ability_on"] = blk[0x13A]
        res["room"] = list(W.a_room(t))
    finally:
        t.close()
    return res


def session_s(img, out, P):
    p = Play(img, out, "tmp-s")
    t = p.t
    res = {"steps": []}
    try:
        p.new()
        p.wait_aria()
        blk = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        if p.put_record(blk, 320, 120) is None:
            P.append("S: the probe could not write his record")
            return res
        p.exit_to(arrival_id(LEDGE_ARRIVAL))
        if not p.fusion_lit():
            P.append("S: no lit Fusion frame")
            return res
        res["arrived"] = [t.read(F.F_ROOM, 8), t.read(F_X, 16), t.read(F_Y, 16)]
        res["abilities"] = t.read(SOMA_ABIL, 8)
        miny = 0xFFFF
        for k, n in CLIMB:
            t.keys(k)
            for _ in range(n):
                t.run(1)
                if t.read(F.F_ROOM, 8) == 0:
                    miny = min(miny, t.read(F_Y, 16))
            res["steps"].append([k, n, t.read(F.F_ROOM, 8), t.read(F_X, 16), t.read(F_Y, 16), t.read(SOMA_GROUNDED, 8)])
            if k == "none" and n == 30:
                t.shot(os.path.join(out, "S-platform.png"))
        t.keys("none")
        res["min_y_in_room0"] = miny
        res["end_room"] = t.read(F.F_ROOM, 8)
        t.shot(os.path.join(out, "S-end.png"))
    finally:
        t.close()
    return res


def soma_abilities(check="soma-abilities-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_ABIL_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    tag = ""
    if mut in MUTATIONS:
        tag = "-mut-" + mut
        if MUTATIONS[mut]:
            opts["defines"] = dict(MUTATIONS[mut])
        if mut == "no-start":
            opts["soma_start"] = None
    seed = W.starts()["soma_start"]
    writes = build_combined.soma_start_writes(seed)
    demo, _ = C.build_variant("abil-demo" + C.base_suffix(base) + tag, units="all", front_end=True, hero_screen=True,
                              hero_units=True, links=W.LINKS, **opts)
    probe, _ = C.build_variant("abil-probe" + C.base_suffix(base) + tag, units="all", front_end=True,
                               hero_screen=True, hero_units=True, test_hooks="hero-probe", **opts)
    res, P = {"mutation": mut or None, "base": base, "seed": seed}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    c = session_c(demo, out, writes, P)
    y = session_y(demo, out, P)
    s = session_s(probe, out, P)
    res.update({"C": c, "Y": y, "S": s})
    want(writes and not c.get("wrong_bytes"), "C: %d of the data file's %d bytes are not in his block (first %r)",
         len(c.get("wrong_bytes") or []), len(writes), (c.get("wrong_bytes") or [None])[0])
    want(abs(c.get("backdash_dx", 0)) >= 40, "C: L moved him %r px (Aria's back-dash with ability soul 0: 43.1 back)",
         c.get("backdash_dx"))
    want(c.get("rises") == 2, "C: %r rises for A, A in the air (Malphas: 2)", c.get("rises"))
    souls = bytes.fromhex(y.get("souls", ""))
    want(y.get("room") == [0, 4] and souls[:1] == b"\x01" and not any(souls[1:]) and y.get("ability_on") == 0,
         "Y: after New as SAMUS, Soma's block in 00-04 has souls %s, abilities on 0x%02X (Aria's new game: the "
         "opening's red soul 0 only)", y.get("souls"), y.get("ability_on") or 0)
    want(s.get("abilities") == 0x1F, "S: station abilities %r from his record (back-dash, slide, double jump, "
         "ability 3 (no move), Hippogryph: 0x1F)",
         s.get("abilities"))
    st = s.get("steps") or []
    want(len(st) > 1 and st[1][2] == 0 and st[1][4] > 575 and st[1][5] == 1,
         "S: not standing below the ledge in room 0 after walking off it (%r)", st[1] if len(st) > 1 else None)
    want(s.get("end_room") == 11 and s.get("min_y_in_room0", 0xFFFF) < 575,
         "S: did not climb out of room 0 (end room %r, highest y %r; the ledge is at 575)", s.get("end_room"),
         s.get("min_y_in_room0"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"soma-abilities-mars-demo": soma_abilities}
