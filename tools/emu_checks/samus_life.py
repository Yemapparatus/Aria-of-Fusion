"""Samus's life in the castle (docs/design/m4-samus-life.md): her death, her figures on Aria's HUD and pause screen,
what she collects, statues. The shipping Samus unit (src/samus, life.c and life.s) on the image of samus-in-aria (an
Aria-only front-end image with the hero units and the question; both heroes start at aria:dance-hall-03-23; a test
define sends 03-23 door 1 to the 00-00 arrival). Emulator only (mGBA 0.10.5, HLE BIOS), tracer sessions.

What the game itself does is measured in the same run, not taken from our own record:
  R0  the image built without the hero units, SOMA: what a zombie of the corridor beyond 00-00 takes off him
      (Aria's own damage, no patch of this unit in the image);
  R1  the same image as S1 with SOMA chosen: Aria's HUD with his HP word at 57, Aria's pause screen (his portrait
      cells and name tiles), and what that zombie takes off him there: the same as R0 (the hook leaves Soma alone);
  R2  Fusion's own death of Samus on the station (energy 0 in sector 1's west tube room), frame by frame: animation
      frame, phase, palette row, the graphics and OAM-frame pointers, the two palette rows, until Fusion says game over.

samus-life (and -mars, -mars-demo)
  S1 (blank chip), FILE 1, New, SAMUS:
    A  figures: energy 57, missiles 7 of 10, power bombs 3 of 10. Aria's HUD number is drawn with exactly the OAM
       entries Aria draws for Soma at 57 HP (R1): "57", not 114; the HP and MP words are 57 and 7; the second row of
       digits reads 7 and 3 (missiles, power bombs).
    B  the pause screen: its HP row reads 57/99, its MP row 7/10, a third row 3/10; her kit rows read what her own
       equipment words say, and SELECT (with LEFT and RIGHT for the marker) switches an ability off; no cell of
       Soma's portrait is on it (R1: where they are) and the name tiles are not his (R1). Her portrait is her own
       sprite: the 48 x 48 picture is compared row by row with the frame composed from the Fusion ROM itself
       (tools/fusion_sprite.py), its palette row with her live palette, and -- with her suit byte set to each of
       the three suits and put back -- with Fusion's own palette for that suit, which is what makes the picture
       wear what she wears. Closed again, her figures, Soma's own values and the rest of his block are as before.
    F  what she collects: gold, experience and an item put into Soma's block, a heart (MP word +2: missiles +2, then
       +5: capped at her maximum), a potion (HP word +20: energy +20, then +100: capped), a level-up's max-word
       changes (+12, +4). Through 03-23 door 1 (a crossing): Aria's live slot on the chip holds the gold, experience
       and item, and Soma's OWN HP and MP with the level-up's maxima, not her figures; her record holds her figures.
       She arrives with them; the gold is still there.
    G  a statue save at energy 30, missiles 2, power bombs 1: all three are full after it, in RAM and in the
       checkpoint's record; Aria's committed slot holds Soma's own HP and MP and the gold.
    E  her death with no hit pending (energy written to 0): slot 0 keeps HER update (never Soma's), and from the
       frame her pose is Fusion's DYING to Fusion's own "game over" her animation state, graphics pointers and
       palette rows are frame for frame those of R2, for the same number of frames; on the screen the only sprite
       entries shown are hers, her tiles in VRAM are the graphics those pointers name, the OBJ palette rows hers;
       the screen goes dark, then white, then black (pixel counts); then the kernel's restore: Samus at the statue
       with the saved (full) figures and the gold.
  S3 (blank chip), New, SAMUS, into the same corridor: her own defence and her suits (2026-11-13). One hit in each
     of the four suit states (her suit byte poked: none, Varia, Gravity, both), the defence the unit used
     recorded; the two suits are independent and equal, and together they add up.  The
     first hit, in no suit, where her defence equals Soma's own at level 1, gives Aria's 2 * ATK for those zombies;
     each suited hit is then judged against ARIA'S OWN formula for the defence the unit used (the session checks
     the player's resist mask is 0, so the plain path runs), never against a record of ours.
  S2 (blank chip), New, SAMUS, into 00-00 among the zombies:
    C  a real hit at energy 500 of 599: Aria's damage for it equals what the same zombie takes off Soma (R1); she
       loses half of it (at least 1), the HP word and her energy agree, she lives.
    D  a real hit at energy 1: her death as E (her update, Fusion's dying pose), the restore, Samus in play again.
  Every store of S1 and S2 passes the ownership rules.

Deliberate breakage, AOF_LIFE_MUTATE=<name> (results in the document, section 9):
  no-scale    sm_life_scale_hit returns the damage unchanged          -> C fails
  old-death   the m3 death (slot 0 handed to Soma's update)           -> E and D fail
  host-m3     the m3 rule at exits and statues (his whole block back) -> F and G fail (the gold is gone)
  host-off    sm_life_host does nothing (her figures saved as his)    -> F and G fail (Soma's HP and MP in the slot)
  no-statue   sm_life_statue does nothing                             -> G fails (power bombs not refilled)
  no-menu     the pause screen is not dressed                         -> B fails
  no-hud      the HUD's draw is not replaced                          -> A fails (no missile or power-bomb digits)
  no-portrait her portrait is not drawn on the page                   -> B fails (the picture, its palette row)
  no-defence  sm_life_defence gives Aria's own figure (no suits)       -> S3 fails (the defence of each hit)
  raw-keys    her update reads Aria's raw keys, not the player's        -> S3 fails (she walks while Aria holds her)
"""
import hashlib
import os
import struct

from . import _common as C
from . import aria_save as AS
from .aria_checkpoint import Run, slot_bytes
from .crossing_progress import aria_room_request
from .save_survival import aria_wait_control
from .samus_in_aria import (EQ, GOLD, HP, LOOP_TARGET, P0, PLAYER, START, VIS, VISV, _image, block, choose,
                            unit_symbol, wait_her)

import fusion_sprite as FS  # noqa: E402

SB = 0x02035800                          # her swap buffer: Fusion IWRAM 0x03000000 + x lives at SB + x
LIFE = 0x0203F600                        # life.c's RAM: +0 dying, +1 test switches, +2 frames of the death
MP, MAXHP, MAXMP = 0x0201327C, 0x0201327E, 0x02013280
EXP, ITEM0, LEVEL = 0x0201328C, 0x02013294, 0x02013279
B_HP, B_MP, B_MAXHP, B_MAXMP = 0x1E, 0x20, 0x22, 0x24
BODY_ROW = 1                            # her body's OBJ palette row (src/samus DRAW_PAL; 6 before m5-samus-castle.md)
F_SAMUS, F_GFX, F_ANIM, F_PAL, F_MODE, F_EQ = 0x03001244, 0x0300129C, 0x030012D8, 0x03004D28, 0x03000BDE, 0x03001310
F_SUIT = F_EQ + 0x0C                     # mf gEquipment.suitMiscStatus: bit 4 Varia, bit 5 Gravity
SUIT_PAL = {0x00: 0x0828DD7C, 0x10: 0x0828DD9C, 0x20: 0x0828DDBC}   # mf sSamusPal_Default_Row0_*
POSE_DYING = 62
MUTATIONS = ("no-scale", "old-death", "host-m3", "host-off", "no-statue", "no-menu", "no-hud", "no-portrait",
             "no-defence", "raw-keys")
TEST_BITS = {"old-death": 1, "no-menu": 2, "host-m3": 4}
RET = {"no-scale": "sm_life_scale_hit", "host-off": "sm_life_host", "no-statue": "sm_life_statue",
       "no-hud": "sm_life_hud", "no-portrait": "sm_life_portrait", "no-defence": "sm_life_defence"}
