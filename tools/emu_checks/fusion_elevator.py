"""Fusion's elevators as crossing ends (docs/design/m2-boundaries-elevators.md).

fusion-elevator   One tour over the 12 ends of the six Main Deck - Sector elevators: an image whose links (a file written
                  into the check's output folder) send each end's exit to the next end's arrival through a kernel
                  hand-over: md-s1 (Main Deck) -> s1 -> md-s2 (Main Deck) -> s2 -> ... -> s6 -> md-s1. So each end is
                  ridden out of once and arrived at once, each elevator in both directions, and the Main Deck - Sector 1
                  elevator in its vanilla pairing. Power on into md-s1 (a fresh arrival; every later arrival resumes
                  from the live copy). Each leg must:
                    * keep every frame black from the hand-over (or power-on, below row SYNC_LINE for frames 1-3, as in
                      fusion_crossing.py) until the room starts to fade in;
                    * bring Samus in riding (SPOSE_USING_ELEVATOR) and stop her on the platform, ending in Fusion's own
                      after-ride pose (facing the screen), in play;
                    * leave her controllable: a tap of RIGHT turns her; on a Main Deck platform (flush with the floor)
                      holding RIGHT walks her off it and LEFT back onto it; on a sector platform (raised) she walks a
                      few pixels along it and back;
                    * ride again: DOWN (a top-of-shaft platform) or UP starts the ride, the exit hook takes the
                      elevator door, the last Fusion frame and the hand-over frame are black, and the kernel token
                      names the partner end's arrival.
                  The Restricted Lab elevator (an exclusion, architecture 7.2) is not toured here; its spike is
                  tools/spikes/fusion-elevators/lab.py.
fusion-elevator-mars  The same tour on MARS's open-world base (skipped when MARS's base patch is absent).
Everything runs in the headless runner (mGBA 0.10.5, HLE BIOS); nothing here says anything about hardware.
"""
import json
import os

from . import _common as C
from .handover import png_pixels

RAM = {"mode": (0x03000BDE, 16), "sub1": (0x03000BE0, 16), "area": (0x0300002C, 8), "room": (0x0300002D, 8),
       "door": (0x0300002E, 8), "x": (0x0300125A, 16), "y": (0x0300125C, 16), "pose": (0x03001245, 8),
       "xing": (0x020334F0, 32)}
IN_GAME, SUB_FADE_IN, SUB_PLAYING = 1, 1, 2
SPOSE_STANDING, SPOSE_USING_ELEVATOR, SPOSE_FACING_FOREGROUND = 0, 23, 57
SYNC_LINE = int(C.layout.load().raw["handover"]["sync_line"])
SECTORS = ["s1", "s2", "s3", "s4", "s5", "s6"]
BLOCK = 64


def _ends():
    with open(os.path.join(C.projconfig.ROOT, "crossings", "fusion.json"), encoding="utf-8") as f:
        d = json.load(f)
    arr = {a["name"]: dict(a, id=i + 1) for i, a in enumerate(d["arrivals"])}
    exits = {e["name"] for e in d["exits"]}
    return arr, exits


def _pair_names(key):
    return "md-%s-elev-md" % key, "md-%s-elev-%s" % (key, "s1" if key == "lab" else key)


def _sample(r):
    s = {k: r.read(a, b) for k, (a, b) in RAM.items()}
    s["frame"] = r.frame()
    _, aid, ok = C.read_token(r)
    s["token"] = aid if ok else None
    return s


def _black(path, from_row=0):
    w, _, px = png_pixels(path)
    return not any(px[from_row * w * 3:])


