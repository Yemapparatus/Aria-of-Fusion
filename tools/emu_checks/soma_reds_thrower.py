"""Lane O, round 4 (docs/design/m8-soma-souls.md 7.7): the shared thrower's variants src/soma/reds.c builds (Aria's
Skill_Skeleton_..._BomberArmor_Use with variants 0 Rock Armor, 1 Waiter Skeleton, 2 Bomber Armor, 4 Giant Skeleton, 5
Zombie Soldier; the Skeleton's 3 is souls.c's, soma-souls-red), thrown on the station with UP+B. The yardstick: Aria,
measured in the castle (tools/spikes/soma-souls/red_soul.py, the room of 0x8001, thrown left; the first frames below
are those runs') and the variant records read from the image.

soma-reds-thrower  vanilla base; the soma-life image, the session of soma-reds (Sector 1 room 21, facing left, the
  room's sprite in slot 1 kept where a step says at health 999). His red soul poked to each variant's soul in turn,
  MP 80 (each variant's record's cost, but Bomber Armor's 50: lane PB, batch 14, the lead, 2026-11-26: "Make Bomber
  Armor cost 50MP"; combat.c sc_red_cost):
  0  Rock Armor (byte 14): MP falls by 22; slot 0 is the thrower's kind (0x18) from the press frame; its flight is
     Aria's arithmetic from the variant (v += g, then the move, from the frame after the throw), equal to Aria's
     measured first six places; the first frame its floor probe (y + 0, the probe table read from the image) meets a
     solid cell it is put on the cell, and it is gone the frame after; the sprite kept on it is hit once; hardware OAM
     is the sprite data's frame 13 of entry 0 mirrored.
  5  Zombie Soldier (byte 9): its flight as above to its first meeting with the floor, which is Aria's (frame 37,
     up at -1.4375 px a frame there and here: the floors agree); every meeting sends it up at half the speed it fell
     with while that was more than 1 px a frame, else it stops across (where, by the station's floor), before frame
     80; its blast's 56 x 40 box is live from frame 80 (a sprite put beside it then is hit once, on frame 80) to
     100; gone on 101. (Each throw's broken blocks are put back: a blast breaks the floor's missile blocks.)
  1  Waiter Skeleton (byte 19): lands (its floor probe 6 px below it, the second table) and stays there, across and
     down; gone on frame 201; shown on every frame until its count is 16 and then every other frame.
     1c (round 6's playtest batch, lane O-c; the lead, 2026-11-21: "Curry should break breakable blocks when it lands
     on them", with a delay; then "Curry: Make it break after 41 frames instead"; m8-soma-souls.md 42.10): a missile
     block (0x54) put as the floor cell under the middle of where it landed and another in the floor cell beside its
     box toward him; thrown again it lands on the same frame, the block under it stands to landing + 40 and is broken
     on landing + 41 (one of Aria's meetings, measured in 04-04 41 frames apart; its wall breaks on the fourth, +123),
     the dish rests to then and falls after, and the other block stands.
  2  Bomber Armor (byte 47): its animation 2 (entry 0's frames 11 and 12) as Aria's; lands and stays to frame 79.
     Round 6's playtest batch (the lead, 2026-11-21: an alternate Mandragora; m8-soma-souls.md 42.2): on frame 80 it is
     Fusion's own Power Bomb explosion (gCurrentPowerBomb started at the bomb's place, the slot its blast, kind 5), which
     hits the sprite put beside the bomb once; two Power Bomb blocks (0x57, by the room's behaviour table, read) put on
     the screen far from it, one 3 blocks above the screen and a bomb block (0x55) on the screen: on frame 79 all four
     stand; after the blast the two Power Bomb blocks and the bomb block on the screen are broken (Fusion's blast).
     Again with her kit given power bombs and his slots cleared on frame 85: no power-bomb stun (bit 7 of the flash
     timer) is left on the sprite once the explosion has ended.
  4  Giant Skeleton (byte 41): through the floor (no test), off the screen by 48 px and gone the frame after; its
     skull two 32 x 16 affine halves of one matrix whose middle is its place, Aria's matrix measured on frames 1-5.
soma-reds-thrower-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS_THROWER_MUTATE), each must make the check fail:
  none      REDS_MUT_NONE: not built.
  bounce    REDS_MUT_TH_NO_BOUNCE: the grenade never bounces.
  flat      REDS_MUT_TH_FLAT: the skull is not turned.
  oldblast  REDS_MUT_BOMBER_OLD_BLAST: Bomber Armor's own blast, as before round 6's playtest batch (2 fails).
  pbstun    SC_MUT_PB_STUN_STAYS: the power-bomb stun stays when the blast's slot went first (2 fails). (Round
            4's nobox and nopb now act only when Fusion's explosion cannot start, which the check does not make.)
  currynow  REDS_MUT_CURRY_NOW: the dish's blocks go on the frame it lands (no delay).
  curryaria REDS_MUT_CURRY_ARIA: they go on landing + 123, Aria's own delay, as before the lead's 41.
  currynone REDS_MUT_CURRY_NONE: the resting dish breaks nothing.
  bacost    SC_MUT_BA_COST: Bomber Armor costs its record's 80, as before batch 14 (2 fails).
"""
import json
import os

