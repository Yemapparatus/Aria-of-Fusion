#!/usr/bin/env python3
"""samus-castle spike: the Garden's moving platforms as a player meets them (m5 section 31).

The lead, 2026-11-15: "Garden platforms still moderately intangible". samus-plats' sessions P and D hold her
over a platform by writing her position and then count the frames she rides it, and they find nothing: she is
on it for all 240 frames. A player arrives differently -- running, jumping, with the camera scrolling -- so
this records every frame of that: her feet, her pose, whether Fusion thinks she is on the ground, the unit's
own boxes, and the box each registered entity would give **now** (its own position plus its hitbox entry plus
the live camera), so a box that is stale by the camera's motion shows up as a difference between the two.

    python3 tools/spikes/samus-castle/garden.py survey            # the room, its platforms and their motion
    python3 tools/spikes/samus-castle/garden.py play [NAME=V ...]  # run and jump around them, frame by frame
    python3 tools/spikes/samus-castle/garden.py soma              # Aria's own hero on the same platform
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

ROOM = (5, 1)
OUT = os.path.join(L.OUT, "garden")
PLAT_COUNT, PLAT_LIST, PLAT_KIND = 0x020131B4, 0x02013170, 0x020131AC
PLAT_STANDING = 0x02013190
PLAT_HITBOX = 0x03001A58
PLATS, PLATS_N = 0x0203F640, 0x0203F660
PLAT_ON = 0x0203F670
ARIA_HP = 0x0201327A


def s8(v):
    return v - 0x100 if v & 0x80 else v


def live_boxes(t):
    """What each entity in Aria's list would give as a box right now, in Aria room pixels."""
    cx, cy = t.read(L.CAM_X, 16), t.read(L.CAM_Y, 16)
    out = []
    for i in range(7):
        e = t.read(PLAT_LIST + i * 4, 32)
        if not e:
            continue
        d = t.mem(e + 0x40, 0x40)                      # +0x40 .. +0x7F
        ex = int.from_bytes(d[2:4], "little", signed=True) + cx
        ey = int.from_bytes(d[6:8], "little", signed=True) + cy
        hb = t.mem(PLAT_HITBOX + 8 * d[0x33] + 4, 4)   # +0x73 is the hitbox index
        if d[0x18] & 0x40:                             # +0x58 bit 6: mirrored
            right = ex - s8(hb[0]); left = right - hb[2]
        else:
            left = ex + s8(hb[0]); right = left + hb[2]
        top = ey + s8(hb[1])
        out.append({"e": e, "slot": (e - L.P0) // 0x84, "box": [left, top, right, top + hb[3]],
                    "pos": [ex, ey], "kind": t.read(PLAT_KIND + i, 8)})
    return out


def unit_boxes(t):
    n = t.read(PLATS_N, 8)
    return [[L.sx(t.read(PLATS + i * 8 + j * 2, 16)) for j in range(4)] for i in range(min(n, 4))]


def sample(t, samus=True):
    r = {"cam": [t.read(L.CAM_X, 16), t.read(L.CAM_Y, 16)],
         "unit": unit_boxes(t), "live": [b["box"] for b in live_boxes(t)],
         "on": t.read(PLAT_ON, 32), "count": t.read(PLAT_COUNT, 8)}
    if samus:
        r.update({"x": t.read(L.SD + 0x16, 16) / 4.0 - 64, "y": t.read(L.SD + 0x18, 16) / 4.0,
                  "pose": t.read(L.SD + 1, 8), "ground": t.read(L.SD + 0x20, 8),
                  "yv": L.sx(t.read(L.SD + 0x1C, 16)), "surf": t.read(L.CTL + 0xD0, 16)})
    else:
        x, y = L.hero_xy(t)
        r.update({"x": x, "y": y, "pose": t.read(L.P0 + 0x58, 8), "ground": 0 if t.read(PLAT_STANDING, 32) else 2,
                  "yv": 0, "surf": 0xFFFF})
    return r


def put(t, x, y, samus=True):
    for _ in range(4):
        if samus:
            t.write(L.SD + 0x16, 16, int((x + 64) * 4))
            t.write(L.SD + 0x18, 16, int(y * 4))
            t.write(L.SD + 0x1C, 16, 0)
        else:
            t.write(L.P0 + 0x42, 16, int(x - t.read(L.CAM_X, 16)) & 0xFFFF)
            t.write(L.P0 + 0x46, 16, int(y - t.read(L.CAM_Y, 16)) & 0xFFFF)
            t.write(L.P0 + 0x4C, 32, 0)
        t.run(1)


