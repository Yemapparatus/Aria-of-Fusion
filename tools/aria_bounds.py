#!/usr/bin/env python3
"""aria_bounds.py - Aria's area boundaries as crossing ends (docs/design/m2-boundaries-aria.md).

    python3 tools/aria_bounds.py list          # the 16 transition rooms, their two doors, the areas they join, and
                                               # the 32 neighbour doors back into them
    python3 tools/aria_bounds.py records       # the 64 arrival and 64 exit records, as JSON (nothing written)
    python3 tools/aria_bounds.py append        # append the records missing from crossings/aria.json (append only)
    python3 tools/aria_bounds.py update        # rewrite the field values of the bound-* records in place (same order)

Reads the user's vanilla Aria ROM. The transition-room list is the zero-terminated pointer list whose address is the
literal at 0x080017DC (VERIFIED: 16 rooms, each 1x1 screen with door 0 on the left edge and door 1 on the right edge;
build/world-interleave/aria_connectors.json and this tool agree). One END is one side of one transition room:

  arrival bound-SS-RR-left    Soma enters SS-RR at its LEFT door edge facing right, as if he had come through the
                              left neighbour's door into SS-RR (the neighbour's door record gives the camera).
  exit    bound-SS-RR-left    Soma leaves SS-RR through its LEFT door (door 0).
  ...-right                   the same for the right side (door 1).

So a link "X -> aria/bound-SS-RR-left" replaces the left neighbour: the other world sits on the left of SS-RR, and
"aria/bound-SS-RR-left -> Y" sends Soma walking left out of SS-RR into Y. Records carry vanilla addresses only.

Each side of a transition room has a second end, at the NEIGHBOUR's door (round R2, the lead's two-way castle
crossings of 2026-11-22; docs/design/m14-crossings.md 8):

  arrival nbr-SS-RR-left      the hero enters the LEFT neighbour room at its door into SS-RR, walking left (away
                              from SS-RR), as a vanilla walk out of SS-RR's left door leaves him: the neighbour's room,
                              SS-RR's door record's camera, the neighbour's own sector/room numbers, x 236, y 111.
  exit    nbr-SS-RR-left      the hero leaves the left neighbour through its door into SS-RR (the neighbour's record).
  ...-right                   the same for the right neighbour (x 4, walking right).

bound-SS-RR-side and nbr-SS-RR-side are the two ends of one vanilla boundary (partners, as a Fusion tube's two
ends): a seed links both or neither, so the hero who walks through either and turns straight back returns where he
was. Vanilla entry measured 2026-11-22 for all 32 neighbour sides (tools/spikes/x2-neighbour-ends/measure.py,
build/x2-measure/soma.json; VERIFIED): the door load puts the hero at screen x 239 (walking left) or 1 (walking
right) at the y he left with (111 in every transition room), the camera the door record names (+48 in y, as for
every entry), facing the way he walks, and the current sector/room bytes become the neighbour's own room key.

Current sector/room bytes (0x0200009E/F): a vanilla door entry into a transition room leaves the transition room's
OWN sector and room numbers there (03-23 entered from either side gives 3 and 23), not the neighbour's (VERIFIED
2026-11-11: emulator, per-frame timeline of a vanilla door entry for six ends, build/fix-aria-room-bytes/measure1.log;
the bytes change at the door fade and stay for the whole stay in the room). So they are derived from the room key.
Values the ROM cannot give (screen position) come from MEASURED, filled from emulator runs of the aria-bounds check
(tools/emu_checks/aria_bounds.py); everything else is derived.
"""
import json
import os
import sys

import aria_doors
import projconfig

TRANSITION_LIST_PTR = 0x080017DC
SECTORS = ("Castle Corridor", "Chapel", "Study", "Dance Hall", "Inner Quarters", "Floating Garden", "Clock Tower",
           "Underground Reservoir", "The Arena", "Top Floor", "Forbidden Area", "Chaotic Realm")
