"""Lane PA (the playtest batch after R2; docs/design/m15-playtest-castle.md 2 and 3): Samus's Screw Attack in the castle.

The lead (2026-11-22): "The game crashed when I killed an Arc demon in the top galamoth room with Screw Attack",
"Tried to screw attack the spinning disc in the manticore room and crashed the game", and "Make Aria bosses immune to
Screw Attack, except for the first 4 mob enemies (Creaking Skull, Manticore, Great Armor, Big Golem)".

Each check is one tracer session on the demo image (what `make demo` builds; mGBA 0.10.5, HLE BIOS): New as Soma,
Aria's room request into 00-14, the statue's Swap (Samus), her Screw Attack given (gEquipment+0x0C bit 3) and her
energy raised, Aria's room request into the room with the camera on the spot, then spin jumps (a running jump with A)
at the target, one try at a time.
  samus-screw-arc     04-00 (the top of the Inner Quarters), the Arc Demon (enemy 0x48): its HP set to 1 before each
                      try, until it is gone.
  samus-screw-disc    01-06 (the Manticore's room): six tries at a spinning disc (special object 0x19, Object19Update
                      vanilla 0x08053D10), then six at the Manticore (enemy 0x36), whose HP must fall: the four bosses
                      the lead exempts still take the Screw Attack.
  samus-screw-bosses  06-07 (Death's room): six tries at his scythe (vanilla 0x080BD358, the part Aria lets the player
                      hit in his first phase). Neither the scythe's HP nor his body's may move, and his touch must
                      hurt her in them (her energy falls: the lead's answer 8, 2026-11-22). Then four pseudo screws
                      (her Screw Attack taken off, her beam charged 80 frames, a spin jump at him with B held; her
                      shots taken out each frame and the charge dropped before B is let go, so only her body can reach
                      him) and four Speed Booster runs (Fusion's flag, gSamusData+6, set each frame of a run at him):
                      neither HP moves. AOF_SCREW_ONLY=screw|pseudo|boost runs one phase alone (for the breakages).
Judged in each: the castle never freezes (Aria's frame counter advances on at least a third of the frames of every try
and of the 120 frames after the last); the Samus unit's IWRAM code (combined.json units.samus.iwram) reads exactly
as the image's copy at the end; no frame breaks adventure_play's rules.

Deliberate breakage (AOF_SCREW_MUTATE=NAME; results in m15-playtest-castle.md 2 and 3):
  castle-drop    SOMA_MUT_CHG_DROP_CASTLE: the Soma unit's charge drop runs in the castle again and writes into her
                 IWRAM code: samus-screw-arc and samus-screw-disc freeze.
  bosses         SM_MUT_SCREW_BOSSES: the bosses take her contact again and she is held as before: samus-screw-bosses
                 fails (and with AOF_SCREW_ONLY=pseudo, and =boost, each phase fails on its own).
  boss-hold      SM_MUT_BOSS_HOLD: the immunity kept, her hold as before: his touch never hurts her; it fails.
"""
import os

from . import _common as C
from . import demo_world as W
from . import statue_twice as ST
from . import swap_statue as S
from .adventure_play import Session, choose, launch, wait_screen
from .crossing_progress import aria_room_request
from .heroes_play import image as heroes_image

import sram_trace as T  # noqa: E402

SB = 0x02035800
EQ = SB + 0x1310                    # her gEquipment in the Samus unit's swap buffer
POSE = SB + 0x1245                  # her gSamusData.pose
SCREW_BIT = 0x08                    # gEquipment+0x0C (mars_open.py)
CHARGE_BIT = 0x01                   # gEquipment+0x0A beamBombsStatus: BF_CHARGE_BEAM (mf)
A_FRAME = 0x02000000
ENT, ENT_SIZE = 0x020004E4, 0x84
CONTACT_HITS = 0x0203DD14           # weapons.c W32(0x14)
PSEUDO_HITS = 0x0203DFF4            # weapons.c W8(0x2F4): frames her pseudo screw hit something
CAM = 0x020003FC                    # Aria's room request: +4 the camera (crossing_progress A_ROOM_REQ[1])
OBJECT19 = 0x08053D10               # vanilla: the spinning disc's update
SCYTHE = 0x080BD358                 # vanilla: Death's scythe's update (samus_bosses.py)
DEATH = 0x080BF5FC                  # vanilla: Death's update
ARC_DEMON, MANTICORE = 0x48, 0x36