def arrive(s, samus, x=120, y=120):
    if not L.wait_play(s.t, samus):
        raise SystemExit("never reached play")
    if not L.goto(s, samus, ROOM[0], ROOM[1], x, y):
        raise SystemExit("never reached %02d-%02d" % ROOM)
    s.t.write(ARIA_HP, 16, 900)
    s.t.write(0x0200042C, 32, s.t.read(0x0200042C, 32) | 1)   # cvaos: the player is held invulnerable (+0x1E = 2)
    if samus:
        L.give_kit(s.t)
        s.t.write(L.SD + 5, 8, 0xFF)                   # invincibility: these rooms have their own enemies
    s.t.run(20)


def survey(hero="samus", defines=None, room=None):
    samus = hero == "samus"
    global ROOM
    if room:
        ROOM = room
    img, _ = L.build("garden-survey-" + hero, hero, defines=defines)
    s = L.Sess(img, OUT, "survey-%02d-%02d-%s" % (ROOM[0], ROOM[1], hero))
    res = {}
    try:
        arrive(s, samus)
        res["start"] = sample(s.t, samus)
        rows = []
        for _ in range(120):
            s.t.run(1)
            rows.append(sample(s.t, samus))
        res["still"] = rows
        s.shot("survey-%02d-%02d" % ROOM)
    finally:
        s.close()
    return res


SEQ = [("none", 10)] + [("A", 20), ("none", 46)] * 7


AT = (128, 224)


def play(hero="samus", defines=None, tag=None, seq=None, at=None):
    samus = hero == "samus"
    img, _ = L.build("garden-play-" + (tag or hero), hero, defines=defines)
    s = L.Sess(img, OUT, tag or ("play-" + hero))
    res = {"hero": hero, "defines": defines}
    try:
        arrive(s, samus)
        put(s.t, (at or AT)[0], (at or AT)[1])
        s.t.run(20)
        rows = []
        for key, n in (seq or SEQ):
            s.t.keys(key)
            for _ in range(n):
                s.t.run(1)
                r = sample(s.t, samus)
                r["key"] = key
                rows.append(r)
        s.t.keys("none")
        res["frames"] = rows
        s.shot("play")
    finally:
        s.close()
    return res


def inside(box, x, y):
    return box and box[0] <= x <= box[2] and box[1] <= y <= box[3]


def show(res):
    rows = res.get("frames") or res.get("still") or []
    for i, r in enumerate(rows):
        u = r["unit"][0] if r["unit"] else None
        lv = r["live"][0] if r["live"] else None
        drop = ""
        if i and rows[i - 1]["y"] < r["y"] - 2:
            drop = "  <-- fell %.2f" % (r["y"] - rows[i - 1]["y"])
        if u and lv and (u[0] != lv[0] or u[1] != lv[1]):
            drop += "  box stale by (%+d,%+d)" % (lv[0] - u[0], lv[1] - u[1])
        if u and inside(u, r["x"], r["y"] + 0.25) and r["ground"] != 0:
            drop += "  INSIDE A BOX, OFF THE GROUND"
        print("%3d %-8s x %7.2f y %7.2f pose %02X gnd %s yv %6d cam %s unit %s live %s on %08X%s"
              % (i, r.get("key", ""), r["x"], r["y"], r["pose"], r["ground"], r["yv"], r["cam"],
                 u, lv, r["on"], drop))


def rooms(sector, lo, hi, hero="samus"):
    """How many standable objects register in each room of a sector, and how many boxes the unit keeps."""
    samus = hero == "samus"
    img, _ = L.build("garden-rooms-" + hero, hero)
    s = L.Sess(img, OUT, "rooms-%d" % sector)
    res = {}
    try:
        if not L.wait_play(s.t, samus):
            raise SystemExit("never reached play")
        for rm in range(lo, hi):
            try:
                ok = L.goto(s, samus, sector, rm, 120, 120)
            except Exception as e:
                res["%02d-%02d" % (sector, rm)] = {"error": repr(e)}
                continue
            s.t.write(ARIA_HP, 16, 900)
            if samus:
                s.t.write(L.SD + 5, 8, 0xFF)
            counts, boxes = [], []
            for _ in range(12):
                s.t.run(1)
                counts.append(s.t.read(PLAT_COUNT, 8))
                boxes.append(unit_boxes(s.t))
            shape = s.t.read(0x0201316C, 32)
            res["%02d-%02d" % (sector, rm)] = {"reached": ok, "count": max(counts),
                                               "kept": max(len(b) for b in boxes), "boxes": boxes[-1],
                                               "shape": shape,
                                               "cam": [s.t.read(L.CAM_X, 16), s.t.read(L.CAM_Y, 16)]}
            print("%02d-%02d reached %s  registered %d  kept %d  shape %08X  %s"
                  % (sector, rm, ok, max(counts), max(len(b) for b in boxes), shape, boxes[-1]))
    finally:
        s.close()
    return res