def _arrive(r, out, tag, a, cold_boot):
    """Step from kernel entry until Samus has ridden in and stopped. Returns (facts, problems)."""
    res, problems = {}, []
    start = r.frame()
    first = {}
    nonblack = []
    shot_dir = os.path.join(out, tag)
    os.makedirs(shot_dir, exist_ok=True)
    riding_seen = False
    for _ in range(600):
        r.run(1)
        s = _sample(r)
        fr = s["frame"] - start
        in_room = s["token"] is None and s["mode"] == IN_GAME and s["area"] == a["area"] and s["room"] == a["room"]
        if in_room and s["sub1"] == SUB_FADE_IN and "fade_in" not in first:
            first["fade_in"] = fr
            res["placed"] = {k: s[k] for k in ("door", "x", "y", "pose")}
        if "fade_in" not in first:
            p = os.path.join(shot_dir, "f%03d.png" % fr)
            r.shot(p)
            if _black(p, SYNC_LINE + 1 if cold_boot and fr <= 3 else 0):
                os.remove(p)
            else:
                nonblack.append(fr)
        if in_room and s["pose"] == SPOSE_USING_ELEVATOR:
            riding_seen = True
        if in_room and s["sub1"] == SUB_PLAYING and "playing" not in first:
            first["playing"] = fr
        if in_room and riding_seen and s["sub1"] == SUB_PLAYING and s["pose"] != SPOSE_USING_ELEVATOR:
            first["stopped"] = fr
            res["stopped"] = {k: s[k] for k in ("x", "y", "pose")}
            break
    r.shot(os.path.join(out, "%s-stopped.png" % tag))
    res["frames_after_kernel_entry"] = first
    if nonblack:
        problems.append("%s: non-black frames before the fade-in: %s" % (tag, nonblack[:8]))
    if "fade_in" not in first:
        problems.append("%s: never reached the arrival room's fade-in" % tag)
    elif res["placed"]["pose"] != SPOSE_USING_ELEVATOR:
        problems.append("%s: Samus is not riding when the room fades in (pose %d)" % (tag, res["placed"]["pose"]))
    if "stopped" not in first:
        problems.append("%s: the ride never stopped within 600 frames" % tag)
    elif res["stopped"]["pose"] != SPOSE_FACING_FOREGROUND:
        problems.append("%s: after the ride Samus is in pose %d, expected %d (facing the screen)"
                        % (tag, res["stopped"]["pose"], SPOSE_FACING_FOREGROUND))
    return res, problems


def _walk_and_return(r, tag, frames):
    """Turn, walk right for `frames` frames, come back onto the platform. Returns (facts, problems).
    The Main Deck platforms are flush with the floor, so Samus walks off them and back (frames = 30). The sector
    platforms stand above the floor on both sides (Samus walking off one drops a few blocks, measured), so there she
    only walks a few pixels along the platform and back (frames = 8)."""
    res, problems = {}, []
    s0 = _sample(r)
    r.keys("RIGHT")
    r.run(2)
    r.keys("0x0")
    r.run(20)
    s1 = _sample(r)
    res["after_tap"] = s1["pose"]
    if s1["pose"] == SPOSE_FACING_FOREGROUND:
        problems.append("%s: a tap of RIGHT did not turn Samus" % tag)
    r.keys("RIGHT")
    r.run(frames)
    r.keys("0x0")
    r.run(20)
    s2 = _sample(r)
    res["walked_to_x"] = s2["x"]
    want = BLOCK if frames >= 30 else 4
    if s2["x"] < s0["x"] + want:
        problems.append("%s: holding RIGHT for %d frames did not walk Samus %d sub-pixels (x %d -> %d)"
                        % (tag, frames, want, s0["x"], s2["x"]))
    r.keys("LEFT")
    for _ in range(90):
        r.run(1)
        if r.read(*RAM["x"]) <= s0["x"]:
            break
    r.keys("0x0")
    r.run(30)
    s3 = _sample(r)
    res["back_at"] = [s3["x"], s3["y"]]
    if s3["x"] // BLOCK != s0["x"] // BLOCK or s3["y"] != s0["y"]:
        problems.append("%s: walking back did not reach the platform (at %d,%d; platform %d,%d)"
                        % (tag, s3["x"], s3["y"], s0["x"], s0["y"]))
    return res, problems


