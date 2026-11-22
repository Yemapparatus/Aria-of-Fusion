"""Catoblepas and Cockatrice, the station's Ice Missiles (the lead, 2026-11-19: "Award Catoblepas and Cockatrice souls as
the ice missile equivalent, and impart Fusion's freezing effect"; docs/design/m8-soma-mode.md 61). src/soma/souls.c
(Cockatrice's beam, a red soul of kind 0x13; Catoblepas's breath and clouds, struct Breath), combat.c (ON_FREEZE:
Fusion's Ice Missile freeze in attack_box; sc_stone_hits, sc_cloud_touch; the clouds' drawing hooks), soma.c
(soma_breath_ok and the breath's hold), soma_gfx.c (Aria's animation 53), tools/soma_pickups.py and
seeds/soma-pickups.json (the Ice Missiles' spot gives Undine, Catoblepas and Cockatrice).

The yardstick is Aria, measured in the castle (tools/spikes/soma-souls/stone.py, the room of arrival 0x8001: Cockatrice
thrown left with his x at 172.25 and right at 177.5, Catoblepas held facing left; the tables below are those runs'
hardware OAM and matrices relative to his whole pixel), and Fusion's own Ice Missile rule (mf projectile.c, read).

soma-stone  The playtest image (as soma-fixes-1118 builds it). One tracer session on a blank chip, under a minute.
  S: New as SOMA, Mina's question, Yes, the station (soma_walker.to_station), Main Deck room 8 loaded through its door,
     block 8; his red soul (combat.c's byte) and blue soul (struct Guard +1) poked, MP 80 before each use.
  cock     Cockatrice (red byte 22) thrown left with his x at a quarter pixel (Aria's): MP 80 -> 56; spear slot 0 is
           kind 0x13 from the press frame to frame 31 and free on 32; a Hornoad held at the beam's first point (27 px
           in front at his feet) is hit on frame 7, where Aria's box (32 - age) & 7 is at point 1, and left 1 health
           and frozen (Fusion: a hit that would kill an unfrozen freezable sprite); a missile block put at point 2's
           cell breaks on frame 6. Hardware OAM on frames 1-32 (both throws): the first three of the beam's pieces
           (32 x 16 double-size entries, 16 px left of Aria's 32 x 32 at the same centre) where Aria's were, OAM matrix
           31 equal to Aria's on every frame, the eye's entries where Aria's were; on frame 10 the beam's tiles are
           Aria's sheet's (soul graphics entry 27, rows 1-2 of column 12-15), the eye's its cell of that frame and OBJ
           row 2 the entry's colours (read from the ROM); then the same thrown right (his x at a half pixel, Aria's
           177.5).
  freeze   Fusion's Ice Missile rule through the beam: the frozen Hornoad at 1 health, hit again, dies; a Ripper
           (weak to freezing and the speed booster only) is frozen and not hurt, its frozen row 15 - (graphics slot +
           offset) written, and Fusion's freezing sound (0x146) starts that frame; the Mimic missile tank (weak to
           missiles only) is hurt and not frozen.
  stand    The Ripper frozen in mid-air by Catoblepas's first cloud: put above it, he falls onto it and stands there
           (his feet at its top, on the ground, Fusion's STANDING_ENEMY), as on any frozen sprite.
  cato     Catoblepas (blue byte 9) held with R, facing left: he breathes from the first frame (struct Breath +0), his
           animation is Aria's 53, MP falls 1 every 4 frames from the 4th, a cloud is made every 5 frames; LEFT, RIGHT,
           DOWN, A and B pressed meanwhile move, turn, crouch, jump and swing nothing; hardware OAM on frames 1-40 holds
           exactly Aria's measured clouds relative to his whole pixel (cell, place, size, flips; a 32 x 32 cell as two
           32 x 16 halves), each cell's tiles Aria's sheet's (read from the ROM); OBJ row 2 is the cloud's colours; a
           Hornoad held in the clouds' path at his chest is frozen and hurt, and hurt again 31 frames later. R let go:
           the breath ends that frame, no cloud is drawn on the next, his animation stays 53 two frames (Aria's).
  air      R held from a jump. Round 5 (the lead, 2026-11-20: "Allow use of catoblepas in midair"): he breathes in
           the air from the frame R is held, spends MP there, comes down and breathes on after landing (Aria does not:
           its breath begins on landing, m8-soma-mode.md 61; that was this step's rule before).
  place    The image's own pickup tables (the unit's soma_pk_major and soma_pk_minor, read through its link map): MARS's
           Ice Missiles location (major 11, Sector 5 data room 1) gives Undine, Catoblepas and Cockatrice, and the
           tanks of Sector 2 rooms 25 and 50 give neither. Not played: on the bare MARS base the data room's door
           records name room 255, so Fusion's room load cannot be pointed at it; the giving itself is pickups.c's
           give_all, every spot's.

Mutations (SOMA_STONE_MUTATE; each must make the check fail):
  freeze   STONE_MUT_NO_FREEZE: the souls hurt as before and freeze nothing: cock, freeze, stand and cato fail.
  cock     STONE_MUT_NO_COCK: Cockatrice not built (UP+B swings): cock fails.
  cato     STONE_MUT_NO_CATO: Catoblepas not built (R does nothing): cato, stand and air fail.
  flat     STONE_MUT_BEAM_FLAT: the beam drawn without its squash: cock's matrix fails.
  cloud    STONE_MUT_CLOUD_FLAT: the clouds drawn unmirrored facing left: cato's pictures fail.
  ground   SOMA_MUT_CATO_GROUND: the breath on the ground only, as before round 5: air fails.
  place    the image built with the table as before the decision (tools/soma_pickups.py placement(ice_souls=False)):
           place fails.
"""
import ast
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import hero_sound as HS
from . import soma_walker as SW
from .soma_quarantine_bay import build_image, load_room_from
from .soma_fixes_1118 import walk_to, SOMA_S, SPRITES, GUARD
from .soma_fixes_1119b import door_to
from .soma_pickups import SEED, REC
from .soma_pickups_playtest import want_bytes
from .soma_pickups_major import box_cycle
from .samus_freeze import spawn, row_kind

import fusion_base  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"freeze": "STONE_MUT_NO_FREEZE", "cock": "STONE_MUT_NO_COCK", "cato": "STONE_MUT_NO_CATO",
               "flat": "STONE_MUT_BEAM_FLAT", "cloud": "STONE_MUT_CLOUD_FLAT", "ground": "SOMA_MUT_CATO_GROUND"}