MUTATIONS = {"castle-drop": {"SOMA_MUT_CHG_DROP_CASTLE": 1}, "bosses": {"SM_MUT_SCREW_BOSSES": 1},
             "boss-hold": {"SM_MUT_BOSS_HOLD": 1}}


def _mutation():
    m = os.environ.get("AOF_SCREW_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_SCREW_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image():
    m = _mutation()
    if not m:
        return heroes_image()
    opts = dict(W.starts())
    opts["defines"] = dict(MUTATIONS[m])
    return C.build_variant("samus-screw-mut-" + m, units="all", front_end=True, hero_screen=True, hero_units=True,
                           links=W.LINKS, **opts)


def entities(t):
    out = []
    for i in range(0x1B, 0xD0):
        e = ENT + ENT_SIZE * i
        u = t.read(e, 32)
        if u:
            out.append({"slot": i, "addr": e, "upd": u, "id": t.read(e + 0x36, 8),
                        "hp": ST._sx(t.read(e + 0x34, 16)),
                        "x": ST._sx(t.read(e + 0x42, 16)) + t.read(0x0200A09A, 16)})
    return out


def screw_session(name, room, spot, plan):
    """plan(ctx) drives the tries; ctx has p, t, P, res, want, aria (vanilla -> image address), tries(pick, n, hp)."""
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation(), "room": room}
    img, info = image()
    L = C.layout.load()
    iw = info["units"]["samus"]["iwram"]
    iw0, iw1, load = int(iw["start"], 16), int(iw["end"], 16), int(iw["load"], 16)

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t

    def running(n, what):
        f0 = t.read(A_FRAME, 32)
        p.run(n)
        adv = (t.read(A_FRAME, 32) - f0) & 0xFFFFFFFF
        want(adv * 3 >= n, "%s: the castle froze (Aria's frame counter moved %d in %d frames)", what, adv, n)
        return adv

    def tries(pick, n, hp=None, tag="try", kind="screw"):
        """n tries at pick(entities) (None: stop); returns each try's target before it. kind: "screw" a running spin
        jump with her Screw Attack; "pseudo" the same with her beam charged (B held 80 frames first, and through the
        jump): the pseudo screw; "boost" a run at it with Fusion's Speed Booster flag (gSamusData+6) set every frame."""
        done = []
        for k in range(n):
            e = pick(entities(t))
            if e is None:
                break
            if hp is not None:
                t.write(e["addr"] + 0x34, 16, hp)
            d = "RIGHT" if e["x"] > W.a_x(t) else "LEFT"
            f0 = t.read(A_FRAME, 32)
            en0, ps0 = t.read(EQ, 16), t.read(PSEUDO_HITS, 8)
            hold = "+B" if kind == "pseudo" else ""
            poses, charge = set(), 0
            def no_shots():
                """the pseudo screw alone: her shots (the first press's, the charged one let go) taken out each
                frame, so that only her body can reach him"""
                for q in range(16):
                    t.write(SB + 0x960 + q * 0x20, 8, 0)

            def frames(n, fn=None):
                for _ in range(n):
                    p.run(1)
                    if kind == "pseudo":
                        no_shots()
                    if fn:
                        fn()

            if kind == "pseudo":
                p.keys("B")
                frames(80)
                charge = t.read(SB + 0x1244 + 0x0C, 8)
                ps0 = t.read(PSEUDO_HITS, 8)
            in_screw = 0
            if kind == "boost":
                for _ in range(46):
                    t.write(SB + 0x1244 + 6, 8, 1)
                    p.keys(d)
                    p.run(1)
                    poses.add(t.read(POSE, 8))
            else:
                p.keys(d + hold)
                frames(6)
                p.keys(d + "+A" + hold)
                trail = []                             # (pose, energy) each frame of the jump

                def look():
                    trail.append((t.read(POSE, 8), t.read(EQ, 16)))
                    poses.add(trail[-1][0])
                frames(40, look)
                # energy lost on a frame that followed one in the Screw Attack's pose: a touch that landed while she
                # screwed (her hold, while it stood, kept Aria's counter up through such a frame)
                in_screw = sum(max(0, trail[i - 1][1] - trail[i][1]) for i in range(1, len(trail))
                               if trail[i - 1][0] == 30)
            if kind == "pseudo":
                t.write(SB + 0x1244 + 0x0C, 8, 0)          # its charge dropped before B is let go: no shot (mf samus.c)
            p.keys("none")
            frames(30)
            adv = (t.read(A_FRAME, 32) - f0) & 0xFFFFFFFF
            want(adv * 3 >= 76, "%s %d: the castle froze (Aria's frame counter moved %d in 76 frames)", tag, k, adv)
            done.append({"target": {x: e[x] for x in ("slot", "id", "hp", "x")}, "hero_x": W.a_x(t),
                         "screw": 30 in poses, "frames": adv, "energy": [en0, t.read(EQ, 16)],
                         "pseudo_hits": t.read(PSEUDO_HITS, 8) - ps0, "charge": charge, "poses": sorted(poses),
                         "lost_screwing": in_screw})
            t.shot(os.path.join(out, "%s-%d.png" % (tag, k)))
            if adv * 3 < 76:
                break
        return done

    ctx = {"p": p, "t": t, "P": P, "res": res, "want": want, "tries": tries, "running": running,
           "aria": lambda a: L.to_combined("aria", a)}
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(30)
        ST.walk_to_statue(p)
        d = S.open_dialogue(p)
        want(d["ours"], "the statue's dialogue did not open for the swap: %r", d)
        S.swap(p, "Soma -> Samus", P)
        p.run(30)
        t.write(EQ + 0x0C, 8, t.read(EQ + 0x0C, 8) | SCREW_BIT)
        t.write(EQ + 0x0A, 8, t.read(EQ + 0x0A, 8) | CHARGE_BIT)     # her Charge Beam (the pseudo screw)
        t.write(EQ + 2, 16, 900)
        t.write(EQ, 16, 900)
        x, y, settle = spot
        cy = max(0, y - 100)
        ptr = aria_room_request(t, room[0], room[1], x, y - cy)
        t.write(CAM, 32, cy << 16)
        _, r = p.until(lambda r: r["a_room"] == ptr, 600)
        want(r is not None, "the room request into %02d-%02d did not arrive", *room)
        p.aria_ctl(1200)
        p.run(settle)
        res["arrived"] = list(W.a_room(t))
        t.shot(os.path.join(out, "0-room.png"))
        plan(ctx)
        res["after"] = running(120, "after the last try")
        res["contact_hits"] = t.read(CONTACT_HITS, 32)
        res["iwram_intact"] = t.mem(iw0, iw1 - iw0) == t.mem(load, iw1 - iw0)
        want(res["iwram_intact"], "her IWRAM code (0x%08X-0x%08X) is not the image's copy", iw0, iw1)
        t.shot(os.path.join(out, "9-end.png"))
    finally:
        r = s.close()
        res["session"] = {k: r[k] for k in ("frames", "violations", "ownership")}
    res["problems"] = P
    return not P, res


