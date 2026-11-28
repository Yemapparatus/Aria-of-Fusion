"""Lane S2 of round R1: the ship's prompt and the ship's save after the Omega (docs/design/m14-swap.md 10; src/fusion/
swap.c, crossing.c fusion_ship_depart and fusion_mode_depart_frame; src/aria/swap.c aria_landing_frame, crossing.c
aria_landing_commit and aria_landing_swap). Emulator only (mGBA 0.10.5 with its HLE BIOS, through the save-chip
tracer, tools/sram_trace.py).

ship-prompt   The Samus playtest mode's image (`make samus-mode`'s options: bare MARS base, both hero units,
              --samus-mode, which implies the ship's departure). One session on a blank chip, New as SAMUS under her
              ship in the docking bay:
  A  the ship takes her (Fusion's lock and pull-up), refills, and asks: the ship's prompt (swap.c STATE +1 = 2,
     K_SHIP: Save / Swap / To castle), three cursor places from left to right, no wrap. A picture: A-prompt.png.
  B  Swap (RIGHT, A): the darkening and Fusion's re-entry (the resume entry 0x7FFD), judged as a crossing; Soma (the
     Soma unit's switch set) stands where she stood (the ship's x, the docking bay); the live block names Soma; no
     save (the directory's save count 0).
  C  The ship takes him and asks the same; "To castle" (RIGHT, RIGHT, A): the departure (the mode's state byte, the
     ending) and the hand-over to the departure's arrival (layout.json ship.depart_arrival, an ordinary arrival)
     judged as a crossing; in the castle for 200 frames the landing's question never opens (Aria's swap state +5
     stays 0) and nothing is saved (save count 0): an ordinary crossing never commits.
  D  Mina's way back to the station (the opening's talk, START, Mina's question, Yes): Soma under the ship again.
     Fusion's event set to 0x67 (EVENT_ORBIT_CHANGE_IMPLEMENTED, the destruct sequence): the ship takes him and
     refills, and no prompt is ever drawn (no cursor for 300 frames, the banner never visible), he is let go to the
     ship's navigation screen (pause screen flag 3) and nothing is saved: no save and no swap from the destruct
     sequence to the Omega (the lead, option B).
Mutations (SHIP_SWAP_MUTATE=NAME): window (FUSION_MUT_SHIP_WINDOW: the ship's prompt in that window too) fails D;
nodepart (FUSION_MUT_NO_DEPART) fails C; ordinary (ARIA_MUT_COMMIT_ORDINARY: every arrival asks and commits) fails C;
vanilla (FUSION_MUT_PROMPT_VANILLA) fails A.

ship-landing  The image of the soma-boss checks (the playtest mode's options with the Samus pickups). One session:
              New as SOMA, Mina's question to the station, then soma-boss-omega's story (Main Deck room 63 at event
              0x68, the husk, the Omega, the SA-X, the fight to 0x6C, the ship after the Omega takes him and Fusion's
              ending begins: soma_boss.omega, with its own judgments):
  F  the flight: the ending's ship-leaving shots and the hand-over to the landing's arrival (layout.json
     ship.landing_arrival, "commit"), judged as a crossing; the directory's save count still 0.
  L  in the castle the question opens (Aria's swap state +5 = 2) within 400 frames of the lit room (the ship comes down
     and its beam lowers him first: ship.c), the cursor on Save (Save, Swap since lane S of batch 16), the hero held
     (LEFT for 20 frames moves him at most 1 px); no save yet.
  S  Swap (RIGHT, A): the darkening and the re-entry through the landing's arrival again (its entry id), judged as a
     crossing; Samus stands there (the visitor hook's magic) and the question opens again; no save yet.
  K  Save (A): the save (save count 1), its block naming Samus as the hero; the question closed and the hold lifted
     (RIGHT moves her at least 10 px).
  X  her death in the castle: the restore brings her back to the landing (its room, 05-07 since R2 lane GA;
     Samus, the save count 1), in
     play (every 10th frame from the 20th to the 120th after the lit room lit, Aria in game, gEwramData+0x64 1), and
     no question opens there.
Mutations: nocommit (ARIA_MUT_LANDING_NO_COMMIT: Stay saves nothing) fails K and X; noflight
(FUSION_MUT_OMEGA_NO_FLIGHT: the ending after the Omega is Fusion's own) fails F and every later step; statuespot
(ARIA_MUT_LANDING_STATUE_SPOT: the save's spot by the statue's own routine, sub_08012688) fails X (the restore puts
her outside 00-00's bounds: a door transition that never ends).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import frontend_common as F
from . import heroes_play as H
from . import samus_mode as SM
from . import swap_station as S
from .swap_statue import facts, VISITOR_MAGIC
from .heroes_play import HOOK, samus_dies_in_castle

import crossings  # noqa: E402
import sram_trace as T  # noqa: E402

EVENT = 0x03000B87
GUNSHIP = 0x1A
K_SHIP = 2
A_SWAP_STATE = 0x0203F2E8              # src/aria/swap.c aria_swap_state: +5 the landing's phase, +6 its cursor
L_UP, L_SAVE = 2, 0                    # the landing's question (swap.c, lane S of batch 16): Save first, then Swap
SOMA_SWITCH = 0x03006000

MUTATIONS = {"window": "FUSION_MUT_SHIP_WINDOW", "nodepart": "FUSION_MUT_NO_DEPART",
             "ordinary": "ARIA_MUT_COMMIT_ORDINARY", "vanilla": "FUSION_MUT_PROMPT_VANILLA",
             "nocommit": "ARIA_MUT_LANDING_NO_COMMIT", "noflight": "FUSION_MUT_OMEGA_NO_FLIGHT",
             "statuespot": "ARIA_MUT_LANDING_STATUE_SPOT"}


def _mutation():
    m = os.environ.get("SHIP_SWAP_MUTATE", "")
    if m and m not in MUTATIONS:
        raise ValueError("SHIP_SWAP_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def mode_opts():
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json", links=sm["links"]))
    return opts


def ship(t):
    for i in range(24):
        e = S.SPRITES + S.SPRITE_SIZE * i
        if t.read(e, 16) & 1 and not t.read(e + 0x34, 8) & 0x80 and t.read(e + 0x1D, 8) == GUNSHIP:
            return {"slot": i, "pose": t.read(e + 0x24, 8), "x": t.read(e + 4, 16)}
    return None


def saves(t):
    """File 1's save count in the kernel's directory (0 or None: nothing saved)."""
    d = F.S.parse_directory(t.sram())[0]
    return d and d["saves"][0]


def walk_under(t):
    """Away from the ship and back under it to the same quarter pixel (samus_mode.board_and_depart's walk)."""
    x0 = t.read(SM.X, 16)
    t.keys("LEFT")
    t.run(25)
    t.keys("none")
    t.run(50)
    for _ in range(200):
        x = t.read(SM.X, 16)
        if abs(x - x0) <= 4:
            break
        t.keys("RIGHT" if x < x0 else "LEFT")
        t.run(1)
    t.keys("none")


def asked(t, maxf=500):
    """Until the prompt's cursor is up: the frames it took (or None), and the ship's poses seen."""
    poses = []
    for i in range(maxf):
        t.run(1)
        s = ship(t)
        if s and (not poses or poses[-1] != s["pose"]):
            poses.append(s["pose"])
        if S.cursor_x(t) is not None:
            t.run(8)
            return i, poses
    return None, poses


def ship_prompt():
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir("ship-prompt")
    mut = _mutation()
    opts = mode_opts()
    if mut:
        opts["defines"] = {MUTATIONS[mut]: 1}
    img, info = C.build_variant("ship-prompt" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                hero_screen=True, hero_units=True, **opts)
    res, P = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        res["start"] = SM.release(t)
        # ---------------- A: the ship's prompt
        x_ship = t.read(SM.X, 16)
        walk_under(t)
        res["A_asked"], res["A_poses"] = asked(t)
        t.shot(os.path.join(out, "A-prompt.png"))
        xs, br, bl = S.places(p)
        res["A"] = a = {"kind": t.read(S.STATE + 1, 8), "places": xs, "after_right": br, "after_left": bl,
                        "saves": saves(t)}
        want(res["A_asked"] is not None and a["kind"] == K_SHIP and len(xs) == 3 and None not in xs
             and xs == sorted(set(xs)) and br == xs[-1] and bl == xs[0] and not a["saves"],
             "A: the ship did not ask its prompt with three places (Save, Swap, To castle): %r %r", a,
             res["A_poses"])
        # ---------------- B: Swap at the ship
        S.to_answer(p, 1)
        p.keys("A")
        rows = p.run(2)
        p.keys("none")
        more, _ = p.until(lambda r: r["token"] is not None, 120)
        rows += more
        more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 400)
        rows += more
        f = res["B_swap"] = AP.judge_window(rows, "fusion", "fusion", "B swap", P)
        p.run(300)
        t.shot(os.path.join(out, "B-swapped.png"))
        fa = facts(t.sram())
        res["B"] = b = {"entry": f.get("entry"), "soma": t.read(SOMA_SWITCH, 8), "room": [t.read(0x0300002C, 8),
                        t.read(0x0300002D, 8)], "ship": ship(t), "x_ship": x_ship, "facts": fa}
        want(b["entry"] == "0x7FFD" and b["soma"] and b["room"] == [0, 0] and fa["live"]
             and fa["live"]["active"] == "soma" and not fa["saves"],
             "B: the swap at the ship did not put Soma there with nothing saved: %r", b)
        # ---------------- C: Soma, To castle: an ordinary arrival, no question, no save
        res["C_boarding"], res["C_departure"] = SM.board_and_depart(t, out, None)
        bo = res["C_boarding"]
        want(bo["asked"] is not None and bo["board"] is not None and bo["ending"] is not None,
             "C: the ship's \"To castle\" did not begin the departure: %r", bo)
        rows, r = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 400)
        c = res["C"] = {"in_castle": r is not None, "room": list(W.a_room(t)), "landing": 0, "saves": None}
        for i in range(200):
            p.run(1)
            c["landing"] = max(c["landing"], t.read(A_SWAP_STATE + 5, 8))
            if t.read(A_SWAP_STATE + 5, 8) == L_UP and "answered" not in c:
                c["answered"] = i                     # (a mutation's question: Stay, to see whether it saves; A is
                p.run(12)                             # taken after the question's first 10 frames)
                p.press("A", 2, 30)
        c["saves"] = saves(t)
        t.shot(os.path.join(out, "C-castle.png"))
        want(c["in_castle"] and c["landing"] == 0 and not c["saves"],
             "C: the ordinary arrival from the ship asked the landing's question or saved: %r", c)
        # ---------------- D: back at the station; the destruct sequence's window
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        q = res["D_talk"] = SM.talk(p, SM.MINA_X)
        if q["presses"] is not None:
            res["D_yes"] = SM.go_yes(p, P, "D the way back")
            res["D_station"] = SM.release(t)
            t.write(EVENT, 8, 0x67)
            walk_under(t)
            seen, banner_drawn, cur, nav = [], 0, None, None
            for i in range(400):
                t.run(1)
                s = ship(t)
                if s and (not seen or seen[-1] != s["pose"]):
                    seen.append(s["pose"])
                if S.cursor_x(t) is not None and cur is None:
                    cur = i
                if S.banner_up(t):
                    banner_drawn += 1
                if t.read(C.F_MODE, 16) != 1 and t.read(SM.PAUSE_FLAG, 8) == 3 and nav is None:
                    nav = i
                    break
            d = res["D"] = {"ship_poses": seen, "cursor_at": cur, "banner_frames": banner_drawn, "navigation_at": nav,
                            "saves": saves(t), "event": t.read(EVENT, 8)}
            t.shot(os.path.join(out, "D-window.png"))
            want(0x3A in seen and cur is None and banner_drawn == 0 and nav is not None and not d["saves"],
                 "D: from the destruct sequence the ship asked, or saved, or did not let him go: %r", d)
        else:
            want(False, "D: Mina's question did not open: %r", q)
        res["problems_play"] = list(P) + p.violations
    finally:
        t.close()
    res["problems"] = P + p.violations
    return not res["problems"], res


