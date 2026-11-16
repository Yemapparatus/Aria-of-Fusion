"""Samus in the castle while Aria holds its hero, and the castle's speed under her fire (the stage 4 verifier's two
repairs in src/samus; docs/design/m4-samus-weapons.md, "Independent verification"). Emulator only (mGBA 0.10.5, HLE
BIOS, the save-chip tracer). On exactly the images `make demo` and `make demo-mars` build (the variant of the heroes
checks, built again here under its own name), walked from New with real keys on the demo's own route.

samus-events-mars-demo   FILE 1, NEW, SAMUS; the ride into 1/41; onto the platform, UP: the castle's 00-04; RIGHT
samus-events             through its door into 00-05.
  A  The hold. The wooden door of 00-05 holds the hero while it opens: Aria sets bits of its flags word 0x0200042C
     (0x181 measured) and does not call slot 0's update (measured 188 frames; the check wants at least 60, so that it
     knows it met the hold). The vanilla game draws its hero standing at the door through the hold. So on every lit
     frame from the crossing to the end of the hold the hardware OAM must hold no entry of Soma's own (an entry on
     his body's tiles, 0x380-0x3FF with bit 4, in OBJ palette row 0 (hers are in her own body row, wherever her
     window is): Aria's sprite pass goes on emitting them for
     slot 0, and before the repair they were drawn from HER tiles: a garbled figure at the door for three seconds),
     and on every frame of the hold it must hold entries of hers (her tiles in her body row, 1 since m5-samus-castle.md, 6 before).
  B  The cost of her fire. In 00-05, after the hold, standing by the door: the beam fired every 8 frames for 240
     frames, three times: as the unit is, with the hit pass and the projectile step as stage 4 was merged (the
     unit's test switch: all 46 entity slots scanned again for every projectile, Fusion's ProjectileUpdate run for
     every effect, and since m5 48 the pass's loops from the cartridge as they ran then), and as the unit is again. Her update's mean cost in scanlines (the unit's own counter, CTL+8)
     must be lower as the unit is, by at least 10 a frame with the seed's beam (three parts a shot; measured 30.6,
     15.6 since m5 48 made the parts both modes share cheaper).
     With the plain beam of the vanilla base the saving is recorded and not judged (one part a shot: measured 8.1,
     within what the room's enemies move it). Standing still, Aria's own frame counter must keep pace with the
     emulator's (the control). This part compares the unit with itself: it guards the repair, it does not prove
     full speed.
     The speed itself (Aria's frames per emulated frame) is recorded in the summary and NOT judged: the castle
     still runs slow under her fire in many places (the document has the figures).

Deliberate breakage, AOF_EVENTS_MUTATE=<name> (test switches of the unit set in RAM by the check, never in play):
  old-hold    CTL+0xBB bit3: Soma's entries are left as they were before the repair          A fails
  slow-fire   weapons block +0x2F bit4 in every phase: Fusion's ProjectileUpdate for every
              effect and the 46 slots scanned for every projectile, as stage 4 was merged    B fails on mars-demo
AOF_EVENTS_IMAGE=<folder with combined.gba and combined.json> runs the check on that image instead of building
one: used once to show both parts failing on the image as stage 4 was merged (results in the document).

Not covered: other holds (a cutscene, a boss's entrance, a soul's absorption); full speed anywhere (not reached:
the document has the measurements); missiles, whose trails cost about 34 scanlines of 228 in the draw hook.
"""
import hashlib
import json
import os

from . import _common as C
from . import demo_world as W
from .adventure_play import MARS_DEMO_BASE, Session
from .heroes_play import HOOK, new_game

import sram_trace as T  # noqa: E402

CTL = 0x0203B000                        # src/samus/samus.c: +4 u32 updates run, +0xBB test switches, +0xC8 u32
WPN = 0x0203DD00                        # src/samus/weapons.c: +0x2F test switches
A_STATE, A_FLAGS, A_FRAME = 0x02000064, 0x0200042C, 0x02000000
SB = 0x02035800                         # her swap buffer (Fusion IWRAM 0x03000000 + x)
MUTATIONS = ("old-hold", "slow-fire")
BODY_ROW = 1                            # her body's OBJ palette row (src/samus DRAW_PAL; 6 before m5-samus-castle.md)
GAIN_MIN = 10                         # scanlines a frame the repair must save with the seed's beam (measured 30.6)