# Screen position and facing after a vanilla-like door entry into a 1x1 room (m1-aria-track.md section 3: x = 236
# walking left at a right edge; the left edge mirrors it). y = 111 is the standing height of the transition rooms.
X_AT = {"left": 4, "right": 236}
Y_STAND = 111
OPPOSITE = {"left": "right", "right": "left"}
# Measured per end (emulator, aria-bounds): {"SS-RR-side": {"cur_sector": s, "cur_room": r, "y": y}}. Ends missing
# here use the derived values: the transition room's own sector/room numbers (what a vanilla door entry leaves).
MEASURED = {}
AJSON = os.path.join(projconfig.ROOT, "crossings", "aria.json")
# Batch 14 (the lead, 2026-11-26: "Cemetery should count as an area and be shuffled"): the Underground Cemetery is room
# 7-13 and every room whose every way to the castle's start passes through it (the compass's own rule,
# tools/rando/patch/compass.py): 13 rooms with one door out, 7-13's into 7-10. That door and 7-10's door back are one
# boundary with two ends, like a side of a transition room: cem-07-13-<side> (the Cemetery's door) and
# cem-07-10-<side> (the Reservoir room's door into it).
CEMETERY = (7, 13)
CEMETERY_NAME = "Underground Cemetery"
CASTLE_START = (0, 0)
# What a vanilla walk through the other door leaves (spike tools/spikes/x2-neighbour-ends/cemetery_measure.py):
# {end name: (cur_sector, cur_room, y)}: control at x 4 or 236 and y 111, the room's own numbers, the door's camera + 48.
CEMETERY_MEASURED = {"cem-07-13-left": (7, 13, 111), "cem-07-10-right": (7, 10, 111)}   # VERIFIED, Soma, 2026-11-26


def transition_rooms(A):
    lst, out = A.w(TRANSITION_LIST_PTR), []
    while A.w(lst + 4 * len(out)):
        out.append(A.w(lst + 4 * len(out)))
    return out


def ends(A=None):
    """One dict per end, in the order of the ROM's transition list, left before right."""
    A = A or aria_doors.Aria()
    rooms = A.rooms()
    by_ptr = {p: k for k, p in rooms.items()}
    out = []
    for tp in transition_rooms(A):
        key = by_ptr[tp]
        doors = A.doors(tp)
        sides = {}
        for d in doors:
            if d["cell"][0] < 0:
                sides["left"] = d
            elif d["cell"][0] >= 1:
                sides["right"] = d
        if set(sides) != {"left", "right"} or len(doors) != 2:
            raise SystemExit("transition room %s: unexpected doors %r" % (aria_doors.name(key), doors))
        for side in ("left", "right"):
            d = sides[side]
            nkey = by_ptr[d["dest"]]
            # The neighbour's door back into the transition room: its record holds the camera an entry uses.
            back = [b for b in A.doors(d["dest"]) if b["dest"] == tp]
            if not back:
                raise SystemExit("%s: neighbour %s has no door back" % (aria_doors.name(key), aria_doors.name(nkey)))
            m = MEASURED.get("%s-%s" % (aria_doors.name(key), side), {})
            out.append({
                "room_key": key, "side": side, "room": tp, "door": d, "neighbour": nkey, "back": back[0],
                "back_count": len(back),
                "cur_sector": m.get("cur_sector", key[0]), "cur_room": m.get("cur_room", key[1]),
                "y": m.get("y", Y_STAND), "measured": bool(m),
                "other": by_ptr[sides["left" if side == "right" else "right"]["dest"]],
            })
    return out


def name(e):
    return "bound-%s-%s" % (aria_doors.name(e["room_key"]), e["side"])


def nbr_name(e):
    return "nbr-%s-%s" % (aria_doors.name(e["room_key"]), e["side"])


