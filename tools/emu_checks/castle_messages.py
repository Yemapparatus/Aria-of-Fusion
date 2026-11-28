"""A Samus item taken in the castle shows vanilla Fusion's message for it in a two-line box, and the game waits for A
(batch 16, lane C; the lead, 2026-11-27: "Samus item descriptions shouid match vanilla when Soma picks them up", the
castle's box "Two-line dialogue box", and "Yes, same box" for Samus's own castle takes; m14-foreign-items.md 14;
src/aria/fmsg.c, src/kernel/include/fmsg.h). The station's part is foreign_messages.py.

castle-messages  One image: the bare MARS base, the front end with the hero question, the hero units, the test unit
        hero-probe, the station's playtest table, --one-pool, and the castle's playtest table with 00-05's flag-17
        pickup made Bombs (a message with a button) beside its flag-64 Energy Tank. What the box must say is worked
        out here from the user's vanilla Fusion ROM: vanilla's English message table (0x0879CDF4, language 2) at the
        item's vanilla entry, its two lines put into Aria's text format by fmsg.c's rule (Fusion's letters, figures and
        signs; its tags give nothing; a button its name).
          A  New as SOMA, 00-05: the Bombs moved onto him and taken. The box comes up (fmsg.h state 2) with the two
             lines wanted, byte for byte; BG0 map rows 5-8 name the glyph area's tile rows 1-4 in palette row 14 and
             those tiles hold ink; a picture. While it is up: RIGHT held 30 frames moves him not a pixel, Aria's
             invulnerability counter of the player is 1 or more, gEwramData+0xA074 bit 1 is clear and START opens no
             pause menu (gEwramData+0x64 stays 1, the box stays). A: the box closes (the cells and the glyph area
             zero, the scene hold off, the START bit as before) and LEFT moves him again. Then the Energy Tank
             (flag 64): its two lines; A closes it.
          B  New as SAMUS, Sector 1's west tube and LEFT into the castle, 00-05: the Bombs moved onto her and taken:
             the same box with the same lines, held still, START refused, A closes it and she moves again. Then her
             jump (A) and the Energy Tank moved onto her on the way up: the box holds her where it caught her (no
             fall while it is up), and after A she comes down to the floor she left.
        Batch 16, the world stopped while the box is up (gEwramData+0xA074 bit 0, Aria's own pause's; granted
        2026-11-27): for both heroes the room's entities (slots 1-0xCF: update, position) do not change over the 30
        frames of the hold, the hero's position neither, and OAM still shows the hero; after A he (she) stands still
        10 frames and then walks LEFT as far as before the take (within 2 px). For Soma the Energy Tank moved onto him
        while the Bombs' box is up is not taken (no Aria box can come over this one), and is taken after.
Mutations (CASTLE_MESSAGES_MUTATE, each fails): name-box (SM_PK_MUT_FMSG_NAME, Aria's one-line name box as before);
no-stop (ARIA_MUT_FMSG_NO_STOP, the hero held but the world not stopped).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import frontend_common as F
from .demo_world import a_room, a_x
from . import samus_pickups as SPK
from .foreign_items import aria_in_play, ours_in, take_onto_him, to_room, TUBE_ROOM
from .samus_pickups import _symbol
from .soma_life import Play

import layout  # noqa: E402
import samus_pickups as SAP  # noqa: E402
import verify_roms  # noqa: E402

BASE = "mars"
MUT_DEFINES = {"name-box": "SM_PK_MUT_FMSG_NAME", "no-stop": "ARIA_MUT_FMSG_NO_STOP"}
FM = 0x0203F200                            # src/kernel/include/fmsg.h: the box's state, +0x10 and +0x40 its lines
GLYPHS, GLYPH_BYTES = 0x06005000, 0x1800
BG0_MAP, MAP_ROW = 0x0600E000, 5
A074, IN_PLAY, PLAYER, SCENE, OAM = 0x0200A074, 0x02000064, 0x020004E4, 0x0200042C, 0x07000000
SD = 0x02035800 + 0x1244                   # her gSamusData in the castle's swap buffer (samus_plats.py)
LOOKUP, ENGLISH = 0x0879CDF4, 2            # Fusion's MessageTextPtrs (mf_u.sym), language 2 English
BOMBS, ENERGY_TANK = 6, 25                 # MARS's upgrade ids
MARS_ENTRY = {6: 7, 25: 50}                # MARS's English table entries (fmsg.h fmsg_entry)
BUTTONS = ("Up", "Down", "Left", "Right", "A", "B", "L", "R")


def mutation():
    m = os.environ.get("CASTLE_MESSAGES_MUTATE", "")
    if m and m not in MUT_DEFINES:
        raise ValueError("CASTLE_MESSAGES_MUTATE must be one of %s" % ", ".join(MUT_DEFINES))
    return m


def vanilla_lines(van, up):
    """The vanilla message of MARS's upgrade `up`, as fmsg.c must put it: two lines in Aria's text format."""
    k = MARS_ENTRY[up]
    k = k - 1 if k <= 22 else k - 11
    lst = struct.unpack_from("<I", van, LOOKUP + 4 * ENGLISH - 0x08000000)[0]
    a = struct.unpack_from("<I", van, lst + 4 * k - 0x08000000)[0] - 0x08000000
    lines, cur = [], ""
    while True:
        c = struct.unpack_from("<H", van, a)[0]
        a += 2
        if c == 0xFF00:
            break
        if c in (0xFE00, 0xFD00):
            lines.append(cur)
            cur = ""
            if len(lines) == 2:
                break
            continue
        hi = c >> 8
        if 0x80 <= hi <= 0x83 or hi == 0xE1 or c >> 12 in (9, 0xA):
            continue
        if 0x300 <= c < 0x310:
            cur += "" if c & 1 else BUTTONS[(c - 0x300) >> 1]
        elif c == 0x42:
            cur += '"'
        elif 0x40 <= c < 0x60:
            cur += chr(c - 0x20)
        elif 0x81 <= c <= 0x9A:
            cur += chr(ord("A") + c - 0x81)
        elif 0xC1 <= c <= 0xDA:
            cur += chr(ord("a") + c - 0xC1)
        else:
            cur += "?"
    if len(lines) < 2:
        lines.append(cur)
    return [b"\x01\x00" + ln.rstrip(" ").encode("latin-1") + b"\x0a\x00" for ln in lines[:2]]


def castle_seed(out):
    """seeds/samus-pickups.json with 00-05's flag-17 pickup (x 208, y 248) made Bombs."""
    s = SAP.load("seeds/samus-pickups.json")
    rows = [r for r in s["pickups"] if r["room"] == "00-05" and (r["x"], r["y"]) == (208, 248)]
    if len(rows) != 1:
        raise RuntimeError("the castle seed has no single pickup at 00-05 (208, 248)")
    rows[0]["gets"] = "Bombs"
    s["name"] = "castle-messages"
    path = os.path.join(out, "castle-seed.json")
    with open(path, "w") as f:
        json.dump(s, f, indent=1)
    return path


