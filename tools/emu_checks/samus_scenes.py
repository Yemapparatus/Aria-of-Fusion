"""A story scene plays, holds the hero, and START ends it (the lead's directives of 2026-11-14,
docs/design/00-lead-directives.md; docs/design/m5-samus-castle.md 20 and 40).

The unit used to delete a scene the frame it saw one. Aria's scenes take the HUD down, stop the room's music and
change the screen's palettes on purpose and put all of it back when they end, so a scene deleted under itself
left the screen as it found it: the lead met a garbled HUD and a silent Clock Tower. The lead's answer was
Aria's own: let the scene play, hold the hero as Aria holds its own, and let START end it, which is what Aria
already does for a cleared file. The Aria unit sets that bit at every entry into the adventure's play.

samus-scenes-mars-demo   The demo image of `make demo-mars`. Three tracer sessions, each under a minute, in room
180 (reached by its header pointer, the room list at vanilla 0x0850E9AC), which holds Yoko Belnades' scene:
  N  New as SOMA, Aria's own hero: the yardstick -- the room really does hold a scene, it runs, it holds him,
     START ends it, and the screen it leaves behind is Aria's own answer.
  S  New as SAMUS: the same room and the same START.
  C  New as SOMA, a statue save, then Aria's own death: the kernel restores the checkpoint and continues it
     (local KERNEL_LOCAL_CONTINUE, the entry the screen's own Continue takes as well), and the same START must
     still end the scene. Aria reads the bit from EWRAM, which its start-up zeroes at every boot, so a boot that
     continues has to set it exactly as an arrival does; until 2026-11-15 only arrivals did, and the lead met the
     consequence: "I've lost the ability to skip cutscenes with start, leading to a softlock in clock tower".
     The bit is the Aria unit's and knows nothing of who the hero is (S is her side of it, on an arrival boot).
Judged:
  - N, S and C: Aria's cleared bit (the one its scene update reads for START) is set while the hero plays;
  - N, S and C: the scene's own update is in a slot while it plays, and the hero's keys do not reach the player;
  - N, S and C: one START press ends it -- no slot holds it afterwards, Aria's hold is 0 and the hero's keys reach
    the player again;
The screen a skipped scene leaves is not judged byte for byte against Aria's own hero: the two heroes' HUDs
hold different things (her weapon counters against his MP), so their palettes differ for good reasons. Each
session keeps a picture before and after the skip (`N-after.png`, `S-after.png`, `C-after.png`), and the HUD a
*deleted* scene left behind is in docs/design/m5-samus-castle.md 20.1. What this check judges is the behaviour the
directive asks for, and the mutations are what fail if the unit goes back to taking scenes away or to setting the
bit on arrivals only.
Mutations:
  SAMUS_SCENES_MUTATE=delete  (SM_MUT_DELETE_SCENES) the unit deletes the scene again: no slot holds it for her
    while it should be playing, and the screen she is left with is not the one Aria's hero gets.
  SAMUS_SCENES_MUTATE=noskip  (ARIA_MUT_NO_SCENE_SKIP) the Aria unit does not set Aria's cleared bit at all, so
    START ends nothing and the scene is still in a slot: N, S and C fail.
  SAMUS_SCENES_MUTATE=nocontinue  (ARIA_MUT_NO_CONTINUE_SKIP) the unit sets the bit on arrivals only, as it did
    until 2026-11-15: N and S pass and C fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import hashlib
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import aria_save as AS
from . import demo_world as W
from . import heroes_play as H
from . import save_survival as SS

import sram_trace as T  # noqa: E402

A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
ROOM_LIST = 0x0850E9AC
P0, SLOT = 0x020004E4, 0x84
A_LOCK = 0x0200001B
PLAYER_KEYS = 0x0200001C
SCENE_UPDATE = 0x0805B510
CLEARED = 0x02000060
ROOM, ENTRY = 180, (120, 120)
DEATH_STAGE = 2                         # Aria's in-game stage 2: its own death sequence (as adventure_play's)


def scene_and_skip(t, p, out, tag, res):
    """In the room that holds the scene: it plays and holds the hero, then START must end it."""
    delta = C.layout.load().aria_delta

    def scene_in_slot():
        return any(t.read(P0 + e * SLOT, 32) and (t.read(P0 + e * SLOT, 32) & ~1) - delta == SCENE_UPDATE
                   for e in range(0x1B, 0x49))

    def keys_reach():
        t.keys("RIGHT")
        t.run(8)
        v = t.read(PLAYER_KEYS, 16)
        t.keys("none")
        t.run(2)
        return v

    res["aria's cleared bit"] = t.read(CLEARED, 32) & 2
    hdr = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + ROOM * 4)
    t.write(C.A_ROOM, 32, 0)
    t.write(A_ROOM_REQ[0], 32, hdr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, ENTRY[0] | (ENTRY[1] << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    res["entered"] = t.until(600, C.A_ROOM, 32, "==", hdr)[0]
    for _ in range(200):
        p.run(2)
        if t.read(C.A_MENU, 8) == 1:
            break
    t.run(80)
    res["the scene is playing"] = scene_in_slot()
    res["aria's hold while it plays"] = t.read(A_LOCK, 8)
    res["the hero's keys while it plays"] = keys_reach()
    t.shot(os.path.join(out, "%s-during.png" % tag))
    presses = 0
    for _ in range(8):
        t.keys("START")
        t.run(4)
        t.keys("none")
        t.run(20)
        presses += 1
        if not scene_in_slot():
            break
    t.run(60)
    res["START presses to end it"] = presses
    res["the scene is still there"] = scene_in_slot()
    res["aria's hold after"] = t.read(A_LOCK, 8)
    res["the hero's keys after"] = keys_reach()
    res["bg palette after"] = hashlib.sha1(bytes(t.mem(0x05000000, 512))).hexdigest()
    t.shot(os.path.join(out, "%s-after.png" % tag))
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
            p.run(120)
        scene_and_skip(t, p, out, tag, res)
    finally:
        t.close()
    return res


def session_after_continue(img, out, tag, P):
    """The same room and the same START, on a boot that continued a checkpoint instead of taking an arrival: New as
    Soma, a statue save (the warp of save_survival.aria_statue_save), then Aria's own death sequence, which the
    kernel answers with the checkpoint's own Continue entry."""
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, tag + ": New as SOMA")
        p.run(60)
        res["the bit on the arrival boot"] = t.read(CLEARED, 32) & 2
        res["save"] = SS.aria_statue_save(t)
        t.write(C.A_MENU + 1, 8, 0)
        t.write(C.A_MENU, 8, DEATH_STAGE)           # his death: the kernel restores the checkpoint and continues it
        back = None
        for _ in range(12):
            t.run(150)
            if AS.controllable(t):
                back = t.frame()
                break
        res["back in play after the death"] = back
        scene_and_skip(t, p, out, tag, res)
    finally:
        t.close()
    return res