def arc():
    def plan(c):
        t, res, want = c["t"], c["res"], c["want"]
        found = [e for e in entities(t) if e["id"] == ARC_DEMON and e["hp"] > 0]
        want(found, "no Arc Demon in 04-00")
        res["tries"] = c["tries"](lambda es: next((e for e in es if e["id"] == ARC_DEMON and e["hp"] > 0), None), 8,
                                  hp=1)
        res["arc_left"] = [e["hp"] for e in entities(t) if e["id"] == ARC_DEMON and e["hp"] > 0]
        want(not res["arc_left"] and res["tries"], "the Arc Demon was not killed by her Screw Attack: %r",
             res["tries"])
    return screw_session("samus-screw-arc", (4, 0), (170, 120, 40), plan)


def disc():
    def plan(c):
        t, res, want, aria = c["t"], c["res"], c["want"], c["aria"]
        upd = aria(OBJECT19) | 1
        h0 = t.read(CONTACT_HITS, 32)
        res["disc"] = c["tries"](lambda es: next((e for e in es if e["upd"] == upd), None), 6, tag="disc")
        res["disc_hits"] = t.read(CONTACT_HITS, 32) - h0
        want(len(res["disc"]) == 6 and res["disc_hits"] > 0, "her Screw Attack never met the disc: %r", res["disc"])

        def manticore(es):
            m = [e for e in es if e["id"] == MANTICORE and e["hp"] > 0]
            return max(m, key=lambda e: e["hp"]) if m else None
        m0 = manticore(entities(t))
        want(m0 is not None, "no Manticore in 01-06")
        res["manticore"] = c["tries"](manticore, 6, tag="manticore")
        m1 = manticore(entities(t))
        res["manticore_hp"] = [m0 and m0["hp"], m1 and m1["hp"]]
        want(m0 is not None and (m1 is None or m1["hp"] < m0["hp"]),
             "the Manticore (exempt) took nothing from her Screw Attack: %r", res["manticore_hp"])
    return screw_session("samus-screw-disc", (1, 6), (200, 830, 120), plan)