ARIA_DEF = 0x020131F0                    # cvaos gEwramData currentDEF: the defence Aria's hit on the player uses
ARIA_RESIST = 0x020131FA                 # its resist mask; while it is 0 the plain path runs (>> 1, not >> 2)
HER_DEF = {0x00: 11, 0x10: 31, 0x20: 31, 0x30: 51}   # life.c DEF_BASE, + DEF_VARIA and + DEF_GRAVITY, which
SUITS = (0x00, 0x10, 0x20, 0x30)         # are independent and add up: none, Varia, Gravity, both


def mutation():
    m = os.environ.get("AOF_LIFE_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_LIFE_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def mutate(img, info, out):
    """A copy of the image with one routine of life.c returning at once (bx lr), under the check's own folder."""
    m = mutation()
    if m not in RET:
        return img
    with open(img, "rb") as fh:
        data = bytearray(fh.read())
    off = (unit_symbol(info, "samus", RET[m]) & ~1) - 0x08000000
    data[off:off + 2] = b"\x70\x47"
    path = os.path.join(out, "mutated-%s.gba" % m)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def test_switch(t):
    m = mutation()
    if m in TEST_BITS:
        t.write(LIFE + 1, 8, TEST_BITS[m])


def hud(t):
    """Aria's HUD digits as the hardware OAM has them: tile 128 + digit, OBJ palette 7. The number in the circle is
    the row at y 6; a second row (y 16) holds her missile count (left) and power-bomb count (right)."""
    oam = t.mem(0x07000000, 0x400)
    rows = {}
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, i * 8)
        tile = a2 & 0x3FF
        if (a0 & 0x300) == 0x200 or not 128 <= tile <= 137 or (a2 >> 12) != 7:
            continue
        rows.setdefault(a0 & 0xFF, []).append((a1 & 0x1FF, tile - 128, a0 & 0xFF00, a1 & 0xFE00, a2 & 0xFC00))
    out = {"rows": {y: sorted(v) for y, v in rows.items()}}
    num = sorted(rows.get(6, []))
    out["number"] = "".join(str(d) for _, d, *_r in num)
    out["number_entries"] = [list(e) for e in num]
    second = sorted(rows.get(16, []))
    out["missiles"] = "".join(str(d) for x, d, *_r in second if x < 89)
    out["bombs"] = "".join(str(d) for x, d, *_r in second if x >= 89)
    return out