def nbr_records(es):
    """The neighbour-door ends: per end of the transition room, an arrival in the neighbour room at its door into the
    transition room (where a vanilla walk out of that side's door puts the hero) and an exit through that door."""
    arr, ext = [], []
    for e in es:
        rk, nk = aria_doors.name(e["room_key"]), aria_doors.name(e["neighbour"])
        cam = e["door"]["dest_camera"]
        walk = "left" if e["side"] == "left" else "right"
        arr.append({
            "name": nbr_name(e),
            "comment": "Neighbour-door end (tools/aria_bounds.py, round R2): %s (%s) at its door %d into transition "
                       "room %s, walking %s, as a vanilla walk out of %s's %s door leaves the hero (%s door %d's "
                       "camera; the room's own sector/room numbers). Partner of bound-%s-%s." % (
                           nk, SECTORS[e["neighbour"][0]], e["back"]["index"], rk, walk, rk, e["side"], rk,
                           e["door"]["index"], rk, e["side"]),
            "room": "0x%08X" % e["door"]["dest"], "cur_sector": e["neighbour"][0], "cur_room": e["neighbour"][1],
            "facing": 1 if e["side"] == "left" else 0, "cam_x": cam[0], "cam_y": cam[1],
            "x": X_AT["right" if e["side"] == "left" else "left"], "y": Y_STAND, "opening": 0})
        ext.append({
            "name": nbr_name(e),
            "comment": "Neighbour-door end (tools/aria_bounds.py, round R2): leaving %s (%s) through its door %d into "
                       "transition room %s (vanilla: into %s at its %s edge). Partner of bound-%s-%s." % (
                           nk, SECTORS[e["neighbour"][0]], e["back"]["index"], rk, rk, e["side"], rk, e["side"]),
            "door": "0x%08X" % e["back"]["record"]})
    return arr, ext


def cemetery_gate(A=None):
    """The Cemetery's boundary, from the ROM's door lists: {"rooms": the Cemetery's rooms, "inner"/"outer": {"room":
    (sector, room), "header", "door": the door record dict leading across, "side": the edge it is at}}. Raises
    SystemExit unless the rooms behind 7-13 have exactly one door out and the room it leads to exactly one back."""
    A = A or aria_doors.Aria()
    rooms = A.rooms()
    inv = {h: k for k, h in rooms.items()}
    doors = {k: A.doors(h) for k, h in rooms.items()}
    adj = {k: set() for k in rooms}
    for k, ds in doors.items():
        for d in ds:
            if d["dest"] in inv:
                adj[k].add(inv[d["dest"]])
                adj[inv[d["dest"]]].add(k)

    def reach(cut):
        seen, todo = {CASTLE_START}, [CASTLE_START]
        while todo:
            for o in adj[todo.pop()]:
                if o not in seen and o != cut:
                    seen.add(o)
                    todo.append(o)
        return seen
    inside = reach(None) - reach(CEMETERY)
    out = [(k, d) for k in sorted(inside) for d in doors[k] if inv.get(d["dest"]) not in inside]
    if len(out) != 1 or out[0][0] != CEMETERY:
        raise SystemExit("the Cemetery's doors out: %r (want one, from %s)" % (out, aria_doors.name(CEMETERY)))
    room, door = out[0]
    outer = inv[door["dest"]]
    back = [d for d in doors[outer] if d["dest"] == rooms[CEMETERY]]
    if len(back) != 1:
        raise SystemExit("%d doors back from %s into the Cemetery" % (len(back), aria_doors.name(outer)))

    # A door beyond the left edge has cell x -1; the one it pairs with is then at the other room's right edge (the
    # header's width is not read here: the measurement walks both doors, cemetery_measure.py).
    if door["cell"][0] >= 0 and back[0]["cell"][0] >= 0:
        raise SystemExit("neither of the Cemetery's two doors is at a left edge: %r %r" % (door, back[0]))
    inner = "left" if door["cell"][0] < 0 else "right"
    return {"rooms": sorted(inside),
            "inner": {"room": room, "header": rooms[room], "door": door, "side": inner},
            "outer": {"room": outer, "header": rooms[outer], "door": back[0], "side": OPPOSITE[inner]}}


def cem_name(end):
    return "cem-%s-%s" % (aria_doors.name(end["room"]), end["side"])