def ship_landing():
    from . import soma_boss as B
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir("ship-landing")
    mut = _mutation()
    opts = mode_opts()
    if mut:
        opts["defines"] = {MUTATIONS[mut]: 1}
    img, info = C.build_variant("ship-landing" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                hero_screen=True, hero_units=True, **opts)
    model = crossings.resolve(crossings.load(links=opts["links"]), C.layout.load())
    landing = crossings.parse_arrival(json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["ship"]
                                      ["landing_arrival"], model)
    rec = model["aria"]["arrivals"][(landing & 0x7FFF) - 1]["values"]
    land_room = [rec["cur_sector"], rec["cur_room"]]   # R2 lane GA: 05-07, the room before Julius (was 00-00)
    res, problems = {"mutation": mut or None, "base": "mars", "landing": "0x%04X" % landing,
                     "landing_room": land_room}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    try:
        B.to_station(t, p, P, want, weapon=B.omega.weapon)
        B.omega(t, want, res, out)
        # ---------------- F: the flight to the landing
        # The ending's ship-leaving shots are the flight (shown on purpose: run unjudged, as samus_mode's departure);
        # from the hand-over on, every frame is judged as a crossing's.
        tok, n = None, 0
        for n in range(1500):
            t.run(1)
            _, aid, ok = F.token(t)
            if ok and aid != 0:
                tok = aid
                break
        rows, r = [], None
        if tok is not None:
            rows, r = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 600)
        res["F"] = fl = {"token": tok, "lit": r is not None, "saves": saves(t), "ending_frames": n}
        if r is not None:
            fl.update(AP.judge_window(rows, None, "aria", "F the flight", P))
        want(r is not None and fl.get("entry") == "0x%04X" % landing and not fl["saves"],
             "F: the ending did not hand over to the landing's arrival with nothing saved: %r", fl)
        # ---------------- L: the question
        rows, r = p.until(lambda r: t.read(A_SWAP_STATE + 5, 8) == L_UP, 400)
        t.run(12)
        t.shot(os.path.join(out, "L-question.png"))
        x0 = W.a_x(t)
        t.keys("LEFT")                                  # (LEFT: the cursor stays on Save, the first)
        p.run(20)
        t.keys("none")
        lq = res["L"] = {"open_after": len(rows) if r else None, "cursor": t.read(A_SWAP_STATE + 6, 8),
                         "moved": W.a_x(t) - x0, "room": list(W.a_room(t)), "samus": t.read(HOOK, 32) == VISITOR_MAGIC,
                         "saves": saves(t)}
        want(r is not None and lq["cursor"] == L_SAVE and abs(lq["moved"]) <= 1 and lq["room"] == land_room
             and not lq["samus"] and not lq["saves"],
             "L: the landing's question did not open on Save with Soma held there: %r", lq)
        # ---------------- S: Swap
        p.press("RIGHT", 2, 6)                          # onto Swap (Save, Swap: lane S of batch 16)
        p.keys("A")
        rows = p.run(2)
        p.keys("none")
        more, r = p.until(lambda r: r["token"] is not None, 60)
        rows += more
        tok = r and r["token"]
        more, r = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 400)
        rows += more
        sw = res["S"] = AP.judge_window(rows, "aria", "aria", "S the landing's swap", P)
        rows, r2 = p.until(lambda r: t.read(A_SWAP_STATE + 5, 8) == L_UP, 400)
        sw.update({"token": tok, "samus": t.read(HOOK, 32) == VISITOR_MAGIC, "asked_again": r2 is not None,
                   "room": list(W.a_room(t)), "saves": saves(t)})
        t.run(12)
        t.shot(os.path.join(out, "S-swapped.png"))
        want(sw["samus"] and sw["asked_again"] and sw["room"] == land_room and not sw["saves"]
             and sw.get("entry") == "0x%04X" % landing,
             "S: the landing's swap did not bring Samus there through its arrival, asked again: %r", sw)
        # ---------------- K: Stay: the save
        p.press("A", 2, 30)
        fa = facts(t.sram())
        x1 = W.a_x(t)
        t.keys("RIGHT")
        p.run(30)
        t.keys("none")
        k = res["K"] = {"saves": fa["saves"], "committed": fa["committed"], "phase": t.read(A_SWAP_STATE + 5, 8),
                        "moved": W.a_x(t) - x1}
        want(k["saves"] == 1 and fa["committed"] and fa["committed"]["active"] == "samus" and k["phase"] == 0
             and abs(k["moved"]) >= 10,
             "K: Stay did not save there with Samus, or did not let her go: %r", k)
        # ---------------- X: her death: back to the landing
        res["X_death"] = samus_dies_in_castle(p, P, out, t.read(0x020004E4, 32), "X her death")
        x = res["X"] = {"room": list(W.a_room(t)), "samus": t.read(HOOK, 32) == VISITOR_MAGIC, "saves": saves(t),
                        "entry": res["X_death"].get("entry"), "asked": 0}
        trace = []
        for i in range(120):
            row = p.run(1)[-1]
            x["asked"] = max(x["asked"], t.read(A_SWAP_STATE + 5, 8))
            if i % 10 == 0:
                trace.append((i, row["lit"], row["engine"], row["a_gs"], t.read(C.A_MENU, 8),
                              t.read(H.EQ_SWAP, 16)))
        x["trace"] = trace
        x["in_play"] = all(lit > 30000 and gs == 4 and menu == 1 for i, lit, eng, gs, menu, e in trace if i >= 20)
        t.shot(os.path.join(out, "X-restored.png"))
        want(x["room"] == land_room and x["samus"] and x["saves"] == 1 and x["asked"] == 0 and x["in_play"],
             "X: her death did not bring her back to the ship's save at the landing, in play: %r", x)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems + P + p.violations
    return not res["problems"], res


CHECKS = {"ship-prompt": ship_prompt, "ship-landing": ship_landing}
