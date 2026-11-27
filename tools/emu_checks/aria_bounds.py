"""Aria's area boundaries as crossing ends (docs/design/m2-boundaries-aria.md; records from tools/aria_bounds.py).

Every Aria transition room (16, one screen each, a door on each side) gives two ends, bound-SS-RR-left and -right,
each an arrival and an exit in crossings/aria.json. Both checks run in the tracer (tools/sram_trace.py), one session
each, and visit all 32 ends in that session.

aria-bounds        Arrivals, and the walk out through the ordinary opposite door. Image: the Aria unit, the
                   front-probe test hooks, no links at all (a links file with an empty list). Power-on into the first
                   end; every other end is entered by a kernel hand-over the probe makes (mailbox command 5). Per end:
                   the token names the end, every frame from the hand-over to the fade-in is entirely black, the
                   first lit frame is in game mode 4, then at the first controllable frame Soma is in the transition
                   room at the expected screen position (x 4 or 236, y 111), camera, facing and current sector/room
                   bytes, and those bytes equal what a vanilla door entry leaves (the transition room's own
                   sector/room from the ROM, independent of the record); then holding the direction he faces walks him through the opposite door, which is an
                   ordinary door: no hand-over, and he arrives in the vanilla neighbour room on that side.
aria-bounds-exits  Exits. Image: the Aria unit, a generated links file that chains every end: exit
                   bound-R-right -> arrival bound-R-right, exit bound-R-left -> arrival bound-(next R)-left. Power-on
                   into the first end, then walk: each exit must hand over with a token naming its linked arrival,
                   black from the door trigger to the fade-in, and the arrival lands as above. This also proves that
                   an unlinked earlier record of the same door (dance-hall-03-23, dance-hall-03-23-west) does not hide
                   a linked later one (crossing.c aria_exit_target).
Emulator only (mGBA 0.10.5, HLE BIOS).
"""
import json
import os
import sys

from . import _common as C
from .aria_crossing import TOKEN, image_room, sx, P, A_PRIO, A_CAM_X, A_CAM_Y

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sram_trace as T  # noqa: E402

BOX = 0x03007FE0
CMD_HANDOVER = 5
GS_IN_GAME = 4
WATCH = [(TOKEN, 32), (C.A_GS, 8), (C.A_MENU, 8), (A_PRIO, 8), (C.A_FRAME, 32), (C.A_PUPD, 32), (C.A_HP, 16)]
TIMEOUT = 58


def bound_arrivals():
    """[(record with local index and id)] of the bound-* arrivals, in file order (left before right per room)."""
    with open(os.path.join(C.projconfig.ROOT, "crossings", "aria.json"), encoding="utf-8") as f:
        doc = json.load(f)
    out = []
    for i, a in enumerate(doc["arrivals"], 1):
        if a["name"].startswith("bound-"):
            rec = {k: (int(v, 0) if isinstance(v, str) and v.startswith("0x") else v) for k, v in a.items()}
            rec["local"], rec["id"] = i, 0x8000 | i
            out.append(rec)
    return out


def neighbours():
    """{end name: vanilla header of the room through the OPPOSITE door} from the ROM (tools/aria_bounds.py)."""
    sys.path.insert(0, os.path.join(C.projconfig.ROOT, "tools"))
    import aria_bounds  # noqa: E402
    rooms = aria_bounds.aria_doors.Aria().rooms()
    return {aria_bounds.name(e): rooms[e["other"]] for e in aria_bounds.ends()}


def vanilla_cur():
    """{end name: [sector, room]} that a vanilla door entry into the end's transition room leaves in 0x0200009E/F:
    the transition room's own numbers, read from the ROM's room table (aria_doors), never from the record. VERIFIED
    2026-11-11 by per-frame timelines of vanilla door entries (build/fix-aria-room-bytes/measure1.log)."""
    sys.path.insert(0, os.path.join(C.projconfig.ROOT, "tools"))
    import aria_bounds  # noqa: E402
    return {aria_bounds.name(e): [e["room_key"][0], e["room_key"][1]] for e in aria_bounds.ends()}


def ctl_row(rows, after):
    for i in range(after, len(rows)):
        tok, gs, menu, prio, fr, pupd, hp = rows[i]["v"]
        if gs == GS_IN_GAME and menu == 1 and prio >> 2 == 0 and pupd != 0 and hp > 0:
            return i
    return None