def box_state(t):
    b = bytes(t.mem(FM, 0x70))

    def line(o):
        x = b[o:o + 48]
        return x[:x.index(b"\x0a") + 2] if b"\x0a" in x else x

    return {"phase": b[0], "timer": b[1], "up": b[3], "opened": b[4], "closed": b[5], "a074_saved": b[6],
            "col": b[7], "cols": b[8], "entry": b[9], "vanilla_table": b[10], "waited": b[11],
            "lines": [line(0x10), line(0x40)]}


def cells_named(t, col, cols):
    """Whether BG0 map rows 5-8, columns col.., name the glyph area's tile rows 1-4 in palette row 14."""
    m = bytes(t.mem(BG0_MAP, 0x800))
    for r in range(4):
        for c in range(col, col + cols):
            if struct.unpack_from("<H", m, 2 * ((MAP_ROW + r) * 32 + c))[0] != (14 << 12 | (0x280 + (1 + r) * 32 + c)):
                return False
    return True


def rows_clear(t):
    m = bytes(t.mem(BG0_MAP, 0x800))
    return not any(m[2 * MAP_ROW * 32:2 * (MAP_ROW + 4) * 32])


def entities(t):
    """{slot: (update, x, y)} of the room's entities but the hero (slots 1-0xCF)."""
    b = bytes(t.mem(PLAYER, 0x84 * 0xD0))
    out = {}
    for i in range(1, 0xD0):
        e = b[0x84 * i:0x84 * (i + 1)]
        if any(e[0:4]):
            out[i] = e[0:4].hex() + e[0x40:0x48].hex()
    return out


