"""world-tour: a chain of real crossings on the bridged world (crossings/links-world.json; docs/design/m2-boundaries.md).

Image: both units, the kernel's screen, links-world.json. One tracer session (tools/sram_trace.py, mGBA 0.10.5 with
its HLE BIOS, under 60 s), blank chip. New on FILE 1 puts Samus in the Sector 1 west tube room (entry 0x0001). Rule W8
(each transition room keeps one vanilla door) means the castle end of fusion/s1-west-tube is one door of a transition
room whose other door leads into the castle. The walk, three round trips (seed 1: the end is 03-23's right door):

  c1  Samus LEFT into the west tube           -> the linked Aria arrival (the transition room, walking left); Soma
                                                 keeps walking LEFT out of the room's vanilla door into a castle room
                                                 (no hand-over; a different room is loaded and Soma is in play)
  c2  Soma RIGHT back into the transition room, then on through its linked door -> fusion/s1-west-tube
  c3-c6  the same twice more.

Every frame is judged by adventure_play.Play (no title, file select or other front-end screen of either game). At
each crossing: the kernel token names the linked arrival; from the first black frame to the first lit frame of the
arrival every frame is black (adventure_play.judge_window), within BLACK_BUDGET frames; the arrival is the right
engine (the hero: Samus in the station, Soma in the castle, today's staging rule) and the right room; the hero then
responds (Soma controllable, Samus in play and, after an elevator, stopped from the ride). Progress: on the first
visit to each side a distinctive value set is poked into the hero's state (crossing_progress.fusion_poke /
aria_poke); at every later visit to that side the same values must be read back.

Not covered: elevators (seed 1 pairs them station to station), a one-block passage (left unlinked by default), a
castle-to-castle link (seed 1 has none).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import fusion_save as FS
from .aria_crossing import image_room
from .crossing_progress import aria_poke, fusion_poke

import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402
import verify_roms  # noqa: E402

LINKS = "crossings/links-world.json"
SPOSE_USING_ELEVATOR = 23
POSE = (0x03001245, 8)
F_AREA = (0x0300002C, 8)
F_DOOR = (0x0300002E, 8)
F_X = (0x0300125A, 16)


def _records():
    root = C.projconfig.ROOT
    with open(os.path.join(root, "crossings", "fusion.json"), encoding="utf-8") as f:
        fa = {a["name"]: dict(a, id=i) for i, a in enumerate(json.load(f)["arrivals"], 1)}
    with open(os.path.join(root, "crossings", "aria.json"), encoding="utf-8") as f:
        aa = {a["name"]: dict(a, id=0x8000 | i) for i, a in enumerate(json.load(f)["arrivals"], 1)}
    with open(os.path.join(root, LINKS), encoding="utf-8") as f:
        links = {ln["exit"]: ln["arrival"] for ln in json.load(f)["links"]}
    return fa, aa, links


def _fusion_progress(t):
    return {"max_energy": t.read(FS.MAXEN, 16), "max_missiles": t.read(FS.MAXMISS, 16),
            "missiles": t.read(FS.MISSILES, 16), "max_power_bombs": t.read(FS.MAXPB, 8), "beams": t.read(FS.BEAMS, 8)}


def _aria_progress(t):
    from . import aria_save as AS
    return {"exp": t.read(AS.EXP), "gold": t.read(AS.GOLD), "item0": t.read(AS.ITEMS, 8)}


def world_tour():
    out = C.out_dir("world-tour")
    P, res = [], {"links": LINKS, "crossings": []}
    fa, aa, links = _records()
    img, info = C.build_variant("world-tour", units="all", front_end=True, links=LINKS)
    rom = verify_roms.verified_rom("fusion")
    tube = "fusion/s1-west-tube"
    back = next((x for x, a in links.items() if x.startswith("aria/") and a == tube), None)
    if back is None or not links.get(tube, "").startswith("aria/"):
        P.append("%s is not linked both ways with a castle end in %s" % (tube, LINKS))
        res["problems"] = P
        return False, res
    # (name, start engine, key, exit name, kind of arrival)
    plan = []
    for i in range(3):
        plan += [("c%d" % (2 * i + 1), "fusion", "LEFT", tube, "castle"),
                 ("c%d" % (2 * i + 2), "aria", "RIGHT", back, "walk-in")]
    trans_room = None
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=58)
    p = AP.Play(t, P)
    marks = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        res["screen_up"] = AP.wait_screen(p)
        AP.choose(p, "A")
        res["new"] = AP.launch(p, "fusion", "New", P)
        if res["new"].get("entry") != "0x0001":
            P.append("New entered %r, expected 0x0001" % res["new"].get("entry"))
        p.fusion_playing()
        p.run(20)
        marks["fusion"] = (fusion_poke(t, 1), _fusion_progress(t))
        p.run(2)
        for tag, eng, key, ex, kind in plan:
            target = links.get(ex)
            one = {"tag": tag, "exit": ex, "arrival": target, "key": key}
            res["crossings"].append(one)
            if target is None:
                P.append("%s: %s is not linked in %s" % (tag, ex, LINKS))
                break
            dst = target.split("/")[0]
            rec = (fa if dst == "fusion" else aa)[target.split("/", 1)[1]]
            rows = []
            if eng == "aria" and trans_room is not None:
                # back from the castle room into the transition room by its vanilla door (an ordinary door fade, not
                # part of the crossing window)
                p.keys(key)
                _, r = p.until(lambda r: r["a_room"] == trans_room and r["lit"] and r["a_gs"] == 4
                               and r["token"] is None, 400)
                one["back_in_transition_room"] = r is not None
                if r is None:
                    P.append("%s: Soma did not walk back into the transition room" % tag)
                    p.keys("none")
                    break
            if key in ("UP", "DOWN"):
                # an elevator ride out: as fusion_elevator does it, turn from the after-ride pose (tap RIGHT, a few
                # pixels along the platform and back), then press the ride key and let go
                x0 = t.read(*F_X)
                p.press("RIGHT", 2, 20)
                p.press("RIGHT", 8, 20)
                p.keys("LEFT")
                p.until(lambda r: t.read(*F_X) <= x0, 90)
                p.keys("none")
                p.run(30)
                rows = p.press(key, 4, 0)
            else:
                p.keys(key)
            more, r = p.until(lambda r: r["token"] is not None, 900)
            rows += more
            if r is None:
                P.append("%s: holding %s never reached a hand-over (engine %s)" % (tag, key, p.log[-1]["engine"]))
                p.keys("none")
                break
            more, _ = p.until(lambda r: r["lit"] and r["engine"] == dst and (
                r["f_mode"] == 1 if dst == "fusion" else r["a_gs"] == 4), 400)
            rows += more
            p.keys("none")
            what = "%s %s -> %s" % (tag, ex, target)
            one["window"] = AP.judge_window(rows, eng, dst, what, P)
            if one["window"].get("entry") != "0x%04X" % rec["id"]:
                P.append("%s: token %r, expected 0x%04X" % (what, one["window"].get("entry"), rec["id"]))
            # the room, the hero, control
            if dst == "aria":
                one["control_frame"] = p.aria_ctl()
                room = t.read(C.A_ROOM)
                one["room"] = "0x%08X" % room
                if room != image_room(int(rec["room"], 16)):
                    P.append("%s: Aria room %s, expected %s" % (what, one["room"], rec["room"]))
                if one["control_frame"] is None:
                    P.append("%s: Soma never controllable" % what)
                one["hero"] = "Soma" if p.log[-1]["engine"] == "aria" else p.log[-1]["engine"]
                trans_room = room
            else:
                if kind == "ride-in":
                    ridden, _ = p.until(lambda r: t.read(*POSE) == SPOSE_USING_ELEVATOR, 120)
                    one["riding_seen"] = _ is not None
                    if _ is None:
                        P.append("%s: Samus did not ride in" % what)
                    p.until(lambda r: r["f_sub"] == 2 and t.read(*POSE) != SPOSE_USING_ELEVATOR, 600)
                else:
                    p.fusion_playing()
                p.run(10)
                one["room"] = [t.read(*F_AREA), t.read(FS.ROOM, 8), t.read(*F_DOOR)]
                if one["room"] != [rec["area"], rec["room"], rec["door"]]:
                    P.append("%s: Fusion area/room/door %r, expected %r" % (what, one["room"],
                                                                         [rec["area"], rec["room"], rec["door"]]))
                one["hero"] = "Samus" if p.log[-1]["engine"] == "fusion" else p.log[-1]["engine"]
            if one["hero"] != ("Samus" if dst == "fusion" else "Soma"):
                P.append("%s: the hero is %r" % (what, one["hero"]))
            # progress carries: poke on the first visit, find it again on every later one
            if dst not in marks:
                marks[dst] = (aria_poke(t, 2) if dst == "aria" else fusion_poke(t, 2),
                              _aria_progress(t) if dst == "aria" else _fusion_progress(t))
                one["progress_set"] = marks[dst][1]
            else:
                now = _aria_progress(t) if dst == "aria" else _fusion_progress(t)
                one["progress_found"] = now
                if now != marks[dst][1]:
                    P.append("%s: progress lost: %r, set %r" % (what, now, marks[dst][1]))
            t.shot(os.path.join(out, "%s-%s.png" % (tag, target.replace("/", "_"))))
            p.run(5)
            if dst == "aria":
                # W8: the transition room's other door is vanilla; keep walking and enter a real castle room
                p.keys(key)
                walk, r = p.until(lambda r: r["a_room"] not in (0, trans_room) and r["lit"] and r["a_gs"] == 4, 400)
                p.keys("none")
                one["castle_room"] = None if r is None else "0x%08X" % r["a_room"]
                if r is None:
                    P.append("%s: Soma never walked from the transition room into a castle room" % what)
                    break
                if any(x["engine"] != "aria" for x in walk):
                    P.append("%s: a hand-over happened on the way into the castle room" % what)
                if p.aria_ctl() is None:
                    P.append("%s: Soma not controllable in the castle room" % what)
                t.shot(os.path.join(out, "%s-castle-room.png" % tag))
                p.run(5)
    finally:
        res["violations"] = p.violations[:10]
        res["frames"] = p.frame()
        t.close()
    if p.violations:
        P.append("%d frames broke the front-end rules, first %r" % (len(p.violations), p.violations[:3]))
    done = [c for c in res["crossings"] if c.get("window", {}).get("entry")]
    res["crossings_done"] = len(done)
    res["castle_rooms_entered"] = sum(1 for c in res["crossings"] if c.get("castle_room"))
    if res["castle_rooms_entered"] < 3:
        P.append("only %d of 3 walks into a castle room" % res["castle_rooms_entered"])
    if len(done) < 6:
        P.append("only %d of 6 crossings handed over" % len(done))
    res["problems"] = P
    return not P, res


CHECKS = {"world-tour": world_tour}
