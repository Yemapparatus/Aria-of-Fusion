"""Samus breaks Aria's breakable walls (the lead's second play report of 2026-11-12: "Samus can't break hidden walls
in the castle"; src/samus/candles.c sm_walls; docs/design/m5-samus-walls.md).

samus-walls-mars-demo   The demo image of `make demo-mars`. Three tracer sessions, each under a minute, all at the
breakable wall of 00-35 (a room entity whose update is cvaos 0x0805008C, special object 8, HP 3), entered by Aria's
room request.
  N  New as SOMA (Aria's own hero, the yardstick): he swings at the wall until its slot is empty.
  S  New as SAMUS, the real ride and crossing, then the same room: she fires her beam at it until the same.
  W  The same as S with the Wave beam cleared (gEquipment.beamStatus bit 3), the lead's rule of 2026-11-13: her shots
     must stop at the wall and those collisions must still take its HP.
Each session records, from the wall's first frame to its last: the HP it lost per hit, the broken-wall bit its own
update sets (the block at *0x084F0B14 + 0x344, bit from the wall's +0x32), the bytes of the box bitmap 0x0200F0C0
that stop being solid (the wall's own stamped boxes: that is what opens the way), and whether the entity is gone.
Judged: in N the wall loses one HP a hit three times and the next hit breaks it, clearing bitmap bytes and setting
its bit (Aria's own rule, the yardstick); in S the same HP steps, the same bytes cleared, the same bit, the slot
empty, the unit counted one wall broken by a weapon of hers in four hits, her four hits are at least three frames
apart (one shot takes one HP, not one a frame) and her first hit puts the same debris into Aria's entity pool as his
does (both are the lead's fourth report of 2026-11-13: "no sound of them cracking or any indication that the initial
hits do anything").
Mutations: SAMUS_WALLS_MUTATE=none (the unit's test switch 0x0203F7A0 bit 1 set from the start): her shots do nothing
to it, S fails. SAMUS_WALLS_MUTATE=burst (the build define SM_MUT_WALL_EVERY_FRAME): a hit counted every frame a shot
of hers is in the wall's box, as before 2026-11-13; the wall still breaks, but the hits fall on consecutive frames
and the spacing judgment fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import layout  # noqa: E402
import sram_trace as T  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
BEAM = 0x02035800 + 0x131A        # her gEquipment.beamStatus in her swap buffer (bit 3 is the Wave beam)
WALL_UPDATE = 0x0805008C          # cvaos: a breakable wall's update (special object 8)
FLAG_LIT = 0x084F0B14             # its update's literal: *(this) + 0x344 + (wall >> 5) * 4, bit (wall & 31)
BITMAP, BITMAP_LEN = 0x0200F0C0, 0x400
CAN = 0x0203F7A0                  # candles.c: +0 test switches, +0x0A the weapon, +0x0C walls broken, +0x0E hits
SD = 0x02035800 + 0x1244
ROOM, AT = (0, 35), (60, 392)


def pool(t, delta):
    """The kinds of entity in Aria's pickup and effect pool (slots 0x49-0xCF), by vanilla update address."""
    return {"0x%08X" % ((t.read(P0 + e * SLOT, 32) & ~1) - delta)
            for e in range(0x49, 0xD0) if t.read(P0 + e * SLOT, 32)}


def find_wall(t, delta):
    for e in range(0x1B, 0x49):
        if (t.read(P0 + e * SLOT, 32) & ~1) - delta == WALL_UPDATE:
            return e, P0 + e * SLOT
    return None, None


def to_room(p, t, samus):
    aria_room_request(t, ROOM[0], ROOM[1], AT[0], AT[1])
    p.run(30)
    for _ in range(200):
        p.run(2)
        if t.read(0x02000064, 8) == 1 and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
            break
    p.run(40)