def hero_pos(t, samus):
    """Soma: Aria's player's x on the screen and y. Samus: her own gSamusData in the castle's swap buffer
    (0x02035800 + 0x1244: +0x16 x, +0x18 y, +0x1A and +0x1C their velocities, as samus_plats.py reads it), where her
    position and momentum live (Aria's entity follows her x for the camera, not her y)."""
    if samus:
        return [t.read(SD + o, 16) for o in (0x16, 0x18, 0x1A, 0x1C)]
    return [a_x(t), t.read(PLAYER + 0x44, 32)]


def hero_drawn(t):
    """OAM entries shown within the hero's 64 x 96 pixels of the screen (Aria's +0x42, +0x46: his screen position)."""
    hx, hy = t.read(PLAYER + 0x42, 16), t.read(PLAYER + 0x46, 16)
    hx, hy = hx - 0x10000 if hx & 0x8000 else hx, hy - 0x10000 if hy & 0x8000 else hy
    o, n = bytes(t.mem(OAM, 1024)), 0
    for i in range(128):
        a0, a1 = struct.unpack_from("<HH", o, 8 * i)
        if (a0 & 0x300) == 0x200:
            continue
        y, x = a0 & 0xFF, a1 & 0x1FF
        y, x = y - 256 if y > 160 else y, x - 512 if x > 240 else x
        n += abs(x - hx) < 32 and -64 < y - hy < 32
    return n


def walk(t, keys, frames=20):
    x0 = a_x(t)
    t.keys(keys)
    t.run(frames)
    t.keys("none")
    t.run(6)
    return a_x(t) - x0