SOMA_X, SOMA_Y, SOMA_MP = SOMA_S + 4, SOMA_S + 8, 0x03006032
GROUNDED, ON_SPRITE, MOVE = SOMA_S + 2, SOMA_S + 0x21, SOMA_S + 0x23
CMB = 0x03006200                  # combat.c struct Cmb: +5 the red soul; spear sp[0] at +0x28 (+0 on, +2 age)
SP0 = CMB + 0x28
BR = 0x03006700                   # souls.c struct Breath: +0 on, +3 clouds made, +4 the pose's tail, clouds at +0x14
ANIM = 0x03006070                 # soma_gfx.c struct Anim +0: the Aria animation drawn
BG1X, BG1Y = 0x03001228, 0x0300122A
DIRECTION = 0x03001244 + 0x12    # gSamusData.direction
STANDING = 0x03001244 + 0x20      # gSamusData.standingStatus (1: STANDING_ENEMY)
CLIP = (0x0300009C, 0x030000A0)
MISSILE_BLOCK = 0x54
HORNOAD, RIPPER, MIMIC = 0x12, 0x88, 0xAE      # mf PSPRITE_HORNOAD, PSPRITE_RIPPER, PSPRITE_MIMIC_MISSILE_TANK
COCKATRICE, CATOBLEPAS = 22, 9    # Aria's equipped bytes
SO_COCK = 0x13
SOUND_FREEZE = 0x146              # mf SOUND_FREEZE_SPRITE
ICE_MAJOR = 11                    # MARS's major location: Sector 5 data room 1 (tools/soma_pickups.py MAJOR_IDS)
DATA_PAD = 0x1E                   # mf PSPRITE_DATA_PAD
CATO_SHEET, CATO_PAL = 0x081E297C, 0x0820B6BC  # vanilla Aria: the cloud's sheet (16 tiles a row) and colours (read)
COCK_SHEET_ENTRY = 0x080E13BC + 12 * 27        # vanilla Aria: soul graphics entry 27 (Cockatrice), tiles and palette
CLOUD_CELLS = [(0, 0), (2, 0), (0, 2), (4, 0), (8, 0), (12, 0)]   # the cloud sprite's cells (sheet column, row)

_CLOUDS_C = (
    "[[(-26,-36,16,1,0,(0,0))],[(-28,-35,16,1,0,(0,0))],[(-29,-35,16,1,0,(0,0))],[(-31,-34,16,1,0,(2,0))],[(-32,-34,1"
    "6,1,0,(2,0))],[(-34,-33,16,1,0,(2,0)),(-26,-36,16,1,0,(0,0))],[(-35,-35,16,1,0,(0,2)),(-28,-36,16,1,0,(0,0))],[("
    "-37,-34,16,1,0,(0,2)),(-29,-35,16,1,0,(0,0))],[(-39,-34,16,1,0,(0,2)),(-31,-35,16,1,0,(2,0))],[(-55,-45,32,1,0,("
    "4,0)),(-32,-35,16,1,0,(2,0))],[(-57,-44,32,1,0,(4,0)),(-34,-34,16,1,0,(2,0)),(-26,-36,16,1,0,(0,0))],[(-59,-44,3"
    "2,1,0,(4,0)),(-35,-36,16,1,0,(0,2)),(-28,-35,16,1,0,(0,0))],[(-60,-43,32,1,0,(4,0)),(-37,-35,16,1,0,(0,2)),(-29,"
    "-35,16,1,0,(0,0))],[(-58,-43,32,0,0,(4,0)),(-39,-35,16,1,0,(0,2)),(-31,-34,16,1,0,(2,0))],[(-60,-42,32,0,0,(4,0)"
    "),(-55,-46,32,1,0,(4,0)),(-32,-33,16,1,0,(2,0))],[(-62,-41,32,0,0,(4,0)),(-57,-46,32,1,0,(4,0)),(-34,-33,16,1,0,"
    "(2,0)),(-26,-36,16,1,0,(0,0))],[(-63,-41,32,0,0,(4,0)),(-59,-45,32,1,0,(4,0)),(-35,-34,16,1,0,(0,2)),(-28,-35,16"
    ",1,0,(0,0))],[(-65,-38,32,0,1,(4,0)),(-60,-45,32,1,0,(4,0)),(-37,-33,16,1,0,(0,2)),(-29,-35,16,1,0,(0,0))],[(-67"
    ",-38,32,0,1,(4,0)),(-58,-44,32,0,0,(4,0)),(-39,-33,16,1,0,(0,2)),(-31,-34,16,1,0,(2,0))],[(-69,-37,32,0,1,(4,0))"
    ",(-60,-44,32,0,0,(4,0)),(-55,-44,32,1,0,(4,0)),(-32,-34,16,1,0,(2,0))],[(-76,-38,32,1,0,(8,0)),(-62,-43,32,0,0,("
    "4,0)),(-57,-43,32,1,0,(4,0)),(-34,-33,16,1,0,(2,0)),(-26,-36,16,1,0,(0,0))],[(-77,-38,32,1,0,(8,0)),(-63,-43,32,"
    "0,0,(4,0)),(-59,-42,32,1,0,(4,0)),(-35,-35,16,1,0,(0,2)),(-28,-36,16,1,0,(0,0))],[(-77,-38,32,1,0,(12,0)),(-65,-"
    "40,32,0,1,(4,0)),(-60,-42,32,1,0,(4,0)),(-37,-34,16,1,0,(0,2)),(-29,-35,16,1,0,(0,0))],[(-79,-37,32,1,0,(12,0)),"
    "(-67,-40,32,0,1,(4,0)),(-58,-41,32,0,0,(4,0)),(-39,-34,16,1,0,(0,2)),(-31,-35,16,1,0,(2,0))],[(-81,-36,32,1,0,(1"
    "2,0)),(-69,-39,32,0,1,(4,0)),(-60,-40,32,0,0,(4,0)),(-55,-45,32,1,0,(4,0)),(-32,-35,16,1,0,(2,0))],[(-76,-41,32,"
    "1,0,(8,0)),(-62,-39,32,0,0,(4,0)),(-57,-44,32,1,0,(4,0)),(-34,-34,16,1,0,(2,0)),(-26,-36,16,1,0,(0,0))],[(-77,-4"
    "0,32,1,0,(8,0)),(-63,-39,32,0,0,(4,0)),(-59,-44,32,1,0,(4,0)),(-35,-36,16,1,0,(0,2)),(-28,-35,16,1,0,(0,0))],[(-"
    "77,-41,32,1,0,(12,0)),(-65,-36,32,0,1,(4,0)),(-60,-43,32,1,0,(4,0)),(-37,-35,16,1,0,(0,2)),(-29,-35,16,1,0,(0,0)"
    ")],[(-79,-40,32,1,0,(12,0)),(-67,-35,32,0,1,(4,0)),(-58,-43,32,0,0,(4,0)),(-39,-35,16,1,0,(0,2)),(-31,-34,16,1,0"
    ",(2,0))],[(-81,-40,32,1,0,(12,0)),(-69,-34,32,0,1,(4,0)),(-60,-42,32,0,0,(4,0)),(-55,-46,32,1,0,(4,0)),(-32,-33,"
    "16,1,0,(2,0))],[(-76,-36,32,1,0,(8,0)),(-62,-41,32,0,0,(4,0)),(-57,-46,32,1,0,(4,0)),(-34,-33,16,1,0,(2,0)),(-26"
    ",-36,16,1,0,(0,0))],[(-77,-35,32,1,0,(8,0)),(-63,-41,32,0,0,(4,0)),(-59,-45,32,1,0,(4,0)),(-35,-34,16,1,0,(0,2))"
    ",(-28,-35,16,1,0,(0,0))],[(-77,-35,32,1,0,(12,0)),(-65,-38,32,0,1,(4,0)),(-60,-45,32,1,0,(4,0)),(-37,-33,16,1,0,"
    "(0,2)),(-29,-35,16,1,0,(0,0))],[(-79,-34,32,1,0,(12,0)),(-67,-38,32,0,1,(4,0)),(-58,-44,32,0,0,(4,0)),(-39,-33,1"
    "6,1,0,(0,2)),(-31,-34,16,1,0,(2,0))],[(-81,-33,32,1,0,(12,0)),(-69,-37,32,0,1,(4,0)),(-60,-44,32,0,0,(4,0)),(-55"
    ",-44,32,1,0,(4,0)),(-32,-34,16,1,0,(2,0))],[(-76,-38,32,1,0,(8,0)),(-62,-43,32,0,0,(4,0)),(-57,-43,32,1,0,(4,0))"
    ",(-34,-33,16,1,0,(2,0)),(-26,-36,16,1,0,(0,0))],[(-77,-38,32,1,0,(8,0)),(-63,-43,32,0,0,(4,0)),(-59,-42,32,1,0,("
    "4,0)),(-35,-35,16,1,0,(0,2)),(-28,-36,16,1,0,(0,0))],[(-77,-38,32,1,0,(12,0)),(-65,-40,32,0,1,(4,0)),(-60,-42,32"
    ",1,0,(4,0)),(-37,-34,16,1,0,(0,2)),(-29,-35,16,1,0,(0,0))],[(-79,-37,32,1,0,(12,0)),(-67,-40,32,0,1,(4,0)),(-58,"
    "-41,32,0,0,(4,0)),(-39,-34,16,1,0,(0,2)),(-31,-35,16,1,0,(2,0))],[(-81,-36,32,1,0,(12,0)),(-69,-39,32,0,1,(4,0))"
    ",(-60,-40,32,0,0,(4,0)),(-55,-45,32,1,0,(4,0)),(-32,-35,16,1,0,(2,0))]]")

