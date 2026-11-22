#!/usr/bin/env python3
"""Lane B of Soma's third playtest batch (docs/design/m8-soma-bosses.md 13): the final sequence after the SA-X. Probes
in the Soma mode's image as the soma-boss-omega checks build it, one tracer session each from a blank chip: New as
SOMA (or SAMUS with HERO=samus), the station, then a scenario. Writes build/soma-bosses/final-<tag>/. Reuses round 4's
spike (r4.py) for the station and the log.

    python3 tools/spikes/soma-bosses/final.py TAG SCENARIO [ARG ...]

Environment: as r4.py (IMAGE, DEFINES, HERO=samus, WEAPON=n, BASE=mars|vanilla); PICKUPS defaults to none here (the
soma-boss-omega checks' image); EVERY / SHOTS_TO (swipe's pictures), POKE_X (swipe: the hero put there at the swipe),
SWING=1 (escape). The image is kept in build/soma-bosses/images/<IMAGE> and never rebuilt: remove it after changing
src/.

Scenarios:
  swipe [FRAMES]   the Omega's room as soma-boss-omega reaches it (the event 0x68, door 145; the husk woken); toward
                   the Omega until its first swipe meets the hero; then a line a frame for FRAMES (default 240) in
                   rows.json: the hero's place, Fusion's pose, velocity, standing, the lock, his own state (knock, kind,
                   vx, move), the camera; pictures every EVERY frames of the first SHOTS_TO.
  escape [SHOTS]   the countdown started as the base starts it (MARS: the event 0x68, the music sub-event 0x9B, room 4
                   by door 4 and RIGHT into the Omega's room, music.s case 9Bh; vanilla: the event 0x66, the operations
                   room 82, onto its pad until the orbit change, then door 145); pictures of the timer and a dump of
                   OBJ tiles 0x3C0-0x3FF (hashed), OBJ row 15 and the OAM entries that use them, at each of SHOTS
                   (frames after the Omega comes, default 0,60,300).
  fight [FRAMES EVERY]  escape's set-up, the swipe, the SA-X, the X put on her or absorbed by his double jump, then his
                   weapon (her beam) at the Omega for FRAMES, the timer's state at each element effect or LEVEL UP sign
                   and every EVERY frames.
  ending [FRAMES EVERY]  fight's set-up; the Omega killed (her: its health written 0; him: two of his hits); under the
                   gunship; raw dumps (palettes, OAM, OBJ tiles, IO) every 2nd frame from the gunship's locking pose
                   (ship-NNNN.bin, s-NNNN.png) and every 4th from the ending's first frame (raw-NNNN.bin, e-NNNN.png)
                   for FRAMES, a log line and picture every EVERY frames. build/ only.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
os.environ.setdefault("PICKUPS", "none")
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
import sram_trace as T  # noqa: E402
import drive  # noqa: E402
import r4  # noqa: E402

SD = 0x03001244                 # mf gSamusData: +1 pose, +0x16 x, +0x18 y, +0x1A xVelocity, +0x1C yVelocity,
                                # +0x20 standingStatus, +0x22 animation frame
EQ = 0x03001310                 # mf gEquipment: +0 energy, +2 max
BG1X, BG1Y = 0x03001228, 0x0300122A   # mf gBg1XPosition, gBg1YPosition
SOMA_S = 0x03006000
ESC_STATUS, ESC_DIGITS, ESC_OAM = 0x030008D7, 0x030008D9, 0x030008E0   # mf gEscapeStatus, gEscapeTimerDigits, ...Oam
MAIN_MODE = 0x03000BDE          # mf gMainGameMode (F_MODE)
log = r4.log
samus = os.environ.get("HERO") == "samus"


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def hero_line(t):
    d = t.mem(SD, 0x24)
    s = t.mem(SOMA_S, 0x40)
    return {"f": t.frame(), "x": d[0x16] | d[0x17] << 8, "y": d[0x18] | d[0x19] << 8,
            "pose": "%02X" % d[1], "vx": s16(d[0x1A] | d[0x1B] << 8), "vy": s16(d[0x1C] | d[0x1D] << 8),
            "st": d[0x20], "anim": d[0x22], "dir": d[0x12] | d[0x13] << 8, "inv": d[5],
            "lock": "%02X" % t.read(B.POSE_LOCK, 8), "cam": t.read(BG1X, 16),
            "hp": t.read(EQ, 16) if samus else t.read(B.SOMA_HP, 16), "e": t.read(EQ, 16),
            "gr": s[2], "knock": s[3], "kk": s[0x3E], "svx": s32(int.from_bytes(s[0xC:0x10], "little")),
            "svy": s32(int.from_bytes(s[0x10:0x14], "little")), "move": s[0x23], "face": s[0x3F],
            "om": list(t.mem(B.OM, 6))}


def full(t):
    if samus:
        t.write(EQ + 2, 16, 999)
        t.write(EQ, 16, 999)
    else:
        t.write(B.SOMA_HP, 16, 9999)


def to_omega(t, out, walk=False):
    """soma-boss-omega's way in: the event 0x68, door 145 (entering sets 0x69), the husk woken; the Omega's sprite.
    walk: into room 4 by its door 4 and RIGHT through it (door 4 leads to 145), so that Fusion's own door transition
    runs (PlayRoomMusicTrack: MARS's sub-event handler starts the countdown there, music.s case 9Bh)."""
    if t.read(B.EVENT, 8) < 0x68:
        t.write(B.EVENT, 8, 0x68)
    if walk:
        r = B.warp(t, 0, 4)
        log(out, {"room4": r, "at": B.pos(t)})
        for i in range(600):
            if t.read(B.ROOM, 8) == 63 and t.read(B.F_SUB, 16) == B.SUB_PLAYING:
                break
            B.hold(t, "RIGHT", 1)
        t.run(10)
        r = [t.read(B.AREA, 8), t.read(B.ROOM, 8)]
    else:
        r = B.warp(t, 0, 145)
    log(out, {"room": r, "event": t.read(B.EVENT, 8), "at": B.pos(t)})
    if not samus:
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    for i in range(600):
        husk = B.find(t, B.OMEGA_HUSK)
        if husk is None or husk["pose"] != 1 or husk["x"] - B.pos(t)[0] <= 200:
            break
        B.hold(t, "RIGHT", 1)
    for i in range(600):
        om = B.find(t, B.OMEGA)
        if om and om["pose"] != 0x37:
            break
        B.hold(t, "LEFT", 1)
    om = B.find(t, B.OMEGA)
    log(out, {"omega": om, "at": B.pos(t), "f": t.frame()})
    return om


def swipe(t, out, frames="240"):
    om = to_omega(t, out)
    if om is None:
        return
    # Toward it, facing it, until its first swipe meets the hero (the lock 0x80).
    for i in range(1500):
        if t.read(B.POSE_LOCK, 8) & 0x80:
            break
        om = B.find(t, B.OMEGA)
        x = B.pos(t)[0]
        right = bool(t.read(B.F_DIR, 16) & 0x10)
        kk = "none"
        if om and ((om["x"] > x) != right or abs(om["x"] - x) > 170):
            kk = "RIGHT" if om["x"] > x else "LEFT"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    log(out, {"swiped_after": i, "omega": B.find(t, B.OMEGA)})
    if os.environ.get("POKE_X"):            # the throw from elsewhere (a measurement of her throw in the open)
        from emu_checks.soma_fixes_1119b import put
        nx = int(os.environ["POKE_X"])
        if samus:
            t.write(B.F_X, 16, nx)
        else:
            put(t, nx, B.pos(t)[1])
    rows = []
    for i in range(int(frames)):
        rows.append(hero_line(t))
        every = int(os.environ.get("EVERY", "8"))
        if i < int(os.environ.get("SHOTS_TO", "64")) and i % every == 0:
            t.shot(os.path.join(out, "swipe-%03d.png" % i))
        t.run(1)
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    for r in rows[:80]:
        print(json.dumps(r))


def oam(t):
    d = t.mem(0x07000000, 0x400)
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(d[8 * i + 2 * k:8 * i + 2 * k + 2], "little") for k in range(3))
        if (a0 & 0x300) == 0x200:
            continue
        out.append({"i": i, "y": a0 & 0xFF, "x": a1 & 0x1FF, "tile": a2 & 0x3FF, "row": a2 >> 12,
                    "shape": a0 >> 14, "size": a1 >> 14, "prio": (a2 >> 10) & 3})
    return out