def _mutation():
    m = os.environ.get("AOF_EVENTS_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_EVENTS_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(base):
    d = os.environ.get("AOF_EVENTS_IMAGE")
    if d:
        with open(os.path.join(d, "combined.json"), encoding="utf-8") as f:
            return os.path.join(d, "combined.gba"), json.load(f)
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    return C.build_variant("events-demo" + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                           hero_units=True, links=W.LINKS, **opts)


def oam_kinds(t):
    """(entries of Soma's own, entries of hers) the hardware shows, not disabled: his are on his own body's
    tiles, 0x380-0x3FF with bit 4, in OBJ palette row 0; hers are in her body row (BODY_ROW), wherever her body
    window is (m5 28 moved it off 0x380 into the two slots the unit claims)."""
    d = t.mem(0x07000000, 0x400)
    his = hers = 0
    for i in range(128):
        a0, a2 = d[i * 8] | d[i * 8 + 1] << 8, d[i * 8 + 4] | d[i * 8 + 5] << 8
        if (a0 & 0x300) == 0x200:
            continue
        t = a2 & 0x3FF
        if (a2 >> 12) == 0 and t >= 0x380 and (t & 0x10):
            his += 1
        elif (a2 >> 12) == BODY_ROW:
            hers += 1
    return his, hers


def events(base=None):
    name = "samus-events" + C.base_suffix(base)
    na = C.base_unavailable(base)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation(), "base": base or "vanilla"}
    m = _mutation()
    seeded = base == MARS_DEMO_BASE
    img, info = image(base)
    with open(img, "rb") as fh:
        res["image_sha1"] = hashlib.sha1(fh.read()).hexdigest()

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    s = Session(out, "E", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        res["new"] = new_game(p, 0, P, "New as Samus")
        W.ride_in(p, P, "New")
        W.step_off_and_board(p, 0, P, "board")
        res["crossing"] = W.elevator_to_castle(p, P, "elevator -> 00-04")
        want(t.read(HOOK, 32) == 0x56495331, "Samus is not the castle's hero after the crossing")
        if m == "old-hold":
            t.write(CTL + 0xBB, 8, t.read(CTL + 0xBB, 8) | 8)
        # ---- A: through the door into 00-05, and its hold
        a = {"lit_frames": 0, "frames_with_his_entries": 0, "hold_frames": 0, "hold_frames_without_her": 0,
             "flags_in_hold": 0}
        p.keys("RIGHT")
        upd, in_room, n = t.read(CTL + 4, 32), None, 0
        for i in range(700):
            r = p.run(1)[0]
            u = t.read(CTL + 4, 32)
            if in_room is None and W.a_room(t) == W.ROOM_0005:
                in_room = i
            if r["lit"]:
                his, hers = oam_kinds(t)
                a["lit_frames"] += 1
                a["frames_with_his_entries"] += his > 0
                if in_room is not None and t.read(A_STATE, 8) == 1 and u == upd:
                    a["hold_frames"] += 1
                    a["hold_frames_without_her"] += hers == 0
                    a["flags_in_hold"] |= t.read(A_FLAGS, 32)
                    if a["hold_frames"] == 90:
                        t.shot(os.path.join(out, "A-the-hold.png"))
            if in_room is not None and u != upd:
                n += 1
            upd = u
            if in_room is not None and n > 40 and a["hold_frames"]:      # 40 updates of hers after the hold
                break
        p.keys("none")
        a["entered_00_05_after"] = in_room
        a["flags_in_hold"] = "0x%X" % a["flags_in_hold"]
        a["frames_drawn_from_her_last_list"] = t.read(CTL + 0xC8, 32)
        res["A"] = a
        want(in_room is not None, "A: she did not walk from 00-04 into 00-05")
        want(a["hold_frames"] >= 60, "A: Aria's hold at the wooden door was not met (%d frames in play without an "
             "update of hers): the check proves nothing", a["hold_frames"])
        want(a["frames_with_his_entries"] == 0, "A: Soma's own entries were shown on %d of %d lit frames (drawn from "
             "her tiles in his colours: a garbled figure)", a["frames_with_his_entries"], a["lit_frames"])
        want(a["hold_frames_without_her"] == 0, "A: she was not drawn on %d of the hold's %d frames (the vanilla game "
             "draws its hero standing at the door)", a["hold_frames_without_her"], a["hold_frames"])
        # ---- B: the cost of her fire, in 00-05
        W.hold(p, "RIGHT", lambda r: W.a_x(t) >= 70, 120)
        p.run(60)
        b = {"x": W.a_x(t), "kit": bytes(t.mem(SB + 0x1310, 0x0D)).hex()}

        def phase(seq, reps, merged):
            sw = t.read(WPN + 0x2F, 8)
            t.write(WPN + 0x2F, 8, sw | 0x10 if merged or m == "slow-fire" else sw & ~0x10)
            f0, cost, n = (t.frame(), t.read(A_FRAME, 32)), 0, 0
            for _ in range(reps):
                for k, nf in seq:
                    p.keys(k)
                    for _ in range(nf):
                        p.run(1)
                        cost += t.read(CTL + 0x08, 16)
                        n += 1
            p.keys("none")
            p.run(90)                                  # every shot and effect gone before the next phase
            t.write(WPN + 0x2F, 8, sw)
            return {"aria_frames": t.read(A_FRAME, 32) - f0[1], "frames": t.frame() - f0[0],
                    "update_scanlines_mean": round(cost / max(1, n), 1)}

        fire = [("B", 3), ("none", 5)]
        b["stand"] = phase([("none", 30)], 4, False)
        b["fire"] = phase(fire, 30, False)
        t.shot(os.path.join(out, "B-firing.png"))
        b["fire_as_merged"] = phase(fire, 30, True)
        b["fire_again"] = phase(fire, 30, False)
        res["B"] = b
        want(b["stand"]["aria_frames"] == b["stand"]["frames"], "B: standing still Aria counted %d frames "
             "in %d (the control fails: the room is too heavy for her at rest here)", b["stand"]["aria_frames"],
             b["stand"]["frames"])
        gain = b["fire_as_merged"]["update_scanlines_mean"] - max(b["fire"]["update_scanlines_mean"],
                                                                  b["fire_again"]["update_scanlines_mean"])
        b["scanlines_saved_a_frame"] = round(gain, 1)
        want(gain >= GAIN_MIN or not seeded, "B: firing the beam every 8 frames her update costs %.1f and %.1f "
             "scanlines a frame, and %.1f with the hit pass and projectile step as stage 4 was merged: under %d saved",
             b["fire"]["update_scanlines_mean"], b["fire_again"]["update_scanlines_mean"],
             b["fire_as_merged"]["update_scanlines_mean"], GAIN_MIN)
    finally:
        res["session"] = s.close()
    res["session"].pop("events", None)
    res["session"].pop("final", None)
    res["problems"] = P
    return not P, res


CHECKS = {"samus-events": events, "samus-events-mars-demo": lambda: events(MARS_DEMO_BASE)}