_EYE_L = (
    "[[(-24,-42,16,1,0),(-24,-26,16,1,1),(-8,-26,16,0,1),(-8,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-26,16,1,1),(-8,-26,"
    "16,0,1),(-8,-42,16,0,0)],[(-23,-41,16,1,0),(-23,-27,16,1,1),(-9,-27,16,0,1),(-9,-41,16,0,0)],[(-23,-41,16,1,0),("
    "-23,-27,16,1,1),(-9,-27,16,0,1),(-9,-41,16,0,0)],[(-22,-40,16,1,0),(-22,-28,16,1,1),(-10,-28,16,0,1),(-10,-40,16"
    ",0,0)],[(-22,-40,16,1,0),(-22,-28,16,1,1),(-10,-28,16,0,1),(-10,-40,16,0,0)],[(-24,-42,16,1,0),(-24,-26,16,1,1),"
    "(-8,-26,16,0,1),(-8,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-26,16,1,1),(-8,-26,16,0,1),(-8,-42,16,0,0)],[(-23,-41,1"
    "6,1,0),(-23,-27,16,1,1),(-9,-27,16,0,1),(-9,-41,16,0,0)],[(-23,-41,16,1,0),(-23,-27,16,1,1),(-9,-27,16,0,1),(-9,"
    "-41,16,0,0)],[(-16,-34,8,1,0),(-16,-26,8,1,1),(-8,-26,8,0,1),(-8,-34,8,0,0)],[(-16,-34,8,1,0),(-16,-26,8,1,1),(-"
    "8,-26,8,0,1),(-8,-34,8,0,0)],[(-15,-33,8,1,0),(-15,-27,8,1,1),(-9,-27,8,0,1),(-9,-33,8,0,0)],[(-15,-33,8,1,0),(-"
    "15,-27,8,1,1),(-9,-27,8,0,1),(-9,-33,8,0,0)],[(-16,-34,16,0,0)],[(-16,-34,16,0,0)],[(-16,-34,16,0,0)],[(-24,-42,"
    "16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1),(-9"
    ",-42,16,0,0)],[(-24,-42,16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-27,16,"
    "1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[(-24,"
    "-42,16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1)"
    ",(-9,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-27"
    ",16,1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[(-24,-42,16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[("
    "-24,-42,16,1,0),(-24,-27,16,1,1),(-9,-27,16,0,1),(-9,-42,16,0,0)],[(-16,-34,16,0,0)],[(-16,-34,16,0,0)],[(-16,-3"
    "4,16,0,0)],[(-16,-34,16,0,0)]]")

_EYE_R = (
    "[[(-8,-42,16,1,0),(-8,-26,16,1,1),(8,-26,16,0,1),(8,-42,16,0,0)],[(-8,-42,16,1,0),(-8,-26,16,1,1),(8,-26,16,0,1)"
    ",(8,-42,16,0,0)],[(-7,-41,16,1,0),(-7,-27,16,1,1),(7,-27,16,0,1),(7,-41,16,0,0)],[(-7,-41,16,1,0),(-7,-27,16,1,1"
    "),(7,-27,16,0,1),(7,-41,16,0,0)],[(-6,-40,16,1,0),(-6,-28,16,1,1),(6,-28,16,0,1),(6,-40,16,0,0)],[(-6,-40,16,1,0"
    "),(-6,-28,16,1,1),(6,-28,16,0,1),(6,-40,16,0,0)],[(-8,-42,16,1,0),(-8,-26,16,1,1),(8,-26,16,0,1),(8,-42,16,0,0)]"
    ",[(-8,-42,16,1,0),(-8,-26,16,1,1),(8,-26,16,0,1),(8,-42,16,0,0)],[(-7,-41,16,1,0),(-7,-27,16,1,1),(7,-27,16,0,1)"
    ",(7,-41,16,0,0)],[(-7,-41,16,1,0),(-7,-27,16,1,1),(7,-27,16,0,1),(7,-41,16,0,0)],[(0,-34,8,1,0),(0,-26,8,1,1),(8"
    ",-26,8,0,1),(8,-34,8,0,0)],[(0,-34,8,1,0),(0,-26,8,1,1),(8,-26,8,0,1),(8,-34,8,0,0)],[(1,-33,8,1,0),(1,-27,8,1,1"
    "),(7,-27,8,0,1),(7,-33,8,0,0)],[(1,-33,8,1,0),(1,-27,8,1,1),(7,-27,8,0,1),(7,-33,8,0,0)],[(0,-34,16,0,0)],[(0,-3"
    "4,16,0,0)],[(0,-34,16,0,0)],[(-8,-42,16,1,0),(-8,-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(-8,-42,16,1,0),(-8"
    ",-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(-8,-42,16,1,0),(-8,-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(-8"
    ",-42,16,1,0),(-8,-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(-8,-42,16,1,0),(-8,-27,16,1,1),(7,-27,16,0,1),(7,-"
    "42,16,0,0)],[(-8,-42,16,1,0),(-8,-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(-8,-42,16,1,0),(-8,-27,16,1,1),(7,"
    "-27,16,0,1),(7,-42,16,0,0)],[(-8,-42,16,1,0),(-8,-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(-8,-42,16,1,0),(-8"
    ",-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(-8,-42,16,1,0),(-8,-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(-8"
    ",-42,16,1,0),(-8,-27,16,1,1),(7,-27,16,0,1),(7,-42,16,0,0)],[(0,-34,16,0,0)],[(0,-34,16,0,0)],[(0,-34,16,0,0)],["
    "(0,-34,16,0,0)]]")