def wait_hud(t, want, maxf=900):
    h = hud(t)
    for _ in range(maxf // 6):
        if h["number"] == want:
            break
        t.run(6)
        h = hud(t)
    return h


# life.c: one tile per letter, 0x6E-0x73 then 0x7A-0x85 for the letters of KIT_LETTERS
KIT_LETTERS = "CHGWIDPLAVESUMFRJ-"
KIT_TILE_LETTER = {t: c for t, c in zip((0x54, 0x55, 0x56, 0x5F, 0x60, 0x61, 0x68, 0x69, 0x6A, 0x6B, 0x6C, 0x6D,
                                         0x74, 0x75, 0x76, 0x77, 0x78, 0x79), KIT_LETTERS)}
# her portrait: life.c por_tile, the thirty-six cells of BG1 rows 1-6, columns 1-6, each naming palette row 14
PORTRAIT = [0xA2, 0xA1, 0xA0, 0x9F, 0x9E, 0x9D, 0x99, 0x98, 0x97, 0x96, 0x95, 0x94,
            0x8D, 0x8C, 0x8B, 0x8A, 0x89, 0x88, 0x85, 0x84, 0x83, 0x82, 0x81, 0x80,
            0x7F, 0x7E, 0x7D, 0x7C, 0x7B, 0x7A, 0x73, 0x72, 0x71, 0x70, 0x6F, 0x6E]
POR_PAL = 14                             # life.c POR_PAL: the palette row the portrait's own cells name
PANEL_TILE = 0xA4                        # life.c MENU_PANEL: the page's plain panel cell
# the same twelve abilities the unit draws, in its own order: (row, word 0 beams / 1 weapons / 2 suit, bit, code)
KIT_ITEMS = [(0, 0, 0, "CHG"), (0, 0, 1, "WID"), (0, 0, 2, "PLA"), (0, 0, 3, "WAV"),
             (1, 0, 4, "ICE"), (1, 1, 1, "SUP"), (1, 1, 2, "IMS"), (1, 1, 3, "DIF"),
             (2, 2, 4, "VAR"), (2, 2, 5, "GRA"), (3, 2, 2, "SPJ"), (3, 2, 3, "SCR")]


def kit_wanted(words):
    """What the kit rows must read for her own equipment words (life.c kit_items)."""
    rows = [[] for _ in range(4)]
    for row, word, bit, code in KIT_ITEMS:
        rows[row].append(code if (words[word] >> bit) & 1 else "---")
    return [" ".join(r) for r in rows]


def pause_page(t):
    """The START menu's status page as VRAM has it: the figures of rows 2-4 (BG0 digit cells 0x3300 + d), the
    portrait's cells (BG1 rows 1-7, columns 1-6) and the name plate's four tiles."""
    bg0 = 0x06000000 + ((t.read(0x04000008, 16) >> 8) & 0x1F) * 0x800
    cnt1 = t.read(0x0400000A, 16)
    bg1 = 0x06000000 + ((cnt1 >> 8) & 0x1F) * 0x800
    chr1 = 0x06000000 + ((cnt1 >> 2) & 3) * 0x4000
    m0, m1 = t.mem(bg0, 0x800), t.mem(bg1, 0x800)

    def num(row, c0, c1):
        s = ""
        for c in range(c0, c1 + 1):
            v = struct.unpack_from("<H", m0, (row * 32 + c) * 2)[0]
            if 0x3300 <= v <= 0x3309:
                s += str(v - 0x3300)
        return s
    cells = [struct.unpack_from("<H", m1, (r * 32 + c) * 2)[0] for r in range(1, 8) for c in range(1, 7)]
    gfx = b"".join(bytes(t.mem(chr1 + tile * 32, 32)) for tile in PORTRAIT)
    colours = {b & 15 for b in gfx} | {b >> 4 for b in gfx}
    rows = []                                      # the picture as 48 rows of 48 palette indices, one hex digit each
    for cy in range(6):
        for r in range(8):
            line = ""
            for cx in range(6):
                for b in gfx[(cy * 6 + cx) * 32 + r * 4:(cy * 6 + cx) * 32 + r * 4 + 4]:
                    line += "%X%X" % (b & 15, b >> 4)
            rows.append(line)
    panel_index = t.read(chr1 + PANEL_TILE * 32, 8) & 15
    kit = []                                       # her kit over Soma's four stat rows (life.c kit_items)
    for r in range(5, 9):
        line = ""
        for c in range(9, 24):
            v = struct.unpack_from("<H", m1, (r * 32 + c) * 2)[0] & 0x3FF
            line += KIT_TILE_LETTER.get(v, " ")
        kit.append(line.rstrip())
    return {"dispcnt": "0x%04X" % t.read(0x04000000, 16), "hp": [num(2, 10, 14), num(2, 16, 19)],
            "mp": [num(3, 10, 14), num(3, 16, 19)], "pb": [num(4, 10, 14), num(4, 16, 19)],
            "portrait": cells,
            "picture": [struct.unpack_from("<H", m1, ((1 + r) * 32 + 1 + c) * 2)[0]
                        for r in range(6) for c in range(6)],
            "picture_tiles": sorted({struct.unpack_from("<H", m1, ((1 + r) * 32 + 1 + c) * 2)[0] & 0x3FF
                                     for r in range(6) for c in range(6)}),
            "below": [struct.unpack_from("<H", m1, (7 * 32 + 1 + c) * 2)[0] for c in range(6)],
            "picture_colours": sorted(colours), "picture_rows": rows,
            "portrait_pal": [t.read(0x05000000 + POR_PAL * 32 + i * 2, 16) for i in range(16)],
            "panel_colour": t.read(0x05000000 + 32 + panel_index * 2, 16),
            "kit": kit, "stat_digits": [num(r, 12, 24) for r in range(5, 9)],
            "name": hashlib.sha1(t.mem(chr1 + 0x57 * 32, 128)).hexdigest(),
            "portrait_gfx": hashlib.sha1(gfx).hexdigest(),
            "plate": [struct.unpack_from("<H", m1, (8 * 32 + c) * 2)[0] for c in range(1, 7)]}


def close_menu(t):
    for k in ("B", "START", "B", "START"):
        if t.read(C.A_MENU, 8) == 1:
            break
        t.press(k, 4, 60)
    return t.read(C.A_MENU, 8) == 1


def dying_rows(t, base, maxf=420):
    """Frame by frame from now: her (or Fusion's own) Samus state while she dies. base is where Fusion's IWRAM is
    read: 0x03000000 on the station, her swap buffer in the castle. One row per frame with the DYING pose, up to the
    frame Fusion's code sets gMainGameMode to 8 (game over). Row: animation frame, phase (loadingSave), palette row,
    OAM-frame and graphics pointers and lengths, a hash of her two palette rows; and lit and white pixel counts."""
    def a(x):
        return base + (x - 0x03000000)
    watch = [(a(F_SAMUS + 1), 8), (a(F_MODE), 16), (a(F_SAMUS + 0x22), 8), (a(F_ANIM), 8), (a(F_ANIM + 2), 8),
             (a(F_GFX), 32), (a(F_GFX + 4), 32), (a(F_GFX + 8), 16), (a(F_GFX + 0xC), 32), (a(F_GFX + 0x10), 16),
             (a(F_GFX + 0x26), 16), (a(F_GFX + 0x28), 32), (a(F_GFX + 0x2C), 32), (a(F_GFX + 0x30), 16),
             (a(F_GFX + 0x34), 32), (a(F_GFX + 0x38), 16)] + [(a(F_PAL + 2 * i), 16) for i in (1, 3, 7, 17, 19, 23)]
    rows, out = t.frames(maxf, watch, (a(F_MODE), 16, "==", 8))[0], []
    for r in rows:
        v = r["v"]
        if v[0] != POSE_DYING:
            continue
        gfx = v[5:16]
        if not (v[10] & 0x3000):                    # no arm-cannon part this frame: its pointers are stale
            gfx = v[5:10] + [v[10]]
        out.append({"state": v[2:5], "gfx": gfx, "pal": v[16:], "lit": r["lit"], "white": r["white"],
                    "frame": r["frame"], "over": v[1] == 8})
    return out


def body_map(n):
    """src/samus/samus.c DRAW_MAP (m5 28): her body window is two claimed slots of sixteen columns, so Fusion's
    four rows of thirty-two go in as a left half and a right half."""
    return (0x290 if (n & 16) else 0x210) + ((((n >> 5) & 3) << 5) + (n & 15))


def screen_is_hers(t):
    """While she dies in the castle: every sprite entry the hardware shows is one of hers (tile = her buffer's entry
    mapped into her body window
    (m5 28), in order, drawn with the Aria palette row that stands for its Fusion row), the tiles of her window are
    the graphics her pointers named a frame ago, and OBJ palette rows BODY_ROW (1; 6 before m5) and 5 are her two rows. Returns a list of what
    is wrong (empty = right).
    Integration (samus-weapons merged with samus-life): Fusion's OBJ row 1 is Aria's row 5 since stage 4's weapons
    (src/samus/weapons.c PAL_ROW1); samus-life alone showed her second dying row through row 15, her beam row. The
    palette row of every entry is now compared too."""
    bad = []
    oam = t.mem(0x07000000, 0x400)
    shown = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, i * 8)
        if (a0 & 0x300) != 0x200 and not (a0 == 0 and a1 == 0x1E0):
            shown.append((a0 & 0xFF00, a1 & 0xFE00, a2 & 0x3FF, (a2 >> 10) & 3, a2 >> 12))
    n = t.read(SB + 0x11EE, 8)
    hers = t.mem(SB + 0x0DE8, n * 8)
    want = []
    for i in range(n):
        a0, a1, a2 = struct.unpack_from("<HHH", hers, i * 8)
        want.append((a0 & 0xFF00, a1 & 0xFE00, body_map(a2 & 0x3FF), 0, {0: BODY_ROW, 1: 5}.get(a2 >> 12, 15)))
    if shown != want:
        bad.append("sprite entries shown %r, hers %r" % (shown[:6], want[:6]))
    if t.mem(0x05000200 + BODY_ROW * 32, 32) != t.mem(SB + 0x4D28, 32) or t.mem(0x05000200 + 5 * 32, 32) != t.mem(
            SB + 0x4D48, 32):
        bad.append("OBJ palette rows %d and 5 are not her two rows" % BODY_ROW)
    return bad


def tiles_are(t, gfx_prev):
    """Her tile window against the graphics the pointers of the frame before named (body halves, tiles 0 and 32)."""
    bad = 0
    for ptr, ln, tile in ((gfx_prev[1], gfx_prev[2], 0), (gfx_prev[3], gfx_prev[4], 32)):
        if ptr and 0 < ln <= 0x400:
            got, n, ft = b"", ln, tile          # the window is runs of sixteen tiles (m5 28)
            while n:
                room = (16 - (ft & 15)) * 32
                m = min(n, room)
                got += t.mem(0x06010000 + body_map(ft) * 32, m)
                n -= m
                ft += m >> 5
            bad += t.mem(ptr, ln) != got
    return bad


def statue_save(t, room_x):
    """A statue save in save room 0:14 through Aria's room-change request (as save_survival.aria_statue_save), but
    walking RIGHT until the hero's room x (room_x(t)) is at the statue: Samus turns and accelerates as Fusion makes
    her, so a fixed number of frames leaves her short of it (measured)."""
    ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
    entered, _ = t.until(600, C.A_ROOM, 32, "==", ptr)
    aria_wait_control(t, 1200)
    t.keys("RIGHT")
    for _ in range(120):
        if room_x(t) >= 118:
            break
        t.run(1)
    t.keys("none")
    t.run(40)
    t.press("UP", 4, 20)
    for _ in range(12):
        t.run(30)
        if t.read(C.A_LOCK, 8) != 0:
            t.press("A", 4, 20)
    return {"entered": entered, "control_after": aria_wait_control(t, 1200), "x": room_x(t)}


def her_x(t):
    return (t.read(SB + (F_SAMUS - 0x03000000) + 0x16, 16) >> 2) - 64


