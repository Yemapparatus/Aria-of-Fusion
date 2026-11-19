"""The Samus playtest mode's journey (docs/design/m7-samus-mode.md; layout.json samus_mode; make samus-mode): from
the station's docking bay, under her ship, to the castle's start with Mina and Arikado, and back.

samus-mode   The mode's image (bare MARS base, both hero units, --samus-mode, the mode's links and starts). One tracer
session, under a minute: New as SAMUS on a blank chip.
  start      Fusion's own new game: she arrives on the gunship's pad (pose 0x20, mf SPOSE_ON_SAVE_PAD), the beam
             lowers her (mf GunshipReleasingSamus: one pixel a frame for 60 frames) and she faces the screen
             (0x39, SPOSE_FACING_FOREGROUND). Judged against those figures of Fusion's code.
  boarding   She steps away, comes back under the ship to the same quarter pixel and stands: Fusion's own lock and
             pull-up take her, and the step after it is the mode's departure (Fusion IWRAM 0x03006370 = 1), which
             leads into Fusion's ending (game mode 9) without the refill's save prompt (the main loop never leaves
             play for the save screen: gPauseScreenFlag stays 0).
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
Mutations: SAMUS_MODE_MUTATE=nodepart (FUSION_MUT_NO_DEPART: the ship refills and asks to save, as on the station)
fails boarding; seen (ARIA_MUT_OPENING_SEEN: the castle's start marks the opening seen, as every other arrival) fails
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
             the back-dash only (the Soma unit's state +0x22 = 1: a new game's Soma owns Grave Keeper alone); after a
             RIGHT tap (the facing pose the release leaves him in waits for a direction), L starts a back-dash (state
             +0x23 = 3) and DOWN+A no slide (never 2). Then back to where the ship let him down.
  page       SELECT (Fusion's pause, the map: his way to it since m9), R: his page instead of MARS's status page (src/soma/menu.c; m8 13): it
             is drawn (its byte at 0x0300613C set, its count moved), and the text read back from BG0's map (screen
             block 12, glyph tiles from 320) says SOMA CRUZ and LV 1 on row 3, EXP 0 on row 5 and WINGED SKELETON (his
             red soul, a new game's) on row 6; RIGHT on that row: none ("-"), and after B his record on the chip says none (Aria's
             player block +0x0D = 0); B: the map again, the page's byte clear and its tiles zero; R and RIGHT again: the
             Winged Skeleton, in his record after B (1); START: in play, still him.
  board      Away and back under the ship: the boarding, the departure (the ship alone, no impact, the hand-over within
             20 frames of its going) as for Samus.
  again      Back at the castle's start in 00-00, free within 120 frames; Arikado's talk (x 132) ends in the question,
             whose text is now the return's, the width the Samus mode's has (116 px, m7 8.2, within 2). Skeleton Blaze
             is put in his castle record (ability soul 1 owned and switched on, Aria's player block 0x02013392 and
             0x02013396, as Aria's soul menu leaves them), Yes: at the station his abilities are the back-dash and the
             slide (3), and DOWN+A slides; a jump and DOWN+A in the air start one slide in the air (its count at
             0x03006177 moves by 1; three or more frames of slide while not on the ground); on his page Skeleton Blaze's row says ON, A turns it OFF, and back in play
             his abilities are 1 and DOWN+A no longer slides. Before Yes, a second weapon, armour and the Cape are put
             among what he holds (Aria's counts); on his page the weapon, armour and accessory rows show Aria's own
             names (the Knife, Casual Clothes, none), RIGHT on each chooses the held one (names read from the image's
             string table, which names 0xE2 = 0xB6 + 0x2C the Chaos Ring, the accessory numbering's check); after B his
             record on the chip has them (weapon 1, armour 1, accessory 0x19; before: 0, 0 and 0xFF, none) and the unit's
             weapon is 1; RIGHT past the last accessory is none again. Two Potions are put among his items and his
             HP set to 100 on the station: the item row reads POTION X2, A uses one (Aria's rule, sub_0804B36C: the
             Potion's type and amount read from the image), HP 100 + the amount on the page and in the unit, X1, and
             after B his record holds 1 Potion and that HP.
Mutations: SOMA_MODE_MUTATE=nogk (the image built with the table as before the lead's note of 2026-11-18: Grave Keeper
in the first canister, no `start`, so Aria's new game alone) fails grave;
always (ARIA_MUT_ALWAYS_RETURN: the return's text on every question) fails question;
slide (SOMA_MUT_MODE_SLIDE: the visitor's slide given in the mode too) fails moves; nopage (SOMA_MUT_NO_PAGE: MARS's
status page for him too) fails page; noairslide (SOMA_MUT_NO_AIR_SLIDE) fails moves; noequip (SOMA_MUT_NO_EQUIP_ROWS: the equipment rows do not choose)
fails page; noitem (SOMA_MUT_NO_ITEM_USE: A on the item row uses nothing) fails page.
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
             "nopage": "SOMA_MUT_NO_PAGE", "noairslide": "SOMA_MUT_NO_AIR_SLIDE", "noequip": "SOMA_MUT_NO_EQUIP_ROWS",
             "noitem": "SOMA_MUT_NO_ITEM_USE"}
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
    """Away from the ship and back under it to the same quarter pixel; then the boarding, the ending's ship-leaving
    stage and the handover, frame by frame."""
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
    board, ending, sub1, sub2, handover, pause = None, None, 0, None, None, 0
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
    return ({"board": board, "ending": ending, "pause_frames": pause},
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
    return_id = crossings.parse_arrival(sm["return_arrival"], model)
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
A_BLOCK = 0x0201325C                                # Aria's player block (cvaos ewram.h unk_1325C)
EQ_WEAPON, EQ_ARMOR, EQ_ACC = 1, 1, 0x19            # m8 21: a second weapon and armour, the first accessory (the Cape)
STRINGS = 0x08506B38                                # Aria's English string table (src/soma/symbols.txt), vanilla
W_WEAPON = 0x03006040                               # src/soma/soma.c WeapState +0: the unit's weapon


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


PG_DRAWN, PG_SHOWN, PAGE_MAP = 0x0300613C, 0x0300613E, 0x06006000   # src/soma/menu.c


def page_text(t, row):
    """A row of his page, read back from BG0's map: glyph tiles from 320 are the characters from 32."""
    m = bytes(t.mem(PAGE_MAP + row * 64, 60))
    out = ""
    for c in range(30):
        tile = (m[2 * c] | m[2 * c + 1] << 8) & 0x3FF
        out += chr(tile - 320 + 32) if 320 <= tile < 384 else " "
    return out.strip()


