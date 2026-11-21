"""Lane O4, round 5 (docs/design/m8-soma-souls.md 40.7 on): part 2 of the red souls (src/soma/reds.c "Lane O4"), on
the station, thrown with UP+B, in the session soma-reds5 uses (Sector 1 room 21, he faces left; the ground Zebesian of
sprite slot 1 kept where a part says, frozen, health held at 500 or more, his HP and invincibility held). Each soul was
measured in Aria first (tools/spikes/soma-souls/red_soul.py, the room of 0x8001, thrown left: Aria's frame f is the
slot's age f) and its routine read (ref/cvaos asm); the figures below quoted from those runs are relative to his whole
pixel (Aria's exact place was 172.25, 111: its offsets + 0.25 in x).

soma-reds5c      vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA; his record written with the Ghost owned and equipped (as soma-reds5); the walk to room 21. Each part throws its
  soul (written into the unit's red soul): MP falls by the record's cost and the soul's song (Aria's, read) is the last
  started on the frame after the press; the tiles under its row-2 entries are tiles of its soul graphics entry's sheet.
  W  Werewolf (40.7): the floor's clip value put whole at his feet for 160 px before him. One slot (kind 0x28) 20 px in
     front (the 0.25 move of frame 0 made: Aria's -20.5) on the floor below where it is made (10 px up: the last free
     pixel above the floor's row), 0.25 px a frame more on each frame, out 69 frames (Aria's: frames 0-68, its
     animation's 70 less one); the sprite at its place is hit once; 0xD9. A wall (the floor's clip value 24 px before
     him at its height) holds it where it is (no frame moves it past the wall's probe).
  H  Harpy (40.8): two slots (kind 0x29), one forward and one back, from 20 px in front, 26 up, 5 px a frame each from
     frame 0 (Aria's -15.25 and -25.25); four row-2 entries a dagger (its frame and the trail's three); the sprite 60 px
     before him is hit by the forward one, which moves once more and is gone the frame after; a wall 24 px behind him at
     its height stops the back one on the frame its probe (6 px out) enters it, 16 frames blinking, then gone; 0xE6.
  U  Une (40.9), on the whole floor: its flight Aria's arithmetic from (8 in front, 26 up), 0.625 forward, -1.5 up and
     0.125 down a frame (v += a, then the move), landed on the floor's row on the frame Aria's did (35) with 0xE0;
     waits 128 frames and sprouts on frame 163 with 0xE8; gone after 221 (Aria's). Thrown again with the sprite where it
     lands: hit on its landing frame, sprouting the frame after.
  N  Needles (40.10): the ball 20 px in front, 26 up, unmoving, bursts on frame 127 (Aria's) with 0xD7, its vertical
     speed from -1.5 to -1 px a frame, 0.125 down more a frame; two needles drawn a frame by turns at the radius rule; gone
     after frame 159 (Aria's). Thrown again with the sprite on the ball: hit on frame 0, burst on frame 1.
  M  Man-Eater (40.11): 8 px in front, 26 up, 1.125 px a frame from frame 0 (Aria's -9.375), its frame the variant's +
     age / 10 to frame 29, then the third; blinking from frame 78 (shown on odd frames from then, Aria's), gone after 95
     (Aria's). Thrown again with the sprite on its path: hit, then from the frame after it stands, its fifth frame, 16
     frames, then blinks 16 and goes.
  K  Ukoback (40.12): 8 px in front, 26 up, unmoving; its row-2 entry affine with the matrix Aria's measured (pa -4096,
     -2048, -1365, ... -256 by frame 16: 256 / its scale, mirrored thrown left); 240 frames, then it shrinks over 8 and is
     gone after frame 247. Thrown again with the sprite on it: hit on frame 0, gone after frame 1.
  F  Fish Head (40.13): 8 px in front, 26 up, its distance Aria's (-10.3125, -12.4375, ..., -64.6875 on 20, -193.125 on
     50: 2 px a frame + 1/16 more each frame); gone the frame its whole pixel is 24 px off the screen; with the sprite on
     its path: hit, gone the frame after.
soma-reds5c-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS5C_MUTATE), each must make the check fail:
  none        REDS_MUT_NONE: reds.c's souls are not built (UP+B swings his weapon).
  wolfair     REDS_MUT_WOLF_AIR: the Werewolf's fire stays where it is made (W fails).
  harpywall   REDS_MUT_HARPY_NO_WALL: walls do nothing to the daggers (H fails).
  unefloat    REDS_MUT_UNE_FLOAT: the seed meets no floor (U fails).
  needlesstill REDS_MUT_NEEDLES_STILL: the ball never bursts (N fails).
  meon        REDS_MUT_ME_ON: a hit does not stop the Man-Eater's ripple (M fails).
  ukoforever  REDS_MUT_UKO_FOREVER: the Ukoback's fire burns on whatever it meets (K fails).
  fhsteady    REDS_MUT_FH_STEADY: the Fish Head's fireball never speeds up (F fails).
"""
import json
import os

