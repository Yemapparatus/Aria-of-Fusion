"""The Samus playtest mode's journey (docs/design/m7-samus-mode.md; layout.json samus_mode; make samus-mode): from
the station's docking bay, under her ship, to the castle's start with Mina and Arikado.

samus-mode   The mode's image (bare MARS base, both hero units, --samus-mode, the mode's links and starts). One tracer
session, under a minute: New as SAMUS on a blank chip.
  start      Fusion's own new game: she arrives on the gunship's pad (pose 0x20, mf SPOSE_ON_SAVE_PAD), the beam
             lowers her (mf GunshipReleasingSamus: one pixel a frame for 60 frames) and she faces the screen
             (0x39, SPOSE_FACING_FOREGROUND). Judged against those figures of Fusion's code.
  boarding   She steps away, comes back under the ship to the same quarter pixel and stands: Fusion's own lock and
             pull-up take her, and the step after it is the mode's departure (Fusion IWRAM 0x03006370 = 1), which
             leads into Fusion's ending (game mode 9) without the refill's save prompt (the main loop never leaves
             play for the save screen: gPauseScreenFlag stays 0).
  departure  The ending's first cutscene runs its stage 2, the station falling towards SR388 and the ship leaving it
             (sub-stage 1), for at least 120 frames; at sub-stage 2 (the impact) the handover follows within 20
             frames (the fade), before the impact's own step ever runs.
  castle     She arrives in 00-00 where vanilla's new game puts its hero after the prologue (x 168: measured on vanilla,
             tools/spikes/samus-mode/vanilla_start.py), the opening scene holds her within 120 frames (Aria's hold
             0x0200001B non-zero), A presses take its dialogue on, START (Aria's own skip) frees her, and RIGHT then
             moves her at least 50 px.
Mutations: SAMUS_MODE_MUTATE=nodepart (FUSION_MUT_NO_DEPART: the ship refills and asks to save, as on the station)
fails boarding; seen (ARIA_MUT_OPENING_SEEN: the castle's start marks the opening seen, as every other arrival) fails
castle.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H

import sram_trace as T  # noqa: E402

X, Y, POSE = 0x0300125A, 0x0300125C, 0x03001245     # Fusion gSamusData +0x16, +0x18 (sub-pixels), +1
SUBMODE, STAGE, SUBSTAGE, MODE_STATE = 0x03000BE0, 0x0300148C, 0x03001698, 0x03006370
PAUSE_FLAG = 0x03000B84                            # mf gPauseScreenFlag (linker.ld 0x00000b84)
VANILLA_START_X = 168


def samus_mode(check="samus-mode", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_MODE_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma="aria:castle-corridor-00-00",
                     samus_mode=True))
    if mut == "nodepart":
        opts["defines"] = {"FUSION_MUT_NO_DEPART": 1}
    elif mut == "seen":
        opts["defines"] = {"ARIA_MUT_OPENING_SEEN": 1}
    img, _ = C.build_variant("samus-mode" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        # start: Fusion's own release
        poses, ys = [], []
        for _ in range(150):
            poses.append(t.read(POSE, 8))
            ys.append(t.read(Y, 16) // 4)
            t.run(1)
        res["start"] = {"room": [t.read(0x0300002C, 8), t.read(0x0300002D, 8)], "first_pose": poses[0],
                        "last_pose": poses[-1], "y": [ys[0], ys[-1]]}
        t.shot(os.path.join(out, "1-released.png"))
        x0 = t.read(X, 16)
        # boarding: away and back to the same quarter pixel, then stand
        t.keys("LEFT")
        t.run(25)
        t.keys("none")
        t.run(50)
        for _ in range(200):
            x = t.read(X, 16)
            if abs(x - x0) <= 4:
                break
            t.keys("RIGHT" if x < x0 else "LEFT")
            t.run(1)
        t.keys("none")
        board, ending, sub1, sub2, handover, pause = None, None, 0, None, None, 0
        for i in range(900):
            t.run(1)
            fm = t.read(C.F_MODE, 16)
            if fm == 1 and t.read(PAUSE_FLAG, 8):
                pause += 1
            if board is None and t.read(MODE_STATE, 8) == 1:
                board = i
            if ending is None and fm == 9:
                ending = i
            if fm == 9 and t.read(SUBMODE, 16) == 1 and t.read(STAGE, 16) == 2:
                s = t.read(SUBSTAGE, 8)
                if s == 1:
                    sub1 += 1
                    if sub1 == 100:
                        t.shot(os.path.join(out, "2-departure.png"))
                elif s >= 2 and sub2 is None:
                    sub2 = i
            if fm not in (1, 9) and ending is not None and handover is None:
                handover = i
                break
        res["boarding"] = {"board": board, "ending": ending, "pause_frames": pause}
        res["departure"] = {"leaving_frames": sub1, "impact_substage": sub2, "handover": handover}
        # castle: the opening scene, A, START, RIGHT
        seen, hold_at, xs = 0, None, None
        for i in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1:
                seen += 1
                if xs is None:
                    xs = W.a_x(t)
                if hold_at is None and t.read(C.A_LOCK, 8):
                    hold_at = seen
                if hold_at is not None and seen > hold_at + 30:
                    break
        t.shot(os.path.join(out, "3-castle.png"))
        res["castle"] = {"room": list(W.a_room(t)), "x": xs, "hold_after": hold_at,
                         "lock": t.read(C.A_LOCK, 8)}
        for _ in range(30):                          # the first conversation, line by line
            p.press("A", 4, 12)
        res["castle"]["after_A"] = {"lock": t.read(C.A_LOCK, 8)}
        t.shot(os.path.join(out, "4-conversation-done.png"))
        p.press("START", 4, 20)
        x1 = W.a_x(t)
        t.keys("RIGHT")
        t.run(60)
        t.keys("none")
        res["castle"]["after_START"] = {"lock": t.read(C.A_LOCK, 8), "moved": W.a_x(t) - x1}
        t.shot(os.path.join(out, "5-free.png"))
    finally:
        t.close()
    st, bo, de, ca = res["start"], res["boarding"], res["departure"], res["castle"]
    want(st["room"] == [0, 0] and st["first_pose"] == 0x20 and st["last_pose"] == 0x39 and 58 <= st["y"][1] - st["y"][0]
         <= 61, "start: not Fusion's own release in the docking bay (room, poses 0x20 -> 0x39, lowered 60 px): %r", st)
    want(bo["board"] is not None and bo["ending"] is not None and 0 <= bo["ending"] - bo["board"] <= 10
         and bo["pause_frames"] == 0, "boarding: the ship did not take her into the departure without its save "
         "prompt: %r", bo)
    want(de["leaving_frames"] >= 120 and de["impact_substage"] is not None and de["handover"] is not None
         and 0 <= de["handover"] - de["impact_substage"] <= 20, "departure: not the ship-leaving stage cut at the "
         "impact with a fade: %r", de)
    want(ca["room"] == [0, 0] and ca["x"] is not None and abs(ca["x"] - VANILLA_START_X) <= 2
         and ca["hold_after"] is not None and ca["hold_after"] <= 120, "castle: not the opening's own start with "
         "its scene holding her (x %d on vanilla): %r", VANILLA_START_X, ca)
    want(ca["after_START"]["lock"] == 0 and ca["after_START"]["moved"] >= 50, "castle: START did not free her after "
         "the first conversation: %r", ca)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-mode": samus_mode}