def aria_string(img, sid):
    """Aria's string sid from the image's own table (its pointers relocated with the rest of Aria): 01 00, then the
    characters up to the first control byte."""
    b = open(img, "rb").read()
    tab = STRINGS + C.layout.load().aria_delta - 0x08000000
    q = int.from_bytes(b[tab + 4 * sid:tab + 4 * sid + 4], "little") - 0x08000000
    if b[q] == 1:
        q += 2
    out = ""
    while 0x20 <= b[q] < 0x7F and len(out) < 40:
        out += chr(b[q])
        q += 1
    return out


def page_probe(p):
    """START, R: his page (drawn, its text); B: the map; START: play."""
    t = p.t
    n0 = t.read(PG_SHOWN, 16)
    p.press("SELECT", 4, 90)                           # m9: SELECT is his way to the station's map (START his menu)
    p.press("R", 4, 60)
    r = {"drawn": t.read(PG_DRAWN, 8), "shown": t.read(PG_SHOWN, 16) - n0, "name": page_text(t, 3),
         "red": page_text(t, 6), "hp_mp": page_text(t, 4), "exp": page_text(t, 5)}
    p.press("RIGHT", 4, 20)                            # his only red soul -> none
    r["stepped"] = page_text(t, 6)
    p.press("B", 4, 60)
    r["after_B"] = {"drawn": t.read(PG_DRAWN, 8), "tiles_zero": not any(t.mem(PAGE_MAP, 0x1000)),
                    "mode": t.read(C.F_MODE, 16)}
    rec = H.record(t.sram(), 1)[2]
    r["record_red"] = rec[0x10 + 0x0D] if rec else None
    p.press("R", 4, 60)                                # the page again: back to the Winged Skeleton
    p.press("RIGHT", 4, 20)
    r["stepped_back"] = page_text(t, 6)
    p.press("B", 4, 60)
    rec = H.record(t.sram(), 1)[2]
    r["record_red_back"] = rec[0x10 + 0x0D] if rec else None
    p.press("START", 4, 90)
    r["after_START"] = {"mode": t.read(C.F_MODE, 16), "switch": t.read(SOMA_SWITCH, 8)}
    return r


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
    soma_seed = "seeds/soma-pickups.json"
    if mut == "nogk":                        # the table before the lead's note: no `start`, Aria's new game alone
        import soma_pickups as SP
        soma_seed = os.path.join(out, "seed-mut-nogk.json")
        with open(soma_seed, "w", encoding="utf-8") as f:
            json.dump(SP.seed_doc(SP.placement(grave_keeper_out=False), start=[]), f, indent=1)
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json",
                     soma_pickups=soma_seed))   # as make samus-mode
    if mut and mut != "nogk":
        opts["defines"] = {MUTATIONS[mut]: 1}
    img, _ = C.build_variant("samus-mode" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], **opts)
    model = crossings.resolve(crossings.load(links=sm["links"]), C.layout.load())
    return_id = crossings.parse_arrival(sm["return_arrival"], model)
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
            y["page"] = page_probe(p)
            t.shot(os.path.join(out, "3b-after-page.png"))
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
                # m8 21: one more weapon, armour and an accessory held (Aria's counts: weapons +0x58, armour +0x93,
                # accessories +0xAC), for his page's equipment rows
                t.write(A_BLOCK + 0x58 + EQ_WEAPON, 8, 1)
                t.write(A_BLOCK + 0x93 + EQ_ARMOR, 8, 1)
                t.write(A_BLOCK + 0xAC + EQ_ACC - 0x19, 8, 1)
                t.write(A_BLOCK + 0x38 + 0, 8, 2)                    # m8 22: two Potions (item 0)
                a.update(go_yes(p, P, "again"))
                a["station"] = release(t)
                a["moves"] = moves_probe(p)
                # the mid-air slide (m8 17): a jump, then DOWN+A in the air
                t.keys("A")
                p.run(6)
                t.keys("DOWN")
                p.run(2)
                n0 = t.read(AIR_SLIDES, 8)
                t.keys("DOWN+A")
                air = []
                for _ in range(10):
                    p.run(1)
                    air.append((t.read(SOMA_MOVE, 8), t.read(SOMA_GROUNDED, 8)))
                t.keys("none")
                p.run(60)
                a["air_slide"] = {"started": t.read(AIR_SLIDES, 8) - n0,
                                  "airborne_slide_frames": sum(1 for m, g in air if m == 2 and not g)}
                # his page: the equipment rows (cursor rows 3-5, screen rows 9-11), RIGHT on each; the item row
                # (cursor row 6, screen row 12): A uses a Potion with his HP at 100; then down to Skeleton Blaze's
                # row (ability soul 1: cursor row 8, screen row 14), A: off
                t.write(SOMA_HP_F, 16, 100)
                p.run(2)
                p.press("SELECT", 4, 90)               # m9: the map is on SELECT for him
                p.press("R", 4, 60)
                eq = a["equip"] = {"before": [page_text(t, 9 + k) for k in range(3)]}
                rec = H.record(t.sram(), 1)[2]
                eq["record_before"] = rec and [rec[0x10 + 0x0C], rec[0x10 + 0x10], rec[0x10 + 0x11]]
                for _ in range(3):
                    p.press("DOWN", 4, 6)
                for k in range(3):
                    p.press("RIGHT", 4, 10)
                    p.press("DOWN", 4, 6)
                eq["after"] = [page_text(t, 9 + k) for k in range(3)]
                p.press("UP", 4, 6)                    # the accessory once more: RIGHT is none (0xFF), then LEFT the Cape
                p.press("RIGHT", 4, 10)
                eq["acc_none"] = page_text(t, 11)
                p.press("LEFT", 4, 10)
                p.press("DOWN", 4, 6)
                it = a["item"] = {"row": page_text(t, 12), "hp_row": page_text(t, 4)}
                p.press("A", 4, 10)
                it.update(row_after=page_text(t, 12), hp_row_after=page_text(t, 4), hp=t.read(SOMA_HP_F, 16))
                p.press("DOWN", 4, 6)
                p.press("DOWN", 4, 6)
                a["abil_row"] = page_text(t, 14)
                p.press("A", 4, 10)
                a["abil_row_off"] = page_text(t, 14)
                p.press("B", 4, 60)
                rec = H.record(t.sram(), 1)[2]
                eq["record"] = rec and [rec[0x10 + 0x0C], rec[0x10 + 0x10], rec[0x10 + 0x11]]
                it["record"] = rec and {"potions": rec[0x10 + 0x38], "hp": rec[0x10 + 0x1E] | rec[0x10 + 0x1F] << 8}
                eq["unit_weapon"] = t.read(W_WEAPON, 8)
                p.press("START", 4, 90)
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
    want(m1.get("abil") == 1 and m1.get("backdash") and not m1.get("slide"), "moves: on his first trip not the "
         "back-dash alone (abilities 0x01, a back-dash, no slide): %r", m1)
    want(m2.get("abil") == 3 and m2.get("slide"), "moves: with Skeleton Blaze in his record no slide on the station "
         "(abilities 0x03 and a slide wanted): %r", m2)
    ag = res.get("again", {})
    asl = ag.get("air_slide", {})
    want(asl.get("started") == 1 and asl.get("airborne_slide_frames", 0) >= 3, "moves: DOWN+A in the air with "
         "Skeleton Blaze did not slide in the air: %r", asl)
    m3 = ag.get("moves_off", {})
    want(ag.get("abil_row", "").startswith(">SKELETON BLAZE") and ag.get("abil_row", "").endswith("ON")
         and ag.get("abil_row_off", "").endswith("OFF") and m3.get("abil") == 1 and not m3.get("slide"),
         "page: switching Skeleton Blaze off on his page did not take his slide away: %r",
         {k: ag.get(k) for k in ("abil_row", "abil_row_off", "moves_off")})
    eq = ag.get("equip", {})
    names = [aria_string(img, i).upper() for i in (0x7B, 0xB6, 0x7B + EQ_WEAPON, 0xB6 + EQ_ARMOR, 0xB6 + EQ_ACC, 0xE2)]
    res["equip_names"] = names
    want(names[5] == "CHAOS RING" and eq.get("before") and eq["before"][0].endswith(names[0])
         and eq["before"][1].endswith(names[1]) and eq["before"][2].endswith("ACCESSORY -")
         and eq.get("after") and eq["after"][0].endswith(names[2]) and eq["after"][1].endswith(names[3])
         and eq["after"][2].endswith(names[4]) and eq.get("acc_none", "").endswith("ACCESSORY -")
         and eq.get("record") == [EQ_WEAPON, EQ_ARMOR, EQ_ACC] and eq.get("record_before") == [0, 0, 0xFF]
         and eq.get("unit_weapon") == EQ_WEAPON,
         "page: RIGHT on the weapon, armour and accessory rows did not choose what he holds, into his record and "
         "the unit (Aria's names %r): %r", names, eq)
    it = ag.get("item", {})
    b = open(img, "rb").read()
    rec0 = 0x08505B3C + C.layout.load().aria_delta - 0x08000000           # Aria's item 0, the Potion
    potion = {"type": b[rec0 + 8], "amount": b[rec0 + 0xA] | b[rec0 + 0xB] << 8}
    res["potion"] = potion
    want_hp = 100 + potion["amount"]                 # under his maximum (320 for a new game's Soma)
    want(potion["type"] == 0 and " ".join(it.get("row", "").split()[1:]) == aria_string(img, 0x5B).upper() + " X2"
         and it.get("row_after", "").endswith(" X1") and it.get("hp") == 100 + potion["amount"]
         and it.get("hp_row", "").startswith("HP 100/") and it.get("hp_row_after", "").startswith("HP %d/" % want_hp)
         and it.get("record") == {"potions": 1, "hp": want_hp},
         "page: A on the item row did not use a Potion by Aria's rule (HP 100 + %r), into his record: %r",
         potion.get("amount"), it)
    pg = y.get("page", {})
    want(pg.get("drawn") == 1 and pg.get("shown") == 1 and pg.get("name", "").startswith("SOMA CRUZ")
         and pg.get("name", "").endswith("LV 1") and pg.get("exp", "").startswith("EXP 0")
         and "WINGED SKELETON" in pg.get("red", "") and pg.get("after_B", {}).get("drawn") == 0
         and pg.get("after_B", {}).get("tiles_zero") and pg.get("after_B", {}).get("mode") == 3
         and pg.get("after_START", {}).get("mode") == 1 and pg.get("after_START", {}).get("switch") == 1,
         "page: his status page was not his, or not left cleanly: %r", pg)
    want(pg.get("stepped", "").endswith("BULLET    -") and pg.get("record_red") == 0
         and "WINGED SKELETON" in pg.get("stepped_back", "") and pg.get("record_red_back") == 1,
         "page: RIGHT did not step his red soul to none and back, into his record: %r", pg)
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
