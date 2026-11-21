"""The Soma mode's walker (docs/design/m8-soma-pickups.md 13): Soma walked through the station with real keys, room by
room, as a player would, by a plan over the live room's blocks. Used by the soma-walk check and the spike
tools/spikes/soma-pickups/walk.py (the first slice's legs). Not a check itself (no CHECKS).

A goal list (run_goals) is walked from wherever he is:
  ("exit", AREA, ROOM)      walk to the current room's door that leads to ROOM and through it (an elevator's floor or
                            ceiling door: ridden); a missile gate in the way (Geron, the missile hatch, a Gadora) is
                            speared, a shot block beside the way is swung at, a hatch that stays shut waits for its
                            room's stabilizer parasite (speared)
  ("cell", X, Y)            walk to block (X, Y) of this room (his feet's block)
  ("tank", X, Y)            walk into the tank block (X, Y), swing there (round 5: a canister breaks by a hit, not
                            a touch), and close its box
  ("padat", X, Y, BIT)      walk onto the data pad at block (X, Y), stop, and wait for MARS's major-location BIT
  ("ride", KEY, AREA, ROOM) stand on the room's elevator and press KEY until the room is AREA/ROOM
  ("spear", ID)             throw his red soul (UP+B) at the sprite of id ID until it is gone
  ("warp", AREA, DOOR)      Fusion's own room load through door DOOR (a leg's start: written down as a poke)
  ("give", "slide")         Skeleton Blaze written into his record (what a blocked pickup gives: a poke)
  ("give", "buer")          Buer owned and equipped as his blue soul (the Sector 2 data room's: a poke)
  ("fight", ID, N)          wait for the sprite of id ID (a boss forming), then swing at it for at most N frames
  ("shell", ID, N)          throw his red soul at the secondary sprite of id ID (a Core-X's shell) for at most N
                            frames, backing off when it comes near (lane B's kite, tools/emu_checks/soma_boss.py)
  ("core", BIT)             the freed Core-X waiting at its target: under it, a jump (and the double jump) into it,
                            until MARS's major location BIT is set; then A until MARS's message lets him go
  ("mouth", X, Y, D)        a raised one-block mouth at block (X, Y), entered moving D (-1 left): from the floor below
                            beside it, a jump whose top puts his feet 2 px over the mouth's floor (the first jump's A
                            held k frames, or the double jump's), then the mid-air slide (DOWN+A, Skeleton Blaze;
                            m8-soma-mode.md 17) into it; k from 1 up until he is through (not planned: asked for)

The ledge grab (m8-soma-pickups.md 17): Fusion's rule as src/soma/soma.c ledge_grab has it is part of the flight
simulation (grab_at), so a flight may end on a ledge; the plan's nodes are the blocks he stands in and the ledges he
hangs on (("h", x, y, d): the ledge's block, d +1 when it is to his right), and from a ledge it plans UP's pull-up,
the jump away from the wall (A with the other direction, the double jump given back), the hop (A alone) and DOWN.

The walking: the room's clipdata in RAM (gBackgroundsData: MARS's rooms as loaded), its blocks' kinds from the game's
own collision and behaviour tables; a plan over the blocks he can stand on (walks; drops and jumps checked by a
simulation of his flight with soma.c's figures: jump 4.953 px/f, gravity 0.2266 rising and 0.1016 falling, walk 1.5
px/f, box 12 x 28 px; Malphas's second jump 4.125 px/f; Skeleton Blaze's slide through a one-block passage; a wall
ladder caught and climbed) by Dijkstra, done one step at a time with held keys and the same steering as the
simulation; after each step his block is read back and the plan made again from where he is. A step missed twice
is struck out. A goal with no plan stops: a block, pictured with the room's reachable blocks (blocked-A-R.txt).
Round 5 (m8-soma-pickups.md 30): a door goal with no plan also tries Buer's wheels (buer_block) at a bomb block in their
reach, when Buer is his equipped blue soul. Round 6 (m8-soma-pickups.md 42): and then the dive kick (kick_block) at a
beam block under a block he reaches, when his abilities hold the kick and the double jump (Kicker Skeleton is his from
New in the playtest seed; Malphas).
"""
import heapq
import json
import os
import time

import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402

from . import adventure_play as AP
from . import heroes_play as H
from . import samus_mode as M
from . import soma_pickups as SPC
from .soma_pickups import decode, PK
import sram_trace as T  # noqa: E402

F_X, F_Y, F_POSE = 0x0300125A, 0x0300125C, 0x03001245
AREA, ROOM, DOOR = 0x0300002C, 0x0300002D, 0x0300002E
F_SUB, F_MODE = 0x03000BE0, 0x03000BDE
CLIP_PTR, CLIP_W, CLIP_H = 0x0300009C, 0x030000A0, 0x030000A2
SOMA_HP, SOMA_MP, ABIL = 0x03006030, 0x03006032, 0x03006022
LAST_TANK = 0x03004FA4
MAJORS = 0x030006AC + 8                 # MARS MiscProgress.MajorLocations (tools/emu_checks/soma_pickups_major.py)
REC = 0x0203E800
SAMUS_ON = 0x03006000
S_GROUND, S_VY = 0x03006002, 0x03006010     # src/soma/soma.c SomaState +2 grounded, +0x10 vy (sub-px << 8)
LAD_KIND = 0x030061E0                       # soma.c struct Ladder +0: 1 wall, 2 ceiling, 3 pulling up, 4 on a ledge
F_DIR = 0x03001256                          # gSamusData.direction (KEY_RIGHT 0x10, KEY_LEFT 0x20): his facing
PLAN_LEDGES = True                          # the soma-walk-ledge check's walker mutation sets it False
SLIDE_DROPS = True                          # round 6: a slide may end over a drop (edges); False: as before
KICK_BLOCKS = True                          # round 6: kick_block (the dive kick at a beam block under him); False: none

DOORS = {}


def doors(a):
    if a not in DOORS:
        rom = fusion_base.rom("mars")
        for k in range(7):
            DOORS[k] = fusion_doors.doors(rom, k)
    return DOORS[a]


# ---------------------------------------------------------------- the room as blocks

# Fusion's clip behaviours (mf include/constants/clipdata.h enum ClipdataBehavior, numbered; VERIFIED against the live
# table gTilemapAndClipPointers.pClipBehaviors in the playtest image: crumble 0x5A -> 0x23, rungs 0x19/0x1A -> 8,
# elevator 0x29/0x2A -> 2/1, shot blocks 0x50-0x53, 0x5B-0x5D, 0x60-0x61 -> 0x10-0x15, 0x1B-0x1F).
BEH_ELEVATOR = (1, 2)
BEH_WALL_LADDER = 8
BEH_SHOT = set(range(0x10, 0x16)) | set(range(0x1B, 0x20))
BEH_CRUMBLE = 0x23
CEILING_SLOPES = range(0x21, 0x27)  # mf CLIPDATA_*_CEILING_SLOPE: collision type 0 in the table, solid to her (and him)
CLIP_POINTERS = 0x03004DDC          # mf gTilemapAndClipPointers: +4 pClipCollisions (u8), +8 pClipBehaviors (u16)


def kind(col, beh):
    """'solid', 'air', 'slope', 'plat' (pass-through from below, or an elevator), 'door' (a hatch: opened by a swing)
    for one clip value's collision type (mf ClipdataType: 0 air, 1 solid, 2-7 floor slopes, 8 enemy-only, 9 stop
    enemy, 10 tank, 11 door, 12 pass-through bottom) and behaviour. Breakable blocks are solid (the walker breaks shot
    blocks itself, spear_block); crumble blocks are planned as holes (they give way under him)."""
    if beh == BEH_CRUMBLE:
        return "air"
    if beh in BEH_ELEVATOR:
        return "plat"
    if col in (0, 8, 9, 10):
        return "air"
    if col == 1:
        return "solid"
    if 2 <= col <= 7:
        return "slope"
    if col == 11:
        return "door"
    if col == 12:
        return "plat"
    return "solid"