def take(t, delta, ours, flag, up, want_lines, tag, out, r, want, hold_test=True, onto=None, samus=False):
    if hold_test:
        # R2 lane F (2026-11-27): for Samus a step RIGHT first, so that the walk measured here turns round as the one
        # after the box does (it follows the RIGHT below). Measured from the take's place it did not: she ran 20 frames
        # LEFT without turning, to 00-05's ledge at x 180, and whether she ran off it hung on one frame of lag (on m1's
        # own Samus code a delay loop of 50 iterations in her update took her over: a fall, a hurt, -34 against -20
        # after the box; of 150 not: -30 against -31); docs/design/m5-samus-speed.md 11.8. (Soma's step RIGHT from
        # there would take 00-05's Missiles.)
        if samus:
            walk(t, "RIGHT")
        r["walk_before"] = walk(t, "LEFT")
        walk(t, "RIGHT")
    want(take_onto_him(t, delta, ours, flag), "%s: the flag-%d item was not taken", tag, flag)
    for _ in range(10):
        if t.read(FM, 8) == 2:
            break
        t.run(1)
    t.run(4)
    st = box_state(t)
    r["box"] = dict(st, lines=[x.hex() for x in st["lines"]])
    want(st["phase"] == 2, "%s: the box is not up (state %r)", tag, r["box"])
    want(st["up"] == up, "%s: the box is for upgrade %r, wanted %d", tag, st["up"], up)
    want(st["lines"] == want_lines, "%s: the box's lines %r are not vanilla's %r", tag, st["lines"], want_lines)
    r["cells"] = cells_named(t, st["col"], st["cols"])
    want(r["cells"] and st["cols"] >= 8, "%s: BG0 rows 5-8 do not show the box (col %r, cols %r)", tag, st["col"],
         st["cols"])
    g = bytes(t.mem(GLYPHS + 32 * 32, 4 * 32 * 32))
    r["ink"] = sum(1 for b in g if b)
    want(r["ink"] > 200, "%s: the box's glyph tiles hold little ink (%d bytes)", tag, r["ink"])
    t.shot(os.path.join(out, "%s-box.png" % tag))
    if hold_test:
        x0, p0, e0, d0 = a_x(t), hero_pos(t, samus), entities(t), hero_drawn(t)
        t.keys("RIGHT")
        t.run(30)
        t.keys("none")
        r["x_moved_held"] = a_x(t) - x0
        want(r["x_moved_held"] == 0, "%s: RIGHT moved the hero %d px while the box was up", tag, r["x_moved_held"])
        e1 = entities(t)
        r["entities"] = len(e1)
        r["entities_moved"] = sorted(i for i in e0 if i in e1 and e0[i] != e1[i])
        want(not r["entities_moved"] and len(e1) >= 3, "%s: %d of the room's %d entities moved while the box was up "
             "(slots %r)", tag, len(r["entities_moved"]), len(e1), r["entities_moved"][:8])
        r["hero_pos_held"] = [p0, hero_pos(t, samus)]
        want(p0 == r["hero_pos_held"][1], "%s: the hero moved or fell while the box was up: %r", tag,
             r["hero_pos_held"])
        r["hero_drawn"] = [d0, hero_drawn(t)]
        want(d0 > 0 and r["hero_drawn"][1] > 0, "%s: the hero is not drawn while the box is up (OAM entries %r)",
             tag, r["hero_drawn"])
        if onto is not None:            # an item moved onto the held hero is not taken while the box is up
            r["onto_taken"] = take_onto_him(t, delta, ours, onto, frames=20)
            want(not r["onto_taken"] and t.read(FM, 8) == 2 and not t.read(FM + 0x0C, 8),
                 "%s: the flag-%d item was taken while the box was up", tag, onto)
            mine = ours_in(t, delta, ours)
            if onto in mine:            # put back beside him, for its own take after the box
                a = SPK.P0 + mine[onto]["slot"] * SPK.SLOT
                t.write(a + 0x42, 16, (t.read(PLAYER + 0x42, 16) + 72) & 0xFFFF)
        r["invulnerable"] = t.read(PLAYER + 0x1E, 8)
        want(r["invulnerable"] >= 1, "%s: Aria's invulnerability counter is %d while the box is up", tag,
             r["invulnerable"])
        r["a074"] = t.read(A074, 8)
        want(not r["a074"] & 2, "%s: START and SELECT still open the menus (0x0200A074 = 0x%02X)", tag, r["a074"])
        t.keys("START")
        t.run(2)
        t.keys("none")
        t.run(20)
        r["in_play_after_start"] = t.read(IN_PLAY, 8)
        want(r["in_play_after_start"] == 1 and t.read(FM, 8) == 2,
             "%s: START opened something while the box was up (gEwramData+0x64 %r)", tag, r["in_play_after_start"])
    t.run(30)
    t.keys("A")
    t.run(2)
    t.keys("none")
    t.run(4)
    st2 = box_state(t)
    r["closed"] = {"phase": st2["phase"], "rows_clear": rows_clear(t),
                   "glyphs_clear": not any(bytes(t.mem(GLYPHS, GLYPH_BYTES))),
                   "scene_bit0": t.read(SCENE) & 1, "a074": t.read(A074, 8)}
    want(st2["phase"] == 0 and r["closed"]["rows_clear"] and r["closed"]["glyphs_clear"]
         and not r["closed"]["scene_bit0"] and (r["closed"]["a074"] & 3) == (st["a074_saved"] & 3),
         "%s: A did not close the box cleanly: %r", tag, r["closed"])
    if hold_test:
        p1 = hero_pos(t, samus)
        t.run(10)
        r["drift_after"] = [p1, hero_pos(t, samus)]
        want(p1 == r["drift_after"][1], "%s: the hero moved by himself after the box closed (momentum, a fall): %r",
             tag, r["drift_after"])
        r["walk_after"] = walk(t, "LEFT")  # (RIGHT walks into 00-05's canister of ours, the table's Missiles)
        want(r["walk_after"] != 0 and abs(r["walk_after"] - r["walk_before"]) <= 2,
             "%s: the hero does not walk as before after the box (%r px, before %r)", tag, r["walk_after"],
             r["walk_before"])