def arrive(t, rec, rows, expect_token_from, cold_boot=False, vcur=None):
    """Judge one arrival from per-frame rows that start before its hand-over. Returns the result dict. cold_boot:
    allow the hardware's power-on white (forced blank) before Aria's main loop first runs (aria-crossing's rule)."""
    res = {"end": rec["name"], "id": "0x%04X" % rec["id"]}
    # the first frame with the complete token (its id and the right check byte); a frame that ended inside the
    # kernel's byte stores (the id without its check byte) is recorded, not taken (C.handover_row)
    ho, mid = C.handover_row([r["v"][0] for r in rows], rec["id"], expect_token_from)
    if mid:
        res["token_mid_store"] = mid
    res["handover_row"] = ho
    if ho is None:
        res["tokens_seen"] = sorted({"0x%06X" % (r["v"][0] & 0xFFFFFF) for r in rows})
        res["ok"] = False
        return res
    lit = next((i for i in range(ho, len(rows)) if rows[i]["lit"] and not rows[i]["white"]), None)
    res["not_black_before_fade_in"] = [rows[i]["frame"] for i in range(ho + 1, lit if lit is not None else len(rows))
                                       if rows[i]["lit"] and not (cold_boot and rows[i]["white"]
                                                                  and rows[i]["v"][4] <= 1)]
    res["first_lit_in_game"] = lit is not None and rows[lit]["v"][1] == GS_IN_GAME and rows[lit]["v"][4] > 0
    c = ctl_row(rows, lit if lit is not None else ho)
    res["frames_handover_to_lit"] = (lit - ho) if lit is not None else None
    res["frames_handover_to_control"] = (c - ho) if c is not None else None
    if c is None:
        res["ok"] = False
        return res
    # The rows ended at control (stop condition) or later: read the state now.
    st = {"room": "0x%08X" % t.read(C.A_ROOM), "px": [sx(t.read(P + 0x42, 16)), sx(t.read(P + 0x46, 16))],
          "camera": [t.read(A_CAM_X, 16), t.read(A_CAM_Y, 16)], "facing_left": bool(t.read(P + 0x58, 8) & 0x40),
          "cur_sector_room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)]}
    res["state"] = st
    res["asserts"] = {
        "room": st["room"] == "0x%08X" % image_room(rec["room"]),
        "position": st["px"] == [rec["x"], rec["y"]],
        "camera": st["camera"] == [rec["cam_x"], rec["cam_y"] + 48],
        "facing": st["facing_left"] == bool(rec["facing"]),
        "cur_sector_room": st["cur_sector_room"] == [rec["cur_sector"], rec["cur_room"]],
        "black_before_fade_in": not res["not_black_before_fade_in"],
        "first_lit_in_game": res["first_lit_in_game"],
    }
    if vcur is not None:
        # The bytes must be what a vanilla door entry through that door leaves (the ROM's room key), not merely the
        # record's values: a wrong record fails here.
        res["vanilla_entry_cur"] = vcur
        res["asserts"]["cur_sector_room_as_vanilla_entry"] = st["cur_sector_room"] == vcur
    res["ok"] = all(res["asserts"].values())
    return res


def run_rows(t, n, stop_ctl=False):
    rows, _ = t.frames(n, WATCH)
    return rows


def walk_out(t, rec, maxf=240):
    """Hold the facing direction until the door trigger (menu state 3). Returns the trigger frame or None."""
    t.keys("LEFT" if rec["facing"] else "RIGHT")
    met, fr = t.until(maxf, C.A_MENU, 8, "==", 3)
    return fr if met else None


def write_links(path, links):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"comment": "generated by tools/emu_checks/aria_bounds.py", "links": links}, f, indent=1)