def cemetery_records(g=None):
    """The Cemetery's two ends: per side of its boundary an arrival where a vanilla walk through the other side's door
    puts the hero (that door record's camera; the measured sector/room bytes and height) and an exit through the
    side's own door."""
    g = g or cemetery_gate()
    arr, ext = [], []
    for me, other in (("inner", "outer"), ("outer", "inner")):
        e, o = g[me], g[other]
        nm = cem_name(e)
        cam = o["door"]["dest_camera"]
        cur_s, cur_r, y = CEMETERY_MEASURED.get(nm, (e["room"][0], e["room"][1], Y_STAND))
        where = "the Cemetery's door" if me == "inner" else "the Underground Reservoir's door into the Cemetery"
        arr.append({
            "name": nm,
            "comment": "Cemetery end (tools/aria_bounds.py, batch 14): %s (%s, its door %d), walking %s into it, as a "
                       "vanilla walk through %s's door %d leaves the hero (that door's camera; sector/room bytes and "
                       "height %s). Partner of %s." % (
                           aria_doors.name(e["room"]), where, e["door"]["index"],
                           "right" if e["side"] == "left" else "left", aria_doors.name(o["room"]),
                           o["door"]["index"], "measured" if nm in CEMETERY_MEASURED else "not yet measured",
                           cem_name(o)),
            "room": "0x%08X" % e["header"], "cur_sector": cur_s, "cur_room": cur_r,
            "facing": 0 if e["side"] == "left" else 1, "cam_x": cam[0], "cam_y": cam[1],
            "x": X_AT[e["side"]], "y": y, "opening": 0})
        ext.append({
            "name": nm,
            "comment": "Cemetery end (tools/aria_bounds.py, batch 14): leaving %s through its door %d at its %s edge "
                       "(vanilla: into %s). Partner of %s." % (
                           aria_doors.name(e["room"]), e["door"]["index"], e["side"], aria_doors.name(o["room"]),
                           cem_name(o)),
            "door": "0x%08X" % e["door"]["record"]})
    return arr, ext


def records(es):
    arr, ext = [], []
    for e in es:
        rk, nk, ok = (aria_doors.name(e["room_key"]), aria_doors.name(e["neighbour"]), aria_doors.name(e["other"]))
        if e["side"] == "right":
            joins = "%s %s | %s %s" % (SECTORS[e["other"][0]], ok, SECTORS[e["neighbour"][0]], nk)
        else:
            joins = "%s %s | %s %s" % (SECTORS[e["neighbour"][0]], nk, SECTORS[e["other"][0]], ok)
        cam = e["back"]["dest_camera"]
        arr.append({
            "name": name(e),
            "comment": "Boundary end (tools/aria_bounds.py): transition room %s (%s), %s edge, as through %s door %d; "
                       "the room joins %s. Soma faces %s, towards %s.%s" % (
                           rk, SECTORS[e["room_key"][0]], e["side"], nk, e["back"]["index"], joins,
                           "right" if e["side"] == "left" else "left", ok,
                           " cur_sector/cur_room are the transition room's own numbers, as a vanilla door entry leaves them (measured "
                           "2026-11-11)." + ("" if e["measured"] else " y not yet measured per end (standing height of "
                                                                      "the transition rooms)")),
            "room": "0x%08X" % e["room"], "cur_sector": e["cur_sector"], "cur_room": e["cur_room"],
            "facing": 0 if e["side"] == "left" else 1, "cam_x": cam[0], "cam_y": cam[1],
            "x": X_AT[e["side"]], "y": e["y"]})
        ext.append({
            "name": name(e),
            "comment": "Boundary end (tools/aria_bounds.py): leaving transition room %s through door %d (%s edge, "
                       "vanilla destination %s, %s). The room joins %s." % (
                           rk, e["door"]["index"], e["side"], nk, SECTORS[e["neighbour"][0]], joins),
            "door": "0x%08X" % e["door"]["record"]})
    return arr, ext


