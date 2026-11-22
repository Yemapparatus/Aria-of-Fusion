"""The Samus playtest mode's journey (docs/design/m7-samus-mode.md; layout.json samus_mode; make samus-mode): from
the station's docking bay, under her ship, to the castle's start with Mina and Arikado, and back.

samus-mode   The mode's image (bare MARS base, both hero units, --samus-mode, the mode's links and starts). One tracer
session, under a minute: New as SAMUS on a blank chip.
  start      Fusion's own new game: she arrives on the gunship's pad (pose 0x20, mf SPOSE_ON_SAVE_PAD), the beam
             lowers her (mf GunshipReleasingSamus: one pixel a frame for 60 frames) and she faces the screen
             (0x39, SPOSE_FACING_FOREGROUND). Judged against those figures of Fusion's code.
  boarding   She steps away, comes back under the ship to the same quarter pixel and stands: Fusion's own lock and
             pull-up take her, the refill runs and the ship's prompt asks (since R1 lane S2: Save / Swap / To castle,
             src/fusion/swap.c); its last answer, "To castle", is the mode's departure (Fusion IWRAM 0x03006370 = 1),
             which leads into Fusion's ending (game mode 9) without a save (the main loop never leaves play for the
             save screen: gPauseScreenFlag stays 0).
  departure  The ending's first cutscene runs its stage 2 with the ship leaving (sub-stage 1) for at least 250 frames
             (the close-up ship waits 240 before it pulls out), and only the ship: none of the station's sprites
             (types 1-3 of the scene's table at Fusion IWRAM 0x030016A0, or any other entry with its live bit set)
             on any frame after the scene's first,
             its impact (sub-stage 2) never reached, and the hand-over within 20 frames (the fade) of the frame both
             ships (types 4, 5) have left (the lead's sixth play report, 2026-11-16).
  castle     She arrives in 00-00 where vanilla's new game puts its hero after the prologue (x 168: measured on vanilla,
             tools/spikes/samus-mode/vanilla_start.py), the opening scene holds her within 120 frames (Aria's hold
             0x0200001B non-zero), A presses take its dialogue on, START (Aria's own skip) frees her, and RIGHT then
             moves her at least 50 px.
The way back (m7 section 8, src/aria/mode.c; the mode's state bytes at EWRAM 0x0203F7F8):
  question   Beside Mina (x 128), UP opens her talk (Aria's hold) and A ends it; within 30 frames of the end the
             question opens (phase 1), on No, held by the scene: RIGHT held for 20 frames moves her by at most 1 px;
             LEFT moves the cursor to Yes and RIGHT back to No. A picture of it: 6-question.png.
  no         B closes it (phase 0, the hold lifted within 30 frames), she stays in the castle (Aria, 00-00, no
             hand-over) and RIGHT moves her at least 20 px.
  yes        Mina again, LEFT, A: the picture fades (every frame until the hand-over lit, at most 24 of them), then the
             hand-over to the mode's return arrival (layout.json samus_mode.return_arrival, the start's own arrival:
             the same entry id New took) as a crossing (AP.judge_window: black until the first lit frame, which is
             Fusion in play, within the crossing budget of 60 frames; no kernel screen). At the station Fusion's own
             release again (poses 0x20 -> 0x39, lowered 60 px; src/fusion fusion_hook_gunship_init gives this
             resumed arrival the new game's release), and then 120 frames with no key in which she is not boarded
             again (the departure byte stays 0, Fusion stays in play, she is never on the pad). The chip: no
             checkpoint (the directory's save count and committed bytes as before, every committed copy of both games
             byte for byte) and Aria's live copy written and flagged (an exit's write).
  again      A second trip: boarding and departure as before, the castle's start resumed from that live copy (no
             opening: she is free within 120 frames), Arikado there (00-00's later scene, script 27) talked to beside
             x 132 until the question opens, LEFT, A: the station again.
Mutations: SAMUS_MODE_MUTATE=nodepart (FUSION_MUT_NO_DEPART: "To castle" lets her go as vanilla's No does) fails
boarding; seen (ARIA_MUT_OPENING_SEEN: the castle's start marks the opening seen, as every other arrival) fails
castle; noquestion (ARIA_MUT_NO_QUESTION: a talk ends as in vanilla Aria) fails question; noreturn (ARIA_MUT_NO_RETURN:
yes answers as no does) fails yes; norelease (FUSION_MUT_NO_RELEASE: the return arrival resumes Fusion's live copy
and the gunship is left to see a loaded file: it waits over her and takes her aboard again) fails yes; station
(FUSION_MUT_KEEP_STATION: the station falls and the hand-over comes at its impact, as on 2026-11-15) fails departure.
soma-mode   The same image, New as SOMA (the Soma mode, docs/design/m8-soma-mode.md 1). One tracer session.
  castle     He starts where vanilla's new game puts its hero after the prologue (00-00, x 168), the opening scene holds
             him within 120 frames, A through it, START frees him, RIGHT moves him at least 50 px.
  grave      (the lead, 2026-11-18: "soma will start with it by default"; m8-soma-pickups.md 18) There his player block
             holds Grave Keeper owned once and switched on (0x02013392 low nibble 1, 0x02013396 bit 0), and L, with no
             other key, back-dashes him: Aria's own back-dash (its test reads ability soul 0, cvaos 0x0801BB9A),
             40-46 px to the left (Aria's 43.1 px, m3-heroes.md 5) within 40 frames.
  question   Mina's talk ends in the question, on No; its text is "Go to the station?" (no station visited: Fusion's live
             copy not valid), judged by the span of the text's own pixels (colour 15) in the question's glyph rows:
             narrower than the return's by more than 15 px.
  yes        LEFT, A: the fade and the crossing (judged as every crossing), the return arrival's entry, and Fusion's own
             release under the ship as for Samus (poses 0x20 -> 0x39, lowered 60 px); he is the hero there (the Soma
             unit's switch set, his HP his own), and 120 frames with no key do not board him again.
  moves      Under the ship, his moves (the lead: "Free back dash, no free slide"): his abilities on the station are
             what the seed's `start` switches on (the Soma unit's state +0x22 = 0x09 since 2026-11-20: Grave Keeper's
             back-dash and Kicker Skeleton, "for now"; tools/soma_pickups.py start_abilities), no slide; after a
             RIGHT tap (the facing pose the release leaves him in waits for a direction), L starts a back-dash (state
             +0x23 = 3) and DOWN+A no slide (never 2). Then back to where the ship let him down.
  (page)     Retired 2026-11-19 with the old page (R on the station's map, menu.c): the lead chose MARS's own
             status page there for both heroes, his things only in his START menu (m9-soma-menu.md 8); the
             soma-menu check covers MARS's page while he plays and his menu's equipping, items and record.
  board      Away and back under the ship: the boarding, the departure (the ship alone, no impact, the hand-over within
             20 frames of its going) as for Samus.
  again      Back at the castle's start in 00-00, free within 120 frames; Arikado's talk (x 132) ends in the question,
             whose text is now the return's, the width the Samus mode's has (116 px, m7 8.2, within 2). Skeleton Blaze
             is put in his castle record (ability soul 1 owned and switched on, Aria's player block 0x02013392 and
             0x02013396, as Aria's soul menu leaves them), Yes: at the station his abilities are those from New and
             the slide (bit 1: 0x0B since 2026-11-20), and DOWN+A slides; a jump and DOWN+A in the air start one slide
             in the air (its count at 0x03006177 moves by 1; three or more frames of slide while not on the ground); on
             his menu's ABILITY page (START, DOWN x3, A; RIGHT: ability soul 1) A switches Skeleton Blaze off in his
             record (bit 1 of +0x13A), B, B: back in play his abilities are those from New again and DOWN+A no longer
             slides. (Until 2026-11-19 this
             was done on the old page, with its equipment and item rows: retired with it, m9-soma-menu.md 8.)
Mutations: SOMA_MODE_MUTATE=nogk (the image built with the table as before the lead's note of 2026-11-18: Grave Keeper
in the first canister, no `start`, so Aria's new game alone) fails grave;
always (ARIA_MUT_ALWAYS_RETURN: the return's text on every question) fails question;
slide (SOMA_MUT_MODE_SLIDE: the visitor's slide given in the mode too) fails moves; noairslide
(SOMA_MUT_NO_AIR_SLIDE) fails moves. (nopage, noequip and noitem went with the old page, 2026-11-19.)
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import frontend_common as F
from . import heroes_play as H

import crossings  # noqa: E402  (tools/ is on sys.path through _common)
import sram_trace as T  # noqa: E402

X, Y, POSE = 0x0300125A, 0x0300125C, 0x03001245     # Fusion gSamusData +0x16, +0x18 (sub-pixels), +1
SUBMODE, STAGE, SUBSTAGE, MODE_STATE = 0x03000BE0, 0x0300148C, 0x03001698, 0x03006370
PAUSE_FLAG = 0x03000B84                            # mf gPauseScreenFlag (linker.ld 0x00000b84)
VANILLA_START_X = 168
WAY = 0x0203F7F8                                   # src/aria/mode.c: phase, cursor, frames, the scene's slot
MINA_X, ARIKADO_LATER_X = 128, 132
MUTATIONS = {"nodepart": "FUSION_MUT_NO_DEPART", "seen": "ARIA_MUT_OPENING_SEEN", "noquestion": "ARIA_MUT_NO_QUESTION",
             "noreturn": "ARIA_MUT_NO_RETURN", "norelease": "FUSION_MUT_NO_RELEASE",
             "station": "FUSION_MUT_KEEP_STATION", "always": "ARIA_MUT_ALWAYS_RETURN", "slide": "SOMA_MUT_MODE_SLIDE",
             "noairslide": "SOMA_MUT_NO_AIR_SLIDE"}
CS_OAM = 0x03001484 + 0x21C       # mf gNonGameplayRam.cutscene.oam[20], 0x24 each: +0x10 type (0: free)


def release(t, maxf=400):
    """Fusion's release under the gunship, from the arrival's first lit frame: the poses in the order they come (pose 0
    while the arrival is still settling is left out), y when she is first on the pad (0x20) and 30 frames after she
    faces the screen (0x39), and the frame of each."""
    poses, y0, f0, f1 = [], None, None, None
    for i in range(maxf):
        pose = t.read(POSE, 8)
        if pose and (not poses or poses[-1] != pose):
            poses.append(pose)
        if pose == 0x20 and y0 is None:
            y0, f0 = t.read(Y, 16) // 4, i
        if pose == 0x39 and f1 is None:
            f1 = i
        if f1 is not None and i >= f1 + 30:
            break
        t.run(1)
    return {"room": [t.read(0x0300002C, 8), t.read(0x0300002D, 8)], "first_pose": poses[0] if poses else None,
            "last_pose": poses[-1] if poses else None, "y": [y0, t.read(Y, 16) // 4], "on_pad_at": f0,
            "facing_at": f1, "poses": poses[:8]}


def released(st):
    return (st["room"] == [0, 0] and st["first_pose"] == 0x20 and st["last_pose"] == 0x39 and st["y"][0] is not None
            and 58 <= st["y"][1] - st["y"][0] <= 61)


def stand_still(t, n=120):
    """n frames with no key after the release: is she boarded again? (the mode's departure byte, Fusion's game mode,
    the on-the-pad pose)."""
    t.keys("none")
    boarded, left_play, on_pad = 0, 0, 0
    for _ in range(n):
        t.run(1)
        boarded += t.read(MODE_STATE, 8) != 0
        left_play += t.read(C.F_MODE, 16) != 1
        on_pad += t.read(POSE, 8) == 0x20
    return {"frames": n, "boarded": boarded, "left_play": left_play, "on_pad": on_pad}


def still_free(st):
    return st is not None and st["boarded"] == 0 and st["left_play"] == 0 and st["on_pad"] == 0


def board_and_depart(t, out, tag):
    """Away from the ship and back under it to the same quarter pixel; then the boarding, the ship's prompt answered
    with its last place ("To castle"), the ending's ship-leaving stage and the handover, frame by frame."""
    from .swap_station import cursor_x
    x0 = t.read(X, 16)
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
    pause, asked = 0, None
    for i in range(500):
        t.run(1)
        if t.read(C.F_MODE, 16) == 1 and t.read(PAUSE_FLAG, 8):
            pause += 1
        if cursor_x(t) is not None:
            asked = i
            break
    if asked is not None:
        t.run(8)
        for k in ("RIGHT", "RIGHT", "A"):
            t.keys(k)
            t.run(2)
            t.keys("none")
            t.run(6)
    board, ending, sub1, sub2, handover = None, None, 0, None, None
    stage2, station, gone = None, 0, None
    for i in range(900):
        t.run(1)
        fm = t.read(C.F_MODE, 16)
        if fm == 1 and t.read(PAUSE_FLAG, 8):
            pause += 1
        if board is None and t.read(MODE_STATE, 8) in (1, 3):
            board = i
        if ending is None and fm == 9:
            ending = i
        if fm == 9 and t.read(SUBMODE, 16) == 1 and t.read(STAGE, 16) == 2:
            s = t.read(SUBSTAGE, 8)
            if s == 1:
                sub1 += 1
                if sub1 in (100, 170, 260, 300) and tag:
                    t.shot(os.path.join(out, tag % sub1))
            elif s >= 2 and sub2 is None:
                sub2 = i
            blk = bytes(t.mem(CS_OAM, 20 * 0x24))
            types = [blk[k * 0x24 + 0x10] for k in range(20)]
            live = [blk[k * 0x24 + 0x10] for k in range(20) if blk[k * 0x24 + 0x18] & 1]
            if stage2 is None and any(ty in (4, 5) for ty in types):
                stage2 = i                             # the scene's own set-up: its ships are in it
            # A station sprite: one of its types (1-3), or anything else still live (+0x18 bit 0, which the scene's
            # loops run and draw by: measured, an entry with only its type cleared is still drawn).
            if stage2 is not None and i > stage2 and (any(1 <= ty <= 3 for ty in types)
                                                      or any(ty not in (4, 5) for ty in live)):
                station += 1
            if stage2 is not None and gone is None and not any(ty in (4, 5) for ty in types):
                gone = i
        if fm not in (1, 9) and ending is not None and handover is None:
            handover = i
            break
    return ({"board": board, "ending": ending, "pause_frames": pause, "asked": asked},
            {"leaving_frames": sub1, "impact_substage": sub2, "handover": handover, "station_frames": station,
             "ships_gone": gone})