from . import _common as C
from .soma_life import Play, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F
from .soma_souls_red import (rehits_ok, record, keep_on, hold_him, clear_slots, him, s16, gfx_entry, clip_addr, SOMA_S, SOMA_MP,
                             CMB, SPEAR0, ENEMY, BG1X, BG1Y, RED_SOULS)
from .soma_reds5 import GHOST, throw, oam_all

MUTS = {"none": "REDS_MUT_NONE", "wolfair": "REDS_MUT_WOLF_AIR", "harpywall": "REDS_MUT_HARPY_NO_WALL",
        "unefloat": "REDS_MUT_UNE_FLOAT", "needlesstill": "REDS_MUT_NEEDLES_STILL", "meon": "REDS_MUT_ME_ON",
        "ukoforever": "REDS_MUT_UKO_FOREVER", "fhsteady": "REDS_MUT_FH_STEADY"}
WEREWOLF, HARPY, UNE, NEEDLES, MANEATER, UKOBACK, FISHHEAD = 23, 24, 25, 26, 27, 28, 29     # equipped bytes
K_WOLF, K_HARPY, K_UNE, K_NEEDLES, K_MANEATER, K_UKOBACK, K_FISHH = range(0x28, 0x2F)
GFX = {WEREWOLF: 14, HARPY: 24, UNE: 0, NEEDLES: 12, MANEATER: 32, UKOBACK: 22, FISHHEAD: 17}
SONG = {WEREWOLF: 0xD9, HARPY: 0xE6, UNE: None, NEEDLES: 0xE0, MANEATER: 0x15E, UKOBACK: 0xDC, FISHHEAD: 0xD8}
# Aria, measured (red_soul.py, thrown left), relative to his whole pixel (the exact place's offsets + 0.25 in x)
WOLF_ARIA = {0: -20.25, 1: -20.5, 10: -22.75, 68: -37.25}     # at his feet; last shown 68
WOLF_LAST = 68
UNE_LAND, UNE_SPROUT, UNE_LAST = 35, 163, 221
UNE_ARIA = {0: (-8.625, -27.375), 4: (-11.125, -31.625), 32: (-28.625, -5.375), 35: (-30.5, 0.25)}
NEEDLES_BURST, NEEDLES_LAST = 127, 159
ME_ARIA = {0: -9.125, 10: -20.375, 30: -42.875, 90: -110.375}
ME_BLINK, ME_LAST = 78, 95
UKO_MTX = {1: -4096, 2: -2048, 3: -1365, 10: -409, 20: -256}
UKO_LAST = 247
FH_ARIA = {0: -10.0625, 1: -12.1875, 20: -64.4375, 50: -192.875}


def cost_of(img, delta, soul):
    return int.from_bytes(img[RED_SOULS + delta - 0x08000000 + 16 * soul + 6:][:2], "little")


def track(rows, kind):
    """Each object of `kind` by its slot: {slot: {frame: state}}."""
    out = {}
    for q in rows:
        for k, s in enumerate(q["sl"]):
            if s["on"] == kind:
                out.setdefault(k, {})[q["f"]] = s
    return out