from . import _common as C
from .soma_life import Play, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F
from .soma_souls_red import (record, oam_row2, keep_on, hold_him, clear_slots, him, clip_addr, s32, s16, matrix,
                             pin_phase, SOMA_S, SOMA_MP, CMB, SPEAR0, ENEMY, BG1X, BG1Y, MISSILE_BLOCK, S_FRAMES,
                             FRAME8)
from .soma_reds import sprite_frames, drawn, anim_at

K_THROW = 0x18
CURRY_DELAY = 41                  # the lead's (2026-11-21): one of Aria's meetings, measured 41 frames apart (42.10)
TILEMAP_CLIP = 0x03004DDC         # Fusion gTilemapAndClipPointers (+8 the clip values' behaviours)
PB_BLOCK, BOMB_BLOCK = 0x57, 0x55
POWER_BOMB = 0x03000110           # mf gCurrentPowerBomb: +0 animationState, +4 x, +6 y (sub-pixels)
EQUIP_WEAPONS, MBF_POWER_BOMBS = 0x03001310 + 0x0B, 0x20     # mf gEquipment.weaponsStatus, its power-bomb bit
MD_BLAST = 5                      # combat.c: a slot that is a Power Bomb explosion's blast
THROWER = 0x084F12C8              # vanilla Aria: the thrower's variants, 24 B
PROBE, PROBE_REST = 0x084F1388, 0x084F139C
SOULS = {0: 14, 1: 19, 2: 47, 4: 41, 5: 9}
COST = {0: 22, 1: 30, 2: 50, 4: 19, 5: 14}         # Bomber Armor's record says 80; 50 on the station (batch 14)
ARIA = {0: [(-8.0, -26.0), (-9.0, -28.125), (-10.0, -30.125), (-11.0, -32.0), (-12.0, -33.75), (-13.0, -35.375)],
        1: [(-8.0, -26.0), (-10.0, -27.375), (-12.0, -28.625), (-14.0, -29.75), (-16.0, -30.75), (-18.0, -31.625)],
        2: [(-8.0, -26.0), (-9.0, -28.375), (-10.0, -30.625), (-11.0, -32.75), (-12.0, -34.75), (-13.0, -36.625)],
        4: [(-8.0, -26.0), (-9.0, -27.875), (-10.0, -29.625), (-11.0, -31.25), (-12.0, -32.75), (-13.0, -34.125)],
        5: [(-8.0, -26.0), (-9.125, -27.5), (-10.25, -28.875), (-11.375, -30.125), (-12.5, -31.25), (-13.625, -32.25)]}
GIANT_MTX = [[-254, 28, 28, 254], [-249, 56, 56, 249], [-242, 83, 83, 242], [-231, 109, 109, 231],
             [-217, 134, 134, 217]]
MUTS = {"none": "REDS_MUT_NONE", "bounce": "REDS_MUT_TH_NO_BOUNCE", "flat": "REDS_MUT_TH_FLAT",
        "oldblast": "REDS_MUT_BOMBER_OLD_BLAST", "pbstun": "SC_MUT_PB_STUN_STAYS", "currynow": "REDS_MUT_CURRY_NOW",
        "curryaria": "REDS_MUT_CURRY_ARIA", "currynone": "REDS_MUT_CURRY_NONE", "bacost": "SC_MUT_BA_COST"}


def variant(img, delta, v):
    a = THROWER + delta - 0x08000000 + 24 * v
    r = img[a:a + 24]
    i32 = lambda o: int.from_bytes(r[o:o + 4], "little", signed=True) / 65536  # noqa: E731
    return {"vx": i32(0), "vy": i32(4), "g": i32(8), "gfx": r[0xC], "frame": r[0xD], "anim": r[0xE],
            "flags": int.from_bytes(r[0x12:0x14], "little"), "turn": int.from_bytes(r[0x14:0x16], "little", signed=True)}