def samus_scenes(check="samus-scenes-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SCENES_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "delete":
        opts["defines"] = {"SM_MUT_DELETE_SCENES": 1}
    elif mut == "noskip":
        opts["defines"] = {"ARIA_MUT_NO_SCENE_SKIP": 1}
    elif mut == "nocontinue":
        opts["defines"] = {"ARIA_MUT_NO_CONTINUE_SKIP": 1}
    img, _ = C.build_variant("scenes-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    c = session_after_continue(img, out, "C", P)
    res.update({"N": n, "S": s, "C": c})
    want(n.get("entered") and s.get("entered") and c.get("entered"),
         "a hero did not reach room %d (N %r, S %r, C %r)", ROOM, n.get("entered"), s.get("entered"),
         c.get("entered"))
    want(c.get("back in play after the death") is not None,
         "C: the hero never came back into play after the death (%r)", c.get("save"))
    for tag, d in (("N", n), ("S", s), ("C", c)):
        want(d.get("aria's cleared bit") == 2,
             "%s: Aria's cleared bit is %r while the hero plays, so its scene update will not let START end a scene",
             tag, d.get("aria's cleared bit"))
        want(d.get("the scene is playing"),
             "%s: no slot held the scene's update while it should have been playing, so %s", tag,
             "the room proves nothing" if tag == "N" else "the scene was taken away instead of played")
        want(d.get("the hero's keys while it plays") == 0,
             "%s: with RIGHT held the player's key word is 0x%04X while the scene plays; the hero must be held",
             tag, d.get("the hero's keys while it plays") or 0)
        want(not d.get("the scene is still there") and d.get("aria's hold after") == 0,
             "%s: START did not end the scene (%r presses, still there %r, hold %r)",
             tag, d.get("START presses to end it"), d.get("the scene is still there"), d.get("aria's hold after"))
        want(d.get("the hero's keys after") == 0x10,
             "%s: after the scene, with RIGHT held, the player's key word is 0x%04X, not RIGHT",
             tag, d.get("the hero's keys after") or 0)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-scenes-mars-demo": samus_scenes}