_MTX_L = (
    "[[-143,211,-27007,-18303],[-144,211,-2160,-1474],[-146,210,-1096,-762],[-147,209,-722,-508],[-148,208,-548,-390]"
    ",[-149,207,-441,-317],[-151,206,-370,-271],[-152,205,-323,-239],[-153,204,-288,-216],[-155,203,-263,-201],[-156,"
    "202,-243,-188],[-157,201,-228,-178],[-158,200,-216,-170],[-159,199,-208,-166],[-161,198,-201,-164],[-162,197,-19"
    "8,-163],[-163,196,-196,-163],[-164,195,-196,-165],[-166,194,-197,-169],[-167,193,-202,-174],[-168,192,-207,-181]"
    ",[-169,191,-217,-192],[-170,190,-229,-205],[-171,189,-245,-221],[-173,188,-265,-244],[-174,187,-295,-274],[-175,"
    "186,-334,-315],[-176,185,-394,-375],[-177,184,-485,-466],[-178,183,-632,-615],[-179,182,-950,-934],[-181,181,-18"
    "53,-1853]]")

_MTX_R = (
    "[[143,211,-27007,18303],[144,211,-2160,1474],[146,210,-1096,762],[147,209,-722,508],[148,208,-548,390],[149,207,"
    "-441,317],[151,206,-370,271],[152,205,-323,239],[153,204,-288,216],[155,203,-263,201],[156,202,-243,188],[157,20"
    "1,-228,178],[158,200,-216,170],[159,199,-208,166],[161,198,-201,164],[162,197,-198,163],[163,196,-196,163],[164,"
    "195,-196,165],[166,194,-197,169],[167,193,-202,174],[168,192,-207,181],[169,191,-217,192],[170,190,-229,205],[17"
    "1,189,-245,221],[173,188,-265,244],[174,187,-295,274],[175,186,-334,315],[176,185,-394,375],[177,184,-485,466],["
    "178,183,-632,615],[179,182,-950,934],[181,181,-1853,1853]]")

_SEG_L = (
    "[[(-33,-34),(-51,-8),(-69,18)],[(-33,-34),(-51,-8),(-70,19)],[(-33,-34),(-52,-7),(-70,19)],[(-33,-33),(-52,-7),("
    "-70,19)],[(-34,-33),(-52,-7),(-71,19)],[(-34,-32),(-52,-6),(-71,20)],[(-34,-32),(-53,-6),(-72,20)],[(-34,-32),(-"
    "53,-6),(-72,20)],[(-34,-31),(-53,-6),(-72,20)],[(-34,-31),(-53,-5),(-73,20)],[(-34,-31),(-54,-5),(-73,20)],[(-34"
    ",-31),(-54,-5),(-73,20)],[(-34,-30),(-54,-5),(-74,20)],[(-34,-30),(-54,-5),(-74,20)],[(-34,-30),(-55,-5),(-75,19"
    ")],[(-34,-30),(-55,-6),(-75,19)],[(-34,-30),(-55,-6),(-75,19)],[(-35,-30),(-55,-6),(-76,19)],[(-35,-30),(-55,-6)"
    ",(-76,18)],[(-35,-31),(-56,-6),(-77,18)],[(-35,-31),(-56,-7),(-77,17)],[(-35,-31),(-56,-7),(-77,17)],[(-35,-31),"
    "(-56,-7),(-78,16)],[(-35,-32),(-56,-8),(-78,16)],[(-35,-32),(-57,-8),(-78,15)],[(-35,-32),(-57,-9),(-79,15)],[(-"
    "35,-33),(-57,-9),(-79,14)],[(-35,-33),(-57,-10),(-79,13)],[(-35,-33),(-58,-10),(-80,13)],[(-35,-34),(-58,-11),(-"
    "80,12)],[(-35,-34),(-58,-11),(-80,12)],[(-36,-34),(-58,-12),(-81,11)]]")

_SEG_R = (
    "[[(1,-34),(19,-8),(37,18)],[(1,-34),(19,-8),(37,19)],[(1,-34),(19,-7),(38,19)],[(1,-33),(20,-7),(38,19)],[(1,-33"
    "),(20,-7),(38,19)],[(1,-32),(20,-6),(39,20)],[(1,-32),(20,-6),(39,20)],[(2,-32),(21,-6),(40,20)],[(2,-31),(21,-6"
    "),(40,20)],[(2,-31),(21,-5),(40,20)],[(2,-31),(21,-5),(41,20)],[(2,-31),(21,-5),(41,20)],[(2,-30),(22,-5),(42,20"
    ")],[(2,-30),(22,-5),(42,20)],[(2,-30),(22,-5),(42,19)],[(2,-30),(22,-6),(43,19)],[(2,-30),(23,-6),(43,19)],[(2,-"
    "30),(23,-6),(43,19)],[(2,-30),(23,-6),(44,18)],[(2,-31),(23,-6),(44,18)],[(3,-31),(24,-7),(45,17)],[(3,-31),(24,"
    "-7),(45,17)],[(3,-31),(24,-7),(45,16)],[(3,-32),(24,-8),(46,16)],[(3,-32),(24,-8),(46,15)],[(3,-32),(25,-9),(46,"
    "15)],[(3,-33),(25,-9),(47,14)],[(3,-33),(25,-10),(47,13)],[(3,-33),(25,-10),(47,13)],[(3,-34),(25,-11),(48,12)],"
    "[(3,-34),(26,-11),(48,12)],[(3,-34),(26,-12),(49,11)]]")


# Aria, measured (stone.py; positions relative to his whole pixel, his feet): by frame 1-32 after the press, the
# beam's first three 32 x 32 entries (top-left), OAM matrix 0, and the eye's entries (x, y, size, hflip, vflip); and by
# frame 1-40 of Catoblepas held, the clouds' entries (x, y, size, hflip, vflip, cell).
SEG_L, SEG_R = ast.literal_eval("".join(_SEG_L)), ast.literal_eval("".join(_SEG_R))
MTX_L, MTX_R = ast.literal_eval("".join(_MTX_L)), ast.literal_eval("".join(_MTX_R))
EYE_L, EYE_R = ast.literal_eval("".join(_EYE_L)), ast.literal_eval("".join(_EYE_R))
CLOUDS = ast.literal_eval("".join(_CLOUDS_C))