def stand(room, offsets=(-22, -20, -18, -17, 17, 18, 20, 22), frames=150, hero="samus", defines=None, key="none"):
    """Put her on a platform at an x offset from its middle and leave her there: does it keep her?
    Fusion lets her stand with her centre up to 7.5 px past a floor's edge, because it asks at her foot edges;
    the unit's own carry (stair_snap) asks under her centre only."""
    samus = hero == "samus"
    global ROOM
    ROOM = room
    img, _ = L.build("garden-stand-" + (hero if not defines else hero + "-mut"), hero, defines=defines)
    s = L.Sess(img, OUT, "stand-%02d-%02d" % room, timeout=90)
    res = {"defines": defines, "key": key}
    try:
        arrive(s, samus)
        for off in offsets:
            b = unit_boxes(s.t)
            if not b:
                res[off] = {"error": "no box"}
                continue
            left, top, right = b[0][0], b[0][1], b[0][2]
            mid = (left + right) // 2
            put(s.t, mid + off, top - 2)
            s.t.run(6)
            rows, air = [], 0
            s.t.keys(key)
            for _ in range(frames):
                s.t.run(1)
                bb = unit_boxes(s.t)
                live = bb[0] if bb else None
                y = s.t.read(L.SD + 0x18, 16) / 4.0
                g = s.t.read(L.SD + 0x20, 8)
                rows.append((round(s.t.read(L.SD + 0x16, 16) / 4.0 - 64, 2), round(y, 2),
                             live and live[1], g, s.t.read(L.SD + 1, 8), live and live[0]))
                if live and abs(y + 0.25 - live[1]) <= 4 and g != 0:
                    air += 1
            s.t.keys("none")
            last = rows[-1]
            res[off] = {"put at": [mid + off, top - 2], "box": [left, top, right],
                        "its left moved": [min(r[5] for r in rows if r[5] is not None),
                                           max(r[5] for r in rows if r[5] is not None)] if any(
                                               r[5] is not None for r in rows) else None,
                        "airborne over it": air, "ended": last,
                        "still on it": last[2] is not None and abs(last[1] + 0.25 - last[2]) <= 4 and last[3] == 0,
                        "every 10": rows[::10]}
            print("  off %+3d  airborne %3d  still on it %-5s  ended x %.2f y %.2f (its top %s) pose %02X gnd %d"
                  "  its left %s"
                  % (off, air, res[off]["still on it"], last[0], last[1], last[2], last[4], last[3],
                     res[off]["its left moved"]))
    finally:
        s.close()
    return res


def inside_it(room, depths=(0, 2, 4, 6, 8, 10), frames=60, hero="samus", defines=None):  # noqa: C901
    """Her apex inside a platform: a jump up through one ends there by chance, and Fusion lands her on a one-way
    surface only by **crossing** its top (mf SamusCheckLandingCollision: gPreviousYPosition < nextY). From inside
    there is no crossing to find, so she falls out of the bottom -- where Aria catches its own hero whose feet are
    in the object's own window (top - 1 .. top + 7)."""
    samus = hero == "samus"
    global ROOM
    ROOM = room
    img, _ = L.build("garden-inside-" + hero + ("-mut" if defines else ""), hero, defines=defines)
    s = L.Sess(img, OUT, "inside-%02d-%02d" % room, timeout=90)
    res = {"defines": defines}
    try:
        arrive(s, samus)
        for d in depths:
            b = unit_boxes(s.t) if samus else [x["box"] for x in live_boxes(s.t)]
            if not b:
                res[d] = {"error": "no box"}
                continue
            left, top, right = b[0][0], b[0][1], b[0][2]
            mid = (left + right) // 2
            put(s.t, mid, top + d, samus)
            rows = []
            for _ in range(frames):
                s.t.run(1)
                bb = unit_boxes(s.t) if samus else [x["box"] for x in live_boxes(s.t)]
                live = bb[0] if bb else None
                if samus:
                    rows.append((round(s.t.read(L.SD + 0x16, 16) / 4.0 - 64, 2),
                                 round(s.t.read(L.SD + 0x18, 16) / 4.0, 2), live and live[1],
                                 s.t.read(L.SD + 0x20, 8), s.t.read(L.SD + 1, 8)))
                else:
                    hx, hy = L.hero_xy(s.t)
                    rows.append((hx, hy, live and live[1],
                                 0 if s.t.read(PLAT_STANDING, 32) else 2, s.t.read(L.P0 + 0x58, 8)))
            last = rows[-1]
            on = last[2] is not None and abs(last[1] + 0.25 - last[2]) <= 4 and last[3] == 0
            res[d] = {"put at": [mid, top + d], "box": [left, top, right], "ended": last, "caught": on,
                      "every 5": rows[::5]}
            print("  feet %2d px into it: caught %-5s  ended x %.2f y %.2f (its top %s) pose %02X gnd %d"
                  % (d, on, last[0], last[1], last[2], last[4], last[3]))
    finally:
        s.close()
    return res