def timer_state(t, out, tag):
    """The escape timer's picture and what it is made of: OBJ tiles 0x3C0-0x3FF (as hashes per tile, and whether each
    is the digits' own, compared with what Fusion's copy put there at the start), OBJ row 15, the OAM using them."""
    import hashlib
    tiles = t.mem(0x06010000 + 0x3C0 * 32, 0x40 * 32)
    row15 = t.mem(0x05000200 + 15 * 32, 32)
    o = oam(t)
    rec = {"tag": tag, "f": t.frame(), "status": t.read(ESC_STATUS, 8), "digits": list(t.mem(ESC_DIGITS, 7)),
           "event": t.read(B.EVENT, 8), "row15": row15.hex(),
           "tiles": [hashlib.sha1(tiles[32 * k:32 * k + 32]).hexdigest()[:6] for k in range(64)],
           "oam_3c0": [e for e in o if 0x3C0 <= e["tile"] < 0x400 or e["row"] == 15],
           "escape_oam": t.mem(ESC_OAM, 8 * 6 + 2).hex()}
    t.shot(os.path.join(out, "timer-%s.png" % tag))
    log(out, rec)
    return rec


def start_escape(t, out):
    """The orbit change as Fusion makes it: the event 0x66 (SA-X defeated), the operations room (Main Deck room 82),
    onto its pad and still until the pad takes the hero (mf OperationsRoomPadStartEscape: 0x67, message 11, whose end
    calls EscapeStart)."""
    from emu_checks.soma_fixes_1119b import door_to
    t.write(B.EVENT, 8, 0x66)
    d = door_to(0, 82)
    r = B.warp(t, 0, d)
    log(out, {"ops_room": r, "door": d, "at": B.pos(t), "spr": r4.spr_line(t)})
    pad = B.find(t, 0x69)               # mf PSPRITE_OPERATIONS_ROOM_PAD
    log(out, {"pad": pad})
    if pad:
        B.to_x(t, pad["x"], 600, hop=True)
    t.shot(os.path.join(out, "ops-0.png"))
    st = None
    for i in range(1200):
        t.keys("none")
        t.run(1)
        if t.read(ESC_STATUS, 8) == 1:
            st = i
            break
        if i % 30 == 0:
            log(out, {"wait": i, "event": t.read(B.EVENT, 8), "at": B.pos(t), "pose": "%02X" % t.read(B.F_POSE, 8),
                      "spr": r4.spr_line(t)})
        if i % 60 == 59:
            t.press("A", 3, 10)
    log(out, {"escape_started_after": st, "event": t.read(B.EVENT, 8), "status": t.read(ESC_STATUS, 8)})
    t.run(60)
    t.shot(os.path.join(out, "ops-1.png"))
    for i in range(900):                # the pad lets the hero go (her pose off the pad's 0x36 / 0x3A)
        if t.read(B.F_POSE, 8) not in (0x36, 0x3A):
            break
        t.keys("LEFT" if i % 40 < 20 else "none")
        t.run(1)
    t.keys("none")
    log(out, {"pad_let_go_after": i, "pose": "%02X" % t.read(B.F_POSE, 8)})
    return st