def _fmt(rec, keys_first=("name", "comment")):
    head = ", ".join("%s: %s" % (json.dumps(k), json.dumps(rec[k])) for k in keys_first)
    rest = ", ".join("%s: %s" % (json.dumps(k), json.dumps(v)) for k, v in rec.items() if k not in keys_first)
    return "    {%s,\n     %s}" % (head, rest)


def append(arr, ext):
    """Append the records whose names are not yet in crossings/aria.json, by inserting text before the closing
    bracket of each list (the existing text is not touched, so ids stay where they are)."""
    with open(AJSON, encoding="utf-8") as f:
        text = f.read()
    doc = json.loads(text)
    have_a = {a["name"] for a in doc["arrivals"]}
    have_x = {x["name"] for x in doc["exits"]}
    new_a = [r for r in arr if r["name"] not in have_a]
    new_x = [r for r in ext if r["name"] not in have_x]
    ia = text.index('\n  ],\n  "exits"')
    ix = text.rindex("\n  ]\n}")
    if not (ia < ix):
        raise SystemExit("unexpected layout of crossings/aria.json")
    add_a = "".join(",\n" + _fmt(r) for r in new_a)
    add_x = "".join(",\n" + _fmt(r) for r in new_x)
    text = text[:ia] + add_a + text[ia:ix] + add_x + text[ix:]
    json.loads(text)
    with open(AJSON, "w", encoding="utf-8") as f:
        f.write(text)
    return len(new_a), len(new_x)


def update(arr):
    """Rewrite each existing bound-* arrival record in place with its derived values. Only the text of those records
    changes; their positions, and every other record, stay as they are (crossing ids are positional)."""
    with open(AJSON, encoding="utf-8") as f:
        text = f.read()
    before = json.loads(text)
    n = 0
    for r in arr:
        head = '    {"name": %s, ' % json.dumps(r["name"])
        i = text.find(head)
        if i < 0 or i > text.index('\n  ],\n  "exits"'):
            continue
        j = text.index("}", text.index("\n     ", i)) + 1
        text = text[:i] + _fmt(r) + text[j:]
        n += 1
    after = json.loads(text)
    if [a["name"] for a in after["arrivals"]] != [a["name"] for a in before["arrivals"]] or after["exits"] != before["exits"]:
        raise SystemExit("update would move records; nothing written")
    with open(AJSON, "w", encoding="utf-8") as f:
        f.write(text)
    return n


def main(argv):
    if len(argv) != 1 or argv[0] not in ("list", "records", "append", "update"):
        raise SystemExit(__doc__)
    es = ends()
    for e in es:        # the neighbour's door back is the record its exit names: exactly one per side (VERIFIED)
        if e["back_count"] != 1:
            raise SystemExit("%s: %d doors back from the neighbour" % (name(e), e["back_count"]))
    if argv[0] == "list":
        for e in es:
            print("%-22s door %d 0x%08X -> %s (%s); entry camera %s from %s door %d%s" % (
                name(e), e["door"]["index"], e["door"]["record"], aria_doors.name(e["neighbour"]),
                SECTORS[e["neighbour"][0]], e["back"]["dest_camera"], aria_doors.name(e["neighbour"]),
                e["back"]["index"], "" if e["back_count"] == 1 else " (%d doors back)" % e["back_count"]))
        for e in es:
            print("%-22s %s door %d 0x%08X -> %s; arrives at camera %s" % (
                nbr_name(e), aria_doors.name(e["neighbour"]), e["back"]["index"], e["back"]["record"],
                aria_doors.name(e["room_key"]), e["door"]["dest_camera"]))
        return 0
    arr, ext = records(es)
    na, nx = nbr_records(es)
    ca, cx = cemetery_records()
    na, nx = na + ca, nx + cx            # appended after the neighbour-door ends (ids are positional)
    if argv[0] == "records":
        arr, ext = arr + na, ext + nx
        print(json.dumps({"arrivals": arr, "exits": ext}, indent=1))
        return 0
    if argv[0] == "update":
        print("updated %d arrivals in place" % update(arr))
        return 0
    print("appended %d arrivals, %d exits" % append(arr + na, ext + nx))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