def session(img, out, tag, hero, P, mut):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    delta = layout.load().aria_delta
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        if hero == 0:
            H.new_game(p, 0, P, tag + ": New as SAMUS")
            W.ride_in(p, P, tag + ": New")
            W.step_off_and_board(p, 0, P, tag + ": board")
            W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
            if mut:
                t.write(CAN, 8, t.read(CAN, 8) | 2)
        else:
            H.new_game(p, 1, P, tag + ": New as SOMA")
            p.run(90)
        to_room(p, t, hero == 0)
        slot, wall = find_wall(t, delta)
        if wall is None:
            P.append(tag + ": no breakable wall in room 00-35")
            return res
        wid = t.read(wall + 0x32, 16)
        flags = t.read(C.layout.load().to_combined("aria", FLAG_LIT), 32)   # the word there is a RAM pointer
        fa = flags + 0x344 + ((wid >> 5) & 0x7F) * 4
        res["wall"] = {"slot": slot, "hp": t.read(wall + 0x34, 16), "id": wid, "flag_addr": "0x%08X" % fa,
                       "flag_before": t.read(fa, 32), "bit": wid & 31}
        bm0 = bytes(t.mem(BITMAP, BITMAP_LEN))
        hp, hits, at, debris = res["wall"]["hp"], [], [], None
        pool0 = pool(t, delta)
        for k in range(240):
            if hero == 0:
                t.keys("LEFT+B" if k % 8 < 2 else "LEFT")
            else:
                t.keys("LEFT+B" if k % 10 < 2 else ("LEFT" if k % 10 < 5 else "none"))
            t.run(1)
            if not t.read(wall, 32):
                break
            now = t.read(wall + 0x34, 16)
            if now != hp:
                if debris is None:                     # what the first hit put into Aria's pool: its debris
                    debris = sorted(set(pool(t, delta)) - set(pool0))
                hits.append(now)
                at.append(k)
                hp = now
        t.keys("none")
        p.run(20)
        bm1 = bytes(t.mem(BITMAP, BITMAP_LEN))
        res.update({"frames": k + 1, "hp_steps": hits, "hit_frames": at, "hit_debris": debris,
                    "gone": t.read(wall, 32) == 0,
                    "cleared": [i for i in range(BITMAP_LEN) if bm0[i] and not bm1[i]],
                    "stamped": [i for i in range(BITMAP_LEN) if bm1[i] and not bm0[i]],
                    "flag_after": t.read(fa, 32),
                    "counters": {"weapon": t.read(CAN + 0x0A, 8), "broken": t.read(CAN + 0x0C, 16),
                                 "hits": t.read(CAN + 0x0E, 16)}})
        t.shot(os.path.join(out, tag + "-after.png"))
    finally:
        t.close()
    return res


def session_wave(img, out, P):
    """W: the lead's rule of 2026-11-13 with the Wave beam cleared (gEquipment.beamStatus bit 3): her shots must stop
    at the wall and the collisions must still take its HP. Recorded while it still has HP: the left-most point any
    live beam of hers reaches, against the wall's own box."""
    t = T.Tracer(img, os.path.join(out, "tmp-W"), timeout=60)
    p = AP.Play(t, P)
    delta = layout.load().aria_delta
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "W: New as SAMUS")
        W.ride_in(p, P, "W: New")
        W.step_off_and_board(p, 0, P, "W: board")
        W.elevator_to_castle(p, P, "W: elevator -> 00-04")
        to_room(p, t, True)
        slot, wall = find_wall(t, delta)
        if wall is None:
            P.append("W: no breakable wall in room 00-35")
            return res
        t.write(BEAM, 8, t.read(BEAM, 8) & ~0x08)      # Wave cleared: her shots must stop at stone
        t.run(2)
        wx = t.read(wall + 0x42, 16) + t.read(0x0200A09A, 16)
        res["beam_bits"] = t.read(BEAM, 8)
        res["box"] = [wx - 16, wx + 16]
        hp, hits, leftmost = t.read(wall + 0x34, 16), [], 9999
        for k in range(240):
            t.keys("LEFT+B" if k % 8 < 2 else "LEFT")
            t.run(1)
            if not t.read(wall, 32):
                break
            now = t.read(wall + 0x34, 16)
            if now != hp:
                hits.append(now)
                hp = now
            if hp:                                     # only while it is still solid: the break opens the way
                for i in range(16):
                    pr = 0x02035800 + 0x960 + i * 0x20
                    if (t.read(pr, 8) & 1) and t.read(pr + 0x0F, 8) < 10:
                        leftmost = min(leftmost, t.read(pr + 0x0A, 16) / 4.0 - 64)
        t.keys("none")
        p.run(20)
        res.update({"frames": k + 1, "hp_steps": hits, "gone": t.read(wall, 32) == 0, "leftmost_beam": leftmost,
                    "counters": {"broken": t.read(CAN + 0x0C, 16), "hits": t.read(CAN + 0x0E, 16)}})
        t.shot(os.path.join(out, "W-after.png"))
    finally:
        t.close()
    return res