SUBEVENT = 0x03000060            # mf gSoundEventCounter (MARS CurrSubEvent)


def escape(t, out, shots="0,60,300"):
    if os.environ.get("BASE", "mars") == "vanilla":
        start_escape(t, out)
        timer_state(t, out, "ops")
    else:
        # MARS (open-escape.s, music.s case 9Bh): no countdown from the orbit change; the music's sub-event 0x9B in the
        # Omega's room (Main Deck 0x3F) starts it (EscapeStart, vanilla 0x08072B4C) with 3 minutes.
        log(out, {"subevent_was": t.read(SUBEVENT, 16)})
        t.write(B.EVENT, 8, 0x68)
        t.write(SUBEVENT, 16, 0x9B)
    om = to_omega(t, out, walk=os.environ.get("BASE", "mars") != "vanilla")
    timer_state(t, out, "omega-in")
    swing = os.environ.get("SWING") == "1"
    last = 0
    for at in [int(v) for v in shots.split(",")]:
        for i in range(at - last):
            full(t)
            if swing:
                om = B.find(t, B.OMEGA)
                x = B.pos(t)[0]
                right = bool(t.read(B.F_DIR, 16) & 0x10)
                kk = "none"
                if om and (om["x"] > x) != right:
                    kk = "RIGHT" if om["x"] > x else "LEFT"
                elif om and abs(om["x"] - x) > 170:
                    kk = "RIGHT" if om["x"] > x else "LEFT"
                elif i % 12 < 3:
                    kk = "B"
                t.keys(kk)
            t.run(1)
        t.keys("none")
        last = at
        timer_state(t, out, "omega-%d" % at)