def sheet_tiles(img, delta, entry, rows=16):
    base = gfx_entry(img, delta, entry, 0)
    return {bytes(img[base + 32 * i:base + 32 * i + 32]) for i in range(16 * rows)}


def keep_at(t, dx, dy, hp=500):
    def keep():
        hx, hy = him(t)
        keep_on(t, (hx + dx) * 4, (hy + dy) * 4)
        t.write(ENEMY + 0x32, 8, 30)                    # frozen: its own AI does not move it
        t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), hp))
    return keep


def floor_value(t):
    hx, hy = him(t)
    return next(v for v in (t.read(clip_addr(t, hx // 16 + d, (hy + 8) // 16), 16) for d in (0, 1, -1, 2, -2)) if v)


class Cells:
    """Clip cells written for a part and put back after."""
    def __init__(self, t):
        self.t, self.kept = t, []

    def put(self, cells, v):
        for c in cells:
            self.kept.append((c, self.t.read(clip_addr(self.t, *c), 16)))
            self.t.write(clip_addr(self.t, *c), 16, v)

    def back(self):
        for c, v in reversed(self.kept):
            self.t.write(clip_addr(self.t, *c), 16, v)
        self.kept = []


def common(p, img, want, name, soul, mp0, rows, tiles, kind):
    """MP, song, the kind out on frame 0, and the tiles under row 2."""
    cost = cost_of(img, p.delta, soul)
    # (cost - 1: his MP's own regain, 1 every 64 frames, may fall on the throw's frame)
    want(mp0 - rows[1]["mp"] in (cost, cost - 1), "%s: UP+B did not throw for its cost: %r", name,
         (mp0, rows[1]["mp"], cost))
    if SONG[soul] is not None:                          # (Une's routine plays none at the throw: read)
        want(rows[1]["snd"] == SONG[soul], "%s: not Aria's song 0x%X the frame after the press: 0x%X", name,
             SONG[soul], rows[1]["snd"])
    want(any(s["on"] == kind for s in rows[0]["sl"]), "%s: no slot of kind 0x%X on the throw's frame", name, kind)
    cells = sheet_tiles(img, p.delta, GFX[soul])
    bad = []
    for f, v in (tiles or {}).items():
        if v is None:
            continue
        shown, _ = v
        bad += [(f, e[4]) for e, b in shown if b not in cells]
    want(tiles and all(v and v[0] for v in tiles.values()) and not bad,
         "%s: the tiles under its row-2 entries are not its sheet's: %r", name, bad[:4])


def wait_still(t, n=20):
    for _ in range(n):
        hold_him(t)
        t.run(1)


def part_w(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 160) // 16, hx // 16 + 2)], fv)
    tiles = {10: None, 40: None}
    _, _, mp0, rows = throw(p, WEREWOLF, 120, 80, keep_at(t, -22, -10), tiles_at=tiles)
    common(p, img, want, "W", WEREWOLF, mp0, rows, tiles, K_WOLF)
    tr = track(rows, K_WOLF)
    k = next(iter(tr), None)
    fy = frow * 16 - 1                                   # the last free pixel above the floor's row
    got = tr.get(k, {})
    bad = [(f, s["x"] / 1024 - hx, s["y"] / 1024 - hy) for f, s in got.items()
           if s["x"] != (hx - 20) * 1024 - 256 * (f + 1) or s["y"] != fy * 1024]
    r["W"] = {"frames": (min(got, default=None), max(got, default=None)), "y": (fy, hy), "bad": bad[:3]}
    want(got and not bad and min(got) == 0 and max(got) == WOLF_LAST,
         "W: not 0.25 px a frame from 20 px in front on the floor, out frames 0-%d: %r", WOLF_LAST, r["W"])
    want(all(abs(((hx - 20) * 1024 - 256 * (f + 1)) / 1024 - hx - x) < 1e-9 for f, x in WOLF_ARIA.items()),
         "W: the rule is not Aria's measured places")
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["W"]["dealt"] = dealt
    want(rehits_ok(dealt, WEREWOLF), "W: the sprite at its place was not hit, again every 13 frames (Aria's rule, round "
         "6's batch): %r", dealt)
    wait_still(t, 20)
    # a wall a little before it at its height: it is held where its side probe (5 px out, 7 up) meets the wall
    wc = ((hx - 26) // 16 - 1, (fy - 7) // 16)
    cells.put([wc], fv)
    _, _, _, rows = throw(p, WEREWOLF, 120, 72, keep_at(t, 100, -100))
    got = track(rows, K_WOLF)
    got = got.get(next(iter(got), None), {})
    edge = wc[0] * 16 + 15                               # the wall's last solid pixel
    xs = [s["x"] >> 10 for f, s in sorted(got.items())]
    r["W"]["wall"] = (edge, xs[:1] + xs[-1:])
    want(xs and min(xs) == edge + 6 and xs[-1] == edge + 6,
         "W: the wall did not hold it where its probe meets it: %r", r["W"]["wall"])
    cells.back()
    wait_still(t, 30)
    return r


def part_h(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    wc = ((hx + 24) // 16, (hy - 26) // 16)
    cells.put([wc], floor_value(t))
    tiles = {3: None}
    _, _, mp0, rows = throw(p, HARPY, 120, 60, keep_at(t, -60, -26), tiles_at=tiles)
    cells.back()
    common(p, img, want, "H", HARPY, mp0, rows, tiles, K_HARPY)
    tr = track(rows, K_HARPY)
    fwd = next((g for g in tr.values() if not g[min(g)]["right"]), {})
    back = next((g for g in tr.values() if g[min(g)]["right"]), {})
    want(fwd and back and min(fwd) == 0 and min(back) == 0, "H: not two daggers, one each way: %r", list(tr))
    x0, y0 = (hx - 20) * 1024, (hy - 26) * 1024
    hit_f = next((q["f"] for q in rows if q["hit"]), None)
    bad = [f for f, s in fwd.items() if f <= (hit_f or 99) + 1 and (s["x"] != x0 - 5120 * (f + 1) or s["y"] != y0)]
    r["fwd"] = {"frames": (min(fwd, default=None), max(fwd, default=None)), "hit": hit_f, "bad": bad[:3]}
    want(not bad and hit_f is not None and max(fwd) == hit_f + 1,
         "H: the forward dagger did not fly 5 px a frame to the sprite, move once more and go: %r", r["fwd"])
    edge = wc[0] * 16                                    # the wall cell's left side
    stop = next((f for f in range(60) if (hx - 20) + 5 * (f + 1) + 6 >= edge), None)
    bx = [(f, s["x"] >> 10) for f, s in sorted(back.items())]
    moving = [f for f, x in bx if f <= stop and x != (hx - 20) + 5 * (f + 1)]
    after = {x for f, x in bx if f >= stop}
    r["back"] = {"stop": stop, "last": max(back, default=None), "moving": moving[:3], "after": sorted(after)}
    want(stop is not None and not moving and len(after) == 1 and max(back) == stop + 18,
         "H: the back dagger did not stop at the wall and go 18 frames later (16 blinking): %r", r["back"])
    n = [len(q["oam"]) for q in rows[2:6]]
    r["oam"] = n
    want(all(v == 8 for v in n), "H: not four row-2 entries a dagger (its frame and the trail's three): %r", n)
    wait_still(t, 30)
    return r


def une_rule(hx, hy, frow, frames):
    """Une's flight by Aria's arithmetic to its landing on the floor's row (th_move's floor probe at its place)."""
    x, y, vx, vy = (hx - 8) * 1024, (hy - 26) * 1024, -640, -1536
    out = {}
    for f in range(frames):
        vy = min(vy + 128, 8192)
        x += vx
        y += vy
        if vy >= 0 and (y >> 10) >= frow * 16:
            y += (frow * 16 - 1 - (y >> 10)) * 1024
            out[f] = (x, y, True)
            break
        out[f] = (x, y, False)
    return out


def part_u(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 160) // 16, hx // 16 + 2)], fv)
    tiles = {5: None, 200: None}
    _, _, mp0, rows = throw(p, UNE, 120, 225, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "U", UNE, mp0, rows, tiles, K_UNE)
    tr = track(rows, K_UNE)
    got = tr.get(next(iter(tr), None), {})
    rule = une_rule(hx, hy, frow, 60)
    land = max(rule)
    bad = [f for f, (x, y, _) in rule.items() if f not in got or (got[f]["x"], got[f]["y"]) != (x, y)]
    r["flight"] = {"land": land, "bad": bad[:3], "aria": UNE_LAND}
    want(not bad and land == UNE_LAND, "U: its flight and landing are not Aria's arithmetic (landed %r): %r", land, bad[:3])
    want(all(abs(rule[f][0] / 1024 - hx - ax) < 1e-9 and (f == UNE_LAND or abs(rule[f][1] / 1024 - hy - ay) < 1e-9)
             for f, (ax, ay) in UNE_ARIA.items()), "U: the rule is not Aria's measured places")
    st = {f: s["vy"] >> 24 & 15 for f, s in got.items()}
    sprout = next((f for f in sorted(st) if st[f] == 3), None)
    r["U"] = {"sprout": sprout, "last": max(got, default=None),
              "snd": [(q["f"], hex(q["snd"])) for q in rows if q["f"] in (land, sprout)]}
    want(sprout == UNE_SPROUT and max(got, default=None) == UNE_LAST,
         "U: it did not sprout on frame %d and go after %d (Aria's): %r", UNE_SPROUT, UNE_LAST, r["U"])
    want(rows[land]["snd"] == 0xE0 and sprout is not None and rows[sprout]["snd"] == 0xE8,
         "U: not 0xE0 as it lands and 0xE8 as it sprouts: %r", r["U"]["snd"])
    wait_still(t, 20)
    lx, ly = (rule[land][0] >> 10) - hx, (rule[land][1] >> 10) - hy
    _, _, _, rows = throw(p, UNE, 120, 45, keep_at(t, lx, ly - 4))
    cells.back()
    tr = track(rows, K_UNE)
    got = tr.get(next(iter(tr), None), {})
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    sprout = next((f for f, s in sorted(got.items()) if (s["vy"] >> 24 & 15) == 3), None)
    r["hit"] = {"dealt": dealt, "sprout": sprout}
    want(dealt and dealt[0][0] == land and sprout == land + 1,
         "U: the sprite where it lands was not hit on its landing frame, sprouting the frame after: %r", r["hit"])
    wait_still(t, 70)
    return r


def part_n(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {5: None, 140: None}
    _, _, mp0, rows = throw(p, NEEDLES, 120, 165, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "N", NEEDLES, mp0, rows, tiles, K_NEEDLES)
    tr = track(rows, K_NEEDLES)
    got = tr.get(next(iter(tr), None), {})
    x0, y0 = (hx - 20) * 1024, (hy - 26) * 1024
    still = [f for f, s in got.items() if f <= NEEDLES_BURST and (s["x"], s["y"]) != (x0, y0)]
    burst = next((f for f, s in sorted(got.items()) if (s["vy"] >> 24 & 15) == 2), None)
    r["N"] = {"still": still[:3], "burst": burst, "last": max(got, default=None)}
    want(not still and burst == NEEDLES_BURST and max(got, default=None) == NEEDLES_LAST,
         "N: not unmoving to its burst on frame %d and gone after %d (Aria's): %r", NEEDLES_BURST, NEEDLES_LAST, r["N"])
    if burst is not None:
        want(rows[burst]["snd"] == 0xD7, "N: not 0xD7 at its burst: 0x%X", rows[burst]["snd"])
        vy = s16(got[burst]["vy"] & 0xFFFF) * 4
        y, ok = y0, -1536 < vy <= -1024
        for f in range(burst + 1, NEEDLES_LAST + 1):
            vy = min(vy + 128, 8192)
            y += vy
            ok = ok and f in got and got[f]["y"] == y
        r["N"]["vy"] = s16(got[burst]["vy"] & 0xFFFF) * 4
        want(ok, "N: its burst's vertical speed or fall is not Aria's (-1.5 to -1, 0.125 a frame): %r", r["N"]["vy"])
    n = [len(q["oam"]) for q in rows[(burst or 0) + 2:(burst or 0) + 8]]
    r["N"]["oam"] = n
    want(n and all(v == 2 for v in n), "N: not two needles drawn a frame after its burst: %r", n)
    wait_still(t, 20)
    _, _, _, rows = throw(p, NEEDLES, 120, 6, keep_at(t, -20, -26))
    got = track(rows, K_NEEDLES)
    got = got.get(next(iter(got), None), {})
    dealt = [q["f"] for q in rows if q["hit"]]
    burst = next((f for f, s in sorted(got.items()) if (s["vy"] >> 24 & 15) == 2), None)
    r["hit"] = (dealt, burst)
    want(dealt and dealt[0] == 0 and burst == 1, "N: the sprite on the ball was not hit on frame 0 and the ball burst "
         "on frame 1: %r", r["hit"])
    wait_still(t, 50)
    return r


def part_m(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {12: None}
    _, _, mp0, rows = throw(p, MANEATER, 120, 100, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "M", MANEATER, mp0, rows, tiles, K_MANEATER)
    tr = track(rows, K_MANEATER)
    got = tr.get(next(iter(tr), None), {})
    x0 = (hx - 8) * 1024
    bad = [f for f, s in got.items() if s["x"] != x0 - 1152 * (f + 1) or s["y"] != (hy - 26) * 1024]
    st = {f: s["vy"] >> 24 & 15 for f, s in got.items()}
    blink = next((f for f in sorted(st) if st[f] == 3), None)
    shown = [q["f"] - 1 for q in rows[1:] if q["oam"]]
    r["M"] = {"bad": bad[:3], "blink": blink, "last": max(got, default=None),
              "blink_shown": [f for f in shown if f >= ME_BLINK][:6]}
    want(not bad and blink == ME_BLINK and max(got, default=None) == ME_LAST,
         "M: not 1.125 px a frame, blinking from %d, gone after %d (Aria's): %r", ME_BLINK, ME_LAST, r["M"])
    want(all(((f - ME_BLINK) & 1) == 1 for f in shown if ME_BLINK <= f <= ME_LAST)
         and len([f for f in shown if ME_BLINK <= f <= ME_LAST]) == 9,
         "M: its blink is not on odd frames from its start (Aria's): %r", r["M"]["blink_shown"])
    want(all(abs((x0 - 1152 * (f + 1)) / 1024 - hx - x) < 1e-9 for f, x in ME_ARIA.items()),
         "M: the rule is not Aria's measured places")
    wait_still(t, 20)
    _, _, _, rows = throw(p, MANEATER, 120, 60, keep_at(t, -30, -26))
    got = track(rows, K_MANEATER)
    got = got.get(next(iter(got), None), {})
    hit = next((q["f"] for q in rows if q["hit"]), None)
    xs = sorted({s["x"] for f, s in got.items() if hit is not None and f > hit})
    last = max(got, default=None)
    r["hit"] = {"hit": hit, "after": [x / 1024 - hx for x in xs], "last": last}
    want(hit is not None and len(xs) == 1 and xs[0] == x0 - 1152 * (hit + 2) and last == hit + 35,
         "M: hit, it did not stop the frame after, 16 frames, then blink 16 and go: %r", r["hit"])
    wait_still(t, 20)
    return r


def part_k(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {20: None}
    _, _, mp0, rows = throw(p, UKOBACK, 120, 252, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "K", UKOBACK, mp0, rows, tiles, K_UKOBACK)
    tr = track(rows, K_UKOBACK)
    k = next(iter(tr), None)
    got = tr.get(k, {})
    bad = [f for f, s in got.items() if (s["x"], s["y"]) != ((hx - 8) * 1024, (hy - 26) * 1024)]
    r["K"] = {"bad": bad[:3], "last": max(got, default=None)}
    want(not bad and max(got, default=None) == UKO_LAST, "K: not unmoving and gone after %d: %r", UKO_LAST, r["K"])
    idx = 31 - (k or 0)
    mt = {f: rows[f]["mtx"].get(idx, [0])[0] for f in UKO_MTX}
    aff = [f for f in UKO_MTX if not any(e[5] == -1 for e in rows[f]["oam"])]
    r["K"]["mtx"] = mt
    want(mt == UKO_MTX and not aff, "K: its matrix is not Aria's measured scale (or its entry not affine): %r",
         (mt, aff))
    wait_still(t, 20)
    _, _, _, rows = throw(p, UKOBACK, 120, 8, keep_at(t, -8, -26))
    got = track(rows, K_UKOBACK)
    got = got.get(next(iter(got), None), {})
    dealt = [q["f"] for q in rows if q["hit"]]
    r["hit"] = (dealt, max(got, default=None))
    want(dealt and dealt[0] == 0 and max(got, default=None) == 1,
         "K: the sprite on it was not hit on frame 0, the fire gone after frame 1: %r", r["hit"])
    wait_still(t, 20)
    return r


def fh_off(n):
    m = min(n, 95)
    return (m + 1) * 2048 + 32 * (m + 1) * (m + 2) + (n - m) * 8192


def part_f(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    tiles = {6: None}
    _, _, mp0, rows = throw(p, FISHHEAD, 120, 80, keep_at(t, 100, -100), tiles_at=tiles)
    common(p, img, want, "F", FISHHEAD, mp0, rows, tiles, K_FISHH)
    tr = track(rows, K_FISHH)
    got = tr.get(next(iter(tr), None), {})
    x0 = (hx - 8) * 1024
    bad = [f for f, s in got.items() if s["x"] != x0 - fh_off(f) or s["y"] != (hy - 26) * 1024]
    cam = rows[0]["cam"][0]
    gone = next((f for f in range(80) if ((x0 - fh_off(f)) >> 10) - cam < -24), None)
    r["F"] = {"bad": bad[:3], "last": max(got, default=None), "gone": gone}
    want(not bad and gone is not None and max(got, default=None) == gone - 1,
         "F: its places are not Aria's arithmetic, or it did not go 24 px off the screen: %r", r["F"])
    want(all(abs((x0 - fh_off(f)) / 1024 - hx - x) < 1e-9 for f, x in FH_ARIA.items()),
         "F: the rule is not Aria's measured places")
    wait_still(t, 20)
    _, _, _, rows = throw(p, FISHHEAD, 120, 30, keep_at(t, -40, -26))
    got = track(rows, K_FISHH)
    got = got.get(next(iter(got), None), {})
    hit = next((q["f"] for q in rows if q["hit"]), None)
    r["hit"] = (hit, max(got, default=None))
    want(hit is not None and max(got) == hit, "F: hit, it was not gone the frame after: %r", r["hit"])
    wait_still(t, 20)
    return r


PARTS = [("W", part_w), ("H", part_h), ("U", part_u), ("N", part_n), ("M", part_m), ("K", part_k), ("F", part_f)]


def session(img_path, out, want, parts=None, part_list=None):
    img = open(img_path, "rb").read()
    p = Play(img_path, out, "tmp-r5c")
    p.out = out
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, GHOST, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        wait_still(t, 30)
        for name, fn in part_list or PARTS:
            if parts and name not in parts:
                continue
            res[name] = fn(p, img, want)
    finally:
        t.close()
    return res


def soma_reds5c(check="soma-reds5c", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS5C_MUTATE", "")
    name = "soma-reds5c" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    parts = os.environ.get("SOMA_REDS5C_PARTS", "")
    res.update(session(img, out, want, parts.split(",") if parts else None))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds5c": soma_reds5c,
          "soma-reds5c-mars-demo": lambda: soma_reds5c("soma-reds5c-mars-demo", "mars-demo")}