def motion(rooms, hero="samus", frames=100):
    """How each room's standable boxes move: a box that slides sideways is one Aria carries its own hero on."""
    samus = hero == "samus"
    img, _ = L.build("garden-motion-" + hero, hero)
    s = L.Sess(img, OUT, "motion", timeout=90)
    res = {}
    try:
        if not L.wait_play(s.t, samus):
            raise SystemExit("never reached play")
        for (sec, rm) in rooms:
            ok = L.goto(s, samus, sec, rm, 120, 120)
            s.t.write(ARIA_HP, 16, 900)
            if samus:
                s.t.write(L.SD + 5, 8, 0xFF)
            s.t.run(10)
            seen = {}
            for _ in range(frames):
                s.t.run(1)
                for i, b in enumerate(unit_boxes(s.t)):
                    k = seen.setdefault(i, [b[0], b[0], b[1], b[1], b[2] - b[0], b[3] - b[1]])
                    k[0] = min(k[0], b[0]); k[1] = max(k[1], b[0])
                    k[2] = min(k[2], b[1]); k[3] = max(k[3], b[1])
            res["%02d-%02d" % (sec, rm)] = {"reached": ok, "boxes": seen}
            print("%02d-%02d %s" % (sec, rm, " | ".join(
                "box %d: left %d..%d top %d..%d size %dx%d" % (i, v[0], v[1], v[2], v[3], v[4], v[5])
                for i, v in sorted(seen.items())) or "none"))
    finally:
        s.close()
    return res


def tour(sector, lo, hi, hero="samus", x=120, y=120):
    """A picture of each room, to see what is in it."""
    samus = hero == "samus"
    img, _ = L.build("garden-tour-" + hero, hero)
    s = L.Sess(img, OUT, "tour-%d" % sector)
    try:
        if not L.wait_play(s.t, samus):
            raise SystemExit("never reached play")
        for rm in range(lo, hi):
            ok = L.goto(s, samus, sector, rm, x, y)
            s.t.write(ARIA_HP, 16, 900)
            if samus:
                s.t.write(L.SD + 5, 8, 0xFF)
            s.t.run(40)
            s.shot("%02d-%02d" % (sector, rm))
            print("%02d-%02d %s" % (sector, rm, ok))
    finally:
        s.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "survey"
    defs = {}
    for a in sys.argv[2:]:
        k, _, v = a.partition("=")
        if "=" in a:
            defs[k] = int(v, 0) if v else 1
    tag = None
    if defs:
        tag = "play-" + "-".join("%s%s" % (k, v) for k, v in defs.items())
    if mode == "stand":
        rm = (int(sys.argv[2]), int(sys.argv[3]))
        res = stand(rm, defines=defs or None, key=(sys.argv[4] if len(sys.argv) > 4 and "=" not in sys.argv[4] else "none"))
        with open(os.path.join(OUT, "stand-%02d-%02d%s.json" % (rm[0], rm[1], "-mut" if defs else "")), "w") as f:
            json.dump(res, f, indent=1, default=str)
        return
    if mode == "inside":
        rm = (int(sys.argv[2]), int(sys.argv[3]))
        who = sys.argv[4] if len(sys.argv) > 4 and "=" not in sys.argv[4] else "samus"
        res = inside_it(rm, defines=defs or None, hero=who)
        with open(os.path.join(OUT, "inside-%02d-%02d-%s%s.json" % (rm[0], rm[1], who, "-mut" if defs else "")), "w") as f:
            json.dump(res, f, indent=1, default=str)
        return
    if mode == "motion":
        rr = [(int(a.split("-")[0]), int(a.split("-")[1])) for a in sys.argv[2:]]
        res = motion(rr)
        with open(os.path.join(OUT, "motion.json"), "w") as f:
            json.dump(res, f, indent=1, default=str)
        return
    if mode == "tour":
        tour(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
        return
    if mode == "rooms":
        sector, lo, hi = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
        res = rooms(sector, lo, hi)
        with open(os.path.join(OUT, "rooms-%d-%d.json" % (sector, lo)), "w") as f:
            json.dump(res, f, indent=1, default=str)
        return
    if mode == "survey":
        rm = None
        if len(sys.argv) > 3 and "=" not in sys.argv[2]:
            rm = (int(sys.argv[2]), int(sys.argv[3]))
        res = survey("samus", defs or None, rm)
    elif mode == "soma":
        res = survey("soma")
    else:
        res = play("samus", defs or None, tag)
    name = (tag or mode) + ("-%02d-%02d" % ROOM if mode in ("survey", "play") else "")
    with open(os.path.join(OUT, "%s.json" % name), "w") as f:
        json.dump(res, f, indent=1, default=str)
    show(res)
    print("->", os.path.join(OUT, "%s.json" % name))


if __name__ == "__main__":
    main()