EFX = 0x030066C8                # elemfx.c struct Efx: +0 / +0xC on, +0xA / +0x16 the graphics slot plus one
LV = 0x0300648A                 # combat.c struct Lv: +0 n, +4 slot


def bot_step(t, i, near=170):
    """omega_bot's one frame (his weapon, or her beam, at the Omega)."""
    om = B.find(t, B.OMEGA)
    x = B.pos(t)[0]
    right = bool(t.read(B.F_DIR, 16) & 0x10)
    kk = "none"
    if samus:
        # Her beam from where she is: facing it, shots straight and up by turns, and now and then a jump.
        if om and (om["x"] > x) != right:
            kk = "RIGHT" if om["x"] > x else "LEFT"
        elif i % 60 < 14:
            kk = "A" + ("+B" if i % 6 < 2 else "")
        elif i % 6 < 2:
            kk = "UP+B" if (i // 6) % 2 else "B"
        t.keys(kk)
        t.run(1)
        return om
    if om and ((om["x"] > x) != right or abs(om["x"] - x) > near):
        kk = "RIGHT" if om["x"] > x else "LEFT"
    elif i % 12 < 3:
        kk = "B"
    t.keys(kk)
    t.run(1)
    return om


def to_fight(t, out):
    """escape's set-up, then the Omega's story as soma-boss-omega walks it: the swipe, the hold, the SA-X, its X, a
    double jump that absorbs it (0x6B). Returns the Omega's sprite, or None."""
    escape_in(t, out)
    full_hp = (lambda: t.write(EQ, 16, 999)) if samus else (lambda: None)
    for i in range(1500):
        if t.read(B.POSE_LOCK, 8) & 0x80:
            break
        bot_step(t, i)
    t.keys("none")
    log(out, {"swiped": i, "hero": hero_line(t)})
    for i in range(2600):
        t.run(1)
        if i > 200 and not t.read(B.POSE_LOCK, 8) & 0x80:
            break
    log(out, {"freed": i, "event": t.read(B.EVENT, 8), "hero": hero_line(t)})
    x_rest = None
    for i in range(600):
        ix = B.find(t, B.ICE_X)
        if ix and ix["pose"] == B.POSE_RESTING:
            x_rest = ix
            break
        t.run(1)
    if x_rest is None:
        log(out, {"no_x": B.sprites(t)})
        return None
    B.walk_under(t, x_rest["x"])
    if samus:
        # Her jump does not reach the X's height without the playtest's jump items: the X is put on her (its y, x).
        t.write(B.SPRITES + x_rest["i"] * 0x38 + 2, 16, B.pos(t)[1] - 40)
        t.write(B.SPRITES + x_rest["i"] * 0x38 + 4, 16, B.pos(t)[0])
        ab = {"put_on_her": True}
        t.run(30)
    else:
        ab = B.absorb_jump(t, x_rest["x"], None)
    for i in range(600):
        if t.read(B.EVENT, 8) >= 0x6B:
            break
        t.run(1)
    full_hp()
    log(out, {"absorb": ab, "event": t.read(B.EVENT, 8), "hero": hero_line(t)})
    return B.find(t, B.OMEGA)


def fight(t, out, frames="1200", every="0"):
    """to_fight; then his weapon at the Omega for FRAMES, the timer's state each frame an element effect or the LEVEL UP
    sign is out (at most 12), and every EVERY frames."""
    om = to_fight(t, out)
    if om is None:
        return
    shots = 0
    for i in range(int(frames)):
        full(t)
        bot_step(t, i)
        fx = t.mem(EFX, 0x18)
        busy = fx[0] or fx[12] or t.read(LV, 8)
        if (busy and shots < 12 and i % 4 == 0) or (int(every) and i % int(every) == 0):
            shots += bool(busy)
            r = timer_state(t, out, "fight-%04d" % i)
            r["fx"] = [fx[0], fx[0xA], fx[12], fx[0x16]]
            log(out, {"fx": r["fx"], "lv": list(t.mem(LV, 5)), "omega": B.find(t, B.OMEGA)})
    t.keys("none")


def escape_in(t, out):
    if os.environ.get("BASE", "mars") == "vanilla":
        start_escape(t, out)
    else:
        t.write(B.EVENT, 8, 0x68)
        t.write(SUBEVENT, 16, 0x9B)
    return to_omega(t, out, walk=os.environ.get("BASE", "mars") != "vanilla")


GUNSHIP_END = 0xC4              # mf PSPRITE_GUNSHIP_END


def regs(t):
    io = t.mem(0x04000000, 0x56)
    w = lambda o: io[o] | io[o + 1] << 8
    return {"dispcnt": "%04X" % w(0), "bg": ["%04X" % w(8 + 2 * k) for k in range(4)],
            "bldcnt": "%04X" % w(0x50), "bldalpha": "%04X" % w(0x52), "bldy": "%04X" % w(0x54),
            "win": ["%04X" % w(o) for o in (0x48, 0x4A)]}


def ending(t, out, frames="2400", every="20"):
    """to_fight; the Omega's health set to two of his hits and fought to its death (0x6C); then the gunship: under its
    beam, a picture every EVERY frames (with the OBJ palette rows 8-15 and slots' tiles hashed) until Fusion's game mode
    leaves play, and then FRAMES more of the ending, a picture every EVERY."""
    import hashlib
    om = to_fight(t, out)
    if om is None:
        return
    for i in range(400):
        om = B.find(t, B.OMEGA)
        if om and not om["pr"] & 0x40:
            break
        t.run(1)
    hit = 30 if samus else max(1, B.his_hit(t))
    # Her: its health written to 0 (mf OmegaMetroidUpdateHealthThreshold then takes it as the killing hit: 0x6C);
    # him: two of his hits, so his kill (and the LEVEL UP sign it may bring) is the game's own.
    t.write(B.SPRITES + om["i"] * 0x38 + 0x14, 16, 0 if samus else 2 * hit)
    for i in range(6000):
        full(t)
        if t.read(B.EVENT, 8) >= 0x6C:
            break
        bot_step(t, i)
    t.keys("none")
    log(out, {"omega_dead": i, "event": t.read(B.EVENT, 8), "hero": hero_line(t)})
    n, mode0, shot, boarded = 0, t.read(MAIN_MODE, 16), 0, None
    for i in range(4000):
        full(t)
        g = B.find(t, GUNSHIP_END)
        kk = "none"
        if g and t.read(MAIN_MODE, 16) == mode0 and abs(g["x"] - B.pos(t)[0]) > 8 and g["pose"] >= 0x1A:
            kk = "RIGHT" if g["x"] > B.pos(t)[0] else "LEFT"
        t.keys(kk)
        t.run(1)
        if g and g["pose"] >= 0x37 and t.read(MAIN_MODE, 16) == mode0:
            # Aligned on the gunship's locking pose (0x37, GunshipEndLockingSamus): every 2nd frame, raw (build/ only).
            if boarded is None:
                boarded = i
            k = boarded
            if (i - k) % 2 == 0:
                with open(os.path.join(out, "ship-%04d.bin" % (i - k)), "wb") as f:
                    f.write(t.mem(0x05000000, 0x400) + t.mem(0x07000000, 0x400) + t.mem(0x06010000, 0x8000)
                            + t.mem(0x04000000, 0x60))
                t.shot(os.path.join(out, "s-%04d.png" % (i - k)))
        if i % int(every) == 0:
            pal = t.mem(0x05000200, 0x200)
            tiles = t.mem(0x06010000 + 0x200 * 32, 0x200 * 32)
            rec = {"i": i, "f": t.frame(), "mode": t.read(MAIN_MODE, 16), "cut": t.read(0x03000BDC, 8),
                   "ship": g and {k: g[k] for k in ("pose", "x", "y", "i")}, "hero": hero_line(t), "regs": regs(t),
                   "rows": [hashlib.sha1(pal[32 * r:32 * r + 32]).hexdigest()[:6] for r in range(16)],
                   "slots": [hashlib.sha1(tiles[0x800 * s:0x800 * s + 0x800]).hexdigest()[:6] for s in range(8)],
                   "fx": list(t.mem(EFX, 0x18)[0:1]) + list(t.mem(EFX, 0x18)[12:13]), "lv": t.read(LV, 8)}
            log(out, rec)
            t.shot(os.path.join(out, "end-%04d.png" % i))
        if t.read(MAIN_MODE, 16) != mode0:
            n += 1
            if n % 4 == 1:
                # Aligned on the ending's first frame: both palettes, the OAM and the OBJ tiles, raw (build/ only).
                with open(os.path.join(out, "raw-%04d.bin" % (n - 1)), "wb") as f:
                    f.write(t.mem(0x05000000, 0x400) + t.mem(0x07000000, 0x400) + t.mem(0x06010000, 0x8000)
                            + t.mem(0x04000000, 0x60))
                t.shot(os.path.join(out, "e-%04d.png" % (n - 1)))
            if n > int(frames):
                break
    t.keys("none")


SCEN = {"swipe": swipe, "escape": escape, "fight": fight, "ending": ending}


def main():
    tag, scen, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-bosses"))      # not build/test, where a suite may run
    out = os.path.join(C.out_root(), "final-" + tag)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    defines = [d for d in os.environ.get("DEFINES", "").split(",") if d]
    os.environ.setdefault("IMAGE", "final" + ("-" + os.environ["BASE"] if os.environ.get("BASE") else "")
                          + ("-" + "-".join(defines) if defines else ""))
    if os.environ.get("BASE") == "vanilla":
        # drive.build always adds the Samus playtest pickups, which are MARS's: the vanilla base without them, as
        # soma_boss.run builds soma-boss-omega-vanilla
        sm = json.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
        opts = dict(C.base_opts("vanilla"))
        opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                         samus_mode=True))
        if defines:
            opts["defines"] = {d: 1 for d in defines}
        name = os.environ["IMAGE"]
        keep = os.path.join(C.out_root(), "images", name, "combined.gba")
        img = keep if os.path.exists(keep) else C.build_variant(
            name, units="all", front_end=True, hero_screen=True, hero_units=True, links=sm["links"], **opts)[0]
    else:
        img, _ = drive.build(tag, defines or None)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=int(os.environ.get("TIMEOUT", "150")))
    P = []
    p = AP.Play(t, P)
    try:
        log(out, {"station": r4.to_station(t, p, P), "at": B.pos(t)})
        SCEN[scen](t, out, *args)
    finally:
        t.close()


if __name__ == "__main__":
    main()