def air_take(t, delta, ours, flag, tag, r, want):
    """Her take in the air: A (her jump), the item moved onto her on the way up; while the box is up she hangs where
    it caught her, her velocities kept (the world stopped: no fall); after A she comes down to the floor she
    left (her own y, gSamusData +0x18)."""
    for _ in range(120):                 # standing still first: no velocity, her y the same 10 frames on
        a = hero_pos(t, True)
        t.run(10)
        if a == hero_pos(t, True) and a[2] == 0 and a[3] == 0:
            break
    y_floor = t.read(SD + 0x18, 16)
    r["stood"] = hero_pos(t, True)
    t.keys("A")
    t.run(6)
    took = take_onto_him(t, delta, ours, flag, frames=10)
    t.keys("none")
    for _ in range(10):
        if t.read(FM, 8) == 2:
            break
        t.run(1)
    p_up = hero_pos(t, True)
    t.run(30)
    r.update({"taken": took, "phase": t.read(FM, 8), "y_floor": y_floor, "caught": p_up,
              "held": hero_pos(t, True)})
    want(took and r["phase"] == 2 and p_up[1] != y_floor and r["held"] == p_up,
         "%s: in the air the box did not hold her where it caught her: %r", tag, r)
    t.keys("A")
    t.run(2)
    t.keys("none")
    land = None
    for f in range(90):
        if t.read(SD + 0x18, 16) == y_floor:
            land = f
            break
        t.run(1)
    r["landed_after"] = land
    r["closed"] = t.read(FM, 8) == 0
    want(r["closed"] and land is not None, "%s: after A she did not come down to the floor: %r", tag, r)


def castle_messages(check="castle-messages"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = mutation()
    o = dict(C.base_opts(BASE))
    o.update(units="all", front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
             samus_pickups=castle_seed(out), soma_pickups="seeds/soma-pickups.json", one_pool=True,
             defines={MUT_DEFINES[mut]: 1} if mut else None)
    img, info = C.build_variant("castle-messages" + ("-" + mut if mut else ""), **o)
    van = verify_roms.verified_rom("fusion")
    delta = layout.load().aria_delta
    ours = _symbol(os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"]), "sm_pk_update")
    want_bombs, want_tank = vanilla_lines(van, BOMBS), vanilla_lines(van, ENERGY_TANK)
    problems = []
    res = {"base": BASE, "mutation": mut or None,
           "want": {"bombs": [x.hex() for x in want_bombs], "energy_tank": [x.hex() for x in want_tank]}}

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    A = res["A"] = {"bombs": {}, "energy_tank": {}}
    p = Play(img, out, "tmp-a")
    t = p.t
    try:
        aid = p.new(soma=True)
        want(aid is not None and aria_in_play(t), "A: New as Soma did not reach the castle (%r)", aid)
        want(to_room(t, 0, 5, 215, 300), "A: 00-05 was not entered")
        t.run(10)
        take(t, delta, ours, 17, BOMBS, want_bombs, "A-bombs", out, A["bombs"], want, onto=64)
        take(t, delta, ours, 64, ENERGY_TANK, want_tank, "A-energy-tank", out, A["energy_tank"], want,
             hold_test=False)
    finally:
        t.close()
    B = res["B"] = {"bombs": {}}
    p = Play(img, out, "tmp-b")
    t = p.t
    try:
        aid = p.new(soma=False)
        want(aid is not None and p.fusion_lit(), "B: New as Samus did not reach the station (%r)", aid)
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "B: no arrival in Sector 1's tube room (%r)", aid)
        t.keys("LEFT")
        aid = F.catch_entry(t, 400)
        t.keys("none")
        want(aid is not None and aid & 0x8000 and aria_in_play(t), "B: LEFT made no crossing into the castle (%r)",
             aid)
        want(to_room(t, 0, 5, 215, 300), "B: 00-05 was not entered")
        t.run(10)
        take(t, delta, ours, 17, BOMBS, want_bombs, "B-bombs", out, B["bombs"], want, samus=True)
        B["air"] = {}
        air_take(t, delta, ours, 64, "B-air", B["air"], want)
        B["room"] = list(a_room(t))
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"castle-messages": castle_messages}
