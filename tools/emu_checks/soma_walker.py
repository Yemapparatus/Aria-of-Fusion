"""The Soma mode's walker (docs/design/m8-soma-pickups.md 13): Soma walked through the station with real keys, room by
room, as a player would, by a plan over the live room's blocks. Used by the soma-walk check and the spike
tools/spikes/soma-pickups/walk.py (the first slice's legs). Not a check itself (no CHECKS).

A goal list (run_goals) is walked from wherever he is:
  ("exit", AREA, ROOM)      walk to the current room's door that leads to ROOM and through it (an elevator's floor or
                            ceiling door: ridden); a missile gate in the way (Geron, the missile hatch, a Gadora) is
                            speared, a shot block beside the way is swung at, a hatch that stays shut waits for its
                            room's stabilizer parasite (speared)
  ("cell", X, Y)            walk to block (X, Y) of this room (his feet's block)
  ("tank", X, Y)            walk into the tank block (X, Y) and close its box
  ("padat", X, Y, BIT)      walk onto the data pad at block (X, Y), stop, and wait for MARS's major-location BIT
  ("ride", KEY, AREA, ROOM) stand on the room's elevator and press KEY until the room is AREA/ROOM
  ("spear", ID)             throw his red soul (UP+B) at the sprite of id ID until it is gone
  ("warp", AREA, DOOR)      Fusion's own room load through door DOOR (a leg's start: written down as a poke)
  ("give", "slide")         Skeleton Blaze written into his record (what a blocked pickup gives: a poke)

The walking: the room's clipdata in RAM (gBackgroundsData: MARS's rooms as loaded), its blocks' kinds from the game's
own collision and behaviour tables; a plan over the blocks he can stand on (walks; drops and jumps checked by a
simulation of his flight with soma.c's figures: jump 4.953 px/f, gravity 0.2266 rising and 0.1016 falling, walk 1.5
px/f, box 12 x 28 px; Malphas's second jump 4.125 px/f; Skeleton Blaze's slide through a one-block passage; a wall
ladder caught and climbed) by Dijkstra, done one step at a time with held keys and the same steering as the
simulation; after each step his block is read back and the plan made again from where he is. A step missed twice
is struck out. A goal with no plan stops: a block, pictured with the room's reachable blocks (blocked-A-R.txt).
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
            for (x, y) in cells:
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


def sim(rm, lx, cell, target, jump, steer, dj):
    """His flight from launch x lx (px) standing in block `cell`, steering to the target block's middle; returns the
    block he lands in (or None). steer: 0 at once, 1 once his feet are above the target's floor (or past his top)."""
    x, y0 = lx, (cell[1] + 1) * 16.0
    y = y0
    vy = -VY0 if jump else 0.0
    tc = target[0] * 16 + 8
    tfloor = (target[1] + 1) * 16
    dj_done = not dj
    rising = jump
    airborne = jump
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
        if not jump and f < 2:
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
        y = ny
        if y > (rm.h + 2) * 16:
            return None
    return None


def jump_ways(rm, x, y, J, dj):
    """Every flight from standing block (x, y): {landing block: (launch px, jump, steer, target block)}."""
    out = {}
    los = [x * 16 + 8, x * 16 + 3, x * 16 + 13]
    for x2 in range(x - 7, x + 8):
        for y2 in range(y - J - 1, y + 40):
            if (x2, y2) == (x, y) or not rm.stand(x2, y2) or (x2, y2) in out:
                continue
            if abs(x2 - x) <= 1 and y2 == y:
                continue
            for jump in (True, False):
                if not jump and (y2 <= y or x2 == x):
                    continue
                done = False
                for lx in los:
                    if not jump and lx != los[0]:
                        continue
                    for steer in (0, 1):
                        for use_dj in ((False, True) if (dj and jump) else (False,)):
                            land = sim(rm, lx, (x, y), (x2, y2), jump, steer, use_dj)
                            if land == (x2, y2):
                                out[(x2, y2)] = (lx, jump, steer, use_dj)
                                done = True
                                break
                        if done:
                            break
                    if done:
                        break
                if done:
                    break
    return out