class Room:
    def __init__(self, t):
        self.a, self.r = t.read(AREA, 8), t.read(ROOM, 8)
        self.w, self.h = t.read(CLIP_W, 16), t.read(CLIP_H, 16)
        raw = t.mem(t.read(CLIP_PTR, 32), 2 * self.w * self.h)
        self.v = [raw[2 * i] | raw[2 * i + 1] << 8 for i in range(self.w * self.h)]
        cols = t.mem(t.read(CLIP_POINTERS + 4, 32), 0x100)
        behs = t.mem(t.read(CLIP_POINTERS + 8, 32), 0x200)
        self.beh_of = [behs[2 * v] | behs[2 * v + 1] << 8 for v in range(0x100)]
        self.b = [0 if v & 0x8000 or v >= 0x100 else self.beh_of[v] for v in self.v]
        self.k = ["solid" if v & 0x8000 or v >= 0x100 or v in CEILING_SLOPES else kind(cols[v], self.beh_of[v])
                  for v in self.v]
        if t.read(GUARD, 8) == 1 and t.read(GUARD + 1, 8) == BUER:     # round 5: Buer's wheels out break bomb blocks
            self.k = ["air" if b in BEH_BOMB else k for b, k in zip(self.b, self.k)]   # as he walks (buer_block)
        self.doors = [d for d in doors(self.a) if d["room"] == self.r]

    def beh(self, x, y):
        return self.b[y * self.w + x] if 0 <= x < self.w and 0 <= y < self.h else 0

    def rung(self, x, y):
        return self.beh(x, y) == BEH_WALL_LADDER

    def elevators(self):
        return [(i % self.w, i // self.w) for i, b in enumerate(self.b) if b in BEH_ELEVATOR]

    def c(self, x, y):
        if x < 0 or x >= self.w:
            return "solid"
        if y < 0:
            return "solid"
        if y >= self.h:
            return "air"
        return self.k[y * self.w + x]

    def foot_ok(self, x, y):           # his feet's block while passing
        return self.c(x, y) in ("air", "door", "plat", "slope")

    def head_ok(self, x, y):
        return self.c(x, y) in ("air", "door", "plat")

    def body(self, x, y):
        return self.c(x, y) in ("air", "door", "plat") and self.head_ok(x, y - 1)

    def stand(self, x, y):
        f = self.c(x, y)
        if f not in ("air", "door", "slope"):
            return False
        if not self.head_ok(x, y - 1):
            return False
        return f == "slope" or self.c(x, y + 1) in ("solid", "slope", "plat")

    def free(self, x, y):              # a block the ledge rule reads as not solid (strict: air or an open door)
        return self.c(x, y) in ("air", "door")

    def ledges(self):
        """Every ledge Fusion's rule can catch in this room (soma.c ledge_grab, m8-soma-mode.md 52): hang nodes
        ("h", cx, L, d): block (cx, L) solid, the block over it free, and his column cx - d free from the row over the
        ledge to the one under his feet while he hangs (rows L-1 .. L+2; his feet 34.75 px under the ledge's top)."""
        if "_ledges" not in self.__dict__:
            out = []
            for L in range(1, self.h):
                for cx in range(self.w):
                    if self.c(cx, L) != "solid" or not self.free(cx, L - 1):
                        continue
                    for d in (-1, 1):
                        hc = cx - d
                        if 0 <= hc < self.w and all(self.free(hc, r) for r in range(L - 1, L + 3)):
                            out.append(("h", cx, L, d))
            self._ledges = out
        return self._ledges

    def draw(self, marks=()):
        sym = {"solid": "#", "air": ".", "slope": "/", "plat": "=", "door": "H"}
        rows = []
        for y in range(self.h):
            row = [sym[self.c(x, y)] for x in range(self.w)]
            rows.append(row)
        for d in self.doors:
            for y in range(d["y"][0], d["y"][1] + 1):
                for x in range(d["x"][0], d["x"][1] + 1):
                    if 0 <= x < self.w and 0 <= y < self.h:
                        rows[y][x] = "D"
        for ch, cells in marks:
            for (x, y) in [c_ for c_ in cells if len(c_) == 2]:
                if 0 <= x < self.w and 0 <= y < self.h:
                    rows[y][x] = ch
        return ["%3d %s" % (y, "".join(r)) for y, r in enumerate(rows)]


# ---------------------------------------------------------------- the plan

VY0, DJ_VY, G_UP, G_DOWN, FALL_MAX, WALK_PX, HALF, TALL = 4.953, 4.125, 0.2266, 0.164, 6.0, 1.5, 6.0, 28.0


def hits(rm, nx, ny, plat_top=None):
    """His box (12 x 28 px, feet at ny) meets a solid block."""
    for by in range(int((ny - TALL) // 16), int((ny - 0.01) // 16) + 1):
        for bx in range(int((nx - HALF) // 16), int((nx + HALF - 0.01) // 16) + 1):
            if rm.c(bx, by) == "solid":
                return True
    return False


def ground_under(rm, nx, ny):
    """The row of the block his feet stand on (feet at ny, falling onto it), or None."""
    by = int(ny // 16)
    for bx in range(int((nx - HALF + 1) // 16), int((nx + HALF - 1.01) // 16) + 1):
        if rm.c(bx, by) in ("solid", "slope", "plat"):
            return by
    return None


HAND, HANG_FEET, HOP_VY = 7.75, 34.75, 4.0     # soma.c LEDGE_DX 31 sub-px; his feet 139 sub-px under the ledge's
                                               # top while he hangs (LEDGE_SNAP); HANG_HOP_VY 16 sub-px a frame


def grab_at(rm, x, ny, y, d):
    """Fusion's ledge test as soma.c ledge_grab makes it at the end of a frame in the air (not rising, the direction he
    faces held: d), at her 4 px steps over the stretch his feet crossed this frame (y to ny): nothing solid 8 px under
    his feet nor 40 px over them, the ledge's block 28 px over his feet in front of his hand (7.75 px ahead of his
    middle) and free 32 px over them. Returns the hang node ("h", cx, L, d) or None."""
    if not d or not PLAN_LEDGES:
        return None
    hx = x + d * HAND
    bx, hb = int(x // 16), int(hx // 16)
    yy = ny
    while True:
        if yy <= y and yy != ny:
            return None
        if rm.free(bx, int((yy + 8) // 16)) and rm.free(bx, int((yy - 40) // 16)) \
                and rm.c(hb, int((yy - 28) // 16)) == "solid" and rm.free(hb, int((yy - 32) // 16)):
            return ("h", hb, int((yy - 28) // 16), d)
        yy -= 4


def hang_xy(h):
    """Where he hangs on ledge node h: his middle against the ledge's wall, his feet 34.75 px under its top."""
    _, cx, L, d = h
    return (cx * 16 - HALF - 0.25 if d > 0 else (cx + 1) * 16 + HALF), L * 16 + HANG_FEET


def fly(rm, start, x, y, target, steer, use_dj, jump=True):
    """His flight with soma.c's figures, frame by frame, steering to the target block's middle; returns the block he
    lands in, the ledge he catches (a hang node, Fusion's rule: grab_at) or None.
    start "stand": from his feet at (x, y) on a floor, a jump (jump) or a drop walked off the edge (not jump);
    "hjump" (on a ledge, A with the other direction: his jump, away from the wall), "hop" (A alone: 4 px a frame up),
    "letgo" (DOWN): the frame of the key moves nothing, then the air. steer: 0 at once, 1 once his feet are above the
    target's floor (or past his top). use_dj: the double jump at the top (holding on gives it back)."""
    tc = target[0] * 16 + 8
    tfloor = (target[1] + 1) * 16
    if start == "stand":
        vy = -VY0 if jump else 0.0
        airborne = rising = jump
    else:
        vy = {"hjump": -VY0, "hop": -HOP_VY, "letgo": 0.0}[start]
        jump = airborne = rising = start != "letgo"
    dj_done = not use_dj
    for f in range(240):
        if not airborne:                              # walking on the start floor toward the edge
            d = 1 if tc > x else -1
            nx = x + d * WALK_PX
            if hits(rm, nx, y):
                return None
            x = nx
            if ground_under(rm, x, y + 0.5) is None:
                airborne = True
            continue
        go = steer == 0 or (y < tfloor - 1) or (not rising)
        if start == "stand" and not jump and f < 2:
            go = True
        d = 0
        if go and abs(x - tc) > 3:
            d = 1 if tc > x else -1
        nx = x + d * WALK_PX
        if d and not hits(rm, nx, y):
            x = nx
        if vy >= 0 and rising:
            rising = False
            if not dj_done:
                dj_done = True
                vy = -DJ_VY
                rising = True
        vy += G_UP if vy < 0.125 else G_DOWN
        vy = min(vy, FALL_MAX)
        ny = y + vy
        if vy < 0:
            if hits(rm, x, ny):
                vy = 0.0
                ny = y
        else:
            row = ground_under(rm, x, ny)
            if row is not None and y <= row * 16 + 0.01:
                fy = row * 16.0                       # landed: walk on toward the target's middle (as the keys do)
                for _ in range(30):
                    if abs(x - tc) <= 3:
                        break
                    d = 1 if tc > x else -1
                    nx = x + d * WALK_PX
                    if hits(rm, nx, fy) or ground_under(rm, nx, fy + 0.5) is None:
                        break
                    x = nx
                return (int(x // 16), row - 1)
            if hits(rm, x, ny):
                return None
            h = grab_at(rm, x, ny, y, d)
            if h:
                return h
        y = ny
        if y > (rm.h + 2) * 16:
            return None
    return None


def sim(rm, lx, cell, target, jump, steer, dj):
    """His flight from launch x lx (px) standing in block `cell` (fly from a floor)."""
    return fly(rm, "stand", lx, (cell[1] + 1) * 16.0, target, steer, dj, jump)


def ledges_near(rm, x, y, J):
    """Ledges whose top his hand may reach from feet in row y: within 8 columns, from J + 3 rows above down."""
    return [h for h in rm.ledges() if abs(h[1] - x) <= 8 and y - J - 3 <= h[2] <= y + 12]


def jump_ways(rm, x, y, J, dj):
    """Every flight from standing block (x, y): {landing block or hang node: (launch px, jump, steer, use_dj,
    steering target)}. A flight aimed at one block may end on a ledge (Fusion's grab): that is a way too."""
    out = {}
    memo = {}
    los = [x * 16 + 8, x * 16 + 3, x * 16 + 13]
    targets = []
    for x2 in range(x - 7, x + 8):
        for y2 in range(y - J - 1, y + 40):
            if (x2, y2) == (x, y) or not rm.stand(x2, y2):
                continue
            if abs(x2 - x) <= 1 and y2 == y:
                continue
            targets.append(((x2, y2), (x2, y2)))
    targets += [(h, (h[1], h[2] - 1)) for h in ledges_near(rm, x, y, J)]
    for goal, aim in targets:
        if goal in out:
            continue
        hang = len(goal) == 4
        done = False
        for jump in (True, False):
            if not jump and (aim[1] <= y or aim[0] == x):
                continue
            for lx in los:
                if not jump and lx != los[0]:
                    continue
                for steer in (0, 1):
                    for use_dj in ((False, True) if (dj and jump) else (False,)):
                        tc = aim[0] * 16 + 8
                        key = (lx, jump, steer, use_dj, tc, (aim[1] + 1) * 16 if steer and jump else None)
                        if key not in memo:
                            memo[key] = sim(rm, lx, (x, y), aim, jump, steer, use_dj)
                        land = memo[key]
                        if land and len(land) == 4 and land not in out:
                            out[land] = (lx, jump, steer, use_dj, aim)
                        if land == goal:
                            out[goal] = (lx, jump, steer, use_dj, aim)
                            done = True
                            break
                    if done:
                        break
                if done:
                    break
            if done:
                break
    return out


def hang_ways(rm, h, J, dj):
    """Every flight from ledge node h: {landing block or hang node: (start, steer, use_dj, steering target)}; start
    "hjump" (A with the direction away from the wall), "hop" (A alone) or "letgo" (DOWN)."""
    out, memo = {}, {}
    hx, hy = hang_xy(h)
    fx, fy = int(hx // 16), int(hy // 16)
    targets = []
    for x2 in range(fx - 7, fx + 8):
        for y2 in range(fy - J - 1, fy + 30):
            if rm.stand(x2, y2):
                targets.append(((x2, y2), (x2, y2)))
    targets += [(g, (g[1], g[2] - 1)) for g in ledges_near(rm, fx, fy, J) if g != h]
    for goal, aim in targets:
        if goal in out:
            continue
        done = False
        for start in ("hjump", "hop", "letgo"):
            if start == "hjump" and (aim[0] - fx) * h[3] > 0:
                continue                                  # the jump away goes away from the wall
            for steer in (0, 1):
                for use_dj in ((False, True) if (dj and start != "letgo") else (False,)):
                    tc = aim[0] * 16 + 8
                    key = (start, steer, use_dj, tc, (aim[1] + 1) * 16 if steer and start != "letgo" else None)
                    if key not in memo:
                        memo[key] = fly(rm, start, hx, hy, aim, steer, use_dj)
                    land = memo[key]
                    if land and land != h and len(land) == 4 and land not in out:
                        out[land] = (start, steer, use_dj, aim)
                    if land == goal:
                        out[goal] = (start, steer, use_dj, aim)
                        done = True
                        break
                if done:
                    break
            if done:
                break
    return out


def hang_edges(rm, h, J, banned, dj=False, slide=False):
    """Moves from ledge node h: UP's pull-up onto the ledge's top where Fusion's rule lets him (the block over the
    ledge and the one over him free, and the one over that free unless he has the slide), and the flights."""
    _, cx, L, d = h
    out = []
    if rm.free(cx - d, L - 1) and rm.free(cx, L - 1) and (rm.free(cx, L - 2) or slide) and rm.stand(cx, L - 1):
        out.append(("pull", (cx, L - 1), 3.0, None))
    cache = rm.__dict__.setdefault("ways", {})
    key = (h, dj)
    if key not in cache:
        cache[key] = hang_ways(rm, h, J, dj)
    hx, hy = hang_xy(h)
    for g, how in cache[key].items():
        gx, gy = (g[1], g[2] + 2) if len(g) == 4 else g
        cost = 3.0 + 0.5 * abs(gx - hx // 16) + 0.3 * abs(gy - hy // 16)
        out.append((how[0], g, cost, how))
    return [e for e in out if (e[0], h, e[1]) not in banned]


def edges(rm, x, y, J, banned, dj=False, slide=False):
    """Moves from standing block (x, y): (kind, (x2, y2) or a hang node, cost, how)."""
    out = []
    for dx in (-1, 1):
        for dy in (0, -1, 1):                              # level, or a slope's step
            if dy and not (rm.c(x, y) == "slope" or rm.c(x + dx, y + dy) == "slope"):
                continue
            if rm.stand(x + dx, y + dy) and rm.head_ok(x + dx, y - 1 + min(dy, 0)):
                out.append(("walk", (x + dx, y + dy), 1.0, None))
    if slide:                                               # Skeleton Blaze: DOWN+A through a one-block passage
        for dx in (-1, 1):                                  # (slides chained from the crouch: up to 9 blocks long)
            tun = 0
            for k in range(1, 12):
                cx = x + dx * k
                if rm.c(cx, y) not in ("air", "door"):
                    break
                if rm.head_ok(cx, y - 1):
                    if tun and rm.stand(cx, y) and ("slide", (x, y), (cx, y)) not in banned:
                        out.append(("slide", (cx, y), 4.0 + k, (dx,)))
                    elif tun and SLIDE_DROPS:
                        # round 6 (m8-soma-pickups.md 42): the passage opens over a drop (Sector 2 room 13's opening
                        # into its one-wide shaft): he slides out and falls to the floor below
                        y2 = y
                        while not rm.stand(cx, y2) and y2 + 1 < rm.h and rm.c(cx, y2 + 1) in ("air", "door"):
                            y2 += 1
                        if y2 > y and rm.stand(cx, y2):
                            out.append(("slide", (cx, y2), 4.0 + k + 0.5 * (y2 - y), (dx,)))
                    break
                tun += 1
                if tun > 9:
                    break
    for dx in (-1, 1):                                     # a wall ladder beside him: jump, catch, climb, pull up
        cx = x + dx
        for gy in range(y, y - 4, -1):
            if rm.rung(cx, gy):
                ty = gy
                while rm.rung(cx, ty - 1):
                    ty -= 1
                if rm.stand(cx, ty - 1) and ("ladder", (x, y), (cx, ty - 1)) not in banned:
                    out.append(("ladder", (cx, ty - 1), 5.0, (dx, ty)))
                break
    cache = rm.__dict__.setdefault("ways", {})          # per loaded room: a broken block or opened hatch reloads it
    key = (x, y, dj)
    if key not in cache:
        cache[key] = jump_ways(rm, x, y, J, dj)
    for g, how in cache[key].items():
        gx, gy = (g[1], g[2] + 2) if len(g) == 4 else g
        cost = (3.0 if how[1] else 2.0) + 0.5 * abs(gx - x) + 0.3 * abs(gy - y)
        out.append(("jump" if how[1] else "drop", g, cost, how))
    return [e for e in out if (e[0], (x, y), e[1]) not in banned]


def plan(rm, start, goals, J, banned, dj=False, slide=False):
    """Dijkstra from start to any goal block: [(kind, from, to, how), ...] or None; also the reached set."""
    dist, prev, q, n_ = {start: 0.0}, {}, [(0.0, 0, start)], 0
    while q:
        d, _, s = heapq.heappop(q)
        if d > dist.get(s, 1e9):
            continue
        if s in goals:
            path = []
            while s != start:
                k, p, how = prev[s]
                path.append((k, p, s, how))
                s = p
            return path[::-1], set(dist)
        es = hang_edges(rm, s, J, banned, dj, slide) if len(s) == 4 else edges(rm, s[0], s[1], J, banned, dj, slide)
        for k, n, c, how in es:
            nd = d + c
            if nd < dist.get(n, 1e9):
                dist[n] = nd
                prev[n] = (k, s, how)
                n_ += 1
                heapq.heappush(q, (nd, n_, n))
    return None, set(dist)


def door_goals(rm, d):
    """Standing blocks from which he goes through door d, and how: ('side', dir) or ('up'|'down', None)."""
    x0, x1, y0, y1 = d["x"][0], d["x"][1], d["y"][0], d["y"][1]
    if x0 == x1:                                            # a door in a side wall
        g = set()
        for dx in (1, 2, 3, -1, -2, -3):
            for y in range(y0 - 1, y1 + 2):
                if rm.stand(x0 + dx, y):
                    g.add((x0 + dx, y))
        left = x0 < rm.w // 2
        if any(rm.stand(x0 + 1, y) or rm.c(x0 + 1, y) != "solid" for y in range(y0, y1 + 1)) and x0 + 1 < rm.w:
            if any(rm.c(x0 - 1, y) != "solid" for y in range(y0, y1 + 1)) and x0 >= 1:
                pass
        return g, ("side", "LEFT" if left else "RIGHT")
    g = set()
    if y0 <= 3:                                             # in the ceiling
        for x in range(x0, x1 + 1):
            for y in range(y1 + 1, y1 + 6):
                if rm.stand(x, y):
                    g.add((x, y))
        return g, ("up", None)
    for x in range(x0 - 1, x1 + 2):                         # in the floor
        for y in range(y0 - 6, y0):
            if rm.stand(x, y):
                g.add((x, y))
    return g, ("down", None)


# ---------------------------------------------------------------- doing it

class Walker:
    def __init__(self, t, out, log):
        self.t, self.out, self.log = t, out, log
        self.frames0 = None

    def pos(self):
        return self.t.read(F_X, 16), self.t.read(F_Y, 16)

    def cell(self):
        x, y = self.pos()
        return x // 64, y // 64

    def hanging(self):
        return self.t.read(LAD_KIND, 8) == 4

    def node(self):
        """Where the plan starts: his feet's block, or the ledge he hangs on ("h", cx, L, d)."""
        if not self.hanging():
            return self.cell()
        x, y = self.pos()
        d = 1 if self.t.read(F_DIR, 16) & 0x10 else -1
        return ("h", (x + 31 * d) // 64, (y - 139) // 64, d)

    def J(self):
        return 4 if self.dj() else 3

    def dj(self):
        return bool(self.t.read(ABIL, 8) & 4)

    def riding(self):
        """Carried by an elevator (Samus's elevator pose, or his body handed to her code: SomaState +0x26)."""
        return self.t.read(F_POSE, 8) == 23 or self.t.read(0x03006026, 8) != 0

    def in_play(self):
        return self.t.read(F_SUB, 16) == 2

    def settle(self, n=200):
        """Run with no key until he stands still (y unchanged 4 frames)."""
        t = self.t
        t.keys("none")
        py, still = None, 0
        for i in range(n):
            t.run(1)
            y = t.read(F_Y, 16)
            still = still + 1 if y == py else 0
            py = y
            if still >= 4 and self.in_play():
                return i
        return None

    def walk_to(self, x2, maxf=400):
        t = self.t
        lo, hi = x2 * 64 + 20, x2 * 64 + 44
        stuck, px = 0, None
        for i in range(maxf):
            x = t.read(F_X, 16)
            if lo <= x <= hi:
                break
            t.keys("RIGHT" if x < lo else "LEFT")
            t.run(1)
            stuck = stuck + 1 if x == px else 0
            px = x
            if stuck > 20 or not self.in_play():
                break
        t.keys("none")
        self.settle(60)

    def slide(self, s, g, how):
        """Skeleton Blaze's slide: face the passage, DOWN held, A pressed; again from the crouch if he stops inside."""
        t = self.t
        d = "RIGHT" if how[0] > 0 else "LEFT"
        self.walk_to(s[0])
        t.keys(d)
        t.run(2)
        n = 0
        for n in range(6):
            t.keys("DOWN")
            t.run(2)
            t.keys("DOWN+A")
            t.run(2)
            t.keys("DOWN")
            t.run(40)
            if self.cell()[0] == g[0] or (how[0] > 0) == (self.cell()[0] > g[0]):
                break
        t.keys(d)
        t.run(6)
        t.keys("none")
        self.settle(30)
        return {"slides": n + 1}

    def climb(self, s, g, how):
        """A wall ladder: from his block's middle jump at the wall (direction and A), keep the direction held so that
        he catches the rungs, then UP until he is pulled up on top and stands."""
        t = self.t
        dx, ty = how
        d = "RIGHT" if dx > 0 else "LEFT"
        self.walk_to(s[0])
        caught = None
        for i in range(500):
            ks = [d]
            if i < 20:
                ks.append("A")
            elif i > 30:
                ks.append("UP")
            t.keys("+".join(ks))
            t.run(1)
            if caught is None and i > 4 and t.read(S_GROUND, 8) == 0 and t.read(S_VY, 32) == 0:
                caught = i
            if i > 40 and t.read(S_GROUND, 8) and t.read(F_Y, 16) // 64 <= g[1]:
                break
            if not self.in_play():
                break
        t.keys("none")
        self.settle(60)
        return {"caught": caught, "frames": i}

    def flight(self, s, g, how, start="stand"):
        """Do one simulated flight: walk to the launch x (from a floor), then the same keys as the simulation (A held
        while rising, a second A at the top for the double jump, the direction toward the steering target's middle).
        From a ledge (start "hjump", "hop", "letgo") the first frame is the key that leaves it: A with the direction
        away from the wall, A alone, DOWN. Ends when he lands or catches a ledge."""
        t = self.t
        first = None
        if start == "stand":
            lx, jump, steer, use_dj = how[:4]
            aim = how[4] if len(how) > 4 else g
            lxs = int(lx * 4)
            for _ in range(90):
                cx = t.read(F_X, 16)
                if abs(cx - lxs) <= 3:
                    break
                t.keys("RIGHT" if cx < lxs else "LEFT")
                t.run(1)
            t.keys("none")
            t.run(1)
        else:
            _, steer, use_dj, aim = how
            jump = start != "letgo"
            first = {"hjump": ("LEFT" if s[3] > 0 else "RIGHT") + "+A", "hop": "A", "letgo": "DOWN"}[start]
        tc = (aim[0] * 16 + 8) * 4
        tfloor = (aim[1] + 1) * 64
        py = t.read(F_Y, 16)
        y0, top, air, rising, dj_at, started = py, py, 0, jump, None, False
        for i in range(260):
            if first:
                t.keys(first)
                t.run(1)
                first = None
                air = 1
                continue
            cx, cy = t.read(F_X, 16), t.read(F_Y, 16)
            vy = t.read(S_VY, 32)
            vy = vy - (1 << 32) if vy & 0x80000000 else vy
            go = steer == 0 or cy < tfloor - 4 or not rising or (not jump and i < 2)
            ks = []
            if go and abs(cx - tc) > 12:
                ks.append("RIGHT" if tc > cx else "LEFT")
            if vy < 0:
                started = True
            if jump and rising and started and vy >= 0:
                rising = False
                if use_dj and dj_at is None:
                    dj_at = i
            if jump and i < 40 and dj_at is None and rising:
                ks.append("A")
            if dj_at is not None and dj_at + 1 <= i < dj_at + 30:
                ks.append("A")
                if i == dj_at + 1:
                    rising = True
            t.keys("+".join(ks) if ks else "none")
            t.run(1)
            ny = t.read(F_Y, 16)
            if os.environ.get("JDEBUG"):
                print("   f", i, "+".join(ks), t.read(F_X, 16), ny, vy, flush=True)
            top = min(top, ny)
            if self.hanging():                         # a ledge caught (Fusion's rule): the flight ends there
                break
            grounded = t.read(S_GROUND, 8)
            if not grounded:
                air += 1
            elif air:
                for _ in range(30):                   # landed: on toward the target's middle
                    cx = t.read(F_X, 16)
                    if abs(cx - tc) <= 12 or not t.read(S_GROUND, 8):
                        break
                    t.keys("RIGHT" if tc > cx else "LEFT")
                    t.run(1)
                break
            if not self.in_play():
                break
        t.keys("none")
        self.settle(60)
        return {"rise_px": (y0 - top) // 4, "dj": dj_at is not None, "hang": self.hanging()}

    def pull(self):
        """On a ledge: UP, Fusion's pull-up onto its top (24 frames), then still until he stands."""
        t = self.t
        n0 = t.read(0x030064CD, 8)                  # soma.c struct Pull +9: pull-ups made
        t.keys("UP")
        for i in range(4):
            t.run(1)
            if t.read(LAD_KIND, 8) == 3:
                break
        t.keys("none")
        for i in range(80):
            t.run(1)
            if t.read(LAD_KIND, 8) == 0 and t.read(S_GROUND, 8):
                break
        self.settle(30)
        return {"pulled": t.read(0x030064CD, 8) != n0}

    def go(self, goals, how, what, max_steps=120):
        """Walk to any of the goal blocks (a set). Returns (ok, info)."""
        t = self.t
        rm = Room(t)
        banned, fails, steps, jumps = set(), {}, 0, []
        self.settle(60)
        while steps < max_steps:
            if not self.in_play():
                for _ in range(600):
                    t.run(1)
                    if self.in_play():
                        break
                if not self.in_play() or Room(t).r != rm.r:
                    return False, {"why": "not in play", "sub": t.read(F_SUB, 16)}
            s = self.node()
            if s in goals:
                return True, {"steps": steps, "jumps": jumps}
            if len(s) == 2 and not rm.stand(*s):
                # in a spot the model does not call standable (a slope's edge, a hatch): try its neighbours
                for alt in ((s[0], s[1] - 1), (s[0] - 1, s[1]), (s[0] + 1, s[1]), (s[0], s[1] + 1)):
                    if rm.stand(*alt):
                        s = alt
                        break
            path, reached = plan(rm, s, goals, self.J(), banned, self.dj(), bool(self.t.read(ABIL, 8) & 2))
            reached = {n for n in reached if len(n) == 2}
            if not path:
                self.blocked(rm, reached, goals, what)
                self.last_reached = reached
                return False, {"why": "no plan", "at": s, "J": self.J(), "reached": len(reached), "jumps": jumps}
            k, a, b, how = path[0]
            if k == "walk":
                end = b
                dirn = b[0] - a[0]
                for k2, a2, b2, _ in path[1:]:
                    if k2 != "walk" or b2[0] - a2[0] != dirn:
                        break
                    end = b2
                self.walk_to(end[0])
                exp = end
            elif k == "slide":
                r = self.slide(a, b, how)
                exp = b
                jumps.append([k, list(a), list(b), r])
            elif k == "ladder":
                r = self.climb(a, b, how)
                exp = b
                jumps.append([k, list(a), list(b), r])
            elif k == "pull":
                r = self.pull()
                exp = b
                jumps.append([k, list(a), list(b), r])
            elif k in ("hjump", "hop", "letgo"):
                r = self.flight(a, b, how, k)
                exp = b
                jumps.append([k, list(a), list(b), r["rise_px"], r["dj"]])
            else:
                r = self.flight(a, b, how)
                exp = b
                jumps.append([k, list(a), list(b), r["rise_px"], r["dj"]])
            steps += 1
            now = self.node()
            jumps.append(["hp", t.read(SOMA_HP, 16), [hex(a_) for a_, _, _ in sprites_at(t)][:8]])
            if now != exp:
                n = fails.get((a, b), 0) + 1
                fails[(a, b)] = n
                if n >= 2:
                    banned.add((k, a, b))
                jumps.append(["missed", list(exp), list(now)])
        return False, {"why": "too many steps", "at": self.cell()}

    def blocked(self, rm, reached, goals, what):
        name = "blocked-%d-%d" % (rm.a, rm.r)
        self.t.shot(os.path.join(self.out, name + ".png"))
        with open(os.path.join(self.out, name + ".txt"), "w") as f:
            f.write("%s: no way from %s (J %d). '*' reached, 'G' goals, '@' him\n" % (what, self.cell(), self.J()))
            f.write("\n".join(rm.draw([("*", reached), ("G", goals), ("@", [self.cell()])])) + "\n")

    def through(self, d, how):
        """Go through door d from where he stands: walk (swinging) into it, or jump into a ceiling door."""
        t = self.t
        a0, r0 = t.read(AREA, 8), t.read(ROOM, 8)
        x0, x1 = d["x"]
        hp0 = t.read(SOMA_HP, 16)
        for i in range(400):
            if t.read(ROOM, 8) != r0 or t.read(AREA, 8) != a0 or not self.in_play():
                break
            if t.read(SOMA_HP, 16) < hp0 // 3:
                break
            if i % 30 == 0:
                self.log.setdefault("through_trace", []).append(
                    [d["index"], i, t.read(SOMA_HP, 16), list(self.cell()),
                     [(hex(a), b // 64, c // 64) for a, b, c in sprites_at(t)]])
            x = t.read(F_X, 16)
            if how[0] == "side":
                kk = "LEFT" if d["x"][0] * 64 < x else "RIGHT"
                if (i // 3) % 5 == 0 and i < 300 and i > 8:
                    kk += "+B"
            else:
                c = (x0 + x1 + 1) * 32
                kk = "RIGHT" if x < c - 16 else ("LEFT" if x > c + 16 else "")
                if how[0] == "up" and i % 40 < 24:
                    kk = (kk + "+A") if kk else "A"
                kk = kk or "none"
            t.keys(kk)
            t.run(1)
        t.keys("none")
        for _ in range(400):
            t.run(1)
            if self.in_play() and (t.read(ROOM, 8) != r0 or t.read(AREA, 8) != a0):
                break
        self.settle(60)
        return (t.read(AREA, 8), t.read(ROOM, 8)) != (a0, r0)


def state(t):
    return {"f": t.frame(), "room": "%d/%d" % (t.read(AREA, 8), t.read(ROOM, 8)), "xy": [t.read(F_X, 16), t.read(F_Y, 16)],
            "cell": [t.read(F_X, 16) // 64, t.read(F_Y, 16) // 64], "hp": t.read(SOMA_HP, 16),
            "mp": t.read(SOMA_MP, 16), "abil": t.read(ABIL, 8), "sub": t.read(F_SUB, 16)}


def to_station(t, p, P):
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 1, P, "New as SOMA")
    for _ in range(200):
        t.run(1)
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    M.talk(p, M.MINA_X)
    M.go_yes(p, P, "yes")
    rel = M.release(t)
    t.keys("RIGHT")
    t.run(2)
    t.keys("none")
    t.run(20)
    return rel


def warp(t, a, door):
    t.write(AREA, 8, a)
    t.write(DOOR, 8, door)
    t.write(0x03004E0C, 16, 0)
    t.write(0x03004E38, 16, 0)
    t.write(F_SUB, 16, 3)
    for _ in range(400):
        t.run(1)
        if t.read(F_SUB, 16) == 2 and t.read(AREA, 8) == a:
            break
    t.run(20)


def box_text(t):
    """The Soma unit's box, the page on show (round 4: pickups.c TX), decoded."""
    return SPC.box_text(t)


def wait_box(t, shot):
    touched = None
    for f in range(700):
        lt = t.read(LAST_TANK, 16)
        if touched is None and lt:
            touched = f
        if touched is not None and f == touched + 40:
            t.shot(shot)
        if touched is not None and not lt and f > touched:
            t.keys("none")
            return touched, f
        t.keys("A" if touched is not None and f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    return touched, None


def spear_at(t, w, sid, e):
    """Throw his red soul (UP+B: the Winged Skeleton's spear, a missile to Fusion) at the sprite of id sid until it is
    gone; walks first to a block 3-6 blocks from it on its row."""
    def spr(hp=False):
        d = t.mem(0x03000140, 24 * 0x38)
        for i in range(24):
            b_ = d[i * 0x38:(i + 1) * 0x38]
            if b_[0] & 1 and b_[0x1D] == sid:
                if hp:
                    return b_[0x14] | b_[0x15] << 8
                return (b_[4] | b_[5] << 8), (b_[2] | b_[3] << 8)
        return None
    sp = spr()
    e["sprite"] = sp
    if not sp:
        return False
    rm = Room(t)
    sx, sy = sp[0] // 64, sp[1] // 64
    me = w.cell()
    side = -1 if me[0] < sx else 1
    goals = {(sx + side * k, yy) for k in (2, 3) for yy in range(sy - 1, sy + 3) if rm.stand(sx + side * k, yy)}
    ok, info = w.go(goals, None, "spear") if goals else (False, {})
    if not ok:
        goals = {(sx + side * k, yy) for k in range(2, 7) for yy in range(sy - 1, sy + 3) if rm.stand(sx + side * k, yy)}
        ok, info = w.go(goals, None, "spear") if goals else (False, {})
    if not ok:                                         # lower down: thrown in a jump
        goals = {(sx + s_ * k, yy) for s_ in (-1, 1) for k in range(2, 6) for yy in range(sy - 1, sy + 5)
                 if rm.stand(sx + s_ * k, yy)}
        ok, info = w.go(goals, None, "spear")
        side = 1 if w.cell()[0] > sx else -1
    e["spear_walk"] = info
    if not ok:
        return False
    t.keys("RIGHT" if side < 0 else "LEFT")
    t.run(2)
    thrown, waited, i, flip, missed = 0, 0, 0, False, 0
    trace = e.setdefault("spear_trace", [])
    while i < SPEAR_PATIENCE and spr() is not None:
        if i % 120 == 0:
            trace.append([i, t.read(SOMA_HP, 16), t.read(SOMA_MP, 16), list(w.cell()), spr(True),
                          [(hex(a), b // 64, c // 64) for a, b, c in sprites_at(t)]])
        if t.read(SOMA_MP, 16) < 12:                   # out of MP: stand and let it come back (Aria's regeneration)
            t.keys("none")
            t.run(10)
            waited += 10
            i += 10
            continue
        sp_ = spr()
        hp_before = spr(True)
        high = bool(sp_ and sp_[1] < t.read(F_Y, 16) - 112)   # above his chest: jump, throw near the top
        if high != flip:
            face = "LEFT" if side > 0 else "RIGHT"
            t.keys(face + "+A")
            t.run(1)
            t.keys("A")
            t.run(14)
            t.keys("UP+B")
            t.run(3)
            t.keys("none")
            t.run(40)
            i += 58
        else:
            t.keys("UP+B")
            t.run(3)
            t.keys("none")
            t.run(27)
            i += 30
        thrown += 1
        if spr() is not None and spr(True) == hp_before:   # it took nothing: the other way next time (standing or
            missed += 1                                    # in a jump; a Geron's position reads above his chest
            flip = not flip                                # while his standing throw hits it: measured, 0/35)
    t.keys("none")
    t.run(20)
    e["spear"] = {"thrown": thrown, "missed": missed, "waited_for_mp": waited, "gone": spr() is None,
                  "mp": t.read(SOMA_MP, 16)}
    return spr() is None


MISSILE_GATES = {0x41, 0x42, 0x43, 0x75} | set(range(0x8F, 0x9F))   # mf: Geron (missile), missile hatch, Gadoras
SPEAR_PATIENCE = 3000             # frames of throwing (and waiting for MP) at one missile gate; a leg may raise it


def spear_block(t, w, e, kinds=BEH_SHOT):
    """A breakable block of `kinds` beside a block he can reach: stand 2 blocks (or 1) from it on its row, facing it,
    and throw the spear (UP+B) until it is gone (at most 6). Returns True when one broke."""
    rm = Room(t)
    reached = getattr(w, "last_reached", set())
    cands = []
    for (x, y) in reached:
        for dx in (-1, 1):
            for k in (1, 2):
                bx = x + dx * k
                for by in (y, y - 1):
                    if not (0 <= bx < rm.w and 0 <= by < rm.h):
                        continue
                    if rm.beh(bx, by) in kinds and all(rm.c(x + dx * j, y) != "solid" and rm.c(x + dx * j, y - 1) != "solid"
                                          for j in range(1, k)):
                        cands.append((k != 1, abs(by - y), (x, y), (bx, by), dx))
    if not cands:
        return False
    cands.sort()
    _, _, stand, blk, dx = cands[0]
    ok, info = w.go({stand}, None, "spear block")
    rec = {"stand": list(stand), "block": list(blk), "behaviour": hex(rm.beh(*blk))}
    if ok:
        t.keys("RIGHT" if dx > 0 else "LEFT")
        t.run(2)
        t.keys("none")
        for n in range(6):                             # his swing first (it breaks shot blocks: measured), then low
            low = n >= 2 and blk[1] == stand[1]
            if low:
                t.keys("DOWN")
                t.run(4)
            t.keys("DOWN+B" if low else "B")
            t.run(3)
            t.keys("DOWN" if low else "none")
            t.run(30)
            t.keys("none")
            t.run(4)
            r2 = Room(t)
            if r2.k[blk[1] * r2.w + blk[0]] != "solid":
                rec["swings"] = n + 1
                rec["low"] = low
                rec["broken"] = True
                break
        for n in range(8 if not rec.get("broken") else 0):
            if t.read(SOMA_MP, 16) < 12:
                for _ in range(120):
                    t.run(10)
                    if t.read(SOMA_MP, 16) >= 12:
                        break
            t.keys("UP+B")
            t.run(3)
            t.keys("none")
            t.run(40)
            r2 = Room(t)
            if r2.k[blk[1] * r2.w + blk[0]] != "solid":
                rec["thrown"] = n + 1
                rec["broken"] = True
                break
    e.setdefault("spear_blocks", []).append(rec)
    return rec.get("broken", False)


BEH_BOMB = (0x17, 0x18)             # mf CLIP_BEHAVIOR_BOMB_BLOCK_NEVER_REFORM, _REFORM (the enum's order, as BEH_SHOT)
BUER = 4                            # blue soul 4; his record's equipped blue soul at +0x0E (soma_buer.py)
GUARD = 0x030061C4                  # combat.c struct Guard: +0 a blue soul out, +1 which (sc_resolve reads the record)


def buer_block(t, w, e, d=None):
    """Round 5 (m8-soma-pickups.md 30): a bomb block in the reach of Buer's wheels from a block he can reach (they
    circle 28 px around a centre 20 px over his feet: the block under him, those beside him, the one over those and
    the next one out: soma-buer, m8-soma-mode.md 4): stand there, R (the wheels out), wait until it is gone (at most
    150 frames); the wheels stay out, and Room plans bomb blocks as open while they are. Only when Buer is his equipped
    blue soul. Of several, the one nearest the door goal d. Returns
    True when one broke."""
    if t.read(GUARD + 1, 8) != BUER:
        return False
    dx0 = (d["x"][0] + d["x"][1]) / 2 if d else 0
    dy0 = (d["y"][0] + d["y"][1]) / 2 if d else 0
    rm = Room(t)
    reached = getattr(w, "last_reached", set())
    cands = []
    for (x, y) in reached:
        if not rm.stand(x, y):
            continue
        for (dx, dy) in ((0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-2, 0), (2, 0), (-2, -1), (2, -1)):
            bx, by = x + dx, y + dy
            if 0 <= bx < rm.w and 0 <= by < rm.h and rm.beh(bx, by) in BEH_BOMB and rm.c(bx, by) == "solid":
                cands.append((abs(bx - dx0) + abs(by - dy0) if d else 0, abs(dx) + abs(dy), (x, y), (bx, by)))
    if not cands:
        return False
    cands.sort()
    _, _, stand, blk = cands[0]
    ok, info = w.go({stand}, None, "buer block")
    rec = {"stand": list(stand), "block": list(blk), "behaviour": hex(rm.beh(*blk))}
    if ok:
        w.settle(10)
        if t.read(GUARD, 8) != 1:
            t.keys("R")                                # the wheels out; they stay out (a reforming block, 0x18,
            t.run(3)                                   # closes again within seconds: he walks on with them)
            t.keys("none")
        for f in range(150):
            t.run(1)
            r2 = Room(t)
            if r2.v[blk[1] * r2.w + blk[0]] & 0xFF == 0 or r2.beh(*blk) not in BEH_BOMB:
                rec["frames"] = f + 1
                rec["broken"] = True
                break
    e.setdefault("buer_blocks", []).append(rec)
    return rec.get("broken", False)


DK_KICKS, DK_BLOCKS = 0x030065DF, 0x030065D6   # souls.c struct Dk +7 kicks begun; struct O2 +0x16 beam blocks broken


def kick_block(t, w, e, d=None, most=12):
    """Round 6 (m8-soma-pickups.md 42): a beam (shot) block under a block he can reach, broken by the dive kick (lane
    O2, m8-soma-souls.md 10.1: Kicker Skeleton switched on, after Malphas's double jump; every beam block its box
    covers, 12 px under his feet with no direction held, breaks and he rebounds): stand on it, centred, a jump, the
    double jump once the jump falls, then DOWN+A with no direction once that falls; again while he lands on another
    beam block (a column of them), at most `most` kicks. Only with his abilities' kick and double jump bits (8 and 4:
    Kicker Skeleton from New since 2026-11-20, Malphas). Of several, the one nearest the door goal d. Returns True when
    one broke."""
    if not KICK_BLOCKS or t.read(ABIL, 8) & 0x0C != 0x0C:
        return False
    dx0 = (d["x"][0] + d["x"][1]) / 2 if d else 0
    dy0 = (d["y"][0] + d["y"][1]) / 2 if d else 0
    rm = Room(t)
    reached = getattr(w, "last_reached", set())
    cands = sorted((abs(x - dx0) + abs(y + 1 - dy0) if d else 0, (x, y)) for (x, y) in reached
                   if rm.stand(x, y) and rm.beh(x, y + 1) in BEH_SHOT and rm.c(x, y + 1) == "solid")
    if not cands:
        return False
    stand = cands[0][1]
    ok, info = w.go({stand}, None, "kick block")
    rec = {"stand": list(stand), "block": [stand[0], stand[1] + 1], "behaviour": hex(rm.beh(stand[0], stand[1] + 1)),
           "tries": []}
    broke = 0
    while ok and len(rec["tries"]) < most:
        st = w.cell()
        blk = (st[0], st[1] + 1)
        r1 = Room(t)
        if r1.beh(*blk) not in BEH_SHOT or r1.c(*blk) != "solid":
            break                                      # not on a beam block (any more)
        w.settle(10)
        lx = (st[0] * 16 + 8) * 4
        for _ in range(60):                            # centred on the block (as mouth_at)
            x = t.read(F_X, 16)
            if abs(x - lx) <= 2:
                break
            t.keys("RIGHT" if x < lx else "LEFT")
            t.run(1)
        t.keys("none")
        t.run(4)
        k0, b0 = t.read(DK_KICKS, 8), t.read(DK_BLOCKS, 8)
        phase, f1, f2 = 0, 0, 0
        for f in range(110):
            vy = t.read(S_VY, 32)
            vy = vy - (1 << 32) if vy & 0x80000000 else vy
            if phase == 0:                             # the jump, A held 8 frames, until it falls
                k = "A" if f < 8 else "none"
                if f >= 8 and vy >= 0:
                    phase, f1 = 1, f
            elif phase == 1:                           # the double jump, A 4 frames, until it falls
                k = "A" if f < f1 + 4 else "none"
                if f >= f1 + 6 and vy >= 0:
                    phase, f2 = 2, f
            elif phase == 2:                           # the kick: DOWN+A, no direction
                k = "DOWN+A" if f < f2 + 2 else "none"
                if f >= f2 + 2:
                    phase = 3
            else:
                k = "none"
                if t.read(S_GROUND, 8) and f > f2 + 8:
                    break
            t.keys(k)
            t.run(1)
        t.keys("none")
        t.run(20)
        tr = {"at": list(st), "kicks": (t.read(DK_KICKS, 8) - k0) & 0xFF,
              "blocks": (t.read(DK_BLOCKS, 8) - b0) & 0xFF, "end": list(w.cell())}
        rec["tries"].append(tr)
        r2 = Room(t)
        if r2.beh(*blk) not in BEH_SHOT or r2.c(*blk) != "solid":
            broke += 1
            continue                                   # broken: on down while he lands on another
        if not tr["kicks"]:
            break                                      # no kick began: nothing more to try
        if tuple(w.cell()) != tuple(st):
            ok, _ = w.go({tuple(st)}, None, "kick block")
    rec["broken"] = broke
    e.setdefault("kick_blocks", []).append(rec)
    return broke > 0


def sprites_at(t):
    d = t.mem(0x03000140, 24 * 0x38)
    return [(d[i * 0x38 + 0x1D], d[i * 0x38 + 4] | d[i * 0x38 + 5] << 8, d[i * 0x38 + 2] | d[i * 0x38 + 3] << 8)
            for i in range(24) if d[i * 0x38] & 1]


LOCKERS = {0x2B}                  # mf: the atmospheric stabilizer's parasite (its room's hatches wait for it)


def fight_at(t, w, sid, e, maxf=2400):
    """Swing (B) at the sprite of id sid until it is gone: walk beside it (1-2 blocks, its row), face it, swing."""
    def spr():
        d = t.mem(0x03000140, 24 * 0x38)
        for i in range(24):
            b_ = d[i * 0x38:(i + 1) * 0x38]
            if b_[0] & 1 and b_[0x1D] == sid:
                return (b_[4] | b_[5] << 8), (b_[2] | b_[3] << 8), b_[0x14] | b_[0x15] << 8
        return None
    rec = {"id": hex(sid), "hp": []}
    f = 0
    while f < maxf and spr():
        sx, sy, hp = spr()
        rec["hp"].append(hp)
        rm = Room(t)
        bx, by = sx // 64, sy // 64
        me = w.cell()
        side = -1 if me[0] < bx else 1
        goals = {(bx + k, yy) for k in range(-2, 3) for yy in range(by - 1, by + 5) if rm.stand(bx + k, yy)}
        ok, info = w.go(goals, None, "fight")
        if not ok:
            rec["why"] = info.get("why")
            break
        for i in range(120):
            sp = spr()
            if not sp:
                break
            face = "RIGHT" if sp[0] > t.read(F_X, 16) else "LEFT"
            high = sp[1] < t.read(F_Y, 16) - 96             # above his reach standing: swing in a jump
            ph = i % 30
            if high:
                kk = "A" if ph < 10 else ("B" if 10 <= ph < 13 else "none")
                if ph == 0:
                    kk = face + "+A"
            else:
                kk = face + "+B" if i % 12 < 3 else (face if i % 12 == 4 else "none")
            t.keys(kk)
            t.run(1)
        f += 120
    t.keys("none")
    rec["gone"] = spr() is None
    e.setdefault("fought", []).append(rec)
    return rec["gone"]


def core_at(t, w, bit, e, maxf=2400):
    """The freed Core-X: wait until it rests at its target (pose 0x5E), walk under it, jump into it (the double jump
    at the top) until MARS's major location bit is set, then A until MARS's message lets him go."""
    def core():
        d = t.mem(0x03000140, 24 * 0x38)
        for i in range(24):
            b_ = d[i * 0x38:(i + 1) * 0x38]
            if b_[0] & 1 and not b_[0x34] & 0x80 and b_[0x24] in (0x5E, 0x5F):
                return b_[4] | b_[5] << 8, b_[2] | b_[3] << 8, b_[0x24]
        return None
    rec = {"tries": 0}
    for f in range(900):
        if core() or t.read(MAJORS, 32) >> bit & 1:
            break
        t.run(1)
    rec["rest_after"] = f
    n = 0
    while n < maxf and not (t.read(MAJORS, 32) >> bit & 1):
        c = core()
        if not c:
            t.run(10)
            n += 10
            continue
        rm = Room(t)
        cx, cy = c[0] // 64, c[1] // 64
        goals = {(cx + k, y) for k in (0, -1, 1) for y in range(cy, cy + 8) if rm.stand(cx + k, y)}
        ok, info = w.go(goals, None, "core") if goals else (False, {"why": "no block under it"})
        rec["walk"] = info
        if not ok:
            break
        rec["tries"] += 1
        f0 = t.frame()
        t.keys("A")
        t.run(18)
        t.keys("none")
        t.run(2)
        t.keys("A")
        t.run(20)
        t.keys("none")
        for i in range(60):
            if t.read(MAJORS, 32) >> bit & 1:
                break
            t.run(1)
        n += t.frame() - f0
        if rec["tries"] > 8:
            break
    rec["taken"] = bool(t.read(MAJORS, 32) >> bit & 1)
    if rec["taken"]:
        for i in range(80):                            # MARS's message: A until a step moves him
            t.keys("A")
            t.run(3)
            t.keys("none")
            t.run(9)
            x0 = t.read(F_X, 16)
            t.keys("RIGHT")
            t.run(6)
            t.keys("none")
            if w.in_play() and t.read(F_X, 16) != x0:
                rec["free_after"] = i + 1
                break
    rec["text"] = box_text(t)
    e["core"] = rec
    return rec["taken"] and rec.get("free_after") is not None


def mouth_at(t, w, hx, hy, d, e):
    """A mid-air slide into the raised one-block mouth (hx, hy), moving d: from a floor block 2-3 columns before it, a
    jump with the direction held whose top puts his feet 2 px over the mouth's floor, then DOWN+A at the top. The top
    is set by how long A is held (the first jump's, or the double jump's when the mouth is higher than a jump); k
    frames, from 1 up, until he is past the mouth (measured on the first one walked, 0/38 (18, 26): a top of 433.25 px
    stopped at the pillar, 430.0 went through)."""
    rm = Room(t)
    want = (hy + 1) * 16 - 2.0
    stands = [(hx - d * k, y) for k in (2, 3) for y in range(hy + 1, hy + 10) if rm.stand(hx - d * k, y)]
    rec = {"tries": []}
    e["mouth"] = rec
    if not stands:
        rec["why"] = "no floor before it"
        return False
    key = "LEFT" if d < 0 else "RIGHT"
    for k in range(1, 12):
        ok, info = w.go(set(stands), None, "mouth")
        if not ok:
            rec["why"] = info.get("why")
            return False
        st = w.cell()
        lx = (st[0] * 16 + 8) * 4
        for _ in range(60):
            x = t.read(F_X, 16)
            if abs(x - lx) <= 2:
                break
            t.keys("RIGHT" if x < lx else "LEFT")
            t.run(1)
        t.keys(key)
        t.run(1)
        t.keys("none")
        t.run(4)
        feet = (st[1] + 1) * 16.0
        dj = feet - want > 52 and w.dj()            # higher than a jump (54 px): the double jump's A is the one held
        phase, top, slid, f0 = 0, 9999.0, None, 0
        for f in range(120):
            vy = t.read(S_VY, 32)
            vy = vy - (1 << 32) if vy & 0x80000000 else vy
            y = t.read(F_Y, 16) / 4.0
            top = min(top, y)
            ks = [key]
            if phase == 0:                          # the first jump: full, or k frames when it is the one cut
                if not dj and f >= k:
                    phase = 3
                else:
                    ks.append("A")
                    if dj and f > 3 and vy >= 0:
                        phase, f0 = 1, f
            elif phase == 1:                        # A let go one frame
                phase = 2
                f0 = f
            elif phase == 2:                        # the double jump, A held k frames
                if f - f0 <= k:
                    ks.append("A")
                else:
                    phase = 3
            elif phase == 3:
                if vy >= 0 and y >= want - 1.5:
                    ks += ["DOWN", "A"]
                    phase, slid = 4, round(y, 2)
            else:
                ks.append("DOWN")
            t.keys("+".join(ks))
            t.run(1)
            if t.read(S_GROUND, 8) and f > 10 and phase >= 3:
                break
        t.keys("none")
        t.run(40)
        c = w.cell()
        rec["tries"].append({"k": k, "top": top, "slid": slid, "dj": dj, "end": list(c)})
        if (c[0] - hx) * d > 0 or (c[0] == hx and c[1] == hy):
            rec["through_with"] = k
            return True
        if top < want - 4:                          # higher than the mouth already: more A only goes higher
            break
    return False


def sprite_ids(t):
    d = t.mem(0x03000140, 24 * 0x38)
    return [d[i * 0x38 + 0x1D] for i in range(24) if d[i * 0x38] & 1]


def run_leg(name, leg, img, out, timeout=110, quiet=False):
    """One tracer session: New as SOMA, the journey to the station, then the leg's "pre" goals, its "warp" (a room
    load through a door) and its goals. Pictures and log.json in out. Returns the log."""
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=timeout)
    P, log = [], {"leg": name, "goals": [], "blocks": []}
    p = AP.Play(t, P)
    w = Walker(t, out, log)
    t0 = time.time()
    global SPEAR_PATIENCE
    SPEAR_PATIENCE = leg.get("patience", 3000)
    try:
        log["release"] = to_station(t, p, P)
        log["start"] = state(t)
        for addr, bits, val in leg.get("give", []):
            t.write(addr, bits, val)
        t.shot(os.path.join(out, "0-start.png"))
        n = 0
        seq = list(leg.get("pre", [])) + ([("warp",) + tuple(leg["warp"])] if "warp" in leg else []) + list(leg["goals"])
        for g in seq:
            n += 1
            e = {"goal": list(g), "before": state(t)}
            ok = False
            if g[0] == "warp":
                warp(t, g[1], g[2])
                ok = w.in_play()
            elif g[0] in ("exit", "door"):
                for _ in range(1500):                     # a ride or a room load still going on
                    if w.in_play() and t.read(S_GROUND, 8) and not w.riding():
                        break
                    t.run(1)
                if g[0] == "exit" and (t.read(AREA, 8), t.read(ROOM, 8)) == (g[1], g[2]):
                    e["after"] = state(t)
                    e["ok"] = True
                    e["note"] = "already there (carried by the ride)"
                    log["goals"].append(e)
                    if not quiet:
                        print(json.dumps(e), flush=True)
                    continue
                rm = Room(t)
                if g[0] == "exit":
                    ds = [d for d in rm.doors if doors(rm.a)[d["dst_door"]]["room"] == g[2] and
                          (d["kind"] != "AREA_CONNECTION")] or [d for d in rm.doors if d["kind"] == "AREA_CONNECTION"]
                else:
                    ds = [d for d in rm.doors if d["index"] == g[1]]
                if not ds:
                    e["result"] = "no such door from %d/%d" % (rm.a, rm.r)
                    log["goals"].append(e)
                    break
                d = ds[0]
                e["door"] = d["index"]
                es = rm.elevators()
                if d["x"][0] != d["x"][1] and es:
                    # an elevator: stand on its platform and press toward the door (DOWN or UP)
                    ex_ = sorted(es)[len(es) // 2]
                    key = "DOWN" if d["y"][0] > ex_[1] else "UP"
                    dst = doors(rm.a)[d["dst_door"]]["room"] if d["kind"] != "AREA_CONNECTION" else None
                    ok, info = w.go({(ex_[0], ex_[1] - 1)}, None, "elevator")
                    e["walk"] = info
                    e["ride"] = key
                    if ok:
                        w.settle(30)
                        a0, r0 = t.read(AREA, 8), t.read(ROOM, 8)
                        for i in range(900):
                            t.keys(key if i % 30 < 4 else "none")
                            t.run(1)
                            if (t.read(AREA, 8), t.read(ROOM, 8)) != (a0, r0) and w.in_play():
                                break
                        w.settle(60)
                        ok = (t.read(AREA, 8), t.read(ROOM, 8)) != (a0, r0)
                    e["after"] = state(t)
                    e["ok"] = ok
                    t.shot(os.path.join(out, "%d-%s.png" % (n, e["after"]["room"].replace("/", "-"))))
                    log["goals"].append(e)
                    if not quiet:
                        print(json.dumps(e), flush=True)
                    if not ok:
                        break
                    continue
                goals, how = door_goals(rm, d)
                ok, info = w.go(goals, how, "door %d" % d["index"])
                e["walk"] = info
                tries = 0
                while not ok and info.get("why") == "no plan" and tries < 6:
                    tries += 1
                    ids = [i for i in sprite_ids(t) if i in MISSILE_GATES and i not in e.get("gave_up", [])]
                    if ids:
                        r_ = spear_at(t, w, ids[0], e)
                        e.setdefault("speared", []).append([hex(ids[0]), r_])
                        if not r_:
                            e.setdefault("gave_up", []).append(ids[0])
                            continue
                    elif not spear_block(t, w, e) and not buer_block(t, w, e, d) and not kick_block(t, w, e, d):
                        break
                    ok, info = w.go(goals, how, "door %d" % d["index"])
                    e["walk%d" % (tries + 1)] = info
                if ok:
                    dc = ((d["x"][0] + d["x"][1] + 1) * 32, (d["y"][0] + d["y"][1] + 1) * 32)
                    for sid, sx, sy in sprites_at(t):
                        if sid in MISSILE_GATES and abs(sx - dc[0]) < 6 * 64 and abs(sy - dc[1]) < 4 * 64:
                            e.setdefault("door_gate", []).append([hex(sid), spear_at(t, w, sid, e)])
                    ok = w.through(d, how)
                    if not ok:
                        for sid in [i for i in sprite_ids(t) if i in LOCKERS]:
                            e.setdefault("lockers", []).append([hex(sid), spear_at(t, w, sid, e)])
                        ok2, info2 = w.go(goals, how, "door %d" % d["index"])
                        ok = ok2 and w.through(d, how)
                    if not ok:
                        e["through"] = "did not go through (hatch locked?)"
                        t.shot(os.path.join(out, "%d-door-%d.png" % (n, d["index"])))
            elif g[0] == "cell":
                ok, info = w.go({(g[1], g[2])}, None, "cell")
                e["walk"] = info
            elif g[0] == "tank":
                rm = Room(t)
                goals = {(g[1] + dx, g[2] + dy) for dx in (-1, 0, 1) for dy in (0, 1, -1) if rm.stand(g[1] + dx, g[2] + dy)}
                goals.add((g[1], g[2]))
                ok, info = w.go(goals, None, "tank")
                e["walk"] = info
                if ok:
                    lo, inside = g[1] * 64 + 24, 0
                    for i in range(180):
                        if t.read(LAST_TANK, 16):
                            break
                        x = t.read(F_X, 16)
                        if x // 64 == g[1]:               # round 5 (m8-soma-pickups.md 32): a canister breaks by
                            inside += 1                   # his hit, not his touch: three frames in its block, then
                            if inside >= 3:               # his swing (an item spot is taken by the touch first)
                                e["on_before_swing"] = e.get("on_before_swing") or inside
                                t.keys("B" if i % 20 < 2 else "none")
                                t.run(1)
                                continue
                        kk = "RIGHT" if x < lo else "LEFT"
                        if i % 30 < 14 and i > 10:
                            kk += "+A"
                        t.keys(kk)
                        t.run(1)
                    e["box"] = wait_box(t, os.path.join(out, "%d-box.png" % n))
                    e["text"] = box_text(t)
                    ok = e["box"][0] is not None
            elif g[0] == "padat":
                ok, info = w.go({(g[1], g[2])}, None, "pad")
                e["walk"] = info
                if ok:
                    bit = g[3]
                    t.keys("none")
                    given = closed = None
                    for i in range(1800):
                        if given is None and t.read(MAJORS, 32) >> bit & 1:
                            given = i
                            t.run(60)
                            t.shot(os.path.join(out, "%d-pad.png" % n))
                        t.keys("A" if i % 40 == 20 and i > 200 else "none")
                        t.run(1)
                        if given is not None and i > given + 120 and w.in_play():
                            # free again: a step to the side moves him
                            x0 = t.read(F_X, 16)
                            t.keys("LEFT")
                            t.run(10)
                            t.keys("none")
                            if t.read(F_X, 16) != x0:
                                closed = i
                                break
                    e["pad"] = [given, closed]
                    e["text"] = box_text(t)
                    ok = given is not None and closed is not None
            elif g[0] == "spear":
                ok = spear_at(t, w, g[1], e)
            elif g[0] == "give":
                # what a blocked pickup would have given (a poke, written down as such): his record and his abilities
                rec = REC + 0x10
                if g[1] == "slide":                       # Skeleton Blaze, ability soul 1 (Arachnus's spot)
                    t.write(rec + 0x136, 8, t.read(rec + 0x136, 8) | 0x10)
                    t.write(rec + 0x13A, 8, t.read(rec + 0x13A, 8) | 0x02)
                    t.write(ABIL, 8, t.read(ABIL, 8) | 0x02)
                if g[1] == "buer":                        # Buer, blue soul 4 (the Sector 2 data room's), equipped
                    t.write(rec + 0xF8 + BUER // 2, 8, t.read(rec + 0xF8 + BUER // 2, 8) | 1 << (4 * (BUER & 1)))
                    t.write(rec + 0x0E, 8, BUER)
                    t.write(GUARD + 1, 8, BUER)           # combat.c struct Guard +1: read from the record at arrival
                ok = True
            elif g[0] == "fight":
                for i in range(1500):                     # a boss forms (Arachnus: about 870 frames after he comes)
                    if g[1] in sprite_ids(t):
                        break
                    t.run(1)
                e["formed_after"] = i
                hp0 = t.read(SOMA_HP, 16)
                ok = g[1] in sprite_ids(t) and fight_at(t, w, g[1], e, g[2])
                e["hp_lost"] = hp0 - t.read(SOMA_HP, 16)
                ok = ok and w.in_play() and t.read(SOMA_HP, 16) > 0     # not "gone" because he died
            elif g[0] == "shell":
                from . import soma_boss as B
                for i in range(600):
                    if B.find(t, g[1], True):
                        break
                    t.run(1)
                d0 = t.read(0x0300620E, 16)
                took = B.kite(t, lambda: B.find(t, g[1], True) if (B.find(t, g[1], True) or {}).get("hp") else None,
                              g[2])
                e["shell"] = {"frames": took, "dealt": t.read(0x0300620E, 16) - d0, "mp": t.read(SOMA_MP, 16)}
                ok = took is not None
            elif g[0] == "core":
                ok = core_at(t, w, g[1], e)
            elif g[0] == "mouth":
                ok = mouth_at(t, w, g[1], g[2], g[3], e)
            elif g[0] == "pad":
                for i in range(60):
                    t.keys("A")
                    t.run(3)
                    t.keys("none")
                    t.run(9)
                    if i > 5 and w.in_play():
                        break
                ok = w.in_play()
            elif g[0] == "ride":
                rm = Room(t)
                es = rm.elevators()
                if es and (t.read(AREA, 8), t.read(ROOM, 8)) != (g[2], g[3]):
                    ex_ = sorted(es)[len(es) // 2]
                    ok, info = w.go({(ex_[0], ex_[1] - 1)}, None, "elevator")
                    e["walk"] = info
                    w.settle(30)
                for i in range(600):
                    t.keys(g[1] if i % 30 < 4 else "none")
                    t.run(1)
                    if t.read(AREA, 8) == g[2] and t.read(ROOM, 8) == g[3] and w.in_play():
                        break
                w.settle(60)
                ok = (t.read(AREA, 8), t.read(ROOM, 8)) == (g[2], g[3])
            if not ok and g[0] == "exit":
                for _ in range(600):
                    if w.in_play():
                        break
                    t.run(1)
                if (t.read(AREA, 8), t.read(ROOM, 8)) == (g[1], g[2]):
                    ok = True
                    e["note"] = "carried there (a fall or a ride through the room)"
            e["after"] = state(t)
            e["ok"] = ok
            t.shot(os.path.join(out, "%d-%s.png" % (n, e["after"]["room"].replace("/", "-"))))
            log["goals"].append(e)
            if not quiet:
                print(json.dumps(e), flush=True)
            if not ok:
                break
        log["end"] = state(t)
        log["problems"] = P
    except RuntimeError as ex:
        log["error"] = str(ex)
    finally:
        log["seconds"] = round(time.time() - t0, 1)
        t.close()
        with open(os.path.join(out, "log.json"), "w") as f:
            json.dump(log, f, indent=1)
    return log




def ex(a, *rooms):
    """("exit", a, r) goals for a room sequence."""
    return [("exit", a, r) for r in rooms]