def samus_walls(check="samus-walls-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_WALLS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "burst":
        opts["defines"] = {"SM_MUT_WALL_EVERY_FRAME": 1}
    img, _ = C.build_variant("walls-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", 1, P, False)
    s = session(img, out, "S", 0, P, mut == "none")
    w = session_wave(img, out, P)
    res.update({"N": n, "S": s, "W": w})
    want(n.get("gone") and n.get("hp_steps") and len(n["hp_steps"]) == 3 and n.get("cleared"),
         "N: Aria's own Soma took %r to break the wall and cleared %r of the box bitmap (3 hits and some bytes "
         "wanted, the yardstick)", n.get("hp_steps"), (n.get("cleared") or [])[:8])
    want(n.get("flag_after") is not None and n.get("flag_after") != n.get("wall", {}).get("flag_before"),
         "N: the broken-wall bit was not set (%r -> %r)", n.get("wall", {}).get("flag_before"), n.get("flag_after"))
    want(s.get("gone"), "S: her shots did not break the wall (its slot still holds it after %r frames, HP steps %r)",
         s.get("frames"), s.get("hp_steps"))
    want(s.get("hp_steps") and s.get("hp_steps") == n.get("hp_steps"), "S: her hits took the wall's HP %r, Soma's "
         "%r (the same wanted: one HP a hit, and the hit at 0 breaks it)", s.get("hp_steps"), n.get("hp_steps"))
    # The bitmap is stamped per screen region as the camera moves, and Soma has to walk to the wall while she shoots
    # from where she stands, so his run clears more of it: hers must be the wall's own boxes, a subset of his.
    want(s.get("cleared") and set(s["cleared"]) <= set(n.get("cleared") or []), "S: the bitmap bytes that stopped "
         "being solid are %r, not among Soma's %r (the same boxes must open)", (s.get("cleared") or [])[:8],
         (n.get("cleared") or [])[:8])
    want(not s.get("stamped"), "S: breaking it stamped %r into the box bitmap", (s.get("stamped") or [])[:8])
    want(s.get("flag_after") == n.get("flag_after"), "S: the broken-wall word is %r, Soma's %r",
         s.get("flag_after"), n.get("flag_after"))
    # One hit per shot, not one a frame: a shot of hers flies through the wall's box for several frames, which counted
    # a hit each before 2026-11-13 ("no sound of them cracking or any indication that the initial hits do anything",
    # the lead's fourth report), so the three cracks and the break all fell within a few frames of the first shot.
    want(s.get("hit_debris") and n.get("hit_debris") and set(s["hit_debris"]) & set(n["hit_debris"]),
         "S: her first hit put %r into Aria's entity pool, Soma's hit %r (the same debris wanted: the hit's own "
         "indication)", s.get("hit_debris"), n.get("hit_debris"))
    gaps = [b - a for a, b in zip(s.get("hit_frames") or [], (s.get("hit_frames") or [])[1:])]
    want(gaps and min(gaps) >= 3, "S: her hits on the wall fell on frames %r (gaps %r): one shot took more than one "
         "of its HP", s.get("hit_frames"), gaps)
    # the lead's rule of 2026-11-13: without the Wave beam her shots stop at the wall, and those collisions still
    # take its HP (with Wave, as her demo kit has it, they pass through and the S session above is that case)
    want(w.get("gone") and w.get("hp_steps") == n.get("hp_steps"), "W: with Wave cleared her shots took the wall's "
         "HP %r and gone is %r (Soma's steps %r wanted: a stopped shot must still count)", w.get("hp_steps"),
         w.get("gone"), n.get("hp_steps"))
    want(w.get("leftmost_beam") is not None and w.get("box") and w["leftmost_beam"] >= w["box"][0] - 8,
         "W: with Wave cleared a beam of hers reached room x %r, past the wall's box %r (her shots must stop at it)",
         w.get("leftmost_beam"), w.get("box"))
    cnt = s.get("counters") or {}
    want(cnt.get("broken") == 1 and cnt.get("hits") == len(n.get("hp_steps") or []) + 1 and cnt.get("weapon"),
         "S: the unit counted %r (one wall, %r hits, a weapon wanted)", cnt, len(n.get("hp_steps") or []) + 1)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-walls-mars-demo": samus_walls}
