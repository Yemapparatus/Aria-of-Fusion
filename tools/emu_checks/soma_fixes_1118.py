"""The lead's second playtest notes of 2026-11-18, the batch built in one piece (docs/design/m8-soma-mode.md 55).

soma-fixes-1118  The playtest image (as soma-ledge builds it). One tracer session on a blank chip:
  journey   New as SOMA, Mina's question, Yes, the station (soma_walker.to_station); Main Deck room 8 (a recharge
            room, 12 x 8 blocks of air) loaded through its door. Every step is in that room (the ship's room is no
            place for it: a hop there boards the ship).
  recharge  First (the pokes below are near its pad): HP 100, MP 20; he walks to the energy-and-ammunition pad (block
            11) and stops; its box (banner type 16, Samus without missiles) reads "HP and MP refilled" (src/soma/
            pickups.c soma_pk_render), centred (round 6's batch: its MARS tag is (224 - its width) / 2 by Fusion's
            glyph widths), and his HP and MP are his maxima. Then he walks back to block 8.
  swing     src/soma/soma.c swing_clip sets Fusion's action before each of its three points when he is crouched
            (ClipdataProcess clears it each call, so before only the top point acted): a shot block (clip 0x50) put
            one block ahead at floor
            level, and one two blocks ahead, are broken by one crouched swing (DOWN, then B); a shot block at head
            height by a standing swing (its top point, which alone acts standing, as before).
  hop       The Buer hop (soma.c hop_begin): Buer (blue soul 4) put in his record and in combat.c's Guard, MP 80.
            DOWN, then R: he rises in the slide's one-block body, the rise 40-46 px (Samus's bomb bounce, 42.75 px by
            mf SamusBombBounce), the wheels on after it (Guard +0 1), Aria's two Buer songs started (sound.c: the last
            id 0x92, two started). Then a lidded pocket built in RAM beside him (the station's kind, m8-soma-mode.md 16):
            a ceiling over him three blocks above the floor, a one-block hole on his right one block under it, a wall
            under the hole: DOWN, R with RIGHT held: he lands in the hole, crouched under its lid. An A jump with RIGHT
            from the same place does not get in (the control: his upright body meets the ceiling first).

The third notes (2026-11-19, m8-soma-mode.md 56) added to the same session:
  swing     a standing swing also breaks shot blocks at floor level and waist height (all three points act).
  hop       R in a crouch with the wheels out puts them away (Guard +0 not 1) and he does not hop; R standing then
            turns them on and off.
  recharge  the box's second line is blank (Fusion showed old characters there with a one-line text).
  panther   Black Panther (blue soul 3) at block 9 of the lower floor, a column of two speed booster blocks (clip
            0x58) two blocks to his left: R+LEFT 45 frames breaks both.
  wet       the room given water 40 px over his feet (soma-water's way): R with the Giant Bat does nothing (Guard +0
            0, Bat phase 0), R+LEFT with the panther walks (< 40 px in 20 frames). Round 5 (the lead, 2026-11-20):
            with Skula equipped (his record's yellow byte and struct Water +0) R+RIGHT with the panther dashes (on, 60
            px or more in 20 frames). Round 6's batch (the lead, 2026-11-21, m8-soma-engine-r6.md 13): Buer's hop
            (DOWN, then R): none in water without Skula, one (30 px or more) with it.
  pillar    Sector 2 room 11 (Fusion's door load): put on its waiting pillar (sprite 0xA7), Buer on: the pillar is
            extending (pose 2) and solid (SSC_SOLID) within 60 frames.
  slide     (round 5, the lead, 2026-11-20: "Make slide break beam-breakable blocks") Main Deck room 8:
            in a corridor laid in its clip, a single shot block 2 blocks to his left in his low body's row: DOWN+A slides
            through it, broken; the control, a speed booster block (0x58) there: not broken, he stops at it.
  pause     (round 5, the lead, 2026-11-20) a jump, START on the frame he lands: his landing sound (187) frozen by the
            pause on Fusion's group 2 (the case); DOWN in his menu starts its cursor sound (0xF1) on group 5, which
            plays (sound.c: one started, none lost); B back to play.

Round 6's playtest batch (lane E, docs/design/m8-soma-engine-r6.md 14; the lead, 2026-11-21: "Main Deck banner colors
messed up when I killed a zombie with it still on screen", "The Auxillary Power station banner turned a weird color when
I did a Hippogryph bonk while it was on screen"):
  banner    a door warp into Main Deck room 7 through its door 14 (a door that shows the area's name: type bit 6), whose
            location banner (sprite slot 0, PSPRITE_AREA_BANNER) Fusion loads into graphics slot 7 (the room's set has
            none); while it shows, a ceiling laid 3 blocks over his head and UP+L (the Hippogryph given): the bonk's
            pieces take a slot other than the banner's (or none), and the banner's palette row and first tile rows stay
            as they were through it.

Mutations (SOMA_FIXES_MUTATE, each a define of the unit; each must make the check fail):
  caa       SOMA_MUT_SWING_CAA_ONCE: the action set once a frame, as before: swing fails.
  hop       SOMA_MUT_NO_HOP: no hop: hop fails.
  sound     SOMA_SND_MUT_BUER: Buer silent: hop fails (its songs).
  recharge  SOMA_MUT_RECHARGE_TEXT: Fusion's own text: recharge fails.
  top       SOMA_MUT_SWING_TOP_ONLY: standing, only the top point acts: swing fails.
  roff      SOMA_MUT_BUER_R_OFF: R in a crouch hops with the wheels out: hop fails.
  wet       SOMA_MUT_WET_SOULS: the bat and the panther work in water: wet fails.
  ghostwet  SOMA_MUT_GHOST_WET: the Giant Ghost comes out and stays out in water without Skula (lane PB, the lead's
            2026-11-24 note): wet fails.
  oneline   SOMA_MUT_RECHARGE_ONE_LINE: the recharge text on one line: recharge fails.
  left      SOMA_MUT_RECHARGE_LEFT: the recharge text 8 px from the left, as before round 6's batch: recharge fails.
  pillar    SOMA_MUT_BUER_NO_PILLAR: the wheels leave pillars alone: pillar fails.
  panther   SOMA_MUT_PANTHER_SHORT: the dash's probe 1 px past his edge: panther fails.
  skula     SOMA_MUT_PANTHER_NO_SKULA: Skula does not free the panther in water (round 5): wet fails.
  slide     SOMA_MUT_SLIDE_NO_BLOCKS: the slide breaks nothing, as before (round 5): slide fails.
  menusnd   SOMA_MUT_MENU_SND_GROUP2: his menu's sounds on his movement's group, as before (round 5): pause fails.
  banner    SOMA_MUT_BANNER_SLOT: the banner's slot counts as free, as before (round 6's batch): banner fails.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import soma_walker as SW
from .soma_quarantine_bay import build_image

import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"caa": "SOMA_MUT_SWING_CAA_ONCE", "hop": "SOMA_MUT_NO_HOP", "sound": "SOMA_SND_MUT_BUER",
               "recharge": "SOMA_MUT_RECHARGE_TEXT", "top": "SOMA_MUT_SWING_TOP_ONLY", "roff": "SOMA_MUT_BUER_R_OFF",
               "wet": "SOMA_MUT_WET_SOULS", "oneline": "SOMA_MUT_RECHARGE_ONE_LINE", "left": "SOMA_MUT_RECHARGE_LEFT",
               "pillar": "SOMA_MUT_BUER_NO_PILLAR", "panther": "SOMA_MUT_PANTHER_SHORT",
               "skula": "SOMA_MUT_PANTHER_NO_SKULA", "menusnd": "SOMA_MUT_MENU_SND_GROUP2",
               "slide": "SOMA_MUT_SLIDE_NO_BLOCKS", "banner": "SOMA_MUT_BANNER_SLOT", "ghostwet": "SOMA_MUT_GHOST_WET"}
BANNER_DOOR = (0, 14)                    # Main Deck door 14: into room 7, type 0x53 (bit 6: its name shown)
AREA_BANNER = 0x1D                       # mf PSPRITE_AREA_BANNER
BK = 0x03006D80                          # bonk.c struct Bonk: +0 on, +3 its graphics slot plus one, +0xC made


def banner_slot(t):
    sp = bytes(t.mem(SPRITES, 0x38))
    return sp[0x1F] if (sp[0] & 1) and sp[0x1D] == AREA_BANNER else None


def banner(t, out, want):
    """Round 6's batch: the bonk's pieces stand aside while a location banner shows from their slot."""
    r = {}
    SW.warp(t, *BANNER_DOOR)
    r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
    s_ = None
    for f in range(120):
        s_ = banner_slot(t)
        if s_ is not None:
            break
        t.run(1)
    r["banner_slot"] = s_
    want(s_ == 7, "banner: no location banner from graphics slot 7 in Main Deck room 7: %r", r)
    if s_ is None or s_ > 7:
        return r
    pal = 0x05000200 + 32 * (8 + s_)
    tiles = 0x06010000 + 32 * (0x200 + 0x40 * s_)
    pal0, tiles0 = bytes(t.mem(pal, 32)), bytes(t.mem(tiles, 32 * 64))
    t.write(ABIL, 8, t.read(ABIL, 8) | 0x10)              # the Hippogryph (ability soul 4)
    x, y = pos(t)
    c, fr = x // 64, (y - 4) // 64
    lid = fr - 4                                          # 3 blocks over his head (his body is two rows)
    solid = t.read(clip_addr(t, c, fr + 1), 16)
    cells = [(cx, lid) for cx in range(c - 2, c + 3)]
    old = {xy: t.read(clip_addr(t, *xy), 16) for xy in cells}
    for xy in cells:
        if not old[xy]:
            t.write(clip_addr(t, *xy), 16, solid)
    made0 = t.read(BK + 0x0C, 8)
    t.keys("UP")
    t.run(2)
    t.keys("UP+L")
    t.run(2)
    t.keys("none")
    seen, changed = [], []
    for f in range(50):
        t.run(1)
        bk = bytes(t.mem(BK, 16))
        if bk[0]:
            seen.append(bk[3])
        if banner_slot(t) == s_ and (bytes(t.mem(pal, 32)) != pal0 or bytes(t.mem(tiles, 32 * 64)) != tiles0):
            changed.append(f)
        if f == 6:
            t.shot(os.path.join(out, "B-banner-bonk.png"))
    for xy, v in old.items():
        t.write(clip_addr(t, *xy), 16, v)
    t.run(60)
    r.update(bonks=t.read(BK + 0x0C, 8) - made0, bk_slots=sorted(set(seen)), changed=changed[:6], lid=lid,
             still=banner_slot(t))
    want(r["bonks"] == 1, "banner: no bonk under the laid ceiling: %r", r)
    want(s_ + 1 not in r["bk_slots"], "banner: the bonk's pieces took the banner's graphics slot %d: %r", s_, r)
    want(not changed, "banner: the banner's palette row or tiles changed while it showed (frames %r)", changed[:6])
    return r
def land_pause(t, img, out, want):
    """Round 5 (the lead, 2026-11-20: "If you access the pause menu in Soma's landing pose, the sound doesn't work";
    m8-soma-engine-r5.md 9): a jump, START on the frame he lands (his landing sound, Aria's 187, still playing on
    Fusion's group 2, which the pause freezes: the reference that the case is the lead's), then DOWN in his menu: its
    sound (Aria's 0xF1) starts (sound.c's count of sounds started up one, none lost) on group 5, Fusion's pause sounds'
    group, which plays it; B back to play."""
    rom = open(img, "rb").read()

    def track(g):
        o = TRACK_TABLE - 0x08000000 + 12 * g
        return int.from_bytes(rom[o:o + 4], "little")
    r = {}
    t.keys("none")
    t.run(30)
    t.keys("A")
    t.run(12)
    t.keys("none")
    for _ in range(120):
        t.run(1)
        if t.read(GROUNDED, 8):
            break
    t.keys("START")
    t.run(2)
    t.keys("none")
    t.run(60)
    g2 = track(2)
    r["frozen"] = {"hdr": t.read(g2 + 0x10, 32), "flags": t.read(g2, 8), "paused": t.read(g2 + 0x1E, 8),
                   "last": t.read(SND + 0xA6, 16), "sub": t.read(SUBMODE, 16)}
    n0, lost0 = t.read(SND + 0xA0, 16), t.read(SND + 0xA3, 8)
    g5 = track(5)
    flags = []
    t.keys("DOWN")
    for f in range(12):
        if f == 2:
            t.keys("none")
        t.run(1)
        flags.append(t.read(g5, 8))
    r["press"] = {"started": t.read(SND + 0xA0, 16) - n0, "lost": t.read(SND + 0xA3, 8) - lost0,
                  "last": t.read(SND + 0xA6, 16), "g5_hdr": t.read(g5 + 0x10, 32), "g5_flags": flags}
    t.shot(os.path.join(out, "P-menu.png"))
    t.keys("B")
    t.run(2)
    t.keys("none")
    back = None
    for f in range(120):
        t.run(1)
        if t.read(SUBMODE, 16) == 2:
            back = f
            break
    r["back"] = back
    fz, pr = r["frozen"], r["press"]
    want(fz["sub"] != 2 and fz["hdr"] == SND + 16 * 2 and fz["flags"] & 2 and fz["paused"] & 1 and fz["last"] == 187,
         "pause: his landing sound was not playing and frozen by the pause on group 2 (the case the check is for): "
         "%r", fz)
    want(pr["started"] == 1 and pr["lost"] == 0 and pr["last"] == 0xF1 and pr["g5_hdr"] == SND + 16 * 5
         and any(f & 2 for f in pr["g5_flags"]), "pause: his menu's cursor sound did not start on group 5 and play: %r",
         pr)
    want(back is not None, "pause: B did not return to play")
    return r


TRACK_TABLE = 0x080A8CDC                 # mf sMusicTrackDataRom (symbols.txt; Fusion's half is not moved), 8 x 12 B
SND = 0x030062C0                         # sound.c: 16 B a group's header copy; +0xA0 started, +0xA3 lost, +0xA6 last
GROUNDED = 0x03006002                    # soma.c struct SomaState +2
SUBMODE = 0x03000BE0                     # mf gSubGameMode1: 2 in play
CLIP = (0x0300009C, 0x030000A0)          # gBackgroundsData.pClipDecomp, .clipdataWidth
SHOT_BLOCK = 0x50
SPEED_BLOCK = 0x58                       # mf behaviour SPEED_BOOST_BLOCK_NO_REFORM (the MARS ROM's behaviour table)
REC = 0x0203E800
BLUE = REC + 0x10 + 0x0E                 # Aria's player block +0x0E: the blue soul equipped
BLUE_OWN = REC + 0x10 + 0xF8             # the blue souls' owned nibbles
BUER = 4
GUARD = 0x030061C4                       # combat.c struct Guard: +0 on, +1 blue soul
HOP = 0x030066A0                         # soma.c: +0 on, +1 off the ground, +2 hops
MOVE = 0x03006023                        # SomaState +0x23: 0 standing, 1 crouched, 2 slide (the hop's body)
SND_STARTED, SND_LAST = 0x03006360, 0x03006366
SONG_BUER2 = 0x92
BAT, PANTHER = 2, 3                      # blue souls: the Giant Bat, Black Panther
GHOST = 6                                # blue soul: the Giant Ghost (lane PB, 2026-11-24)
WET = 0x03006392                         # soma.c struct Water +2: his lower probe in a liquid
WATER_YELLOW = 0x03006390                # soma.c struct Water +0: his yellow soul (combat.c sc_resolve)
YELLOW = REC + 0x10 + 0x0F               # Aria's player block +0x0F: the yellow soul equipped
YELLOW_OWN = REC + 0x10 + 0x112          # the yellow souls' owned nibbles (cvaos yellowSoulInventory)
SKULA = 2
BAT_PHASE = 0x03006380                   # soma.c struct Bat +0 phase (0: not a bat)
ROOM_ENTRY = 0x030000A4                  # gCurrentRoomEntry: +1 bg0Prop, +0x12 effectY, +0x14 damagingEffect
EFFECT_Y = 0x03000044                    # gEffectYPosition
SPRITES, PILLAR = 0x03000140, 0xA7       # mf gSpriteData (0x38 each); PSPRITE_PILLAR
SOMA_S = 0x03006000                      # soma.c struct SomaState: +4 x, +8 y, +0x10 vy (sub-pixels << 8)
F_DIR = 0x03001256                       # gSamusData.direction
TILE_CLIP_PTRS = 0x03004DDC              # mf gTilemapAndClipPointers: +8 pClipBehaviors (u16 a clip value)
ABIL = SOMA_S + 0x22                     # SomaState +0x22: his ability bits (bit 1 the slide)


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def pos(t):
    return t.read(SW.F_X, 16), t.read(SW.F_Y, 16)


def press(t, held, extra, frames):
    t.keys(held + "+" + extra if held else extra)
    t.run(1)
    t.keys(held or "none")
    t.run(frames)


def swing(t, want):
    r = {}
    x, y = pos(t)
    c = (x // 4 + 6) // 16 + 1                   # the first block ahead of his front (he faces right)
    row = (y - 4) // 64                          # floor level: the row over his feet
    cells = {"floor1": (c, row), "floor2": (c + 1, row), "head": (c, row - 2)}
    before = {k: t.read(clip_addr(t, *v), 16) for k, v in cells.items()}
    want(all(v == 0 for v in before.values()), "swing: the cells ahead are not air: %r", before)
    for k in ("floor1", "floor2"):
        t.write(clip_addr(t, *cells[k]), 16, SHOT_BLOCK)
    t.keys("DOWN")
    t.run(12)
    press(t, "DOWN", "B", 44)
    t.keys("none")
    t.run(20)
    r["crouched"] = {k: t.read(clip_addr(t, *cells[k]), 16) for k in ("floor1", "floor2")}
    t.write(clip_addr(t, *cells["head"]), 16, SHOT_BLOCK)
    press(t, "", "B", 44)
    t.run(10)
    r["standing_head"] = t.read(clip_addr(t, *cells["head"]), 16)
    low = {"floor": (c, row), "waist": (c, row - 1)}        # 2026-11-19: a standing swing acts at all three points
    for v in low.values():
        t.write(clip_addr(t, *v), 16, SHOT_BLOCK)
    press(t, "", "B", 44)
    t.run(10)
    r["standing_low"] = {k: t.read(clip_addr(t, *v), 16) for k, v in low.items()}
    for v in low.values():
        t.write(clip_addr(t, *v), 16, 0)
    want(0 in r["standing_low"].values(), "swing: a standing swing broke no block below head height: %r", r)
    for v in cells.values():
        t.write(clip_addr(t, *v), 16, 0)
    r["cells"] = cells
    want(r["crouched"] == {"floor1": 0, "floor2": 0}, "swing: a crouched swing left blocks at floor level: %r", r)
    want(r["standing_head"] == 0, "swing: a standing swing left the block at head height (its top point, as always): %r", r)
    return r


def give_buer(t):
    t.write(BLUE_OWN + BUER // 2, 8, t.read(BLUE_OWN + BUER // 2, 8) | (1 << (4 * (BUER & 1))))
    t.write(BLUE, 8, BUER)
    t.write(GUARD + 1, 8, BUER)
    t.write(SW.SOMA_MP, 16, 80)


def hop_free(t, out, want):
    r = {}
    t.keys("DOWN")
    t.run(12)
    s0, y0 = t.read(SND_STARTED, 16), t.read(SW.F_Y, 16)
    t.keys("DOWN+R")
    ys, moves, songs = [], set(), None
    for f in range(90):
        if f == 1:
            t.keys("DOWN")
        t.run(1)
        ys.append(t.read(SW.F_Y, 16))
        moves.add(t.read(MOVE, 8))
        if f == 2:
            songs = {"started": t.read(SND_STARTED, 16) - s0, "last": t.read(SND_LAST, 16)}
        if f == 12:
            t.shot(os.path.join(out, "H-1-hop.png"))
    t.keys("none")
    r["rise_px"] = (y0 - min(ys)) / 4
    r["landed"] = ys[-1] == y0
    r["moves_in_air"] = sorted(moves)
    r["hops"] = t.read(HOP + 2, 8)
    r["wheels_on"] = t.read(GUARD, 8)
    r["songs"] = songs
    want(r["hops"] == 1 and 40 <= r["rise_px"] <= 46 and r["landed"], "hop: DOWN, R did not rise 40-46 px and land: %r",
         r)
    want(2 in moves, "hop: not in the slide's body: %r", r)
    want(r["wheels_on"] == 1, "hop: Buer's wheels did not stay on: %r", r)
    want(r["songs"]["started"] >= 2 and r["songs"]["last"] == SONG_BUER2, "hop: Buer's songs not started: %r", r)
    # 2026-11-19: R in a crouch with the wheels on puts them away, and he does not hop
    t.run(20)
    t.keys("DOWN")
    t.run(12)
    hops0 = t.read(HOP + 2, 8)
    press(t, "DOWN", "R", 30)
    r["crouch_R"] = {"wheels": t.read(GUARD, 8), "hops": t.read(HOP + 2, 8) - hops0, "move": t.read(MOVE, 8)}
    t.keys("none")
    t.run(20)
    want(r["crouch_R"]["wheels"] != 1 and r["crouch_R"]["hops"] == 0,
         "hop: R in a crouch with the wheels on did not put them away without a hop: %r", r)
    # R standing turns them on and off (Buer's own rule, unchanged)
    press(t, "", "R", 30)
    r["wheels_after_standing_R"] = t.read(GUARD, 8)
    press(t, "", "R", 30)
    r["wheels_after_second_R"] = t.read(GUARD, 8)
    want(r["wheels_after_standing_R"] == 1 and r["wheels_after_second_R"] != 1,
         "hop: R standing did not turn Buer's wheels on and then off: %r", r)
    return r


def pillar(t, out, want):
    """2026-11-19: Buer's wheels set off Fusion's pillar (sprite 0xA7) as a bomb does. Sector 2 room 11 (loaded by
    Fusion from its door, read from the image), its pillar waiting (pose 1, no collision); he is put on its place
    (Fusion's x and y and the unit's own), Buer on with R: within 60 frames it is extending (pose 2) and solid
    (SSC_SOLID), what mf PillarIdle does on a bomb's touch."""
    r = {}
    rom = fusion_base.rom("mars")
    door = next(d for d in fusion_doors.doors(rom, 2) if d["room"] == 11)
    SW.warp(t, 2, door["index"])
    t.run(20)

    def pil():
        for i in range(24):
            s = bytes(t.mem(SPRITES + 0x38 * i, 0x38))
            if s[0] & 1 and s[0x1D] == PILLAR:
                return {"x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "pose": s[0x24], "ssc": s[0x25]}
        return None
    r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
    r["before"] = q = pil()
    want(q is not None and q["pose"] == 1 and q["ssc"] == 0, "pillar: no waiting pillar in 2/11: %r", r)
    if q is None:
        return r
    t.write(SW.F_X, 16, q["x"])
    t.write(SW.F_Y, 16, q["y"] - 8)
    t.write(SOMA_S + 4, 32, q["x"] << 8)
    t.write(SOMA_S + 8, 32, (q["y"] - 8) << 8)
    t.write(SOMA_S + 0x10, 32, 0)
    t.run(30)
    give_buer(t)
    t.write(GUARD, 8, 0)
    t.run(3)
    press(t, "", "R", 60)
    r["wheels"] = t.read(GUARD, 8)
    r["after"] = a = pil()
    t.shot(os.path.join(out, "P-pillar.png"))
    want(a is not None and a["pose"] == 2 and a["ssc"] == 1, "pillar: Buer's wheels did not set off the pillar: %r", r)
    return r


def panther(t, out, want):
    """2026-11-19: Black Panther's dash breaks a speed booster column ahead of it. On Main Deck room 8's lower floor
    (feet row 10), put at block 9; a column of two speed booster blocks (clip 0x58, mf behaviour
    SPEED_BOOST_BLOCK_NO_REFORM) two blocks to his left at rows 10 and 9; R+LEFT for 45 frames: both are broken (before,
    the dash stopped 3 px short of it and broke neither: tools/spikes/soma-mode/notes_1119.py)."""
    r = {}
    t.write(BLUE_OWN + PANTHER // 2, 8, t.read(BLUE_OWN + PANTHER // 2, 8) | (1 << (4 * (PANTHER & 1))))
    t.write(BLUE, 8, PANTHER)
    t.write(GUARD + 1, 8, PANTHER)
    t.write(GUARD, 8, 0)
    t.write(SW.SOMA_MP, 16, 80)
    x0, y0 = 9 * 64 + 32, 10 * 64 + 63
    t.write(SW.F_X, 16, x0)
    t.write(SW.F_Y, 16, y0)
    t.write(SOMA_S + 4, 32, x0 << 8)
    t.write(SOMA_S + 8, 32, y0 << 8)
    t.write(SOMA_S + 0x10, 32, 0)
    t.write(SOMA_S + 0x0C, 32, 0)
    press(t, "", "LEFT", 20)
    cells = [(7, 10), (7, 9)]
    r["before"] = [t.read(clip_addr(t, *c), 16) for c in cells]
    for c in cells:
        t.write(clip_addr(t, *c), 16, SPEED_BLOCK)
    t.keys("R+LEFT")
    t.run(45)
    t.keys("none")
    t.run(10)
    r["after"] = [t.read(clip_addr(t, *c), 16) for c in cells]
    r["at"] = pos(t)
    for c, v in zip(cells, r["before"]):
        t.write(clip_addr(t, *c), 16, v)
    want(r["before"] == [0, 0], "panther: the cells of the column are not air: %r", r)
    want(r["after"] == [0, 0], "panther: the dash did not break the speed booster column: %r", r)
    return r


def slide_at(t, block):
    """A corridor laid in Main Deck room 8's clip (its cells written, put back after): row 11 the floor's own clip value
    under blocks 3-10,
    rows 8-10 air over them; he stands at block 9 (feet 703) facing left, block in cell (7, 10), the row of his low
    body; DOWN, DOWN+A: the slide. The cell after, and his x."""
    x0, y0 = 9 * 64 + 32, 10 * 64 + 63
    hx, hy = pos(t)
    floor = t.read(clip_addr(t, hx // 64, (hy - 4) // 64 + 1), 16)    # the floor's own clip value under him (as pocket)
    cells = {(bx, by): (floor if by == 11 else 0) for bx in range(3, 11) for by in (8, 9, 10, 11)}
    cells[(7, 10)] = block
    saved = {c: t.read(clip_addr(t, *c), 16) for c in cells}
    t.write(ABIL, 8, t.read(ABIL, 8) | 2)                 # the slide (Aria's ability bit 1)
    for k, n in (("LEFT", 2), ("none", 4)):
        t.keys(k)
        t.run(n)
    for c, v in cells.items():
        if c != (7, 10):
            t.write(clip_addr(t, *c), 16, v)
    t.write(SW.F_X, 16, x0)
    t.write(SW.F_Y, 16, y0)
    t.write(SOMA_S + 4, 32, x0 << 8)
    t.write(SOMA_S + 8, 32, y0 << 8)
    t.write(SOMA_S + 0x10, 32, 0)
    t.write(SOMA_S + 0x0C, 32, 0)
    t.run(10)
    t.write(clip_addr(t, 7, 10), 16, block)
    moves = []
    for k, n in (("DOWN", 6), ("DOWN+A", 2), ("DOWN", 40)):
        t.keys(k)
        for _ in range(n):
            t.run(1)
            moves.append((t.read(MOVE, 8), t.read(SW.F_X, 16), t.read(SW.F_Y, 16)))
    t.keys("none")
    t.run(20)
    after, x = t.read(clip_addr(t, 7, 10), 16), t.read(SW.F_X, 16)
    for c, v in saved.items():
        t.write(clip_addr(t, *c), 16, v)
    return {"after": after, "x": x, "x0": x0, "slid": [m for m in moves if m[0] == 2][:1] + [moves[-1]], "moves": moves}


def slide(t, out, want):
    """Round 5 (the lead, 2026-11-20: "Make slide break beam-breakable blocks"; m8-soma-engine-r5.md 10): in a corridor
    laid in Main Deck room 8's clip (slide_at), a single shot block (the room's first clip value of behaviour 16, 21 or
    27: mf CLIP_BEHAVIOR_SHOT_BLOCK_*; 0x50 is a 2 x 2 block's corner, whose break takes the floor with it) 2 blocks to
    his left in his low body's row: his slide breaks it and slides on past it; the control, a speed booster block
    (0x58, not a beam block) there: it stays and stops him."""
    beh = bytes(t.mem(t.read(TILE_CLIP_PTRS + 8, 32), 2 * 0x100))
    one = [v for v in range(1, 0x100) if (beh[2 * v] | beh[2 * v + 1] << 8) in (16, 21, 27)]
    r = {"block": one[0] if one else None}
    want(one, "slide: no clip value of a single shot block (behaviour 16, 21 or 27) in the room's table")
    if not one:
        return r
    r.update(beam=slide_at(t, one[0]), speed=slide_at(t, SPEED_BLOCK))
    b, c = r["beam"], r["speed"]
    want(b["after"] != r["block"] and b["x"] < 7 * 64 + 32,
         "slide: the slide did not break the beam block and pass it (cell 7 of row 10): %r", b)
    want(c["after"] == SPEED_BLOCK and c["x"] >= 8 * 64,
         "slide: the slide broke or passed a speed booster block (the control: beam blocks only): %r", c)
    return r


def wet_souls(t, out, want):
    """2026-11-19: no Giant Bat and no Black Panther in water. The room is given water 40 px over his feet (as the
    soma-water check gives it: the room entry's effect and line poked); R with the bat equipped does nothing, and R
    held with RIGHT and the panther equipped walks (1.5 px a frame), it does not dash."""
    r = {}
    t.keys("none")
    t.run(10)
    feet = t.read(SW.F_Y, 16)
    surface = feet + 1 - 40 * 4
    saved = [t.read(ROOM_ENTRY + 1, 8), t.read(ROOM_ENTRY + 0x12, 16), t.read(ROOM_ENTRY + 0x14, 8), t.read(EFFECT_Y, 16)]
    t.write(ROOM_ENTRY + 1, 8, saved[0] or 1)
    t.write(ROOM_ENTRY + 0x12, 16, surface)
    t.write(ROOM_ENTRY + 0x14, 8, 1)
    t.write(EFFECT_Y, 16, surface)
    t.run(10)
    r["wet"] = t.read(WET, 8)
    for soul, name in ((BAT, "bat"), (PANTHER, "panther")):
        t.write(BLUE_OWN + soul // 2, 8, t.read(BLUE_OWN + soul // 2, 8) | (1 << (4 * (soul & 1))))
        t.write(BLUE, 8, soul)
        t.write(GUARD + 1, 8, soul)
        t.write(GUARD, 8, 0)
        t.write(SW.SOMA_MP, 16, 80)
        t.run(5)
        x0 = t.read(SW.F_X, 16)
        if soul == BAT:
            press(t, "", "R", 20)
            r[name] = {"on": t.read(GUARD, 8), "bat_phase": t.read(BAT_PHASE, 8)}
        else:
            t.keys("R+LEFT")
            t.run(20)
            r[name] = {"on": t.read(GUARD, 8), "px_in_20": (x0 - t.read(SW.F_X, 16)) / 4}
            t.keys("none")
            t.run(10)
    # Round 5 (the lead, 2026-11-20: "Skula needs to allow underwater Panter use"; m8-soma-engine-r5.md 7): with Skula
    # (his yellow soul, as his menu puts it: the record's byte and struct Water +0) the panther dashes in the water
    r["hop"] = wet_hop(t)                   # round 6's batch: Buer's hop in water, without Skula
    yel = t.read(YELLOW, 8)
    t.write(YELLOW_OWN + SKULA // 2, 8, t.read(YELLOW_OWN + SKULA // 2, 8) | (1 << (4 * (SKULA & 1))))
    t.write(YELLOW, 8, SKULA)
    t.write(WATER_YELLOW, 8, SKULA)
    t.write(BLUE, 8, PANTHER)
    t.write(GUARD + 1, 8, PANTHER)
    t.write(GUARD, 8, 0)
    t.write(SW.SOMA_MP, 16, 80)
    t.run(5)
    x0 = t.read(SW.F_X, 16)
    t.keys("R+RIGHT")                   # (away from the wall the panther step leaves him by)
    t.run(20)
    r["panther_skula"] = {"on": t.read(GUARD, 8), "px_in_20": (t.read(SW.F_X, 16) - x0) / 4, "wet": t.read(WET, 8),
                          "x0": x0}
    t.keys("none")
    t.run(10)
    r["hop_skula"] = wet_hop(t)             # round 6's batch: and with Skula
    r["ghost_skula"] = wet_ghost(t)         # lane PB (2026-11-24): the Giant Ghost comes out with Skula ...
    t.write(WATER_YELLOW, 8, yel)           # ... and goes when Skula is off in the water
    t.run(20)
    r["ghost_skula"]["after_off"] = t.read(GUARD, 8)
    r["ghost"] = wet_ghost(t)               # without Skula: it does not come out
    t.write(YELLOW, 8, yel)
    t.write(WATER_YELLOW, 8, yel)
    t.shot(os.path.join(out, "W-wet.png"))
    t.write(ROOM_ENTRY + 1, 8, saved[0])
    t.write(ROOM_ENTRY + 0x12, 16, saved[1])
    t.write(ROOM_ENTRY + 0x14, 8, saved[2])
    t.write(EFFECT_Y, 16, saved[3])
    t.write(BLUE, 8, 0)
    t.write(GUARD + 1, 8, 0)
    want(r["wet"] == 1, "wet: the room's water did not reach him: %r", r)
    want(r["bat"]["on"] == 0 and r["bat"]["bat_phase"] == 0, "wet: the Giant Bat came on in water: %r", r)
    want(r["panther"]["on"] == 0 and r["panther"]["px_in_20"] < 40, "wet: Black Panther dashed in water: %r", r)
    q = r["panther_skula"]
    want(q["wet"] == 1 and q["on"] == 1 and q["px_in_20"] >= 60,
         "wet: with Skula Black Panther did not dash in water (on, 60 px or more in 20 frames): %r", q)
    # Round 6's batch (the lead, 2026-11-21: "The Buer bounce doesn't work underwater with skula? - it should";
    # m8-soma-engine-r6.md 13): DOWN, then R with Buer: no hop in water without Skula, the hop with it
    want(r["hop"]["hops"] == 0, "wet: Buer's hop came in water without Skula: %r", r["hop"])
    # Lane PB (the lead, 2026-11-24: "Giant Ghost shouldn't work underwater in the station without Skula")
    g, gs = r["ghost"], r["ghost_skula"]
    want(g["on"] == 0 and gs["on"] == 1 and gs["after_off"] == 0, "wet: the Giant Ghost in water: without Skula it "
         "came out, or with Skula it did not, or it stayed out once Skula was off: %r", {"no": g, "skula": gs})
    want(r["hop_skula"]["hops"] == 1 and r["hop_skula"]["wet"] == 1 and r["hop_skula"]["rise"] >= 30,
         "wet: with Skula Buer's hop did not come in water (one hop, 30 px or more): %r", r["hop_skula"])
    return r


def wet_ghost(t):
    """The Giant Ghost (blue soul 6) equipped, MP 80, off; R: whether it came out (Guard +0)."""
    t.write(BLUE_OWN + GHOST // 2, 8, t.read(BLUE_OWN + GHOST // 2, 8) | (1 << (4 * (GHOST & 1))))
    t.write(BLUE, 8, GHOST)
    t.write(GUARD + 1, 8, GHOST)
    t.write(GUARD, 8, 0)
    t.write(SW.SOMA_MP, 16, 80)
    t.run(5)
    press(t, "", "R", 20)
    return {"on": t.read(GUARD, 8), "wet": t.read(WET, 8)}


def wet_hop(t):
    """Buer (blue soul 4) equipped, MP 80, wheels off; DOWN 12 frames, DOWN+R: the hops counted and his rise."""
    t.write(BLUE_OWN + BUER // 2, 8, t.read(BLUE_OWN + BUER // 2, 8) | (1 << (4 * (BUER & 1))))
    t.write(BLUE, 8, BUER)
    t.write(GUARD + 1, 8, BUER)
    t.write(GUARD, 8, 0)
    t.write(SW.SOMA_MP, 16, 80)
    t.run(5)
    h0, y0 = t.read(HOP + 2, 8), t.read(SW.F_Y, 16)
    t.keys("DOWN")
    t.run(12)
    t.keys("DOWN+R")
    t.run(1)
    t.keys("DOWN")
    top = y0
    for _ in range(40):
        t.run(1)
        top = min(top, t.read(SW.F_Y, 16))
    t.keys("none")
    t.run(60)
    r = {"hops": t.read(HOP + 2, 8) - h0, "rise": (y0 - top) / 4, "wet": t.read(WET, 8)}
    if t.read(GUARD, 8):                    # (the wheels came on with R: off again)
        t.keys("R")
        t.run(1)
        t.keys("none")
        t.run(30)
    t.write(GUARD, 8, 0)
    t.write(GUARD + 1, 8, 0)
    t.write(BLUE, 8, 0)
    t.run(10)
    return r


def pocket(t, out, want, use_hop):
    """A lidded pocket built beside him: returns where he ends."""
    x, y = pos(t)
    c, fr = x // 64, (y - 4) // 64                   # his column, the row over the floor
    lid, mouth = fr - 3, fr - 2
    solid = t.read(clip_addr(t, c, fr + 1), 16)      # the floor's own clip value under him
    put = [(cx, lid) for cx in range(c - 2, c + 4)] + [(c + 1, fr), (c + 1, fr - 1), (c + 2, fr), (c + 2, fr - 1),
                                                       (c + 4, mouth)]
    old = {xy: t.read(clip_addr(t, *xy), 16) for xy in put + [(c + 1, mouth), (c + 2, mouth), (c + 3, mouth)]}
    for xy in put:
        t.write(clip_addr(t, *xy), 16, solid)
    for xy in ((c + 1, mouth), (c + 2, mouth), (c + 3, mouth)):
        t.write(clip_addr(t, *xy), 16, 0)
    t.write(SW.SOMA_MP, 16, 80)
    if use_hop:
        t.keys("DOWN")
        t.run(12)
        t.keys("DOWN+RIGHT+R")
        t.run(1)
        t.keys("RIGHT")
    else:
        t.keys("RIGHT+A")
    for f in range(90):
        t.run(1)
    t.keys("none")
    t.run(20)
    ex, ey = pos(t)
    r = {"him": [x, y], "built": {"solid_clip": solid, "lid_row": lid, "mouth_row": mouth, "hole_cols": [c + 1, c + 3]},
         "end": [ex, ey], "end_cell": [ex // 64, (ey - 4) // 64], "move": t.read(MOVE, 8), "grounded": t.read(SW.S_GROUND, 8)}
    t.shot(os.path.join(out, "H-%s-pocket.png" % ("2-hop" if use_hop else "3-jump")))
    for xy, v in old.items():
        t.write(clip_addr(t, *xy), 16, v)
    t.run(30)                                        # (he falls back to the floor)
    return r


def recharge(t, out, want):
    r = {}
    rom = fusion_base.rom("mars")
    door = next(d for d in fusion_doors.doors(rom, 0) if d["room"] == 8)
    SW.warp(t, 0, door["index"])
    r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
    t.write(SW.SOMA_HP, 16, 100)
    t.write(SW.SOMA_MP, 16, 20)
    walk_to(t, 11)                               # its pad, block 11 (the room's sprite list, read)
    r["at"] = pos(t)
    seen = None
    for f in range(1200):
        t.run(1)
        for i in range(24):
            s = bytes(t.mem(0x03000140 + 0x38 * i, 0x38))
            if seen is None and s[0] & 1 and s[0x1D] == 0x21 and 15 <= s[0x1E] <= 17:
                seen = {"frame": f, "type": s[0x1E]}
        if seen and f == seen["frame"] + 150:
            break
    t.shot(os.path.join(out, "R-recharge-box.png"))
    r["banner"], r["text"] = seen, SW.box_text(t)
    r["hp_mp"] = [t.read(SW.SOMA_HP, 16), t.read(SW.SOMA_MP, 16)]
    r["maxima"] = [t.read(0x03006128, 16), t.read(0x0300612A, 16)]     # hero.c SomaHero +8 maxHp, +0xA maxMp
    want(r["hp_mp"] == r["maxima"], "recharge: the pad did not fill his HP and MP: %r", r)
    want(r["room"] == "0/8" and seen is not None, "recharge: no recharge box in 0/8: %r", r)
    want(len(r["text"]) == 2 and r["text"][0] == "HP and MP refilled" and not r["text"][1].strip(),
         "recharge: the box does not read 'HP and MP refilled' over a blank line: %r", r)
    # round 6's playtest batch (m8-soma-pickups.md 46; the lead, 2026-11-21: "The recharge room text is off center"):
    # its line's MARS tag (0x80nn: nn px on) centres it in the box's 224 px by Fusion's glyph widths
    import soma_pickups as SP
    w = SP.text_width(SP.char_widths(rom), "HP and MP refilled")
    r["tag"], r["tag_wanted"] = hex(t.read(0x0201AE80, 16)), hex(0x8000 | (224 - w) // 2)
    want(r["tag"] == r["tag_wanted"], "recharge: the line is not centred (its tag %s, %s wanted)", r["tag"],
         r["tag_wanted"])
    return r


def walk_to(t, bx):
    x = bx * 64 + 32
    t.keys("RIGHT" if t.read(SW.F_X, 16) < x else "LEFT")
    for _ in range(300):
        t.run(1)
        if abs(t.read(SW.F_X, 16) - x) <= 6:
            break
    t.keys("none")
    t.run(20)


def to_room(t, want):
    for _ in range(12):                              # the pad lets him go (A closes the box)
        if t.read(0x03001348, 8) == 0:
            break
        t.keys("A")
        t.run(4)
        t.keys("none")
        t.run(30)
    walk_to(t, 8)
    t.keys("RIGHT")                                  # facing right
    t.run(1)
    t.keys("none")
    t.run(10)
    r = {"room": "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8)), "at": pos(t)}
    want(r["room"] == "0/8" and 8 <= r["at"][0] // 64 <= 9 and (r["at"][1] - 4) // 64 == 10, "not at block 8 or 9 of 0/8: %r",
         r)
    return r


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        r["recharge"] = recharge(t, out, want)
        r["room"] = to_room(t, want)
        r["swing"] = swing(t, want)
        give_buer(t)
        r["hop"] = hop_free(t, out, want)
        r["pocket_jump"] = pocket(t, out, want, False)
        r["pocket_hop"] = pocket(t, out, want, True)
        r["panther"] = panther(t, out, want)
        r["wet"] = wet_souls(t, out, want)
        r["slide"] = slide(t, out, want)
        r["pillar"] = pillar(t, out, want)
        r["pause"] = land_pause(t, img, out, want)
        r["banner"] = banner(t, out, want)
        h, j = r["pocket_hop"], r["pocket_jump"]
        cols = h["built"]["hole_cols"]
        want(cols[0] <= h["end_cell"][0] <= cols[1] and h["end_cell"][1] == h["built"]["mouth_row"] and h["grounded"]
             and h["move"] == 1, "hop: he did not end crouched in the lidded hole: %r", h)
        want(not (cols[0] <= j["end_cell"][0] <= cols[1] and j["end_cell"][1] == j["built"]["mouth_row"]),
             "hop: a plain jump got into the lidded hole (the control): %r", j)
    finally:
        t.close()
    return r


def soma_fixes_1118(check="soma-fixes-1118", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FIXES_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["F"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-fixes-1118": soma_fixes_1118}