def way(t):
    return {"phase": t.read(WAY, 8), "cursor": t.read(WAY + 1, 8), "lock": t.read(C.A_LOCK, 8),
            "room": list(W.a_room(t)), "x": W.a_x(t)}


def talk(p, x, presses=90):
    """Beside x, UP, then A (each followed by up to 30 frames) until the question opens; its facts."""
    t = p.t
    W.castle_to_x(p, x)
    p.press("UP", 4, 20)
    held = t.read(C.A_LOCK, 8)
    for i in range(presses):
        p.press("A", 4, 0)
        for _ in range(30):
            p.run(1)
            if t.read(WAY, 8):
                p.run(12)                          # the question's first frames take no answer (mode.c)
                return {"talk_held": held, "presses": i + 1, "open": way(t)}
    return {"talk_held": held, "presses": None, "open": way(t)}


def go_yes(p, P, what):
    """LEFT, A: the fade and the crossing to the station, judged as a crossing."""
    t = p.t
    p.press("LEFT", 4, 6)
    cur = t.read(WAY + 1, 8)
    p.keys("A")
    rows = p.run(2)
    p.keys("none")
    more, _ = p.until(lambda r: r["token"] is not None, 40)
    rows += more
    fade = len(rows)
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 300)
    rows += more
    f = AP.judge_window(rows, "aria", "fusion", what, P)
    f.update({"cursor": cur, "frames_to_handover": fade})
    return f