def zombie_hit(t, maxf=1500, walk=True):
    """From the 00-00 arrival: RIGHT for 300 frames (through the door into the zombies' corridor and a little way
    in), then stand until Aria takes something off the HP word. walk=False waits where she already stands, for a
    second hit. Returns (what was taken, frames waited) or (0, n)."""
    if walk:
        t.keys("RIGHT")
        t.run(300)
        t.keys("none")
    h0 = t.read(HP, 16)
    for i in range(maxf // 2):
        t.run(2)
        h = t.read(HP, 16)
        if h < h0:
            return h0 - h, 2 * i
    return 0, maxf


def reference_soma(base, out, P, plain=False):
    """R1: the same image with SOMA chosen. plain: R0, the image built WITHOUT the hero units (no patch of this unit
    in it), for the one thing the unit changes in Aria's own code path: the damage of a hit on Soma."""
    import sram_trace as T
    if plain:
        opts = C.base_opts(base) if base else {}
        img, info = C.build_variant("samus-life-plain" + C.base_suffix(base), units="aria", front_end=True,
                                    hero_screen=True, hero_units=False, start_arrival=START,
                                    start_arrival_samus=START, defines={"AOF_ARIA_TEST_EXIT_TARGET": LOOP_TARGET},
                                    **opts)
    else:
        img, info = _image(base, "samus-life",
                       {"SM_MUT_RAW_KEYS": 1} if mutation() == "raw-keys" else None)
    r = {}
    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
        t.cmd("reset")
        choose(t, 1)
        AS.wait_control(t, 900)
        t.run(60)
        if not plain:
            t.write(HP, 16, 57)
            r["hud"] = wait_hud(t, "57")
            t.shot(os.path.join(out, "R1-hud.png"))
            t.press("START", 4, 60)
            r["page"] = pause_page(t)
            t.shot(os.path.join(out, "R1-pause.png"))
            close_menu(t)
            t.keys("LEFT")
            t.run(20)
            t.write(HP, 16, t.read(MAXHP, 16))
        AS.walk_out(t, LOOP_TARGET)
        AS.wait_control(t, 900)
        t.run(30)
        r["zombie_damage"], r["zombie_wait"] = zombie_hit(t)
        t.shot(os.path.join(out, "R%d-hit.png" % (0 if plain else 1)))
    except Exception as e:  # noqa: BLE001
        P.append("R%d (Soma's reference): %r" % (0 if plain else 1, e))
    finally:
        t.close()
    return r


def reference_fusion(base, out, P):
    """R2: Fusion's own death of Samus on the station."""
    import sram_trace as T
    img, _info = C.build_variant("samus-life-native" + C.base_suffix(base), units="all",
                                 cold_boot_arrival="fusion:s1-west-tube", **(C.base_opts(base) if base else {}))
    rows = []
    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.cmd("reset")
        t.run(240)
        t.write(F_SAMUS + 0x12, 16, 0x10)             # facing right, as she will in the castle
        t.run(2)
        t.write(F_EQ, 16, 0)
        rows = dying_rows(t, 0x03000000)
        t.shot(os.path.join(out, "R2-end.png"))
    except Exception as e:  # noqa: BLE001
        P.append("R2 (Fusion's own death): %r" % e)
    finally:
        t.close()
    return rows


def her_death(t, upd, out, tag, native, P, want):
    """Her death from now (energy is 0 or about to be): what E and D assert. Returns the facts."""
    f = {}
    rows = dying_rows(t, SB)
    f["frames"], f["native_frames"] = len(rows), len(native)
    f["upd_during"] = "0x%08X" % t.read(P0)
    f["dying_flag"] = t.read(LIFE, 8)
    want(rows and t.read(P0) == upd, "%s: no death of her own (slot 0 update 0x%08X, %d dying frames)", tag,
         t.read(P0), len(rows))
    key = lambda r: (r["state"], r["gfx"], r["pal"])  # noqa: E731
    best = None
    for shift in (0, 1, -1):                         # her first dying frame against Fusion's first, second, or ...
        a, b = (rows[shift:], native) if shift >= 0 else (rows, native[-shift:])
        diff = [i for i in range(min(len(a), len(b))) if key(a[i]) != key(b[i])]
        if best is None or len(diff) < len(best[1]) or (len(diff) == len(best[1]) and abs(len(a) - len(b)) < best[2]):
            best = (shift, diff, abs(len(a) - len(b)))
    f["shift"], f["first_difference"], f["length_difference"] = best[0], best[1][:3], best[2]
    want(not best[1] and best[2] == 0 and rows and rows[-1]["over"],
         "%s: her death is not Fusion's own frame for frame: %d frames against %d (best shift %d: %d differences, "
         "first at %r)", tag, len(rows), len(native), best[0], len(best[1]), best[1][:3])
    if rows:
        dark = [r for r in rows[40:100]]
        white = [r for r in rows if r["state"][1] == 2]
        f["dark_lit"] = sorted({r["lit"] for r in dark})[:4] + sorted({r["lit"] for r in dark})[-2:]
        f["white_pixels"] = max([r["white"] for r in white] or [0])
        want(dark and all(40 <= r["lit"] <= 1200 for r in dark),
             "%s: the dark half of her death does not show her alone on black (lit pixels %r)", tag, f["dark_lit"])
        want(f["white_pixels"] > 30000, "%s: the second half never went white (%d white pixels)", tag,
             f["white_pixels"])
    return f


def samus_life(base=None):
    if base and C.base_missing(base):
        return C.base_unavailable(base)
    tag = "samus-life" + C.base_suffix(base)
    out = C.out_dir(tag)
    S = C.savelayout.load()
    owners, P = {}, []
    img, info = _image(base, "samus-life",
                       {"SM_MUT_RAW_KEYS": 1} if mutation() == "raw-keys" else None)
    upd = unit_symbol(info, "samus", "sm_update")
    run_img = mutate(img, info, out)
    res = {"base": base or "vanilla", "mutation": mutation()}

    def want(ok, msg, *a):
        if not ok:
            P.append(msg % a if a else msg)

    soma = res["R1"] = reference_soma(base, out, P)
    plain = res["R0"] = reference_soma(base, out, P, plain=True)
    want(plain.get("zombie_damage") and plain.get("zombie_damage") == soma.get("zombie_damage"),
         "R0/R1: a zombie takes %r off Soma without the hero units and %r with them (the DamagePlayer hook must leave "
         "Soma's damage alone)", plain.get("zombie_damage"), soma.get("zombie_damage"))
    native = reference_fusion(base, out, P)
    res["R2"] = {"frames": len(native), "phases": sorted({r["state"][1] for r in native}),
                 "white_pixels": max([r["white"] for r in native] or [0])}
    want(len(native) > 100 and native[-1]["over"], "R2: Fusion's own death was not measured (%d frames)", len(native))
    want(soma.get("hud", {}).get("number") == "57" and soma.get("zombie_damage", 0) > 0,
         "R1: Soma's reference was not measured: %r", {k: soma.get(k) for k in ("zombie_damage",)})
    soma_cells = set((soma.get("page") or {}).get("portrait", []))

    def figures(t):
        return {"energy": t.read(EQ, 16), "max": t.read(EQ + 2, 16), "missiles": t.read(EQ + 4, 16),
                "max_missiles": t.read(EQ + 6, 16), "bombs": t.read(EQ + 8, 8), "max_bombs": t.read(EQ + 9, 8),
                "hp_word": t.read(HP, 16), "mp_word": t.read(MP, 16), "maxhp_word": t.read(MAXHP, 16),
                "maxmp_word": t.read(MAXMP, 16), "soma_hp": t.read(VIS + B_HP, 16), "soma_mp": t.read(VIS + B_MP, 16),
                "soma_maxhp": t.read(VIS + B_MAXHP, 16), "soma_maxmp": t.read(VIS + B_MAXMP, 16)}

    def s1(t, ctx):
        f = {}
        choose(t, 0)
        fr = wait_her(t, upd)
        want(fr is not None, "S1: Samus never became the player")
        test_switch(t)
        soma_own = (t.read(VIS + B_HP, 16), t.read(VIS + B_MP, 16), t.read(VIS + B_MAXHP, 16),
                    t.read(VIS + B_MAXMP, 16))
        f["soma_own"] = soma_own
        # A: her figures on the HUD
        t.write(EQ, 16, 57)
        t.write(EQ + 4, 16, 7)
        t.write(EQ + 6, 16, 10)
        t.write(EQ + 8, 8, 3)
        t.write(EQ + 9, 8, 10)
        h = wait_hud(t, "57")
        f["A"] = {"hud": {k: h[k] for k in ("number", "missiles", "bombs")}, **figures(t)}
        t.shot(os.path.join(out, "A-hud.png"))
        want(h["number"] == "57" and h["number_entries"] == soma.get("hud", {}).get("number_entries"),
             "A: the HUD number is not drawn as Aria draws 57 for Soma: %r against %r", h["number_entries"],
             soma.get("hud", {}).get("number_entries"))
        want((f["A"]["hp_word"], f["A"]["mp_word"], f["A"]["maxhp_word"], f["A"]["maxmp_word"]) == (57, 7, 99, 10),
             "A: the HP and MP words are not her figures: %r", f["A"])
        want(h["missiles"] == "7" and h["bombs"] == "3", "A: the HUD's second row does not read 7 and 3: %r",
             h["rows"])
        # B: the pause screen
        blk0 = block(t)
        # a mix of her own equipment words, so the kit rows show letters and dashes side by side (restored below)
        eq = SB + (F_EQ - 0x03000000)
        kept = [t.read(eq + 0x0A + i, 8) for i in range(3)]
        for i, v in enumerate((0x0B, 0x0A, 0x24)):
            t.write(eq + 0x0A + i, 8, v)
        t.run(2)
        t.press("START", 4, 60)
        pg = pause_page(t)
        f["B"] = {k: pg[k] for k in ("dispcnt", "hp", "mp", "pb", "name", "plate", "kit", "stat_digits")}
        f["B"]["portrait_cells"] = sorted({"0x%04X" % c for c in pg["portrait"]})
        t.shot(os.path.join(out, "B-pause.png"))
        want(pg["hp"] == ["57", "99"] and pg["mp"] == ["7", "10"] and pg["pb"] == ["3", "10"],
             "B: the pause screen's figures are not hers: HP %r MP %r PB %r", pg["hp"], pg["mp"], pg["pb"])
        want(soma_cells and len(soma_cells) > 30 and not (set(pg["portrait"]) & soma_cells),
             "B: Soma's portrait cells are on her pause screen: %r", f["B"]["portrait_cells"][:6])
        want(pg["name"] != (soma.get("page") or {}).get("name") and pg["plate"] == (soma.get("page") or {}).get(
            "plate"), "B: the name plate still holds Soma's name tiles")
        # her portrait (2026-11-13): it is her own sprite, so what the page draws is compared with the frame
        # composed from the Fusion ROM itself (tools/fusion_sprite.py), pixel for pixel; the thirty-six cells point
        # at the panel's own tiles and name the palette row of her colours; that row is her live palette, which is
        # what makes the picture wear the suit she is in, over the page's own panel colour; and the row below the
        # picture keeps the panel, because three of its tiles are the page's "PB" label and the kit's marker
        rom = FS.load_rom()
        wanted = ["".join("%X" % v for v in row) for row in FS.box(rom)]
        bad = [i for i, (a, b) in enumerate(zip(pg["picture_rows"], wanted)) if a != b]
        f["B"]["picture"] = ["0x%04X" % c for c in pg["picture"]]
        f["B"]["picture_colours"] = pg["picture_colours"]
        f["B"]["picture_rows"] = pg["picture_rows"]
        f["B"]["picture_rows_wanted"] = wanted
        f["B"]["portrait_pal"] = ["0x%04X" % v for v in pg["portrait_pal"]]
        f["B"]["panel_colour"] = "0x%04X" % pg["panel_colour"]
        want(pg["picture"] == [(POR_PAL << 12) + t for t in PORTRAIT],
             "B: her portrait's cells are %r", f["B"]["picture"][:6])
        want(pg["portrait_gfx"] != (soma.get("page") or {}).get("portrait_gfx"),
             "B: the portrait's tiles still hold Soma's own graphics")
        want(not bad, "B: %d of the 48 rows of the picture are not her own sprite as the ROM holds it (first %r: "
             "%r wanted, %r drawn)", len(bad), bad[:4], wanted[bad[0]] if bad else "",
             pg["picture_rows"][bad[0]] if bad else "")
        want(len(pg["picture_colours"]) >= 12, "B: the picture uses %d colours (12 wanted: her own fourteen and the "
             "panel): %r", len(pg["picture_colours"]), pg["picture_colours"])
        want(pg["portrait_pal"][1] == pg["panel_colour"] and pg["panel_colour"] != 0,
             "B: the picture's background is 0x%04X, the page's own panel colour 0x%04X",
             pg["portrait_pal"][1], pg["panel_colour"])
        live = [t.read(SB + (F_PAL - 0x03000000) + i * 2, 16) for i in range(16)]
        f["B"]["samus_pal"] = ["0x%04X" % v for v in live]
        want(pg["portrait_pal"][2:] == live[2:] and len(set(live[2:])) >= 12,
             "B: her palette row holds %r, her own sprite's palette %r", f["B"]["portrait_pal"], f["B"]["samus_pal"])
        want(all(c == 0x1000 + PANEL_TILE for c in pg["below"]),
             "B: the row below the picture is %r (the panel wanted: its tiles are the page's own labels)",
             ["0x%04X" % c for c in pg["below"]])
        # the picture wears the suit she is in: Fusion sets her palette from gEquipment.suitMiscStatus every frame
        # (mf SamusUpdateGraphics), which this unit calls in the castle too. Her suit byte is put back afterwards.
        suit = SB + (F_SUIT - 0x03000000)
        was = t.read(suit, 8)
        f["B"]["suits"] = {}
        for bits in (0x00, 0x10, 0x20):
            t.write(suit, 8, (was & ~0x30) | bits)
            t.run(4)
            close_menu(t)
            t.press("START", 4, 60)
            row = [t.read(0x05000000 + POR_PAL * 32 + i * 2, 16) for i in range(16)]
            mine = ["0x%04X" % v for v in row[2:]]
            f["B"]["suits"]["0x%02X" % bits] = mine
            hers = ["0x%04X" % v for v in FS.palette(rom, SUIT_PAL[bits])[2:]]
            want(mine == hers, "B: in the suit 0x%02X her picture's colours are %r, Fusion's own for that suit %r",
                 bits, mine, hers)
        t.write(suit, 8, was)
        t.run(4)
        close_menu(t)
        t.press("START", 4, 60)
        pg = pause_page(t)
        # her kit in place of Soma's STR, CON, INT, LCK, ATT and DEF (2026-11-13): the twelve codes, the letters for
        # what her own words say is on, dashes for the rest, and no figure of his left in those rows
        words = [t.read(SB + (F_EQ - 0x03000000) + 0x0A + i, 8) for i in range(3)]
        f["B"]["words"] = ["0x%02X" % w for w in words]
        want(pg["kit"] == kit_wanted(words), "B: the kit rows of her pause screen read %r, her own words "
             "%r want %r", pg["kit"], f["B"]["words"], kit_wanted(words))
        want(not any(pg["stat_digits"]), "B: Soma's own figures are still in those rows: %r", pg["stat_digits"])
        want(pg["kit"][0] == "CHG WID --- WAV", "B: the beams her words name are not the ones shown: %r", pg["kit"])
        # the page's own cursor and toggle (2026-11-13): SELECT switches the ability under the marker, LEFT and RIGHT
        # walk it; Aria's page ignores all three (its own cursor is UP and DOWN)
        t.write(0x0203B000 + 0x40, 8, t.read(0x0203B000 + 0x40, 8) & ~2)   # the reload flag, clear before the toggle
        t.press("SELECT", 4, 20)                    # the marker starts on the first code, CHG
        pg2 = pause_page(t)
        after = t.read(eq + 0x0A, 8)
        # her shot's tiles are Fusion's, loaded for the beam she had: a switch must queue them again (CTL+0x40 bit 1),
        # or the shot keeps the old beam's look (the lead, 2026-11-13)
        f["B"]["reload_queued"] = (t.read(0x0203B000 + 0x40, 8) & 2) != 0
        want(f["B"]["reload_queued"], "B: switching a beam did not ask for her shot's graphics again (CTL+0x40 0x%02X)",
             t.read(0x0203B000 + 0x40, 8))
        t.press("RIGHT", 4, 16)
        t.press("SELECT", 4, 20)                    # the next one, WID
        pg3 = pause_page(t)
        f["B"]["toggled"] = {"beams": ["0x%02X" % after, "0x%02X" % t.read(eq + 0x0A, 8)],
                             "kit": [pg2["kit"][0], pg3["kit"][0]]}
        want(after == words[0] - 1 and pg2["kit"][0] == "--- WID --- WAV",
             "B: SELECT did not switch the first ability off: beams 0x%02X, row %r", after, pg2["kit"][0])
        want(t.read(eq + 0x0A, 8) == words[0] - 3 and pg3["kit"][0] == "--- --- --- WAV",
             "B: RIGHT then SELECT did not switch the second one off: beams 0x%02X, row %r",
             t.read(eq + 0x0A, 8), pg3["kit"][0])
        # what she owns, as MARS records it (PermanentUpgrades, Fusion IWRAM 0x0300003B, carried into the castle in
        # her swap buffer): an ability she does not own is not shown at all and SELECT cannot switch it on. Only the
        # MARS bases keep that record (the unit reads it under AOF_FUSION_MARS); on vanilla Fusion the page shows and
        # switches all twelve, and 0x0300003B is one of Fusion's own globals, so it is left alone here.
        if base:
            perm = SB + 0x3B
            kept_perm = [t.read(perm + i, 8) for i in range(3)]
            t.write(perm, 8, 0x0A)                  # of the beams, only WID and WAV are hers
            t.write(eq + 0x0A, 8, 0)                # and both are switched off
            t.run(2)
            pg4 = pause_page(t)
            t.press("LEFT", 4, 16)                  # back to the first code, CHG, which she does not own
            t.press("SELECT", 4, 20)
            f["B"]["unowned"] = {"row": pg4["kit"][0], "beams_after_select": "0x%02X" % t.read(eq + 0x0A, 8)}
            want(pg4["kit"][0].strip() == "---     ---" and t.read(eq + 0x0A, 8) == 0,
                 "B: the abilities she does not own are shown or can be switched on: %r", f["B"]["unowned"])
            for i, v in enumerate(kept_perm):
                t.write(perm + i, 8, v)
        for i, v in enumerate(kept):
            t.write(eq + 0x0A + i, 8, v)
        # Aria's own Soma keeps his page: his four stat rows still hold his figures (the letter tiles of her kit are
        # the tiles of his STR, CON, INT, LCK, ATT and DEF labels, so his page cannot be read for kit rows)
        want(any((soma.get("page") or {}).get("stat_digits") or []),
             "N: Aria's own Soma's page lost its own figures: %r", (soma.get("page") or {}).get("stat_digits"))
        closed = close_menu(t)
        t.keys("LEFT")                              # away from door 1
        t.run(30)
        t.keys("none")
        t.run(10)
        f["B"]["after"] = figures(t)
        want(closed and t.read(P0) == upd and (f["B"]["after"]["energy"], f["B"]["after"]["missiles"],
                                               f["B"]["after"]["bombs"]) == (57, 7, 3),
             "B: after the pause screen her figures changed: %r", f["B"]["after"])
        want((f["B"]["after"]["soma_hp"], f["B"]["after"]["soma_mp"], f["B"]["after"]["soma_maxhp"],
              f["B"]["after"]["soma_maxmp"]) == soma_own, "B: Soma's own values changed over the pause screen")
        b1 = block(t)
        want(b1[:B_HP] == blk0[:B_HP] and b1[B_MAXMP + 2:] == blk0[B_MAXMP + 2:],
             "B: Soma's block changed over the pause screen")
        t.shot(os.path.join(out, "B-after.png"))
        # F: what she collects
        item0 = t.read(ITEM0, 8)
        level0 = t.read(LEVEL, 8)
        t.write(GOLD, 32, 4242)
        t.write(EXP, 32, 77)
        t.write(ITEM0, 8, item0 + 1)
        t.write(MP, 16, t.read(MP, 16) + 2)         # a heart: Aria adds to the MP word
        t.run(2)
        m1 = t.read(EQ + 4, 16)
        t.write(MP, 16, t.read(MP, 16) + 5)
        t.run(2)
        m2 = t.read(EQ + 4, 16)
        t.write(HP, 16, t.read(HP, 16) + 20)        # a potion: Aria adds to the HP word
        t.run(2)
        e1 = t.read(EQ, 16)
        t.write(HP, 16, t.read(HP, 16) + 100)
        t.run(2)
        e2 = t.read(EQ, 16)
        t.write(MAXHP, 16, t.read(MAXHP, 16) + 12)  # a level-up: Aria adds to the max words and the level
        t.write(MAXMP, 16, t.read(MAXMP, 16) + 4)
        t.write(LEVEL, 8, level0 + 1)
        t.run(2)
        f["F"] = {"missiles": [m1, m2], "energy": [e1, e2], **figures(t)}
        want((m1, m2) == (9, 10), "F: a heart did not refill her missiles (to 9, then capped at 10): %r", (m1, m2))
        want((e1, e2) == (77, 99), "F: a potion did not heal her (to 77, then capped at 99): %r", (e1, e2))
        want((f["F"]["max"], f["F"]["maxhp_word"], f["F"]["max_missiles"], f["F"]["maxmp_word"]) == (99, 99, 10, 10)
             and (f["F"]["soma_maxhp"], f["F"]["soma_maxmp"]) == (soma_own[2] + 12, soma_own[3] + 4),
             "F: a level-up's maxima did not go to Soma: %r", f["F"])
        eq_before = bytes(t.read(EQ + i, 8) for i in range(0x0D))
        wf = AS.walk_out(t, LOOP_TARGET)
        chip = t.sram()
        live = slot_bytes(chip, S, 1)
        rec = (S.hero_view(chip, 0).get("records") or {}).get("samus")

        def slot16(b, o):
            return int.from_bytes(b[o:o + 2], "little")
        f["F"]["live_slot"] = {"gold": int.from_bytes(live[GOLD - PLAYER[0]:GOLD - PLAYER[0] + 4], "little"),
                               "exp": int.from_bytes(live[EXP - PLAYER[0]:EXP - PLAYER[0] + 4], "little"),
                               "item0": live[ITEM0 - PLAYER[0]], "level": live[LEVEL - PLAYER[0]],
                               "hp": slot16(live, B_HP), "mp": slot16(live, B_MP), "maxhp": slot16(live, B_MAXHP),
                               "maxmp": slot16(live, B_MAXMP)}
        f["F"]["record"] = rec and {"energy": slot16(rec, 0x10), "missiles": slot16(rec, 0x14), "bombs": rec[0x18]}
        ls = f["F"]["live_slot"]
        want(wf is not None, "F: the crossing out of 03-23 did not happen")
        want((ls["gold"], ls["exp"], ls["item0"], ls["level"]) == (4242, 77, item0 + 1, level0 + 1),
             "F: what she collected is not in Aria's live slot: %r", ls)
        want((ls["hp"], ls["mp"], ls["maxhp"], ls["maxmp"]) == (soma_own[0], soma_own[1], soma_own[2] + 12,
                                                                soma_own[3] + 4),
             "F: Aria's live slot does not hold Soma's own HP and MP (%r): %r", soma_own, ls)
        want(rec is not None and bytes(rec[0x10:0x1D]) == eq_before and f["F"]["record"]["energy"] == 99
             and f["F"]["record"]["missiles"] == 10, "F: her record does not hold her figures: %r", f["F"]["record"])
        fr = wait_her(t, upd)
        test_switch(t)
        t.run(4)
        f["F"]["arrived"] = {"gold": t.read(GOLD), **figures(t)}
        want(fr is not None and f["F"]["arrived"]["gold"] == 4242 and f["F"]["arrived"]["energy"] == 99
             and f["F"]["arrived"]["missiles"] == 10 and f["F"]["arrived"]["bombs"] == 3,
             "F: she did not arrive with her figures and Soma's gold: %r", f["F"]["arrived"])
        # G: the statue heals whoever saves
        t.write(EQ, 16, 30)
        t.write(EQ + 4, 16, 2)
        t.write(EQ + 8, 8, 1)
        t.run(4)
        sv = statue_save(t, her_x)
        t.run(30)
        test_switch(t)
        chip = t.sram()
        crec = (S.hero_view(chip, 0).get("records") or {}).get("samus")
        slot0 = slot_bytes(chip, S, 0)
        f["G"] = {"save": sv, **figures(t),
                  "record": crec and {"energy": slot16(crec, 0x10), "missiles": slot16(crec, 0x14),
                                      "bombs": crec[0x18]},
                  "slot": {"hp": slot16(slot0, B_HP), "mp": slot16(slot0, B_MP),
                           "gold": int.from_bytes(slot0[GOLD - PLAYER[0]:GOLD - PLAYER[0] + 4], "little")}}
        t.shot(os.path.join(out, "G-statue.png"))
        want((f["G"]["energy"], f["G"]["missiles"], f["G"]["bombs"]) == (99, 10, 10),
             "G: the statue did not fill her energy, missiles and power bombs: %r", f["G"])
        want(f["G"]["record"] == {"energy": 99, "missiles": 10, "bombs": 10},
             "G: the checkpoint's record does not hold her healed: %r", f["G"]["record"])
        want(S.checkpoint(chip, 0) is not None and f["G"]["slot"]["gold"] == 4242
             and (f["G"]["slot"]["hp"], f["G"]["slot"]["mp"]) == (soma_own[0], soma_own[1]),
             "G: Aria's committed slot does not hold Soma's own HP and MP and the gold: %r", f["G"]["slot"])
        # E: her death with no hit pending
        t.write(EQ, 16, 55)
        t.write(SB + (F_SAMUS - 0x03000000) + 0x12, 16, 0x10)
        t.run(2)
        t.write(EQ, 16, 0)
        f["E"] = her_death(t, upd, out, "E", native, P, want)
        t.shot(os.path.join(out, "E-over.png"))
        booted, _ = t.until(900, VISV + 4, 8, "==", 0)
        fr = wait_her(t, upd, 1500)
        f["E"]["after"] = {"booted": booted, "back": fr, "gold": t.read(GOLD), **figures(t),
                           "room": AS.facts(t)["cur_sector_room"]}
        t.shot(os.path.join(out, "E-restored.png"))
        want(booted and fr is not None and (f["E"]["after"]["energy"], f["E"]["after"]["missiles"],
                                            f["E"]["after"]["bombs"]) == (99, 10, 10)
             and f["E"]["after"]["gold"] == 4242, "E: the restore did not bring her back as saved: %r",
             f["E"]["after"])
        return f

    def s2(t, ctx):
        f = {}
        choose(t, 0)
        wait_her(t, upd)
        test_switch(t)
        AS.walk_out(t, LOOP_TARGET)
        fr = wait_her(t, upd)
        test_switch(t)
        want(fr is not None, "S2: she did not arrive in 00-00")
        t.write(EQ + 2, 16, 599)
        t.write(EQ, 16, 500)
        t.run(30)
        n0 = t.read(LIFE + 0x20)
        took, waited = zombie_hit(t)
        t.run(2)
        f["C"] = {"aria_damage": t.read(LIFE + 0x24, 16), "loss": t.read(VISV + 0x14, 16), "energy": t.read(EQ, 16),
                  "hp_word": t.read(HP, 16), "scaled": t.read(LIFE + 0x20) - n0, "dying": t.read(LIFE, 8),
                  "soma_takes": soma.get("zombie_damage"), "word_drop": took, "waited": waited}
        t.shot(os.path.join(out, "C-hit.png"))
        c = f["C"]
        want(c["energy"] < 500, "C: no zombie hit her in 00-00: %r", c)
        want(c["aria_damage"] == soma.get("zombie_damage") and c["scaled"] == 1
             and 500 - c["energy"] == max(1, (soma.get("zombie_damage") or 0) // 2) and c["hp_word"] == c["energy"]
             and c["dying"] == 0,
             "C: a zombie's hit (%r off Soma) did not cost her half of it: %r", soma.get("zombie_damage"), c)
        # D: a real hit that kills
        t.run(90)
        t.write(EQ, 16, 1)
        hit = None
        for _ in range(900):
            t.run(1)
            if t.read(EQ, 16) == 0 or t.read(P0) != upd:
                hit = t.frame()
                break
        f["D"] = {"hit_frame": hit, "upd": "0x%08X" % t.read(P0), "dying": t.read(LIFE, 8),
                  "pose": t.read(SB + (F_SAMUS - 0x03000000) + 1, 8), "hp_word": t.read(HP, 16)}
        # the screen, in the dark half (40 frames in) and in the white half (160 frames in); START in between must
        # not open the pause screen over her death
        t.press("START", 4, 6)
        f["D"]["state_after_start"] = t.read(C.A_MENU, 8)
        want(f["D"]["state_after_start"] == 1, "D: START during her death changed Aria's state to %d",
             f["D"]["state_after_start"])
        t.run(30)
        t.shot(os.path.join(out, "D-dying-dark.png"))
        wrong = screen_is_hers(t) if t.read(LIFE, 8) == 1 else ["she is not dying her own death"]
        g0 = [t.read(SB + (F_GFX - 0x03000000) + o, b) for o, b in ((0, 32), (4, 32), (8, 16), (0xC, 32), (0x10, 16))]
        t.run(1)
        nt = tiles_are(t, g0)
        wrong += ["%d of her two body tile runs differ from the graphics her pointers named" % nt] if nt else []
        t.run(119)
        t.shot(os.path.join(out, "D-dying-white.png"))
        wrong += screen_is_hers(t) if t.read(LIFE, 8) == 1 else ["she is not dying her own death (white half)"]
        f["D"]["screen"] = wrong
        rows = dying_rows(t, SB)
        f["D"]["frames_after_shots"] = len(rows)
        f["D"]["upd_at_end"] = "0x%08X" % t.read(P0)
        want(hit is not None and f["D"]["dying"] == 1 and f["D"]["pose"] == POSE_DYING and not wrong
             and t.read(P0) == upd and rows and rows[-1]["over"],
             "D: a killing hit did not start her own death (Fusion's dying pose, her update, only her on screen): %r",
             f["D"])
        booted, _ = t.until(900, VISV + 4, 8, "==", 0)
        fr = wait_her(t, upd, 1500)
        f["D"]["after"] = {"booted": booted, "back": fr, **figures(t)}
        t.shot(os.path.join(out, "D-restored.png"))
        want(booted and fr is not None and f["D"]["after"]["energy"] == 99,
             "D: no restore after her death: %r", f["D"]["after"])
        return f

    def s3(t, ctx):
        """S3, the suits as her defence (2026-11-13): the same zombies' corridor, one hit in each of the three suit
        states. Aria's own hit on the player is 2 * ATK - DEF (cvaos sub_08021654, the plain path while the player's
        resist mask is 0, which the session checks), so the first hit -- in no suit, where her defence equals Soma's
        own at level 1 -- gives 2 * ATK, and what each suit must then leave follows from Aria's own formula, not
        from any record of ours. Her suit byte is Fusion's own gEquipment.suitMiscStatus."""
        f = {}
        choose(t, 0)
        wait_her(t, upd)
        test_switch(t)
        AS.walk_out(t, LOOP_TARGET)
        fr = wait_her(t, upd)
        test_switch(t)
        want(fr is not None, "S3: she did not arrive in 00-00")
        t.write(EQ + 2, 16, 599)
        suit = SB + (F_SUIT - 0x03000000)
        f["soma_def"] = t.read(ARIA_DEF, 16)
        f["resist"] = t.read(ARIA_RESIST, 16)
        f["hits"] = {}
        want(f["resist"] == 0, "S3: the player's resist mask is 0x%04X, so Aria's halved path may be running and "
             "these figures cannot be read straight off", f["resist"])
        for k, bits in enumerate(SUITS):
            t.write(suit, 8, (t.read(suit, 8) & ~0x30) | bits)
            t.write(EQ, 16, 500)
            t.run(4)
            took, waited = zombie_hit(t, walk=(k == 0))
            t.run(2)
            f["hits"]["0x%02X" % bits] = h = {
                "aria_damage": t.read(LIFE + 0x24, 16), "defence": t.read(LIFE + 0x27, 8),
                "suit_byte": "0x%02X" % t.read(suit, 8),
                "loss": 500 - t.read(EQ, 16), "hp_word": t.read(HP, 16), "word_drop": took, "waited": waited}
            want(h["defence"] == HER_DEF[bits],
                 "S3: in the suit 0x%02X her hit was taken through defence %r (%d wanted)",
                 bits, h["defence"], HER_DEF[bits])
            want(h["loss"] > 0, "S3: no zombie hit her in the suit 0x%02X: %r", bits, h)
        t.shot(os.path.join(out, "S3-suits.png"))
        # m5 (2026-11-13, the lead: "Samus is not immobilized during cutscenes"). Aria holds the player through
        # its own sequences with SetPlayerInput (cvaos 0x080009A0), which zeroes the player's own key words and
        # sets A_LOCK; Aria's own hero reads those words and stands still. Hers must too, or Aria's sequences --
        # a conversation, a warp, a save -- wait for a hero who has walked away. Judged on a real hold: the save
        # statue of room 0:14, RIGHT held from the moment UP is pressed.
        f["hold"] = {}
        ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
        t.until(600, C.A_ROOM, 32, "==", ptr)
        aria_wait_control(t, 1200)
        t.keys("RIGHT")
        for _ in range(120):
            if her_x(t) >= 118:
                break
            t.run(1)
        t.keys("none")
        t.run(40)
        t.press("UP", 4, 2)
        held, keys = [], set()
        t.keys("RIGHT")                                # held, and A is left alone so the hold lasts
        for _ in range(150):
            t.run(1)
            if t.read(C.A_LOCK, 8):
                held.append(her_x(t))
                keys.add(t.read(SB + (0x030011E8 - 0x03000000), 16))
        t.keys("none")
        t.run(10)
        for _ in range(12):                            # then let the save finish
            t.run(30)
            if t.read(C.A_LOCK, 8) != 0:
                t.press("A", 4, 20)
        f["hold"] = {"frames": len(held), "x": [held[0], held[-1]] if held else None,
                     "keys": sorted("0x%04X" % v for v in keys)}
        t.shot(os.path.join(out, "S3-hold.png"))
        want(f["hold"]["frames"] > 0, "S3: Aria never held the player at the statue, so the hold is unjudged: %r",
             f["hold"])
        want(f["hold"]["x"] and f["hold"]["x"][0] == f["hold"]["x"][1],
             "S3: with RIGHT held she moved from %r to %r while Aria held the player; Aria's own hero stands "
             "still through its own sequences", (f["hold"]["x"] or [None])[0], (f["hold"]["x"] or [0, None])[1])
        want(all(int(v, 16) & 0x10 == 0 for v in f["hold"]["keys"] or ["0x0010"]),
             "S3: her update was handed %r while Aria held the player; RIGHT (0x10) must not reach it",
             f["hold"]["keys"])
        bare = f["hits"].get("0x00") or {}
        if bare.get("aria_damage"):
            twice_atk = bare["aria_damage"] + HER_DEF[0]        # Aria's own 2 * ATK for these zombies
            f["twice_atk"] = twice_atk
            for bits in SUITS[1:]:
                h = f["hits"].get("0x%02X" % bits) or {}
                d = max(1, twice_atk - HER_DEF[bits])
                want(h.get("aria_damage") == d and h.get("loss") == max(1, d // 2),
                     "S3: in the suit 0x%02X the hit was %r for a loss of %r; Aria's own formula for her defence "
                     "%d against these zombies (2 * ATK = %d) gives %d, half of it %d",
                     bits, h.get("aria_damage"), h.get("loss"), HER_DEF[bits], twice_atk, d, max(1, d // 2))
            # these zombies hit for 2 * ATK = 18, so every suited hit reaches Aria's own floor of 1: the order can
            # only be judged as "no suit takes less than a worse one", and the figures above are what proves each.
            # The two suits are independent and equal, so one alone must give what the other alone gives.
            want(f["hits"]["0x10"]["defence"] == f["hits"]["0x20"]["defence"]
                 and f["hits"]["0x10"]["loss"] == f["hits"]["0x20"]["loss"],
                 "S3: Varia alone and Gravity alone are not worth the same: %r", f["hits"])
            want(f["hits"]["0x30"]["defence"] - HER_DEF[0] == (f["hits"]["0x10"]["defence"] - HER_DEF[0])
                 + (f["hits"]["0x20"]["defence"] - HER_DEF[0]),
                 "S3: the two suits together are not the sum of the two apart: %r", f["hits"])
            want(all(f["hits"]["0x%02X" % b]["loss"] <= bare["loss"] for b in SUITS[1:])
                 and f["hits"]["0x30"]["loss"] < bare["loss"],
                 "S3: the suits did not each take at least as much off the hit: %r", f["hits"])
        return f

    run = Run(out, S, owners, P)
    blank = bytes([0xFF]) * S.chip_size
    for name, body in (("1", s1), ("2", s2), ("3", s3)):
        try:
            res["s" + name], _chip = run(tag + "-" + name, run_img, info, blank, body)
        except Exception as e:  # noqa: BLE001
            P.append("session %s: %r" % (name, e))
    res["ownership"] = owners
    res["problems"] = P
    return not P, res


CHECKS = {"samus-life": samus_life, "samus-life-mars": lambda: samus_life("mars"),
          "samus-life-mars-demo": lambda: samus_life("mars-demo")}