def bosses():
    def plan(c):
        t, res, want, aria = c["t"], c["res"], c["want"], c["aria"]
        sc, dt = aria(SCYTHE) | 1, aria(DEATH) | 1

        def hp(u):
            return [e["hp"] for e in entities(t) if e["upd"] == u]
        res["before"] = {"scythe": hp(sc), "death": hp(dt)}
        want(res["before"]["scythe"] and res["before"]["death"], "Death or his scythe is not in 06-07: %r",
             res["before"])
        scythe = lambda es: next((e for e in es if e["upd"] == sc), None)  # noqa: E731
        only = os.environ.get("AOF_SCREW_ONLY")          # breakage evidence: one phase alone (m15 3.1)
        if only in (None, "screw"):
            res["tries"] = c["tries"](scythe, 6, tag="scythe")
            res["after_hp"] = {"scythe": hp(sc), "death": hp(dt)}
            want(len(res["tries"]) == 6 and sum(x["screw"] for x in res["tries"]) >= 3,
                 "too few Screw Attacks at the scythe: %r", res["tries"])
            want(res["after_hp"] == res["before"], "Death or his scythe took her Screw Attack: %r -> %r",
                 res["before"], res["after_hp"])
            # the lead's answer 8 (2026-11-22): his touch hurts her while she screws
            res["screw_energy_lost"] = sum(x["lost_screwing"] for x in res["tries"])
            want(res["screw_energy_lost"] > 0, "his touch never hurt her while she screwed at him: %r",
                 [(x["energy"], x["lost_screwing"]) for x in res["tries"]])
        if only in (None, "pseudo"):
            # the pseudo screw (a spin with her beam charged, her Screw Attack taken off for it): nothing either
            t.write(EQ + 0x0C, 8, t.read(EQ + 0x0C, 8) & ~SCREW_BIT)
            b0 = {"scythe": hp(sc), "death": hp(dt)}
            res["pseudo"] = c["tries"](scythe, 4, tag="pseudo", kind="pseudo")
            res["after_pseudo"] = {"scythe": hp(sc), "death": hp(dt)}
            t.write(EQ + 0x0C, 8, t.read(EQ + 0x0C, 8) | SCREW_BIT)
            want(res["pseudo"] and sum(x["charge"] >= 64 and bool({0x0A, 0x0B} & set(x["poses"]))
                                       for x in res["pseudo"]) >= 2,
                 "no charged spin at the scythe: %r", res["pseudo"])
            want(res["after_pseudo"] == b0, "Death or his scythe took her pseudo screw: %r -> %r (its hits: %r)",
                 b0, res["after_pseudo"], [x["pseudo_hits"] for x in res["pseudo"]])
        if only in (None, "boost"):
            # a Speed Booster run at it (Fusion's flag set each frame of the run): nothing either
            b0 = {"scythe": hp(sc), "death": hp(dt)}
            res["boost"] = c["tries"](scythe, 4, tag="boost", kind="boost")
            res["after_boost"] = {"scythe": hp(sc), "death": hp(dt)}
            want(res["after_boost"] == b0, "Death or his scythe took her Speed Booster: %r -> %r", b0,
                 res["after_boost"])
    return screw_session("samus-screw-bosses", (6, 7), (200, 128, 200), plan)


CHECKS = {"samus-screw-arc": arc, "samus-screw-disc": disc, "samus-screw-bosses": bosses}