def chip_facts(chip):
    S = F.S
    rec = S.parse_directory(chip)[0] or {}
    committed = []
    for e in (0, 1):
        for f in (0, 1):
            a, n = S.slot(e, f, False)
            committed.append(chip[a:a + n])
    return {"saves": rec.get("saves"), "committed": rec.get("committed"), "live": rec.get("live"),
            "active": rec.get("active")}, committed


def samus_mode(check="samus-mode", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_MODE_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json",
                     soma_pickups="seeds/soma-pickups.json"))   # as make samus-mode
    if mut:
        opts["defines"] = {MUTATIONS[mut]: 1}
    img, _ = C.build_variant("samus-mode" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], **opts)
    model = crossings.resolve(crossings.load(links=sm["links"]), C.layout.load())
    ship = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["ship"]   # R2: the way back's arrival
    return_id = crossings.parse_arrival(ship["return_arrival"], model)
    res, P = {"mutation": mut or None, "base": base, "return_arrival": "0x%04X" % return_id}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        new = H.new_game(p, 0, P, "New as SAMUS")
        res["start"] = release(t)
        res["start"]["entry"] = new.get("entry")
        t.shot(os.path.join(out, "1-released.png"))
        res["boarding"], res["departure"] = board_and_depart(t, out, "2-departure-%d.png")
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
        # the way back: Mina's talk, the question, no
        q = res["question"] = talk(p, MINA_X)
        if q["presses"] is not None:
            x2 = W.a_x(t)
            t.keys("RIGHT")
            p.run(20)
            q["held_lock"] = t.read(C.A_LOCK, 8)
            t.keys("none")
            q["held_moved"] = W.a_x(t) - x2
            q["after_RIGHT"] = t.read(WAY + 1, 8)
            p.press("LEFT", 4, 6)
            q["after_LEFT"] = t.read(WAY + 1, 8)
            t.shot(os.path.join(out, "6-question.png"))
            p.press("RIGHT", 4, 6)
            q["after_RIGHT_again"] = t.read(WAY + 1, 8)
            p.press("B", 4, 0)
            rows, r = p.until(lambda r: t.read(C.A_LOCK, 8) == 0 and t.read(WAY, 8) == 0, 30)
            n = res["no"] = {"closed_after": len(rows) if r else None, "state": way(t),
                             "token": any(r["token"] is not None for r in rows)}
            t.shot(os.path.join(out, "7-no.png"))
            x3 = W.a_x(t)
            t.keys("RIGHT")
            rows = p.run(30)
            t.keys("none")
            n["moved"] = W.a_x(t) - x3
            n["engine"] = rows[-1]["engine"]
            n["room"] = list(W.a_room(t))
            # yes
            q2 = talk(p, MINA_X)
            res["yes"] = {"talk": q2}
            chip0 = t.sram()
            if q2["presses"] is not None:
                res["yes"].update(go_yes(p, P, "yes"))
                res["yes"]["station"] = release(t)
                res["yes"]["still"] = stand_still(t)
                t.shot(os.path.join(out, "8-station.png"))
                d0, c0 = chip_facts(chip0)
                d1, c1 = chip_facts(t.sram())
                res["yes"]["chip"] = {"before": d0, "after": d1,
                                      "committed_same": [a == b for a, b in zip(c0, c1)]}
                # again: a second trip, Arikado's later scene
                a = res["again"] = {}
                a["boarding"], a["departure"] = board_and_depart(t, out, None)
                rows, r = p.until(lambda r: r["engine"] == "aria" and r["lit"] and r["a_gs"] == 4, 400)
                a["castle_room"] = list(W.a_room(t))
                a["arrived"] = r is not None
                a["free_at"] = p.aria_ctl(120)
                a["talk"] = talk(p, ARIKADO_LATER_X)
                t.shot(os.path.join(out, "9-arikado.png"))
                if a["talk"]["presses"] is not None:
                    a.update(go_yes(p, P, "again"))
                    a["station"] = release(t)
                    a["still"] = stand_still(t)
    finally:
        t.close()
    st, bo, de, ca = res["start"], res["boarding"], res["departure"], res["castle"]
    want(released(st), "start: not Fusion's own release in the docking bay (room, poses 0x20 -> 0x39, lowered 60 px): "
         "%r", st)
    want(bo["board"] is not None and bo["ending"] is not None and 0 <= bo["ending"] - bo["board"] <= 10
         and bo["pause_frames"] == 0, "boarding: the ship did not take her into the departure without its save "
         "prompt: %r", bo)
    want(de["leaving_frames"] >= 250 and de["impact_substage"] is None and de["station_frames"] == 0
         and de["handover"] is not None and de["ships_gone"] is not None and 0 <= de["handover"] - de["ships_gone"] <= 20,
         "departure: not the ship pulling out alone (no station, no impact) cut with a fade once it has gone: %r", de)
    want(ca["room"] == [0, 0] and ca["x"] is not None and abs(ca["x"] - VANILLA_START_X) <= 2
         and ca["hold_after"] is not None and ca["hold_after"] <= 120, "castle: not the opening's own start with "
         "its scene holding her (x %d on vanilla): %r", VANILLA_START_X, ca)
    want(ca["after_START"]["lock"] == 0 and ca["after_START"]["moved"] >= 50, "castle: START did not free her after "
         "the first conversation: %r", ca)
    q = res["question"]
    want(q["talk_held"] and q["presses"] is not None and q["open"]["phase"] == 1 and q["open"]["cursor"] == 0
         and q["open"]["room"] == [0, 0] and abs(q.get("held_moved", 99)) <= 1 and q.get("held_lock")
         and q.get("after_RIGHT") == 0 and q.get("after_LEFT") == 1 and q.get("after_RIGHT_again") == 0,
         "question: Mina's talk did not end in the question, on No, held, LEFT and RIGHT moving the cursor: %r", q)
    n = res.get("no", {})
    want(n.get("closed_after") is not None and not n.get("token") and n.get("moved", 0) >= 20
         and n.get("engine") == "aria" and n.get("room") == [0, 0], "no: B did not leave her free in the castle: %r",
         n)
    y = res.get("yes", {})
    ch = y.get("chip", {})
    want(y.get("cursor") == 1 and y.get("entry") == "0x%04X" % return_id and y.get("entry") == st.get("entry")
         and y.get("frames_to_handover") is not None and y["frames_to_handover"] <= 24
         and released(y.get("station", {"room": None})) and still_free(y.get("still")), "yes: not the fade and the "
         "crossing to her ship's start, Fusion lowering her, and her free under it (entry %s, New's %s): %r",
         "0x%04X" % return_id, st.get("entry"), {k: v for k, v in y.items() if k != "chip"})
    want(ch and all(ch["committed_same"]) and ch["before"]["saves"] == ch["after"]["saves"]
         and ch["before"]["committed"] == ch["after"]["committed"] and ch["after"]["live"]
         and ch["after"]["live"][ch["after"]["active"]] & 2, "yes: the way back saved a checkpoint or did not write "
         "Aria's live copy: %r", ch)
    a = res.get("again", {})
    want(a.get("arrived") and a.get("castle_room") == [0, 0] and a.get("free_at") is not None
         and a.get("talk", {}).get("presses") and a.get("entry") == "0x%04X" % return_id
         and released(a.get("station", {"room": None})) and still_free(a.get("still")),
         "again: the second trip did not end in Arikado's question and the station: %r", a)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