def probe(img, delta, rest):
    a = (PROBE_REST if rest else PROBE) + delta - 0x08000000
    return [int.from_bytes(img[a + 2 * i:a + 2 * i + 2], "little", signed=True) for i in range(5)]


def arc(v, n):
    """Free flight, thrown left: places relative to his whole pixel for frames 0..n-1 (Aria's rule), px."""
    out, x, y, vy = [], -8.0, -26.0, v["vy"]
    for a in range(n):
        if a:
            vy = min(vy + v["g"], 8)
            x -= v["vx"]
            y += vy
        out.append((x, y, vy))
    return out


def solid_cell(t, px, py):
    bx, by = px // 16, py // 16
    return t.read(clip_addr(t, bx, by), 16) != 0


def throw(p, img, vnum, frames, want, place_sprite=None, tag=""):
    t = p.t
    clear_slots(t)
    t.write(CMB + 5, 8, SOULS[vnum])
    t.write(SOMA_MP, 16, 80)
    for _ in range(4):
        hold_him(t)
        t.run(1)
    hx, hy = him(t)
    t.write(ENEMY + 0x14, 16, 999)
    mp0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 0x0E, 16)
    rows = []
    t.keys("UP+B")
    for f in range(frames):
        if f == 2:
            t.keys("none")
        hold_him(t)
        if place_sprite:
            place_sprite(f, hx, hy)
        h_before = t.read(ENEMY + 0x14, 16)
        t.run(1)
        sp = bytes(t.mem(SPEAR0, 0x18))
        w = int.from_bytes(sp[0xC:0x10], "little")
        rows.append({"pb": t.read(POWER_BOMB, 8), "pbxy": (t.read(POWER_BOMB + 4, 16), t.read(POWER_BOMB + 6, 16)),
                     "sx": s32(int.from_bytes(sp[4:8], "little")) >> 8, "sy": s32(int.from_bytes(sp[8:12], "little")) >> 8,
                     "mtx31": matrix(t, 31), "f": f, "on": sp[0], "age": sp[2], "x": s32(int.from_bytes(sp[4:8], "little")) / 1024 - hx,
                     "y": s32(int.from_bytes(sp[8:12], "little")) / 1024 - hy, "vy": s16(w & 0xFFFF) / 256,
                     "d": w >> 16 & 0xFF, "st": w >> 24 & 7, "mp": t.read(SOMA_MP, 16),
                     "hit": h_before - t.read(ENEMY + 0x14, 16), "oam": oam_row2(t),
                     "cam": (t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2)})
        if f == 30:
            t.shot(os.path.join(p.out, "T%d%s.png" % (vnum, tag)))
    for _ in range(10):
        hold_him(t)
        t.run(1)
    want(mp0 - rows[1]["mp"] == COST[vnum], "%d: UP+B did not throw for the record's cost (%d): MP %d -> %d", vnum,
         COST[vnum], mp0, rows[1]["mp"])
    want(rows[0]["on"] == K_THROW, "%d: slot 0 is not the thrower's kind on the press frame: %#x", vnum, rows[0]["on"])
    return rows, hx, hy, t.read(CMB + 0x0E, 16) - d0


def first_contact(rows, v, hx, hy):
    """The first frame the station's place leaves the free flight (thrown left), with the flight: the frame its probe
    met the room."""
    ar = arc(v, len(rows) + 1)
    for r in rows:
        if r["on"] != K_THROW or (r["x"], r["y"]) != ar[r["f"]][:2]:
            return r["f"], ar
    return None, ar