def _ride_out(r, out, tag, key, want_id):
    """Press the ride key and follow the ride to the hand-over. Returns (facts, problems)."""
    res, problems = {"key": key}, []
    r.keys(key)
    r.run(4)
    r.keys("0x0")
    started = None
    prev = None
    for _ in range(600):
        r.run(1)
        s = _sample(r)
        if started is None and s["xing"]:
            started = s["frame"]
            res["exit_started"] = {k: s[k] for k in ("area", "room", "door", "x", "y", "pose")}
        if started is not None:
            p = os.path.join(out, "%s-exit-%03d.png" % (tag, s["frame"] - started))
            r.shot(p)
            if s["token"] is not None:
                res["token"] = "0x%04X" % s["token"]
                res["frames_exit_to_handover"] = s["frame"] - started
                res["last_fusion_frame_black"] = bool(prev) and _black(prev)
                res["handover_frame_black"] = _black(p)
                break
            prev = p
    if started is None:
        problems.append("%s: the ride never reached the exit hook" % tag)
    elif "token" not in res:
        problems.append("%s: no hand-over within 600 frames of the exit" % tag)
    else:
        if res["token"] != "0x%04X" % want_id:
            problems.append("%s: hand-over to %s, expected 0x%04X" % (tag, res["token"], want_id))
        if not res["last_fusion_frame_black"]:
            problems.append("%s: the last Fusion frame before the hand-over is not black" % tag)
        if not res["handover_frame_black"]:
            problems.append("%s: the hand-over frame is not black" % tag)
    return res, problems


def _ride_key(a):
    """DOWN on a platform whose shaft continues below (the end's door is at the bottom of the room), else UP."""
    return "DOWN" if a["door_bottom"] else "UP"


def chain_order(keys):
    """The ends in the order the chain visits them: md-s1 (Main Deck), s1, md-s2 (Main Deck), s2, ..."""
    order = []
    for k in keys:
        order += list(_pair_names(k))
    return order


def write_chain_links(out, order):
    """Links for one tour: each end's exit leads to the next end's arrival, the last back to the first."""
    links = [{"exit": "fusion/" + order[i], "arrival": "fusion/" + order[(i + 1) % len(order)]}
             for i in range(len(order))]
    p = os.path.join(out, "elevator-chain-links.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"comment": "fusion-elevator check: a tour of elevator ends, each exit to the next end's arrival "
                              "through a kernel hand-over", "links": links}, f, indent=1)
    return p


def run_chain(keys, tag="chain", base=None, defines=None):
    """Power on into the first end, then ride every end of the chain once and arrive at every end once (the first
    twice: fresh at power-on, resumed from the live copy at the end of the tour)."""
    out = C.out_dir(os.path.join("fusion-elevator", tag + C.base_suffix(base)))
    arr, exits = _ends()
    order = chain_order(keys)
    missing = [n for n in order if n not in arr or n not in exits]
    if missing:
        return False, {"problems": ["crossings/fusion.json lacks the ends %s" % missing]}
    import fusion_doors
    import verify_roms
    rom = verify_roms.verified_rom("fusion")
    for n in order:
        dr = fusion_doors.doors(rom, arr[n]["area"])[arr[n]["door"]]
        arr[n]["door_bottom"] = dr["y"][0] >= 8
    links = write_chain_links(out, order)
    img, _ = C.build_variant("fusion-elevator-%s%s" % (tag, C.base_suffix(base)), units="fusion",
                             cold_boot_arrival="fusion:%d" % arr[order[0]]["id"], links=links, defines=defines,
                             **C.base_opts(base))
    res, problems = {"order": order, "legs": []}, []
    r = C.Runner(img, aos=False)
    try:
        visits = order + [order[0]]
        for i, name in enumerate(visits):
            end = arr[name]
            leg = {"arrival": name}
            res["legs"].append(leg)
            ltag = "%02d-%s" % (i, name)
            leg["arrive"], p = _arrive(r, out, ltag, end, i == 0)
            problems += p
            if p:
                break
            flush = end["area"] == 0 and not name.startswith("md-lab")
            leg["walk"], p = _walk_and_return(r, ltag, 30 if flush else 8)
            problems += p
            if p or i == len(visits) - 1:
                break
            nxt = arr[visits[i + 1]]
            leg["ride"], p = _ride_out(r, out, ltag, _ride_key(end), nxt["id"])
            problems += p
            if p:
                break
        res["fail"] = r.fail
        if r.fail:
            problems.append("runner watchdog: %s" % r.fail)
    finally:
        res["report"] = r.close().get("result")
    res["problems"] = problems
    return not problems, res


def fusion_elevator():
    return run_chain(SECTORS)


def fusion_elevator_mars():
    """The same tour on MARS's open-world base (skipped when MARS's base patch is absent)."""
    s = C.base_unavailable("mars")
    if s:
        return s
    return run_chain(SECTORS, base="mars")


CHECKS = {
    "fusion-elevator": fusion_elevator,
    "fusion-elevator-mars": fusion_elevator_mars,
}