def edges(rm, x, y, J, banned, dj=False, slide=False):
    """Moves from standing block (x, y): (kind, (x2, y2), cost, how)."""
    out = []
    for dx in (-1, 1):
        for dy in (0, -1, 1):                              # level, or a slope's step
            if dy and not (rm.c(x, y) == "slope" or rm.c(x + dx, y + dy) == "slope"):
                continue
            if rm.stand(x + dx, y + dy) and rm.head_ok(x + dx, y - 1 + min(dy, 0)):
                out.append(("walk", (x + dx, y + dy), 1.0, None))
    if slide:                                               # Skeleton Blaze: DOWN+A through a one-block passage
        for dx in (-1, 1):
            tun = 0
            for k in range(1, 6):
                cx = x + dx * k
                if rm.c(cx, y) not in ("air", "door"):
                    break
                if rm.head_ok(cx, y - 1):
                    if tun and rm.stand(cx, y) and ("slide", (x, y), (cx, y)) not in banned:
                        out.append(("slide", (cx, y), 4.0 + k, (dx,)))
                    break
                tun += 1
                if tun > 3:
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
        cost = (3.0 if how[1] else 2.0) + 0.5 * abs(g[0] - x) + 0.3 * abs(g[1] - y)
        out.append(("jump" if how[1] else "drop", g, cost, how))
    return [e for e in out if (e[0], (x, y), e[1]) not in banned]


def plan(rm, start, goals, J, banned, dj=False, slide=False):
    """Dijkstra from start to any goal block: [(kind, from, to, how), ...] or None; also the reached set."""
    dist, prev, q = {start: 0.0}, {}, [(0.0, start)]
    while q:
        d, s = heapq.heappop(q)
        if d > dist.get(s, 1e9):
            continue
        if s in goals:
            path = []
            while s != start:
                k, p, how = prev[s]
                path.append((k, p, s, how))
                s = p
            return path[::-1], set(dist)
        for k, n, c, how in edges(rm, s[0], s[1], J, banned, dj, slide):
            nd = d + c
            if nd < dist.get(n, 1e9):
                dist[n] = nd
                prev[n] = (k, s, how)
                heapq.heappush(q, (nd, n))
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
        for n in range(4):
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

    def flight(self, s, g, how):
        """Do one simulated flight: walk to the launch x, then the same keys as the simulation (A held while rising,
        a second A at the top for the double jump, the direction toward the target's middle)."""
        t = self.t
        lx, jump, steer, use_dj = how
        lxs = int(lx * 4)
        for _ in range(90):
            cx = t.read(F_X, 16)
            if abs(cx - lxs) <= 3:
                break
            t.keys("RIGHT" if cx < lxs else "LEFT")
            t.run(1)
        t.keys("none")
        t.run(1)
        tc = (g[0] * 16 + 8) * 4
        tfloor = (g[1] + 1) * 64
        py = t.read(F_Y, 16)
        y0, top, air, rising, dj_at, started = py, py, 0, jump, None, False
        for i in range(260):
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
        return {"rise_px": (y0 - top) // 4, "dj": dj_at is not None}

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
            s = self.cell()
            if s in goals:
                return True, {"steps": steps, "jumps": jumps}
            if not rm.stand(*s):
                # in a spot the model does not call standable (a slope's edge, a hatch): try its neighbours
                for alt in ((s[0], s[1] - 1), (s[0] - 1, s[1]), (s[0] + 1, s[1]), (s[0], s[1] + 1)):
                    if rm.stand(*alt):
                        s = alt
                        break
            path, reached = plan(rm, s, goals, self.J(), banned, self.dj(), bool(self.t.read(ABIL, 8) & 2))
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
            else:
                r = self.flight(a, b, how)
                exp = b
                jumps.append([k, list(a), list(b), r["rise_px"], r["dj"]])
            steps += 1
            now = self.cell()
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
    """The Soma unit's last message (lane P's struct Pk +0x10: its two lines), decoded."""
    pk = bytes(t.mem(PK + 0x10, 112))
    return decode([int.from_bytes(pk[2 * i:2 * i + 2], "little") for i in range(56)])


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
    thrown, waited, i = 0, 0, 0
    trace = e.setdefault("spear_trace", [])
    while i < 3000 and spr() is not None:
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
        if sp_ and sp_[1] < t.read(F_Y, 16) - 112:      # above his chest: jump, throw near the top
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
    t.keys("none")
    t.run(20)
    e["spear"] = {"thrown": thrown, "waited_for_mp": waited, "gone": spr() is None, "mp": t.read(SOMA_MP, 16)}
    return spr() is None


MISSILE_GATES = {0x41, 0x42, 0x43, 0x75} | set(range(0x8F, 0x9F))   # mf: Geron (missile), missile hatch, Gadoras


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
                    elif not spear_block(t, w, e):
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
                    lo = g[1] * 64 + 24
                    for i in range(120):
                        if t.read(LAST_TANK, 16):
                            break
                        x = t.read(F_X, 16)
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
                ok = True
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