def oam_row2(t):
    """Hardware OAM entries in palette row 2, not hidden: dicts of x, y, w, h, tile, hf, vf, affine, double, mtx."""
    oam = bytes(t.mem(0x07000000, 1024))
    sizes = (((8, 8), (16, 16), (32, 32), (64, 64)), ((16, 8), (32, 8), (32, 16), (64, 32)),
             ((8, 16), (8, 32), (16, 32), (32, 64)))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 >> 8) & 3 == 2 or (a2 >> 12) != 2 or (a0 >> 14) == 3:
            continue
        w, h = sizes[a0 >> 14][a1 >> 14]
        y, x = a0 & 0xFF, a1 & 0x1FF
        y -= 256 if y >= 160 else 0
        x -= 512 if x >= 256 else 0
        aff = (a0 >> 8) & 1
        out.append({"x": x, "y": y, "w": w, "h": h, "tile": a2 & 0x3FF, "hf": 0 if aff else (a1 >> 12) & 1,
                    "vf": 0 if aff else (a1 >> 13) & 1, "affine": aff, "double": (a0 >> 9) & 1 if aff else 0,
                    "mtx": (a1 >> 9) & 31 if aff else None})
    return out


def matrix(t, idx):
    m = bytes(t.mem(0x07000000 + 32 * idx, 32))
    return [int.from_bytes(m[j:j + 2], "little", signed=True) for j in (6, 14, 22, 30)]


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def him(t):
    """His whole pixel on screen (x, feet y), as the OAM tables count from it."""
    return ((s32(t.read(SOMA_X, 32)) >> 10) - (t.read(BG1X, 16) >> 2),
            (s32(t.read(SOMA_Y, 32)) >> 10) - (t.read(BG1Y, 16) >> 2))


def px(t):
    return s32(t.read(SOMA_X, 32)) >> 10, s32(t.read(SOMA_Y, 32)) >> 10


def face(t, key):
    t.keys(key)
    t.run(1)
    t.keys("none")
    t.run(10)


def fraction(t, q):
    """His x put at the fraction q of a pixel (1/1024 units), the whole pixel kept (Aria's runs: .25 left, .5 right)."""
    t.write(SOMA_X, 32, (t.read(SOMA_X, 32) & ~0x3FF) | q)
    t.run(1)


def spr(slot):
    return SPRITES + 0x38 * slot


def hold(t, slot, x, y):
    """A sprite kept at (x, y) world px (its AI runs on), its touch not reaching him."""
    a = spr(slot)
    t.write(a + 4, 16, x * 4)
    t.write(a + 2, 16, y * 4)
    t.write(a + 0x26, 8, 8)


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def rom_cells(t, rom, delta):
    """The first tile row of each cloud cell (two tiles for 16 x 16, four for 32 x 32) in the image (Aria's sheet, read
    from the ROM: compared, never kept)."""
    base = CATO_SHEET + delta - 0x08000000
    return {cell: rom[base + cell[1] * 0x200 + cell[0] * 0x20:][:0x20 * (4 if cell[0] >= 4 else 2)]
            for cell in CLOUD_CELLS}


def throw(t, hx, hy, target, frames=34):
    """UP+B; per frame the slot, MP, the target (slot, x, y held until frozen) and the row-2 OAM. Returns rows."""
    rows = []
    t.keys("UP+B")
    for f in range(frames):
        if f == 3:
            t.keys("none")
        if target and not t.read(spr(target[0]) + 0x32, 8) and t.read(spr(target[0]), 16) & 1:
            hold(t, *target)
        t.run(1)
        r = {"f": f, "on": t.read(SP0, 8), "age": t.read(SP0 + 2, 8), "mp": t.read(SOMA_MP, 16), "oam": oam_row2(t),
             "mtx": matrix(t, 31), "him": him(t)}
        if target:
            a = spr(target[0])
            r.update(hp=t.read(a + 0x14, 16), fz=t.read(a + 0x32, 8), st=t.read(a, 16) & 1, row=row_kind(t, target[0]))
        rows.append(r)
    return rows


def beam_pictures(rows, seg, mtx, eye, want, tag):
    """The beam's and the eye's entries on frames 1-32 against Aria's (relative to his whole pixel on screen)."""
    bad = []
    for f in range(1, 33):
        r = rows[f]
        hx, hy = r["him"]
        segs = [(o["x"] + 16 - hx, o["y"] - hy) for o in r["oam"]
                if o["affine"] and o["double"] and o["w"] == 32 and o["h"] == 16 and o["mtx"] == 31][:3]
        aria = [tuple(s) for s in seg[f - 1] if hy + s[1] < 160][:3]     # (on the station's screen too)
        eyes = sorted((o["x"] - hx, o["y"] - hy, o["w"], o["hf"], o["vf"]) for o in r["oam"] if not o["affine"])
        if len(aria) < 2 or segs != aria or r["mtx"] != mtx[f - 1] or eyes != sorted(tuple(e) for e in eye[f - 1]):
            bad.append({"f": f, "segs": segs, "aria": seg[f - 1], "mtx": r["mtx"], "aria_mtx": mtx[f - 1], "eye": eyes,
                        "aria_eye": eye[f - 1]})
    want(not bad, "cock %s: the beam's picture differs from Aria's on %d frames, first %r", tag, len(bad),
         bad[:1])
    return len(bad)


def cock_sheet(rom, delta, which):
    """Soul graphics entry 27's tiles (which 0) or colours (1), after its 4-byte header, in the image."""
    a = int.from_bytes(rom[COCK_SHEET_ENTRY + delta - 0x08000000 + 4 * which:][:4], "little") + 4
    return a - 0x08000000


