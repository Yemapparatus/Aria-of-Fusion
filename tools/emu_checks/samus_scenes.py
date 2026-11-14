"""No story scene holds her (the lead's directive of 2026-11-14, "The story cutscenes come out";
src/samus/samus.c scene_check; docs/design/m5-samus-castle.md 16).

Aria's story scenes are special object 0x20, update cvaos sub_0805B510; thirteen rooms hold one, among them
06-11, where the Clock Tower's Graham scene plays. A scene takes the player's control through Aria's hold
(A_LOCK 0x0200001B) and gives it back when it is done. With her in play one did not: the lead was left without
control while Graham walked to the exit for ever.

samus-scenes-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, in room
161 (reached by its header pointer, the room list at vanilla 0x0850E9AC):
  N  New as SOMA, Aria's own hero: the yardstick -- the room really does hold a scene, it runs, and it holds him.
  S  New as SAMUS: the same room.
Judged, against what Aria does for its own hero in the same image:
  - N: the scene's own update is in a slot, and Aria's hold on the player is not 0 while it plays;
  - S: no slot holds that update after the first few frames, and the hold is 0;
  - S: the unit counted the scene it removed, and the hold it lifted if the scene had already taken her;
  - S: her keys reach the player (Aria's own player input word is what the pad says).
Mutation (SAMUS_SCENES_MUTATE=keep, the build defines SM_MUT_KEEP_SCENES): the scene stays for her as it does
for him, the hold never clears, and the judgments for S fail.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H

import sram_trace as T  # noqa: E402

A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
ROOM_LIST = 0x0850E9AC
P0, SLOT = 0x020004E4, 0x84
A_LOCK = 0x0200001B
PLAYER_KEYS = 0x0200001C                     # cvaos playerHeldInput, what a hold empties
SCENE_UPDATE = 0x0805B510                    # cvaos sub_0805B510: special object 0x20, a story scene
SCENES_GONE, HOLDS_LIFTED = 0x0203F668, 0x0203F66C     # samus.c
ROOM, ENTRY = 161, (120, 120)
WATCH = 240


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
        hdr = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + ROOM * 4)
        t.write(C.A_ROOM, 32, 0)
        t.write(A_ROOM_REQ[0], 32, hdr)
        t.write(A_ROOM_REQ[1], 32, 0)
        t.write(A_ROOM_REQ[2], 32, ENTRY[0] | (ENTRY[1] << 16))
        t.write(C.A_MENU + 1, 8, 0)
        t.write(C.A_MENU, 8, 8)
        res["entered"] = t.until(600, C.A_ROOM, 32, "==", hdr)[0]
        for _ in range(200):
            t.run(2)
            if t.read(C.A_MENU, 8) == 1:
                break
        seen_scene, locks = False, []
        for f in range(WATCH):
            t.run(1)
            if any((t.read(P0 + e * SLOT, 32) & ~1) - delta == SCENE_UPDATE
                   for e in range(0x1B, 0x49) if t.read(P0 + e * SLOT, 32)):
                if f < 8:
                    seen_scene = True
            if f % 40 == 0:
                locks.append(t.read(A_LOCK, 8))
            if f in (120, 180):
                t.press("A", 4, 20)
        res["the scene was there at the start"] = seen_scene
        res["the scene is there at the end"] = any(
            (t.read(P0 + e * SLOT, 32) & ~1) - delta == SCENE_UPDATE
            for e in range(0x1B, 0x49) if t.read(P0 + e * SLOT, 32))
        res["aria's hold, every 40 frames"] = locks
        res["aria's hold at the end"] = t.read(A_LOCK, 8)
        t.keys("RIGHT")
        t.run(8)
        res["the player's keys with RIGHT held"] = t.read(PLAYER_KEYS, 16)
        t.keys("none")
        if samus:
            res["scenes removed"] = t.read(SCENES_GONE, 32)
            res["holds lifted"] = t.read(HOLDS_LIFTED, 32)
        t.shot(os.path.join(out, "%s.png" % tag))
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
    if mut == "keep":
        opts["defines"] = {"SM_MUT_KEEP_SCENES": 1}
    img, _ = C.build_variant("scenes-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    want(n.get("entered") and s.get("entered"),
         "a hero did not reach room %d (N %r, S %r)", ROOM, n.get("entered"), s.get("entered"))
    want(n.get("the scene is there at the end"),
         "N: Aria's own hero does not have the scene in a slot, so the room is not a fair test: %r", n)
    want(n.get("aria's hold at the end"),
         "N: Aria's hold on its own hero is %r, so the scene is not holding anyone and the room proves nothing",
         n.get("aria's hold at the end"))
    want(s.get("the scene was there at the start"),
         "S: the scene was never in a slot for her, so nothing was removed and the room proves nothing: %r", s)
    want(not s.get("the scene is there at the end"),
         "S: the scene is still in a slot for her at the end")
    want(s.get("aria's hold at the end") == 0,
         "S: Aria's hold on her is %r at the end, and %r through the watch",
         s.get("aria's hold at the end"), s.get("aria's hold, every 40 frames"))
    want((s.get("scenes removed") or 0) >= 1,
         "S: the unit counted %r scenes removed", s.get("scenes removed"))
    want(s.get("the player's keys with RIGHT held") == 0x10,
         "S: with RIGHT held the player's own key word is 0x%04X, not RIGHT (0x0010): something still holds her",
         s.get("the player's keys with RIGHT held") or 0)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-scenes-mars-demo": samus_scenes}
