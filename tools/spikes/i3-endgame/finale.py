"""Spike (lane I3, batch 16; docs/design/m14-integration.md 20.6): an endgame save (tools/gomode_save.py's, Soma in Main
Deck room 44 before the mimic) driven on to the end, in sessions joined by the game's own saves (no state of ours
carried between them; each session is about as long as goal-flight's or goal-julius's).

    python3 tools/spikes/i3-endgame/finale.py flight IMAGE SAV OUT.sav [DIR]
        Continue from SAV (the station); the mimic's defeat and the Omega as goal-flight drives them (MARS's
        SaxDefeated written, soma_boss.omega: its swipe, the X, a straight weapon's hits); the flight; the landing's
        question in the castle; Save. OUT.sav is the chip after that save (the landing's commit).
    python3 tools/spikes/i3-endgame/finale.py castle IMAGE SAV [DIR]
        Continue from the landing's save (05-07); what stands at Julius's door (Aria's barrier, object 0x06); LEFT into
        05-06; his talk; the fight, shortened: his HP written to 1, then Soma walks to him swinging (B) until he
        falls; A through his defeat; LEFT into 05-14 and on, its portal into the Chaotic Realm (sector 11); then
        Aria's room request to Chaos's room 11-20 (the realm's rooms between not walked), his first phase's death
        and his second phase's core put in their lethal states as goal-ending does, A tapped until the staff roll.

Results as JSON on stdout and in DIR/result-<stage>.json (DIR default build/i3-endgame). Emulator: mGBA 0.10.5 with
its HLE BIOS through tools/sram_trace.py (the screen, Continue and the kernel's handovers: the tracer, CLAUDE.md).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import goal_castle as GC  # noqa: E402
from emu_checks import goal_station as GS  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks import ship_swap as SS  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

BARRIER = 0x06                          # Aria's object 0x06, the barrier at Julius's door (m14-goal-castle.md 4.2)
SOMA = 1


def session(img, out, tag, timeout=170):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=timeout)
    P = []
    return t, P, AP.Play(t, P)


def cont(t, p, P, sav, engine):
    t.sram_load(open(sav, "rb").read())
    t.cmd("reset")
    AP.wait_screen(p)
    AP.choose(p, "A")
    return AP.launch(p, engine, "Continue", P)


def aria_flags(t):
    return {"room": list(W.a_room(t)), "boss": "%04X" % t.read(GC.BOSS, 16),
            "event58": (t.read(GC.EVENTS + 4, 32) >> (58 - 32)) & 1, "world": GS.world(t)}


def specials(t, kind):
    """The entity slots whose +0x36 byte is `kind` (samus_late reads enemies' kinds there). Recorded as barrier_slots,
    but not a sign of the barrier: slot 27 showed 6 in both images, barrier or not; the walk is what is judged."""
    return [e for e in range(0x1B, 0xD0) if t.read(SL.P0 + e * SL.SLOT, 32)
            and t.read(SL.P0 + e * SL.SLOT + 0x36, 8) == kind]


def flight(img, sav, out_sav, out):
    t, P, p = session(img, out, "flight")
    res, problems = {"stage": "flight", "image": img, "sav": sav, "base": "mars"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    try:
        res["continue"] = cont(t, p, P, sav, "fusion")
        p.run(60)
        res["start"] = {"room": [t.read(B.AREA, 8), t.read(B.ROOM, 8)], "soma": t.read(SS.SOMA_SWITCH, 8),
                        "world": GS.world(t), "weapon": t.read(B.REC + 0x10 + 0x0C, 8)}
        t.write(GS.STORY_FLAGS, 16, t.read(GS.STORY_FLAGS, 16) | GS.SAX_DEFEATED)   # the mimic beaten (goal-flight)
        # The save's own weapon (the full save's Death's Sickle), not the checks' Broadsword that omega() expects by
        # default: this drive gives him none (the bug desk, 2026-11-28: the "weapon given" line was this script's).
        B.omega(t, want, res, out, weapon=res["start"]["weapon"])
        station, tok = 0, None
        for n in range(1500):
            t.run(1)
            if t.read(GS.F_MODE, 16) == 9 and t.read(GS.CS_STAGE, 16) == 2 and t.read(GS.CS_SUBSTAGE, 8) == 1:
                station += 1
            _, aid, ok = C.read_token(t)
            if ok and aid:
                tok = aid
                break
        res["flight"] = {"frames": n, "station_frames": station, "token": None if tok is None else "0x%04X" % tok,
                         "world": GS.world(t)}
        rows, r = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 600)
        res["landed"] = aria_flags(t) if r else None
        rows, r = p.until(lambda r: t.read(SS.A_SWAP_STATE + 5, 8) == SS.L_UP, 600)
        p.run(12)
        t.shot(os.path.join(out, "flight-question.png"))
        res["question"] = {"up": r is not None, "cursor": t.read(SS.A_SWAP_STATE + 6, 8)}
        saves0 = SS.saves(t)
        p.press("A", 4, 30)                     # Save (the cursor starts on it)
        p.run(300)
        res["saved"] = {"before": saves0, "after": SS.saves(t), "flags": aria_flags(t)}
        want(res["saved"]["after"] and res["saved"]["after"] != saves0, "the landing's Save made no save: %r",
             res["saved"])
        with open(out_sav, "wb") as f:
            f.write(t.sram())
        res["out_sav"] = out_sav
    finally:
        t.close()
    res["problems"] = problems + P + p.violations
    return res


def castle(img, sav, out):
    t, P, p = session(img, out, "castle")
    res = {"stage": "castle", "image": img, "sav": sav, "rooms": []}
    problems = []

    def note_room():
        r = list(W.a_room(t))
        if not res["rooms"] or res["rooms"][-1] != r:
            res["rooms"].append(r)
        return r

    try:
        res["continue"] = cont(t, p, P, sav, "aria")
        p.run(60)
        res["start"] = aria_flags(t)
        res["barrier_slots"] = specials(t, BARRIER)
        t.shot(os.path.join(out, "castle-05-07.png"))
        note_room()
        # LEFT to Julius's door: off the lift and up the ramp (a jump whenever the walk has not moved him for 6
        # frames, as soma_boss.to_x's hop); the furthest x left he reached is kept
        last, still, hop, xmin = None, 0, 0, 9999
        for i in range(600):
            GC.keep_hp(t, SOMA) if i % 20 == 0 else None
            x = W.a_x(t)
            xmin = min(xmin, x)
            still = still + 1 if x == last else 0
            last = x
            if still >= 6 and not hop:
                hop, still = 16, 0
            t.keys("LEFT+A" if hop > 2 else "LEFT")
            hop = max(0, hop - 1)
            t.run(1)
            if note_room() == [5, 6]:
                break
        t.keys("none")
        res["walk_left"] = {"frames": i, "x_min": xmin, "x_end": W.a_x(t)}
        res["entered"] = list(W.a_room(t))
        if res["entered"] != [5, 6]:
            res["stopped"] = {"where": "05-07, Julius's door", "x": W.a_x(t),
                              "flags": aria_flags(t), "barrier_slots": specials(t, BARRIER)}
            t.shot(os.path.join(out, "castle-stopped.png"))
            return res
        # Julius: his talk (A), the fight shortened (his HP 1, Soma walks to him and swings), his defeat (A)
        jul, talk, beaten_at, wrote = None, False, None, False
        for f in range(4400):
            boss = t.read(GC.BOSS, 16)
            s = SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.JULIUS)
            jul = SL.P0 + s[0] * SL.SLOT if s else jul
            if jul is not None and t.read(jul + 0x0A, 8) not in (0, 1):
                talk = True
            if talk and not wrote and jul is not None:
                t.write(jul + 0x34, 16, 1)
                wrote = f
            if not talk:
                k = "A" if f % 8 < 2 else "none"
            elif not boss & 4 and jul is not None and SL.hp(t, jul) > 0 and t.read(jul + 0x0A, 8) != 0xF0:
                hx = AP.AC.sx(t.read(SL.P0 + 0x42, 16))         # screen x, both entities (demo_world.a_x)
                jx = AP.AC.sx(t.read(jul + 0x42, 16))
                k = ("RIGHT" if jx > hx else "LEFT") if abs(jx - hx) > 28 else ("B" if f % 8 < 2 else "none")
            elif not boss & 4:
                k = "A" if f % 8 < 2 else "none"
                beaten_at = beaten_at or f
            elif note_room() == [5, 6]:
                k = "LEFT"
            else:
                k = "UP" if f % 16 < 2 else "none"
            if f % 20 == 0:
                GC.keep_hp(t, SOMA)
            if note_room()[0] == 11:
                break
            t.keys(k)
            p.run(1)
        t.keys("none")
        res["julius"] = {"talk": talk, "hp_written_at": wrote, "fell_at": beaten_at,
                         "boss": "%04X" % t.read(GC.BOSS, 16), "frames": f}
        t.shot(os.path.join(out, "castle-realm.png"))
        if note_room()[0] != 11:
            res["stopped"] = {"where": "Julius or 05-14", "flags": aria_flags(t)}
            return res
        p.run(60)
        res["realm_entry"] = aria_flags(t)
        # Chaos (goal-ending's way: his room by Aria's room request)
        aria_room_request(t, 11, 20, 120, 120)
        p.run(40)
        GC.tap(t, "A", 300, SOMA)
        p.run(30)
        t.write(SL.P0 + 0x1B * SL.SLOT + 0x0B, 8, 0)
        t.write(SL.P0 + 0x1B * SL.SLOT + 0x0A, 8, 3)
        for i in range(900):
            GC.keep_hp(t, SOMA) if i % 20 == 0 else None
            p.run(1)
            if note_room() == [11, 22]:
                break
        p.run(120)
        c = SL.P0 + 0x1C * SL.SLOT
        res["core"] = t.read(c + 0x36, 8)
        for o, b, v in ((0x34, 16, 0), (0x0D, 8, 0x78), (0x15, 8, 0), (0x0B, 8, 0), (0x0A, 8, 3)):
            t.write(c + o, b, v)
        modes = []
        for i in range(4200):
            t.keys("A" if i % 8 < 2 else "none")
            p.run(1)
            gm = t.read(GC.GAME_MODE, 8)
            if not modes or modes[-1] != gm:
                modes.append(gm)
            if gm == 4:
                note_room()
            if gm != 4 and [0, 36] in res["rooms"]:
                break
        t.keys("none")
        t.shot(os.path.join(out, "castle-end.png"))
        # game mode 6 is the staff roll (m14-goal-castle.md 5.2); goal-ending's cold-boot session passes 00-36 before
        # it, a session Continued from a save the room of that save (05-07 here)
        res["ending"] = {"modes": modes, "frames": i, "staff_roll": modes[-1] == 6}
    finally:
        t.close()
        res["problems"] = problems + P + p.violations
    return res


def main(argv):
    stage = argv[0]
    if stage == "flight":
        img, sav, out_sav = argv[1:4]
        out = argv[4] if len(argv) > 4 else os.path.join("build", "i3-endgame")
        r = flight(img, sav, out_sav, out)
    elif stage == "castle":
        img, sav = argv[1:3]
        out = argv[3] if len(argv) > 3 else os.path.join("build", "i3-endgame")
        r = castle(img, sav, out)
    else:
        raise SystemExit(__doc__)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "result-%s.json" % stage), "w") as f:
        json.dump(r, f, indent=1, default=str)
    print(json.dumps(r, indent=1, default=str)[:6000])
    return 0 if not r.get("problems") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