def cock(t, out, want, rom, delta):
    r = {}
    walk_to(t, 8)
    face(t, "LEFT")
    fraction(t, 0x100)                               # Aria's 172.25
    hx, hy = px(t)
    t.write(CMB + 5, 8, COCKATRICE)
    t.write(SOMA_MP, 16, 80)
    slot = spawn(t, HORNOAD, (hy + 4) * 4, (hx - 30) * 4)
    want(slot is not None, "cock: no free sprite slot")
    if slot is None:
        return r, None
    for f in range(20):
        hold(t, slot, hx - 30, hy + 4)
        t.run(1)
    hp0 = t.read(spr(slot) + 0x14, 16)
    bx, by = (hx - 8 - 38) // 16, (hy - 26 + 50) // 16      # point 2's cell (age 6: 2 x (-19, 25) from the eye)
    ca = clip_addr(t, bx, by)
    clip0 = t.read(ca, 16)
    t.write(ca, 16, MISSILE_BLOCK)
    blk = []
    t.keys("UP+B")
    rows = []
    sheet, colours = cock_sheet(rom, delta, 0), cock_sheet(rom, delta, 1)
    tiles = {}
    for f in range(34):
        if f == 3:
            t.keys("none")
        if not t.read(spr(slot) + 0x32, 8):
            hold(t, slot, hx - 30, hy + 4)
        t.run(1)
        a = spr(slot)
        rows.append({"f": f, "on": t.read(SP0, 8), "age": t.read(SP0 + 2, 8), "mp": t.read(SOMA_MP, 16),
                     "oam": oam_row2(t), "mtx": matrix(t, 31), "him": him(t), "hp": t.read(a + 0x14, 16),
                     "fz": t.read(a + 0x32, 8), "row": row_kind(t, slot)})
        blk.append(t.read(ca, 16))
        if f == 16:
            t.shot(os.path.join(out, "s-cock-16.png"))
        if f == 10:
            # the beam's texture (sheet rows 1-2, columns 12-15) and the eye's cell of the age drawn (9: Aria's
            # animation 0 shows frame 6 then, the 16 x 16 cell at sheet (8, 2)); OBJ row 2 the entry's colours
            tiles["beam"] = all(bytes(t.mem(0x06010000 + (0x90 + 32 * rr + c) * 32, 32))
                                == rom[sheet + (1 + rr) * 0x200 + (12 + c) * 0x20:][:32] for rr in range(2) for c in range(4))
            tiles["eye"] = all(bytes(t.mem(0x06010000 + (0x94 + 32 * rr + c) * 32, 32))
                               == rom[sheet + (2 + rr) * 0x200 + (8 + c) * 0x20:][:32] for rr in range(2) for c in range(2))
            tiles["row2"] = bytes(t.mem(0x05000200 + 64 + 2, 30)) == rom[colours + 2:][:30]
    if blk[-1] == MISSILE_BLOCK:
        t.write(ca, 16, clip0)
    hit = next((x["f"] for x in rows if x["hp"] != hp0 or x["fz"]), None)
    r["left"] = {"hp0": hp0, "mp": [x["mp"] for x in rows[:2]], "on": [x["on"] for x in rows], "hit": hit,
                 "after_hit": [(x["hp"], x["fz"], x["row"]) for x in rows[hit:hit + 2]] if hit is not None else None,
                 "block_broke": next((f for f, v in enumerate(blk) if v != MISSILE_BLOCK), None), "block_cell": (bx, by)}
    want(rows[0]["mp"] == 56, "cock: MP %d after the throw, wanted 80 - 24", rows[0]["mp"])
    want(all(x["on"] == SO_COCK for x in rows[:32]) and rows[32]["on"] == 0, "cock: slot 0 %r, wanted kind 0x13 on "
         "frames 0-31 and free on 32", r["left"]["on"])
    want(hit == 7 and rows[7]["hp"] == 1 and rows[7]["fz"] in (239, 240) and rows[7]["row"] == "F",
         "cock: the Hornoad (health %d) was not hit on frame 7 and left 1 health, frozen: %r", hp0, r["left"])
    want(blk[5] == MISSILE_BLOCK and blk[6] != MISSILE_BLOCK, "cock: the missile block at point 2 did not break on "
         "frame 6: %r", blk[:10])
    r["left"]["picture_bad"] = beam_pictures(rows, SEG_L, MTX_L, EYE_L, want, "left")
    r["left"]["tiles"] = tiles
    want(tiles == {"beam": True, "eye": True, "row2": True}, "cock: the beam's or the eye's tiles or OBJ row 2 are not "
         "Aria's (soul graphics entry 27): %r", tiles)
    t.run(20)
    # thrown right, his x at a half pixel (Aria's 177.5)
    face(t, "RIGHT")
    fraction(t, 0x200)
    t.write(SOMA_MP, 16, 80)
    rows = throw(t, None, None, None)
    r["right"] = {"mp": rows[0]["mp"], "picture_bad": beam_pictures(rows, SEG_R, MTX_R, EYE_R, want, "right")}
    t.run(10)
    return r, slot


def cock_at(t, slot, hx, hy, sid=None, hp=None):
    """A Cockatrice thrown left at a sprite held at the beam's first point. Returns per-frame rows of the sprite."""
    if sid is not None:
        slot = spawn(t, sid, (hy + 4) * 4, (hx - 30) * 4)
        for f in range(20):
            hold(t, slot, hx - 30, hy + 4)
            if hp is not None:
                t.write(spr(slot) + 0x14, 16, hp)
            t.run(1)
    t.write(SOMA_MP, 16, 80)
    tb = HS.Tables("mars")
    snd = []
    rows = []
    t.keys("UP+B")
    for f in range(12):
        if f == 3:
            t.keys("none")
        if not t.read(spr(slot) + 0x32, 8) and t.read(spr(slot), 16) & 1:
            hold(t, slot, hx - 30, hy + 4)
        t.run(1)
        a = spr(slot)
        snd.append(HS.fusion_row(t, tb))
        rows.append({"f": f, "st": t.read(a, 16) & 1, "hp": t.read(a + 0x14, 16), "fz": t.read(a + 0x32, 8),
                     "row": row_kind(t, slot), "pal": t.read(a + 0x20, 8),
                     "want_pal": (15 - (t.read(a + 0x1F, 8) + t.read(a + 0x35, 8))) & 0xFF})
    starts = [e for e in HS.fusion_starts(snd, tb, range(0, 8)) if e["id"] == SOUND_FREEZE]
    t.run(30)
    return slot, rows, starts


def freeze(t, out, want, hornoad):
    r = {}
    walk_to(t, 8)
    face(t, "LEFT")
    hx, hy = px(t)
    t.write(CMB + 5, 8, COCKATRICE)
    # the frozen Hornoad at 1 health, hit again: it dies
    a = spr(hornoad) if hornoad is not None else None
    if a is not None and t.read(a, 16) & 1 and t.read(a + 0x32, 8):
        _, rows, _ = cock_at(t, hornoad, hx, hy)
        r["frozen_hornoad"] = [(x["st"], x["hp"], x["fz"]) for x in rows[6:9]]
        want(rows[7]["hp"] == 0 or not rows[7]["st"], "freeze: the frozen Hornoad at 1 health was not killed: %r",
             r["frozen_hornoad"])
    else:
        want(False, "freeze: no frozen Hornoad at 1 health was left by cock")
    if a is not None:
        t.write(a, 16, 0)
    t.run(5)
    # a Ripper (freezing and the speed booster only): frozen, not hurt, its frozen row, Fusion's freezing sound
    slot, rows, starts = cock_at(t, None, hx, hy, RIPPER)
    hit = next((x["f"] for x in rows if x["fz"]), None)
    r["ripper"] = {"hit": hit, "rows": [(x["hp"], x["fz"], x["pal"], x["want_pal"]) for x in rows[6:9]],
                   "sound_starts": len(starts)}
    want(hit == 7 and rows[7]["hp"] == rows[0]["hp"] and rows[7]["fz"] in (239, 240)
         and rows[7]["pal"] == rows[7]["want_pal"],
         "freeze: the Ripper was not frozen on frame 7 without hurt, in its frozen row: %r", r["ripper"])
    want(len(starts) == 1, "freeze: Fusion's freezing sound 0x146 started %d times", len(starts))
    t.write(spr(slot), 16, 0)
    t.run(5)
    # the Mimic missile tank (missiles only): hurt, not frozen
    slot, rows, _ = cock_at(t, None, hx, hy, MIMIC, hp=200)
    r["mimic"] = [(x["hp"], x["fz"]) for x in rows[5:9]]
    want(rows[7]["hp"] < 200 and all(x["fz"] == 0 for x in rows), "freeze: the Mimic tank was not hurt and left "
         "unfrozen: %r", r["mimic"])
    t.write(spr(slot), 16, 0)
    t.run(5)
    return r


