"""Fusion's horizontal sector boundaries (docs/design/m2-boundaries-fusion.md): the 7 sector tubes and the 3 one-block
passages, 20 ends, every one an arrival and an exit in crossings/fusion.json (tools/fusion_bounds.py).

fusion-bounds   One image (--units fusion) built with a TEST links file that chains the ends: the exit of end k goes
                to the arrival of end k+1. The session powers on into the first end (cold-boot arrival), then for
                every end: Samus must stand in the end's room at its door's arrival position, facing into the room,
                all black before the fade-in, and respond to the key that walks into the room
                (fusion_crossing.observe_arrival); then she walks back into the same door and the exit hook must start
                a hand-over whose kernel token names the next end's arrival (walk_to_exit), which the kernel hands to
                Fusion again. If an end fails, the session is closed and a new one cold-boots into the next end, so one
                failure does not hide the rest. Finally, with the game's own links (none of these ends is linked
                today) one end used as an exit must run Fusion's vanilla area connection to its partner room with no
                token: an unlisted door keeps working.
fusion-bounds-mars   The same on --fusion-base mars (SKIP when MARS's base patch is absent).
Every run is the headless runner (mGBA 0.10.5, HLE BIOS). Results: <out>/fusion-bounds/summary.json.
"""
import os

from . import _common as C
from . import fusion_crossing as F

import fusion_bounds  # noqa: E402  (tools/ is on sys.path through _common)
import verify_roms  # noqa: E402


def _ids(arr):
    return {(a["area"], a["room"], a["door"]): local for local, a in arr.items()}


SPOSE_MORPH_BALL = 13      # mf include/constants/samus.h; a one-block passage is entered as a morph ball


def _expect(e, expect):
    x = dict(expect or {})
    if e["kind"] == "passage":
        x["pose"] = SPOSE_MORPH_BALL
    return x


def _rom(base):
    if base in (None, "vanilla"):
        return verify_roms.verified_rom("fusion")
    import fusion_base
    return fusion_base.rom(base)


def run_bounds(check="fusion-bounds", base=None, expect=None, names=None):
    out = C.out_dir(check)
    rom = _rom(base)
    ends = [e for e in fusion_bounds.ends(rom) if names is None or e["name"] in names]
    arr, ex, _ = F.fusion_crossings()
    ids = _ids(arr)
    missing = [e["name"] for e in ends if (e["area"], e["room"], e["door"]) not in ids]
    if missing:
        return False, {"problems": ["crossings/fusion.json lacks arrivals for %s (tools/fusion_bounds.py append)"
                                    % missing]}
    links = os.path.join(out, "chain-links.json")
    fusion_bounds.chain_links(rom, links, names=[e["name"] for e in ends])
    res, problems = {"base": base or "vanilla", "ends": {}}, []
    sfx = C.base_suffix(base)
    k = 0
    sessions = 0
    while k < len(ends):
        first = ends[k]
        local = ids[(first["area"], first["room"], first["door"])]
        img, _ = C.build_variant("bounds-%d%s" % (local, sfx), units="fusion", cold_boot_arrival="fusion:%d" % local,
                                 links=links, **C.base_opts(base))
        sessions += 1
        r = C.Runner(img, aos=False)
        ho = None
        try:
            while k < len(ends):
                e = ends[k]
                a = arr[ids[(e["area"], e["room"], e["door"])]]
                nxt = ends[(k + 1) % len(ends)]
                want = ids[(nxt["area"], nxt["room"], nxt["door"])]
                one = {"id": "0x%04X" % ids[(e["area"], e["room"], e["door"])], "kind": e["kind"]}
                cold = ho is None
                one["arrival"], p = F.observe_arrival(r, out, e["name"], 0 if cold else ho - 1, a, e["walk_in"],
                                                      cold_boot=cold, base=base, expect=_expect(e, expect))
                pl = one["arrival"].get("placed") or {}
                one["placed_pose"] = pl.get("pose")
                back = "LEFT" if e["walk_in"] == "RIGHT" else "RIGHT"
                ho = None
                if not p:
                    one["exit"], p2, ho = F.walk_to_exit(r, out, e["name"], back, want)
                    p += p2
                one["problems"] = p
                res["ends"][e["name"]] = one
                problems += ["%s: %s" % (e["name"], x) for x in p]
                if r.fail:
                    problems.append("%s: runner watchdog: %s" % (e["name"], r.fail))
                k += 1
                if p or r.fail or ho is None:
                    break
        finally:
            r.close()
    res["sessions"] = sessions
    # An unlisted end keeps its vanilla destination: the game's own links do not link it.
    if names is None and ends:
        e = ends[min(10, len(ends) - 1)]
        local = ids[(e["area"], e["room"], e["door"])]
        img, _ = C.build_variant("bounds-unlinked-%d%s" % (local, sfx), units="fusion",
                                 cold_boot_arrival="fusion:%d" % local, **C.base_opts(base))
        r = C.Runner(img, aos=False)
        try:
            a = arr[local]
            un = {"end": e["name"]}
            un["arrival"], p = F.observe_arrival(r, out, "unlinked", 0, a, e["walk_in"], cold_boot=True, base=base,
                                                 expect=_expect(e, expect))
            if not p:
                back = "LEFT" if e["walk_in"] == "RIGHT" else "RIGHT"
                s = F.walk_to_room(r, back, e["partner"]["area"], e["partner"]["room"], max_frames=400)
                un["after"] = {k2: s[k2] for k2 in ("area", "room", "door", "mode", "sub1", "token")}
                if s["token"] is not None:
                    p.append("an unlinked end started a hand-over (token 0x%04X)" % s["token"])
                elif (s["area"], s["room"]) != (e["partner"]["area"], e["partner"]["room"]):
                    p.append("vanilla area connection did not reach %d/%d (at %d/%d)"
                             % (e["partner"]["area"], e["partner"]["room"], s["area"], s["room"]))
            un["problems"] = p
            res["unlinked_exit"] = un
            problems += ["unlinked %s: %s" % (e["name"], x) for x in p]
        finally:
            r.close()
    res["passed_ends"] = sorted(n for n, o in res["ends"].items() if not o["problems"])
    res["problems"] = problems
    return not problems, res


def fusion_bounds_check():
    return run_bounds()


def fusion_bounds_mars():
    """The same on MARS's open-world base. A fresh MARS arrival takes MARS's own new-game state (event 0, security
    bit mask 0x01), not the records' vanilla story fields (mars_base.MARS_FRESH)."""
    s = C.base_unavailable("mars")
    if s:
        return s
    from . import mars_base as M
    return run_bounds("fusion-bounds-mars", base="mars",
                      expect={"event": M.MARS_FRESH["event"], "security": M.MARS_FRESH["security_bits"]})


CHECKS = {"fusion-bounds": fusion_bounds_check, "fusion-bounds-mars": fusion_bounds_mars}