def on_cell(t, hx, hy, row, bottom):
    """Its floor probe's pixel is the last free one above a cell holding something (Aria's push out of the floor)."""
    py = int(hy + row["y"] // 1) + bottom
    px = int(hx + row["x"] // 1)
    return (py + 1) % 16 == 0 and solid_cell(t, px, py + 1)


def curry_step(p, img, want, v1, landed, land_f, hx, hy, prr, restore):
    """1, the curry's blocks (round 6's playtest batch, lane O-c; the lead, 2026-11-21: "Curry should break breakable
    blocks when it lands on them (compare to Aria behavior, there's a delay on the breakage ...)";
    m8-soma-souls.md 42.10). Aria, measured (tools/spikes/soma-souls/curry_aria.py, 04-04's breakable floor): the dish
    meets the wall on the frame it lands and every 41 frames after; the wall's HP 3 makes the fourth meeting, landing +
    123, the one that breaks it, and the dish falls through. The lead then: "Curry: Make it break after 41 frames
    instead". Here: a missile block put as the floor cell under the middle of the dish's last landing, and a second (a
    control) in the floor cell beside its box, toward him; thrown again, the dish lands on the same frame, the block
    stands to landing + 40 and is broken on landing + 41, the dish leaves its rest after, and the control stands. His
    frame count and Fusion's 8-bit counter are put back after, so the later steps keep their phase
    (soma_souls_red.pin_phase)."""
    t = p.t
    phase = (t.read(S_FRAMES, 16), t.read(FRAME8, 8))  # (put back after: the later steps keep the phase they had)
    cx, cy = int((hx + landed["x"]) // 1), int((hy + landed["y"]) // 1)
    by = (cy + prr[2] + 1) // 16
    blk, ctrl = (cx // 16, by), ((cx + 8) // 16 + 1, by)        # (thrown left: its box cx - 7 .. cx + 8)
    r = {"dish": (cx, cy), "block": blk, "control": ctrl,
         "was": (t.read(clip_addr(t, *blk), 16), t.read(clip_addr(t, *ctrl), 16))}
    want(all(r["was"]) and ctrl[0] < hx // 16, "1c: the cells under the dish and beyond its box are not floor, or the "
         "control is not between them and him: %r", r)
    if not all(r["was"]):
        return r
    t.write(clip_addr(t, *blk), 16, MISSILE_BLOCK)
    t.write(clip_addr(t, *ctrl), 16, MISSILE_BLOCK)
    cells = {}

    def watch(f, hx_, hy_):
        keep_on(t, (hx_ + 100) * 4, (hy_ - 100) * 4)
        cells[f - 1] = (t.read(clip_addr(t, *blk), 16), t.read(clip_addr(t, *ctrl), 16))
    rows, hx2, hy2, _ = throw(p, img, 1, 200, want, watch, tag="c")
    cells[199] = (t.read(clip_addr(t, *blk), 16), t.read(clip_addr(t, *ctrl), 16))
    restore()
    t.write(S_FRAMES, 16, phase[0])     # (his MP comes back when his count & 63 is 0: soma_souls_red.pin_phase)
    t.write(FRAME8, 8, phase[1])
    land2, _ = first_contact(rows, v1, hx2, hy2)
    r["land"] = land2
    want((hx2, hy2) == (hx, hy) and land2 == land_f, "1c: the dish did not land where and when it did on the plain "
         "floor (frame %r): frame %r", land_f, land2)
    gone = next((f for f in sorted(cells) if f >= 0 and cells[f][0] != MISSILE_BLOCK), None)
    r["broken_on"] = gone
    r["after_land"] = gone - land_f if gone is not None else None
    want(gone == land_f + CURRY_DELAY, "1c: the block under the resting dish did not break %d frames after it landed "
         "(the lead's, frame %d): %r", CURRY_DELAY, land_f + CURRY_DELAY, gone)
    want(all(v[1] == MISSILE_BLOCK for v in cells.values()), "1c: the control block beyond the dish's box broke: %r",
         sorted({v[1] for v in cells.values()}))
    wy = lambda q: int(hy + q["y"] // 1)  # noqa: E731  (its whole pixel, as the rest above is judged)
    fell = next((q["f"] for q in rows[land_f + 1:] if q["on"] == K_THROW and wy(q) > cy), None)
    r["fell_on"] = fell
    want(fell is not None and gone is not None and fell > gone and all(wy(q) == cy for q in rows[land_f:gone + 1]),
         "1c: the dish did not rest to the break and fall after it: rest to %r, fell on %r", gone, fell)
    return r


def session(img_path, out, want):
    img = open(img_path, "rb").read()
    p = Play(img_path, out, "tmp-t")
    p.out = out
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, 5, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21")
        pin_phase(t)                    # round 5 (lane M2): soma_souls_red.pin_phase
        for _ in range(30):
            hold_him(t)
            t.run(1)
        d = p.delta
        hx0, hy0 = him(t)
        res["floor"] = {by: [t.read(clip_addr(t, bx, by), 16) for bx in range((hx0 - 112) // 16, hx0 // 16 + 2)]
                        for by in range((hy0 - 16) // 16, (hy0 + 40) // 16)}
        res["him0"] = (hx0, hy0)
        res["oam_end"] = [t.read(0x07000000 + 8 * i + 6, 16) for i in range(120, 128)]
        V = {n: variant(img, d, n) for n in SOULS}
        floor = {(bx, by): t.read(clip_addr(t, bx, by), 16) for bx in range((hx0 - 160) // 16, hx0 // 16 + 2)
                 for by in range((hy0 - 48) // 16, (hy0 + 40) // 16)}

        def restore():
            """The blocks a throw broke put back (a blast breaks the floor's missile blocks), so each throw lands on
            the same floor."""
            for (bx, by), v in floor.items():
                t.write(clip_addr(t, bx, by), 16, v)
        res["variants"] = V
        for n in SOULS:
            want(all(abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9 for a, b in zip(arc(V[n], 6), ARIA[n])),
                 "%d: Aria's arithmetic from the variant does not give Aria's measured places", n)

        # 0 Rock Armor: breaks on the floor; the sprite kept on it
        r0 = {}
        pr = probe(img, d, False)
        r0["probe"] = pr

        def keep_rock(f, hx, hy):
            sp = bytes(t.mem(SPEAR0, 0x18))
            if 1 <= f <= 10 and sp[0] == K_THROW:
                keep_on(t, s32(int.from_bytes(sp[4:8], "little")) >> 8, s32(int.from_bytes(sp[8:12], "little")) >> 8)
            else:
                keep_on(t, (hx + 100) * 4, (hy - 100) * 4)
        rows, hx, hy, dealt = throw(p, img, 0, 80, want, keep_rock)
        restore()
        hit_f, ar = first_contact(rows, V[0], hx, hy)
        life = [r["f"] for r in rows if r["on"] == K_THROW]
        r0["contact"], r0["life_end"] = hit_f, life[-1] if life else None
        want(hit_f is not None and hit_f >= 30 and life == list(range(hit_f + 1)), "0: the boulder does not fly as "
             "Aria's arithmetic and go the frame after its floor probe meets the floor (contact %r): %r", hit_f,
             life[-1:])
        if hit_f:
            want(on_cell(t, hx, hy, rows[hit_f], pr[2]), "0: the boulder is not put on the floor's cell on its "
                 "contact frame: %r", rows[hit_f])
        hits = [(r["f"], r["hit"]) for r in rows if r["hit"]]
        want(len(hits) == 1 and hits[0][1] == dealt > 0, "0: the sprite kept on the boulder is not hit once: %r", hits)
        parts, anim = sprite_frames(img, d, V[0]["gfx"])
        exp = drawn(parts(V[0]["frame"]), left=True)
        badp = []
        for r in rows[1:(hit_f or 1)]:
            pv = rows[r["f"] - 1]
            ex, ey = int((hx + pv["x"]) // 1) - r["cam"][0], int((hy + pv["y"]) // 1) - r["cam"][1]
            got = sorted((e[0] - ex, e[1] - ey, e[2], e[3], e[5]) for e in r["oam"])
            if got != exp:
                badp.append((r["f"], got, exp))
        want(not badp, "0: the boulder's picture is not the sprite data's on %d frames: %r", len(badp), badp[:1])
        res["0"] = r0

        # 5 Zombie Soldier: bounces, stops; its blast from frame 80 hits a sprite put beside it
        r5 = {}

        def keep_beside(f, hx, hy):
            if f >= 78:
                sp = bytes(t.mem(SPEAR0, 0x18))
                keep_on(t, (s32(int.from_bytes(sp[4:8], "little")) >> 8) + 20 * 4,
                        (s32(int.from_bytes(sp[8:12], "little")) >> 8) - 10 * 4)
            else:
                keep_on(t, (hx + 100) * 4, (hy - 100) * 4)
        rows, hx, hy, dealt = throw(p, img, 5, 110, want, keep_beside)
        restore()
        hit_f, ar = first_contact(rows, V[5], hx, hy)
        r5["contact"] = hit_f
        want(hit_f and hit_f >= 30, "5: the grenade's flight is not Aria's arithmetic to its first bounce: %r", hit_f)
        if hit_f:
            want(on_cell(t, hx, hy, rows[hit_f], pr[2]), "5: the grenade is not put on the floor's cell when it "
                 "bounces: %r", rows[hit_f])
            before = ar[hit_f - 1][2]
            r5["bounce"] = (before, rows[hit_f]["vy"])
            want(before > 1 and rows[hit_f]["vy"] == -before / 2, "5: the grenade did not bounce up at half the "
                 "speed it fell with (%r): %r", before, rows[hit_f]["vy"])
        # every meeting with the floor: up at half the speed it fell with while that was more than 1 px a frame,
        # else it stops across (Aria's rule; when depends on the station's floor)
        meets, bad = [], []
        for r in rows[hit_f or 1:80]:
            pv = rows[r["f"] - 1]
            if r["vy"] != min(pv["vy"] + V[5]["g"], 8):
                meets.append((r["f"], pv["vy"], r["vy"]))
                if pv["vy"] > 1 and r["vy"] != -pv["vy"] / 2:
                    bad.append(meets[-1])
                if pv["vy"] <= 1 and any(q["x"] != r["x"] for q in rows[r["f"]:80]):
                    bad.append(meets[-1] + ("moved on",))
        r5["meets"] = meets
        want(meets and not bad and meets[-1][1] <= 1, "5: the grenade's bounces are not Aria's rule: %r", bad or meets)
        life = [r["f"] for r in rows if r["on"] == K_THROW]
        want(life == list(range(101)), "5: the grenade is not out to frame 100 (gone on 101): %r", life[-1:])
        hits = [(r["f"], r["hit"]) for r in rows if r["hit"]]
        r5["hits"], r5["dealt"] = hits, dealt
        want(len(hits) == 1 and hits[0][0] == 80 and hits[0][1] == dealt > 0, "5: the blast does not hit the sprite "
             "beside it once, on frame 80: %r", hits)
        res["5"] = r5

        # 1 Waiter Skeleton: lands, stays, gone on 201, the last 16 frames every other one shown
        r1 = {}
        prr = probe(img, d, True)

        def away(f, hx, hy):
            keep_on(t, (hx + 100) * 4, (hy - 100) * 4)
        rows, hx, hy, dealt = throw(p, img, 1, 210, want, away)
        restore()
        hit_f, ar = first_contact(rows, V[1], hx, hy)
        r1["contact"] = hit_f
        life = [r["f"] for r in rows if r["on"] == K_THROW]
        want(life == list(range(201)), "1: the dish is not out to frame 200 (gone on 201): %r", life[-1:])
        want(hit_f and hit_f >= 20, "1: the dish's flight is not Aria's arithmetic to its landing: %r", hit_f)
        if hit_f:
            want(on_cell(t, hx, hy, rows[hit_f], prr[2]), "1: the dish is not put on the floor's cell (its probe 6 px "
                 "below it): %r", rows[hit_f])
            rest = {(r["x"], int(hy + r["y"] // 1)) for r in rows[hit_f + 1:200]}
            want(len(rest) == 1, "1: the dish does not stay where it landed: %r", sorted(rest)[:3])
        shown = [bool(r["oam"]) for r in rows[180:203]]
        r1["shown_180"] = shown
        want(shown[:5] == [True] * 5 and shown[5:21] == [i % 2 == 0 for i in range(16)] and shown[21] and not shown[22],
             "1: the dish is not shown every other frame for its last 16: %r", shown)
        if hit_f:
            r1["curry"] = curry_step(p, img, want, V[1], rows[hit_f], hit_f, hx, hy, prr, restore)
        res["1"] = r1

        # 2 Bomber Armor: its animation, lands, blast on 80, gone on 101; the blast's box hurts the sprite beside it
        # (part 1) and the blast breaks every Power Bomb block on the screen (part 2; the lead, 2026-11-19)
        r2 = {}
        beh = int.from_bytes(t.mem(TILEMAP_CLIP + 8, 4), "little")
        pb_beh = int.from_bytes(t.mem(beh + 2 * PB_BLOCK, 2), "little")
        bomb_beh = int.from_bytes(t.mem(beh + 2 * BOMB_BLOCK, 2), "little")
        r2["behaviours"] = (pb_beh, bomb_beh)
        want(pb_beh == 25 and bomb_beh in (23, 24), "2: the room's behaviour table does not make 0x57 a Power Bomb block "
             "and 0x55 a bomb block: %r", r2["behaviours"])
        cam = (t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2)
        hx1, hy1 = him(t)
        cx0, cy0, cx1, cy1 = cam[0] // 16, cam[1] // 16, (cam[0] + 239) // 16, (cam[1] + 159) // 16
        width = t.read(0x030000A0, 16)

        def air_near(bx, by):
            for dx in range(0, 6):
                for sgn in (1, -1):
                    c = (bx + sgn * dx, by)
                    if 0 <= c[0] < width and t.read(clip_addr(t, *c), 16) == 0:
                        return c
            return None
        cells = {"pb_top": air_near(hx1 // 16, cy0 + 1), "pb_left": air_near(cx0 + 1, cy0 + 2),
                 "pb_off": air_near(hx1 // 16, cy0 - 3), "bomb": air_near(hx1 // 16 + 2, cy0 + 2)}
        r2["cam"], r2["cells"] = (cx0, cy0, cx1, cy1), cells
        want(all(cells.values()) and cells["pb_off"][1] < cy0 and cx0 <= cells["pb_left"][0] <= cx1
             and len(set(cells.values())) == 4,
             "2: no air cells for the Power Bomb blocks: %r", cells)
        for name, c in cells.items():
            if c:
                t.write(clip_addr(t, *c), 16, BOMB_BLOCK if name == "bomb" else PB_BLOCK)

        def bomb_beside(f, hx, hy):
            if f >= 78:
                sp = bytes(t.mem(SPEAR0, 0x18))
                keep_on(t, (s32(int.from_bytes(sp[4:8], "little")) >> 8) + 20 * 4,
                        (s32(int.from_bytes(sp[8:12], "little")) >> 8) - 10 * 4)
            else:
                keep_on(t, (hx + 100) * 4, (hy - 100) * 4)
            if f in (79, 81):
                r2.setdefault("cells_at", {})[f] = {n: t.read(clip_addr(t, *c), 16) for n, c in cells.items() if c}
        rows, hx, hy, dealt = throw(p, img, 2, 110, want, bomb_beside)
        after = {n: t.read(clip_addr(t, *c), 16) for n, c in cells.items() if c}
        r2["after"] = after
        want(r2.get("cells_at", {}).get(79) == {"pb_top": PB_BLOCK, "pb_left": PB_BLOCK, "pb_off": PB_BLOCK,
                                                "bomb": BOMB_BLOCK},
             "2: a block went before the blast (frame 79): %r", r2.get("cells_at", {}).get(79))
        # round 6's playtest batch (the lead, 2026-11-21: "Add Bomber Armor as an alternate Mandragora ... make the bomb
        # animation match the Power Bomb animation, screen wipe, damage, destroy all blocks etc."; m8-soma-souls.md
        # 42.2): on frame 80 the bomb is Fusion's own Power Bomb explosion at its place, the slot its blast
        r2["pb"] = [(r["f"], r["pb"], r["on"]) for r in rows[78:83]]
        want(rows[79]["pb"] == 0 and rows[80]["pb"] and rows[80]["on"] == MD_BLAST
             and rows[80]["pbxy"] == (rows[79]["sx"] & 0xFFFF, rows[79]["sy"] & 0xFFFF),
             "2: Fusion's Power Bomb explosion did not start at the bomb's place on frame 80: %r",
             (r2["pb"], rows[80]["pbxy"], (rows[79]["sx"], rows[79]["sy"])))
        want(after.get("pb_top") == 0 and after.get("pb_left") == 0 and after.get("bomb") == 0,
             "2: Fusion's explosion did not break the Power Bomb and bomb blocks on the screen: %r", after)
        hits = [(r["f"], r["hit"]) for r in rows if r["hit"]]
        r2["hits"], r2["dealt"] = hits, dealt
        want(len(hits) == 1 and hits[0][0] >= 80 and hits[0][1] == dealt > 0, "2: the blast does not hit the sprite "
             "beside the bomb once: %r", hits)
        for c in cells.values():
            if c:
                t.write(clip_addr(t, *c), 16, 0)
        restore()
        life = [r["f"] for r in rows if r["on"] == K_THROW]
        want(life == list(range(80)), "2: the bomb is not out to frame 79 (its blast from 80): %r", life[-1:])
        parts, anim = sprite_frames(img, d, V[2]["gfx"])
        badp = []
        for r in rows[1:20]:
            pv = rows[r["f"] - 1]
            ex, ey = int((hx + pv["x"]) // 1) - r["cam"][0], int((hy + pv["y"]) // 1) - r["cam"][1]
            exp = drawn(parts(anim_at(anim(V[2]["anim"]), r["f"] - 1)), left=True)
            got = sorted((e[0] - ex, e[1] - ey, e[2], e[3], e[5]) for e in r["oam"])
            if got != exp:
                badp.append((r["f"], got, exp))
        want(not badp, "2: the bomb's picture is not its animation's on %d frames: %r", len(badp), badp[:1])
        hit_f, ar = first_contact(rows, V[2], hx, hy)
        want(hit_f and on_cell(t, hx, hy, rows[hit_f], pr[2]), "2: the bomb does not land on the floor: %r", hit_f)
        if hit_f:
            rest = {(r["x"], int(hy + r["y"] // 1)) for r in rows[hit_f + 1:100]}
            want(len(rest) == 1, "2: the bomb does not stay where it landed: %r", sorted(rest)[:3])
        for _ in range(240):                            # (Fusion's explosion runs out before the next step)
            if not t.read(POWER_BOMB, 8):
                break
            hold_him(t)
            t.run(1)
        for _ in range(4):
            hold_him(t)
            t.run(1)
        # the stun left by Fusion's own blast check (her kit given power bombs) is taken off when the explosion ends,
        # even when the blast's slot is gone before (his slots cleared on frame 85; combat.c sc_souls_step, 42.2)
        w0 = t.read(EQUIP_WEAPONS, 8)
        t.write(EQUIP_WEAPONS, 8, w0 | MBF_POWER_BOMBS)

        def gone_early(f, hx_, hy_):
            bomb_beside(f, hx_, hy_)
            if f == 85:
                clear_slots(t)
        rows, _, _, _ = throw(p, img, 2, 90, want, gone_early, tag="s")
        stun_mid = t.read(ENEMY + 0x2C, 8) & 0x80
        for _ in range(240):
            if not t.read(POWER_BOMB, 8):
                break
            hold_him(t)
            t.run(1)
        for _ in range(3):
            hold_him(t)
            t.run(1)
        t.write(EQUIP_WEAPONS, 8, w0)
        r2["stun"] = (stun_mid, t.read(ENEMY + 0x2C, 8))
        want(not (t.read(ENEMY + 0x2C, 8) & 0x80), "2: the power-bomb stun stayed on the sprite after the explosion (its "
             "slot gone first): %r", r2["stun"])
        restore()
        res["2"] = r2

        # 4 Giant Skeleton: through the floor, off the screen, its matrix
        r4 = {}
        rows, hx, hy, dealt = throw(p, img, 4, 80, want, away)
        restore()
        ar = arc(V[4], 80)
        life = [r for r in rows if r["on"] == K_THROW]
        bad = [(r["f"], (r["x"], r["y"]), ar[r["f"]][:2]) for r in life if (r["x"], r["y"]) != ar[r["f"]][:2]]
        want(not bad, "4: the skull's flight is not Aria's (through the floor): %r", bad[:2])
        cam_y = rows[0]["cam"][1]
        off = next(a for a in range(80) if int(hy + ar[a][1] // 1) - cam_y > 208)
        want(life and life[-1]["f"] == off, "4: the skull does not go the frame after it is 48 px below the screen "
             "(%d): %r", off + 1, life[-1]["f"] + 1 if life else None)
        mtx, mids = [], []
        for r in rows[1:6]:
            ents = [e for e in r["oam"] if e[6]]
            mtx.append(r["mtx31"] if ents and ents[0][8] == 31 else None)
        r4["mtx"] = mtx
        want(mtx == GIANT_MTX, "4: the skull's matrix on frames 1-5 is not Aria's measured: %r", mtx)
        for r in rows[1:20]:
            ents = [e for e in r["oam"] if e[6]]
            pv = rows[r["f"] - 1]
            ex, ey = int((hx + pv["x"]) // 1) - r["cam"][0], int((hy + pv["y"]) // 1) - r["cam"][1]
            if len(ents) == 2:
                cx = sum(e[0] + 32 for e in ents) / 2
                cy = sum(e[1] + 16 for e in ents) / 2
                if abs(cx - ex) > 1 or abs(cy - ey) > 1:
                    mids.append((r["f"], (cx, cy), (ex, ey)))
            elif -32 < ey < 192:
                mids.append((r["f"], len(ents)))
        want(not mids, "4: the skull's halves are not about its place: %r", mids[:2])
        res["4"] = r4
    finally:
        t.close()
    return res


def soma_reds_thrower(check="soma-reds-thrower", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS_THROWER_MUTATE", "")
    name = "soma-reds-thrower" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTS[mut]: 1} if mut in MUTS else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds-thrower": soma_reds_thrower,
          "soma-reds-thrower-mars-demo": lambda: soma_reds_thrower("soma-reds-thrower-mars-demo", "mars-demo")}