def cato(t, out, want, rom, delta):
    r = {}
    walk_to(t, 8)
    face(t, "LEFT")
    fraction(t, 0x100)
    hx, hy = px(t)
    t.write(GUARD + 1, 8, CATOBLEPAS)
    t.write(CMB + 5, 8, 0)
    t.write(SOMA_MP, 16, 80)
    slot = spawn(t, HORNOAD, (hy - 24) * 4, (hx - 30) * 4)
    for f in range(10):
        hold(t, slot, hx - 30, hy - 24)
        t.run(1)
    hp0 = t.read(spr(slot) + 0x14, 16)
    cells = rom_cells(t, rom, delta)
    keys = ["R"] * 15 + ["R+LEFT"] * 4 + ["R+RIGHT"] * 4 + ["R+DOWN"] * 4 + ["R+A"] * 4 + ["R+B"] * 4 + ["R"] * 5
    rows, bad, pal = [], [], None
    for f, k in enumerate(keys + ["none"] * 4):
        t.keys(k)
        if not t.read(spr(slot) + 0x32, 8) and t.read(spr(slot), 16) & 1:
            hold(t, slot, hx - 30, hy - 24)
        t.run(1)
        a = spr(slot)
        oam = oam_row2(t)
        x0, y0 = him(t)
        pics = []
        halves = [o for o in oam if o["w"] == 32 and o["h"] == 16 and not o["affine"]]
        for o in [o for o in oam if not o["affine"] and o["w"] == 16 and o["h"] == 16]:
            pics.append((o["x"] - x0, o["y"] - y0, 16, o["hf"], o["vf"], o["tile"]))
        for o in halves:                            # a 32 x 32 cell: its top half (the lower one when flipped)
            mate = [m for m in halves if m is not o and m["x"] == o["x"] and m["y"] == o["y"] + (16 if not o["vf"] else -16)
                    and m["tile"] == o["tile"] + 4]
            if mate:
                pics.append((o["x"] - x0, min(o["y"], mate[0]["y"]) - y0, 32, o["hf"], o["vf"], o["tile"]))
        named = []
        for (x, y, w, hf, vf, tile) in pics:
            data = bytes(t.mem(0x06010000 + tile * 32, 32 * (w // 8)))
            cell = next((c for c, d in cells.items() if d == data), None)
            named.append((x, y, w, hf, vf, cell))
        rows.append({"f": f, "k": k, "on": t.read(BR, 8), "made": t.read(BR + 3, 8), "mp": t.read(SOMA_MP, 16),
                     "anim": t.read(ANIM, 8), "pos": px(t), "dir": t.read(DIRECTION, 16), "move": t.read(MOVE, 8),
                     "pics": sorted(named),
                     "hp": t.read(a + 0x14, 16), "fz": t.read(a + 0x32, 8)})
        if 1 <= f <= 40 and sorted(named) != sorted(tuple(c[:5]) + (tuple(c[5]),) for c in CLOUDS[f - 1]):
            bad.append({"f": f, "station": sorted(named), "aria": CLOUDS[f - 1]})
        if f == 20:
            pal = bytes(t.mem(0x05000200 + 32 * 2, 32))
            t.shot(os.path.join(out, "s-cato-20.png"))
    n = len(keys)
    drops = [x["f"] for x in rows[1:n] if x["mp"] < rows[x["f"] - 1]["mp"]]
    hits = [x["f"] for x in rows[:n] if x["hp"] != (rows[x["f"] - 1]["hp"] if x["f"] else hp0)]
    r.update(on=[x["on"] for x in rows[:n]], drops=drops, made=rows[n - 1]["made"], anim=[x["anim"] for x in rows],
             pos=sorted({x["pos"] for x in rows[:n]}), dirs=sorted({x["dir"] for x in rows[:n]}),
             moves=sorted({x["move"] for x in rows[:n]}), hornoad={"hp0": hp0, "hits": hits,
                                                                   "fz": [x["fz"] for x in rows[:3]]},
             picture_bad=len(bad), first_bad=bad[:1], released=[(x["on"], x["anim"], len(x["pics"])) for x in rows[n:]])
    want(all(x["on"] == 1 for x in rows[:n]), "cato: he did not breathe on every frame R was held: %r", r["on"])
    want(all(x["anim"] == 53 for x in rows[:n]), "cato: his animation was not Aria's 53 throughout: %r", r["anim"])
    want(drops and drops[0] == 3 and all((d - 3) % 4 == 0 for d in drops) and len(drops) >= n // 4 - 1,
         "cato: MP fell on frames %r, wanted every 4th from frame 3", drops)
    want(r["made"] == (n + 4) // 5, "cato: %d clouds made in %d frames, wanted one every 5 from the first", r["made"], n)
    want(len(r["pos"]) == 1 and len(r["dirs"]) == 1 and r["moves"] == [0],
         "cato: a key moved, turned or crouched him while he breathed: %r %r %r", r["pos"], r["dirs"], r["moves"])
    want(not bad, "cato: the clouds' picture differs from Aria's on %d of frames 1-40, first %r", len(bad), bad[:1])
    want(pal[2:] == rom[CATO_PAL + delta - 0x08000000 + 2:][:30], "cato: OBJ row 2 is not the cloud's colours")
    want(any(x["fz"] for x in rows[:3]) and len(hits) >= 2 and hits[1] - hits[0] == 31, "cato: the Hornoad in the clouds' path was not "
         "frozen and hurt every 31 frames: %r", r["hornoad"])
    rel = rows[n:]
    want(rel[0]["on"] == 0 and len(rel[1]["pics"]) == 0 and [x["anim"] for x in rel[:3]] == [53, 53, rel[2]["anim"]]
         and rel[2]["anim"] != 53, "cato: let go, the breath and its clouds did not end with two frames of the pose: %r",
         r["released"])
    t.write(spr(slot), 16, 0)
    t.run(10)
    return r


def stand(t, out, want):
    """A Ripper frozen in mid-air by the first cloud; he is put above it and falls onto it."""
    r = {}
    walk_to(t, 8)
    face(t, "LEFT")
    hx, hy = px(t)
    t.write(GUARD + 1, 8, CATOBLEPAS)
    t.write(SOMA_MP, 16, 80)
    slot = spawn(t, RIPPER, (hy - 30) * 4, (hx - 30) * 4)
    for f in range(10):
        hold(t, slot, hx - 30, hy - 30)
        t.run(1)
    t.keys("R")
    for f in range(12):
        if not t.read(spr(slot) + 0x32, 8):
            hold(t, slot, hx - 30, hy - 30)
        t.run(1)
    t.keys("none")
    t.run(4)
    a = spr(slot)
    fz = t.read(a + 0x32, 8)
    top = (t.read(a + 2, 16) + (t.read(a + 0x0A, 16) - (0x10000 if t.read(a + 0x0A, 16) & 0x8000 else 0)))
    r["frozen"] = fz
    # put him over it, a little above its top, and let him fall
    t.write(SW.F_X, 16, t.read(a + 4, 16))
    t.write(SW.F_Y, 16, top - 4 * 12)
    land = []
    for f in range(40):
        t.run(1)
        land.append((t.read(SW.F_Y, 16), t.read(GROUNDED, 8), t.read(STANDING, 8), t.read(a + 0x32, 8)))
    r.update(top=top, land=land[-3:])
    want(fz > 0 and abs(land[-1][0] - top) <= 4 and land[-1][1] == 1 and land[-1][2] == 1,
         "stand: he did not come to stand on the frozen Ripper (its top %d sub-pixels): %r", top, r)
    t.write(a, 16, 0)
    t.run(10)
    return r


def air(t, out, want):
    r = {}
    walk_to(t, 8)
    t.write(GUARD + 1, 8, CATOBLEPAS)
    t.write(SOMA_MP, 16, 80)
    rows = []
    t.keys("A")
    for f in range(90):
        if f == 4:
            t.keys("A+R")
        if f == 14:
            t.keys("R")
        t.run(1)
        rows.append((t.read(GROUNDED, 8), t.read(BR, 8), t.read(SOMA_MP, 16)))
    t.keys("none")
    t.run(10)
    air_f = [f for f, x in enumerate(rows) if not x[0]]
    land = next((f for f in range(air_f[-1] + 1, len(rows)) if rows[f][0]), None) if air_f else None
    r.update(air=(air_f[:1] + air_f[-1:]) if air_f else None, land=land,
             breath=[f for f, x in enumerate(rows) if x[1]][:1], mp_air=sorted({x[2] for x in rows if not x[0]}))
    # Round 5 (the lead, 2026-11-20: "Allow use of catoblepas in midair"; m8-soma-engine-r5.md 8): he breathes in the
    # air from the frame R is held (Aria does not: measured, m8-soma-mode.md 61, its breath begins on landing), spends
    # MP there, still comes down, and breathes on after he lands. Under SOMA_MUT_CATO_GROUND, the rule as before.
    r["breath_air"] = [f for f in air_f if rows[f][1]]
    want(air_f and r["breath_air"] and r["breath_air"][0] <= 6 and len(r["mp_air"]) > 1,
         "air: he did not breathe in the air from the frame R was held (4), spending MP: %r", r)
    want(land is not None and all(rows[f][1] for f in range(land, min(land + 10, len(rows)))),
         "air: he did not land, or stopped breathing when he did: %r", r)
    return r


def session_s(img, out, want, rom, delta):
    t = T.Tracer(img, os.path.join(out, "tmp-s"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(30)
        walk_to(t, 8)
        r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        want(r["room"] == "0/8", "not in Main Deck room 8: %r", r["room"])
        r["cock"], hornoad = cock(t, out, want, rom, delta)
        r["freeze"] = freeze(t, out, want, hornoad)
        t.write(CMB + 5, 8, 0)
        r["stand"] = stand(t, out, want)
        r["cato"] = cato(t, out, want, rom, delta)
        r["air"] = air(t, out, want)
        t.shot(os.path.join(out, "s-end.png"))
    finally:
        t.close()
    return r


def unit_symbols(img):
    """The Soma unit's link map of this image: {name: address}."""
    out = {}
    with open(os.path.join(os.path.dirname(img), "units", "soma", "unit.map")) as f:
        for line in f:
            w = line.split()
            if len(w) == 2 and w[0].startswith("0x") and not w[1].startswith("0x"):
                out[w[1]] = int(w[0], 16)
    # R2 (lane P, docs/design/m14-patcher.md): the pickup tables lie in the seed region; the unit links their labels
    # as absolute symbols, which the map does not list. combined.json "seed" "symbols" gives them.
    with open(os.path.join(os.path.dirname(img), "combined.json")) as f:
        for k, v in json.load(f).get("seed", {}).get("symbols", {}).items():
            out.setdefault(k, int(v, 16))
    return out


def place(img, rom, want, seed_file):
    """The pickups the image itself carries (the unit's generated tables, read through its link map): MARS's Ice
    Missiles location (major 11, Sector 5 data room 1) gives Undine, Catoblepas and Cockatrice; the tanks of Sector 2
    rooms 25 and 50 give neither. (Played, the download is the same give_all path as every spot's; the room itself
    cannot be loaded on the bare MARS base, whose door records of rooms 5 and 6 of Sector 5 name room 255.)"""
    sym = unit_symbols(img)
    rd = lambda a, n: rom[a - 0x08000000:a - 0x08000000 + n]  # noqa: E731
    major, things, minor = sym["soma_pk_major"], sym["soma_pk_things"], sym["soma_pk_minor"]
    first, n = rd(major + 2 * ICE_MAJOR, 2)
    kinds = {4: "red soul", 5: "blue soul", 6: "yellow soul", 7: "ability soul"}
    ice = [(kinds.get(k, k), i) for k, i in zip(rd(things + 2 * first, 2 * n)[0::2], rd(things + 2 * first, 2 * n)[1::2])]
    seed = SP.load(seed_file)
    entries, _ = SP.minor_table(fusion_base.rom("mars"), seed)
    tanks = {}
    for i, e, k in entries:
        if k is not None and (seed["spots"][k]["area"], seed["spots"][k]["room"]) in ((2, 25), (2, 50)):
            f, c = rd(minor + 2 * i, 2)
            tanks["%d/%d" % (seed["spots"][k]["area"], seed["spots"][k]["room"])] = [
                (kinds.get(kk, kk), ii) for kk, ii in zip(rd(things + 2 * f, 2 * c)[0::2], rd(things + 2 * f, 2 * c)[1::2])]
    r = {"ice": ice, "tanks": tanks}
    want(ice == [("yellow soul", 0), ("blue soul", CATOBLEPAS), ("red soul", COCKATRICE - 1)],
         "place: the Ice Missiles' location gives %r, wanted Undine, Catoblepas and Cockatrice", ice)
    want(len(tanks) == 2 and all(("blue soul", CATOBLEPAS) not in v and ("red soul", COCKATRICE - 1) not in v
                                 for v in tanks.values()), "place: a Sector 2 canister still gives one: %r", tanks)
    return r


def soma_stone(check="soma-stone", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_STONE_MUTATE", "")
    seed_file = SEED
    if mut == "place":                       # the table as before the lead's decision of 2026-11-19
        seed_file = os.path.join(out, "seed-mut-place.json")
        with open(seed_file, "w", encoding="utf-8") as f:
            json.dump(SP.seed_doc(SP.placement(ice_souls=False)), f, indent=1)
    img, info = build_image(check, mut, MUT_DEFINES, base, seed=seed_file)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    rom = open(img, "rb").read()
    delta = layout.load().aria_delta
    res["S"] = session_s(img, out, want, rom, delta)
    res["place"] = place(img, rom, want, seed_file)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-stone": soma_stone}