def bounds():
    out = C.out_dir("aria-bounds")
    recs = bound_arrivals()
    nb = neighbours()
    vc = vanilla_cur()
    links = os.path.join(out, "links-none.json")
    write_links(links, [])
    img, _ = C.build_variant("aria-bounds", units="aria", test_hooks="front-probe",
                             cold_boot_arrival="aria:%s" % recs[0]["name"], links=links)
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=TIMEOUT)
    ends = []
    try:
        for k, rec in enumerate(recs):
            if k:
                t.write(BOX + 1, 8, rec["id"] & 0xFF)
                t.write(BOX + 2, 8, rec["id"] >> 8)
                t.write(BOX + 15, 8, 0)
                t.write(BOX, 8, CMD_HANDOVER)
            rows = run_rows(t, 90 if k else 120)
            res = arrive(t, rec, rows, 0, cold_boot=not k, vcur=vc[rec["name"]])
            if res.get("frames_handover_to_control") is not None:
                t.shot(os.path.join(out, "%02d-%s.png" % (k, rec["name"])))
                t.run(5)
                trig = walk_out(t, rec)
                res["walk_door_trigger"] = trig is not None
                if trig is not None:
                    met, _ = t.until(60, C.A_MENU, 8, "==", 1)
                    t.keys("none")
                    t.run(2)
                    room = t.read(C.A_ROOM)
                    res["walked_into"] = "0x%08X" % room
                    res["walk_token"] = "0x%06X" % (t.read(TOKEN) & 0xFFFFFF)
                    res["asserts"]["walk_out_ordinary"] = bool(met and room == image_room(nb[rec["name"]])
                                                               and res["walk_token"] == "0x000000")
                else:
                    res["asserts"]["walk_out_ordinary"] = False
                t.keys("none")
                res["ok"] = all(res["asserts"].values())
            ends.append(res)
    finally:
        t.close()
    failed = [e["end"] for e in ends if not e["ok"]]
    return len(ends) == 32 and not failed, {"ends": ends, "failed": failed, "count": len(ends)}


def exits():
    out = C.out_dir("aria-bounds-exits")
    recs = bound_arrivals()
    by = {r["name"]: r for r in recs}
    vc = vanilla_cur()
    rooms = []
    for r in recs:
        base = r["name"].rsplit("-", 1)[0]
        if base not in rooms:
            rooms.append(base)
    # The walk order: arrive R-left, walk right (exit R-right) -> arrive R-right, walk left (exit R-left) -> next.
    order = []
    for i, base in enumerate(rooms):
        order.append((base + "-left", base + "-right", base + "-right"))
        order.append((base + "-right", base + "-left", rooms[(i + 1) % len(rooms)] + "-left"))
    links = os.path.join(out, "links-chain.json")
    write_links(links, [{"exit": "aria/" + x, "arrival": "aria/" + a} for _, x, a in order])
    img, _ = C.build_variant("aria-bounds-exits", units="aria", cold_boot_arrival="aria:%s" % order[0][0],
                             links=links)
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=TIMEOUT)
    hops = []
    try:
        rows = run_rows(t, 120)
        first = arrive(t, by[order[0][0]], rows, 0, cold_boot=True, vcur=vc[order[0][0]])
        first["via"] = "cold boot"
        hops.append(first)
        for k, (cur, ex, target) in enumerate(order):
            if not hops[-1].get("frames_handover_to_control") and not hops[-1].get("state"):
                break
            t.run(5)
            trig = walk_out(t, by[cur])
            hop = {"exit": ex}
            if trig is None:
                hop.update({"end": target, "ok": False, "door_trigger": None})
                hops.append(hop)
                break
            t.keys("none")      # released at the trigger: the door walk carries Soma through on its own
            rows = run_rows(t, 80)
            res = arrive(t, by[target], rows, 0, vcur=vc[target])
            res["exit"] = ex
            res["via"] = "exit " + ex
            res["trigger_frame"] = trig
            # black also from the door trigger to the hand-over (Aria's own fade-out)
            ho = res.get("handover_row")
            if ho is not None:
                res["not_black_trigger_to_handover"] = [r["frame"] for r in rows[:ho] if r["lit"]]
                res.setdefault("asserts", {})["black_trigger_to_handover"] = not res["not_black_trigger_to_handover"]
                res["ok"] = res["ok"] and res["asserts"]["black_trigger_to_handover"]
            if res["ok"] and k % 4 == 0:
                t.shot(os.path.join(out, "%02d-%s.png" % (k, target)))
            hops.append(res)
            if res.get("frames_handover_to_control") is None:
                break
    finally:
        t.close()
    failed = [(h.get("exit"), h.get("end")) for h in hops if not h.get("ok")]
    return len(hops) == 33 and not failed, {"hops": hops, "failed": failed, "count": len(hops)}


CHECKS = {"aria-bounds": bounds, "aria-bounds-exits": exits}