GLYPHS = 0x06005000                                # src/aria/mode.c: the question's glyph area, 32 tiles a tile row
SOMA_SWITCH, SOMA_HP_F = 0x03006000, 0x03006030    # the Soma unit's switch and his HP on the station (heroes_play)
RETURN_TEXT_PX = 116                               # "Return to the station?" in Aria's font (m7-samus-mode.md 8.2)
SOMA_ABIL, SOMA_MOVE = 0x03006022, 0x03006023      # src/soma/soma.c SomaState +0x22 abilities, +0x23 move (3 back-dash, 2 slide)
SOMA_GROUNDED, AIR_SLIDES = 0x03006002, 0x03006177  # SomaState +2; the mid-air slides begun (m8 17)
ABIL_OWN, ABIL_ON = 0x02013392, 0x02013396         # Aria's player block: ability souls owned (a nibble each), switched on


CLIP = (0x0300009C, 0x030000A0)                    # mf gBackgroundsData.pClipDecomp, .clipdataWidth
F_DIR = 0x03001256                                 # gSamusData.direction (0x10 right)
DK_KICKS = 0x030065DF                              # souls.c struct Dk +7: dive kicks begun


def air_slide(p, opening=False):
    """A jump (A 6 frames), DOWN 2, DOWN+A: the mid-air slides begun and the frames of his slide's body in the air. With
    `opening`, a one-tile opening (a solid cell over and under the air cell of the row his feet are in at the press,
    from a probe jump) two blocks ahead of his front first, put back after."""
    t = p.t
    laid, rec = {}, {}

    def jump(press):
        t.keys("A")
        p.run(6)
        t.keys("DOWN")
        p.run(2)
        if not press:
            return
        t.keys("DOWN+A")
    if opening:
        jump(False)
        x, y = t.read(X, 16), t.read(Y, 16)
        t.keys("none")
        p.run(60)
        right = t.read(F_DIR, 16) & 0x10
        base, w = t.read(CLIP[0], 32), t.read(CLIP[1], 16)
        fr = (y - 1) // 64
        bx = (x + (24 if right else -24)) // 64 + (2 if right else -2)
        floor = t.read(base + 2 * (((t.read(Y, 16) + 1) // 64) * w + t.read(X, 16) // 64), 16)
        cells = [(bx, fr - 1), (bx, fr), (bx, fr + 1)]
        laid = {xy: t.read(base + 2 * (xy[1] * w + xy[0]), 16) for xy in cells}
        rec.update(row=fr, block=bx, right=bool(right), before=list(laid.values()), floor_clip=floor)
        if not laid[(bx, fr)] and floor:
            for xy in ((bx, fr - 1), (bx, fr + 1)):
                if not laid[xy]:
                    t.write(base + 2 * (xy[1] * w + xy[0]), 16, floor)
        else:
            rec["not_laid"] = True
    n0, k0 = t.read(AIR_SLIDES, 8), t.read(DK_KICKS, 8)
    jump(True)
    air = []
    for _ in range(10):
        p.run(1)
        air.append((t.read(SOMA_MOVE, 8), t.read(SOMA_GROUNDED, 8)))
    t.keys("none")
    p.run(60)
    if laid:
        base, w = t.read(CLIP[0], 32), t.read(CLIP[1], 16)
        for xy, v in laid.items():
            t.write(base + 2 * (xy[1] * w + xy[0]), 16, v)
    rec.update(started=t.read(AIR_SLIDES, 8) - n0, airborne_slide_frames=sum(1 for m, g in air if m == 2 and not g),
               kicks=t.read(DK_KICKS, 8) - k0)
    return rec


def moves_probe(p):
    """His abilities on the station, then L (a back-dash?) and DOWN+A (a slide?), the move byte read every frame. A
    RIGHT tap first: Fusion's facing pose after the ship's release holds him until a direction is pressed, as after an
    elevator ride (m4-survey-station.md 1)."""
    t = p.t
    t.keys("RIGHT")
    p.run(2)
    t.keys("none")
    p.run(20)
    r = {"abil": t.read(SOMA_ABIL, 8)}
    for name, seq in (("backdash", (("L", 3),)), ("slide", (("DOWN", 3), ("DOWN+A", 3), ("DOWN", 3)))):
        seen = set()
        for k, n in seq:
            t.keys(k)
            for _ in range(n):
                p.run(1)
                seen.add(t.read(SOMA_MOVE, 8))
        t.keys("none")
        for _ in range(20):
            p.run(1)
            seen.add(t.read(SOMA_MOVE, 8))
        r[name] = (3 if name == "backdash" else 2) in seen
        p.run(20)
    return r


SOMA_REC = 0x0203E800                              # src/soma/hero.c: his record on the station; +0x10 Aria's block
AM_PAGE = 0x03006787                               # src/soma/amenu.c struct Am +7: his menu's page (4 ABILITY)


def walk_to(t, x0, maxf=300):
    """Back to Fusion's x x0 (sub-pixels), within 4: held while far, then one-frame taps (his walk moves 6 sub-pixels a
    frame once it runs, so held keys overshoot the last few)."""
    for _ in range(maxf):
        x = t.read(X, 16)
        if abs(x - x0) <= 4:
            break
        t.keys("RIGHT" if x < x0 else "LEFT")
        if abs(x - x0) > 32:
            t.run(1)
        else:
            t.run(1)
            t.keys("none")
            t.run(8)
    t.keys("none")
    t.run(20)
    return t.read(X, 16)


def question_span(t):
    """The span in pixels of the question's own text (colour 15) in its glyph rows (text row 1: tile rows 1-2)."""
    data = bytes(t.mem(GLYPHS + 0x400, 0x800))
    cols = set()
    for tr in range(2):
        for tile in range(32):
            base = tr * 0x400 + tile * 32
            for row in range(8):
                for b in range(4):
                    v = data[base + row * 4 + b]
                    if v & 0xF == 15:
                        cols.add(tile * 8 + 2 * b)
                    if v >> 4 == 15:
                        cols.add(tile * 8 + 2 * b + 1)
    return (max(cols) - min(cols) + 1) if cols else 0


def soma_mode(check="soma-mode", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_MODE_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    import soma_pickups as SP
    soma_seed = "seeds/soma-pickups.json"
    if mut == "nogk":                        # the table before the lead's note: no `start`, Aria's new game alone
        soma_seed = os.path.join(out, "seed-mut-nogk.json")
        with open(soma_seed, "w", encoding="utf-8") as f:
            json.dump(SP.seed_doc(SP.placement(grave_keeper_out=False, kicker_start=False), start=[]), f, indent=1)
    # His abilities from New on the station: what the seed's `start` switches on (0x09 since 2026-11-20: Grave Keeper's
    # back-dash and Kicker Skeleton, the lead's "Start Soma with Kicker Skeleton for now"; m8-soma-pickups.md 38)
    from_new = SP.start_abilities(SP.load(soma_seed))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json",
                     soma_pickups=soma_seed))   # as make samus-mode
    if mut and mut != "nogk":
        opts["defines"] = {MUTATIONS[mut]: 1}
    img, _ = C.build_variant("samus-mode" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], **opts)
    model = crossings.resolve(crossings.load(links=sm["links"]), C.layout.load())
    ship = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["ship"]   # R2: the way back's arrival
    return_id = crossings.parse_arrival(ship["return_arrival"], model)
    res, P = {"mutation": mut or None, "base": base, "return_arrival": "0x%04X" % return_id}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=100)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        res["new"] = H.new_game(p, 1, P, "New as SOMA")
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
        ca = res["castle"] = {"room": list(W.a_room(t)), "x": xs, "hold_after": hold_at}
        t.shot(os.path.join(out, "1-castle.png"))
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        x1 = W.a_x(t)
        t.keys("RIGHT")
        t.run(60)
        t.keys("none")
        ca["after_START"] = {"lock": t.read(C.A_LOCK, 8), "moved": W.a_x(t) - x1}
        gk = ca["grave_keeper"] = {"owned": t.read(ABIL_OWN, 8) & 0x0F, "on": t.read(ABIL_ON, 8) & 1}
        t.run(10)
        x2 = W.a_x(t)
        p.press("L", 4, 36)
        gk["L_moved"] = W.a_x(t) - x2
        t.shot(os.path.join(out, "1b-back-dash.png"))
        q = res["question"] = talk(p, MINA_X)
        q["span"] = question_span(t)
        t.shot(os.path.join(out, "2-question.png"))
        if q["presses"] is not None:
            y = res["yes"] = go_yes(p, P, "yes")
            y["station"] = release(t)
            y["hero"] = {"switch": t.read(SOMA_SWITCH, 8), "hp": t.read(SOMA_HP_F, 16)}
            t.shot(os.path.join(out, "3-station.png"))
            y["still"] = stand_still(t)
            xpad = t.read(X, 16)
            y["moves"] = moves_probe(p)
            walk_to(t, xpad)
            res["boarding"], res["departure"] = board_and_depart(t, out, None)
            a = res["again"] = {}
            rows, r = p.until(lambda r: r["engine"] == "aria" and r["lit"] and r["a_gs"] == 4, 400)
            a["arrived"] = r is not None
            a["castle_room"] = list(W.a_room(t))
            a["free_at"] = p.aria_ctl(120)
            a["talk"] = talk(p, ARIKADO_LATER_X)
            a["span"] = question_span(t)
            t.shot(os.path.join(out, "4-arikado.png"))
            if a["talk"]["presses"] is not None:
                t.write(ABIL_OWN, 8, t.read(ABIL_OWN, 8) | 0x10)     # Skeleton Blaze (ability soul 1) owned
                t.write(ABIL_ON, 8, t.read(ABIL_ON, 8) | 0x02)       # and switched on
                a.update(go_yes(p, P, "again"))
                a["station"] = release(t)
                a["moves"] = moves_probe(p)
                # the mid-air slide (m8 17): a jump, then DOWN+A in the air. Round 6's batch (the lead, 2026-11-21,
                # "Context slide"; m8-soma-engine-r6.md 10): only before a one-tile opening right ahead at his feet's
                # row: in open air first (no slide), then with one laid in the room's clipdata two blocks ahead of his
                # front (a probe jump finds the row) and put back after
                a["air_slide_open"] = air_slide(p)
                a["air_slide"] = air_slide(p, opening=True)
                # Skeleton Blaze off on his menu's ABILITY page (m9; the old page on R of the map is retired, the
                # lead, 2026-11-19, m9-soma-menu.md 8): START (it opens on SOULSET), DOWN x3, A; RIGHT (ability
                # soul 1, the right column's first row), A; B, B back to play
                ab = a["abil_menu"] = {"on_before": t.read(SOMA_REC + 0x10 + 0x13A, 8)}
                p.press("START", 4, 40)
                for _ in range(3):
                    p.press("DOWN", 4, 8)
                p.press("A", 4, 30)
                ab["page"] = t.read(AM_PAGE, 8)
                p.press("RIGHT", 4, 8)
                p.press("A", 4, 10)
                ab["on_after"] = t.read(SOMA_REC + 0x10 + 0x13A, 8)
                p.press("B", 4, 30)
                p.press("B", 4, 90)
                ab["mode"] = t.read(C.F_MODE, 16)
                a["moves_off"] = moves_probe(p)
    finally:
        t.close()
    ca, q = res["castle"], res["question"]
    want(ca["room"] == [0, 0] and ca["x"] is not None and abs(ca["x"] - VANILLA_START_X) <= 2
         and ca["hold_after"] is not None and ca["hold_after"] <= 120 and ca["after_START"]["lock"] == 0
         and ca["after_START"]["moved"] >= 50, "castle: not the opening's own start, held by its scene and freed by "
         "START: %r", ca)
    gk = ca.get("grave_keeper", {})
    want(gk.get("owned") == 1 and gk.get("on") == 1 and -46 <= gk.get("L_moved", 0) <= -40, "grave: Grave Keeper not "
         "his from New (owned and switched on), or L not Aria's back-dash in the castle: %r", gk)
    a = res.get("again", {})
    want(q["presses"] is not None and q["open"]["phase"] == 1 and q["open"]["cursor"] == 0 and q["span"]
         and a.get("span") and q["span"] + 15 < a["span"], "question: his first question is not the narrower \"Go to "
         "the station?\" (its text %r px, the return's %r px): %r", q.get("span"), a.get("span"), q)
    y = res.get("yes", {})
    want(y.get("cursor") == 1 and y.get("entry") == "0x%04X" % return_id and y.get("frames_to_handover") is not None
         and y["frames_to_handover"] <= 24 and released(y.get("station", {"room": None})) and still_free(y.get("still"))
         and y.get("hero", {}).get("switch") == 1, "yes: not the crossing to the ship's start, Fusion lowering him "
         "and him the hero, free under it: %r", y)
    m1, m2 = y.get("moves", {}), res.get("again", {}).get("moves", {})
    want(m1.get("abil") == from_new and from_new & 1 and not from_new & 2 and m1.get("backdash")
         and not m1.get("slide"), "moves: on his first trip not his seed's abilities from New (0x%02X: the back-dash, "
         "no slide): %r", from_new, m1)
    want(m2.get("abil") == from_new | 2 and m2.get("slide"), "moves: with Skeleton Blaze in his record no slide on the "
         "station (abilities 0x%02X and a slide wanted): %r", from_new | 2, m2)
    ag = res.get("again", {})
    asl = ag.get("air_slide", {})
    want(asl.get("started") == 1 and asl.get("airborne_slide_frames", 0) >= 3 and not asl.get("not_laid"),
         "moves: DOWN+A in the air with Skeleton Blaze before a one-tile opening did not slide in the air: %r", asl)
    aso = ag.get("air_slide_open", {})
    want(aso.get("started") == 0 and aso.get("kicks") == 0, "moves: DOWN+A in open air on a single jump slid or "
         "kicked (round 6's batches: the slide only before a one-tile opening, no kick on a single jump): %r", aso)
    m3 = ag.get("moves_off", {})
    ab = ag.get("abil_menu", {})
    want(ab.get("page") == 4 and ab.get("on_before", 0) & 2 and not ab.get("on_after", 2) & 2 and ab.get("mode") == 1
         and m3.get("abil") == from_new and not m3.get("slide"),
         "abilities: switching Skeleton Blaze off on his menu's ABILITY page did not take his slide away: %r",
         {"abil_menu": ab, "moves_off": m3})
    bo, de = res.get("boarding", {}), res.get("departure", {})
    want(bo.get("board") is not None and bo.get("ending") is not None and 0 <= bo["ending"] - bo["board"] <= 10
         and bo.get("pause_frames") == 0, "board: the ship did not take him into the departure: %r", bo)
    want(de.get("leaving_frames", 0) >= 250 and de.get("impact_substage") is None and de.get("station_frames") == 0
         and de.get("handover") is not None and de.get("ships_gone") is not None
         and 0 <= de["handover"] - de["ships_gone"] <= 20, "board: not the ship leaving alone: %r", de)
    want(a.get("arrived") and a.get("castle_room") == [0, 0] and a.get("free_at") is not None
         and a.get("talk", {}).get("presses") and a.get("span") and abs(a["span"] - RETURN_TEXT_PX) <= 2,
         "again: back at the castle's start, Arikado's question is not the return's (%r px, %d wanted): %r",
         a.get("span"), RETURN_TEXT_PX, a)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-mode": samus_mode, "soma-mode": soma_mode}
