"""The Charge Core-X and Zazabi with Soma in the Soma mode (docs/design/m8-soma-bosses.md 5; src/soma/boss.c boss_k and
boss_attack, called from soma.c swing_hit and combat.c spear_hits).

Both checks build the Soma mode's image (make samus-mode: bare MARS base, both hero units, the mode's starts, links and
pickups) and run one tracer session from a blank chip: New as SOMA, the castle's start, Mina's question, Yes, the
release in the docking bay (0/0). The boss's room is then loaded by a poke through one of its doors (gCurrentArea,
gLastDoorUsed, gSubGameMode1 = loading a room, as a door does): the route there is not his yet.

soma-boss-charge   Sector 1 room 40, through its door 82 (the right side).
  ball      He walks LEFT to the Chozo statue (x 500) and swings at it: its fake ball (1 HP) breaks and the statue
            becomes the Charge Beam Core-X (sprite 0x56) within 300 frames.
  eye       Its eye (secondary 0x29, 33 HP, weak to missiles only) is fought (3,000 frames at most) with his red soul (the Winged Skeleton's
            spear): kept between 100 and 260 sub-pixels in front of him, back-dashing away when nearer, his MP refilled
            when it runs out and his HP set to 9999 (the bot misses about half its throws, and a level-1 Soma's
            survival there is the lead's balance, m8-soma-mode.md 49). The eye
            dies with him alive; every spear that landed took what Samus's normal missile takes, numbers.h
            SOMA_RED_MISSILE (10), from the boss's sprite as from any other (lane E's E10, m8-soma-engine-r3.md 4: a new
            Soma's spear is one missile; before it, Aria's 19 / BOSS_DMG_OUT_K 2) (his souls' Fusion damage counted by
            combat.c, and boss.c's count of boss hits, agree). The bot reaches the eye about three times before it
            settles where the spear cannot reach it, so the eye's health is first set to what three spears take (30;
            28 for E7's 19 / K 2, 33 for lane B's K 4 and the soul's multiplier as its worth); three landed.
  absorb    The Core-X goes to its target and waits (pose 0x5E). From the platform under it he jumps: it is absorbed
            (pose 0x5F), Samus's Charge Beam bit is set (gEquipment +0xA bit 0, what the spot gives today), and after
            MARS's message (A pressed) RIGHT moves him again.
  Mutation: SOMA_BOSS_MUTATE=red (SOMA_MUT_RED_OLD: the red souls' rule before E10, Aria's 19 / K 2) fails eye: the
            spears take 9 and 10 by turns (28 in three) and the eye outlives the fight's frames. SOMA_BOSS_MUTATE=k
            (SOMA_MUT_BOSS_K: bosses on the common scale, K 10) still fails eye, but only by boss.c's count of boss
            hits (0): since E10 a red soul takes the missile's figure from bosses and others alike (under k the three
            spears still took 30 in the same 1,178 frames), and K matters only to his swings and blue souls against
            bosses.

soma-boss-zazabi   Sector 2 room 18, through its door 40 (the left side). Malphas's double jump is given by a poke of
his ability flags (the placement gives it at the Quarantine Bay; lane P), and his HP is set to 9999 (the fight measures
his damage, not his survival: m8-soma-bosses.md 5.2).
  wall      From the door, RIGHT and a double jump: over the corridor's 4-block wall (64 px; one jump of his reaches
            52) and down into the arena (y 1343).
  fight     Zazabi (sprite 0x4B, 100 HP) forms. While it falls with its mouth to be hit (pose 0x1B or 0x1C, work3 0,
            mf ZazabiEnableProjectilesToPassThrough's window) he gets under it and swings as the open mouth comes
            down; otherwise he keeps 3 blocks away. Zazabi dies within 9,000 frames, every one of its health steps was
            10 (ZAZABI_DAMAGE_RECEIVED), and boss.c counted ten hits.
  core      Its Core-X (sprite 0x44, the High Jump core) comes in its shell (secondary 0x5E, 40 HP, weak to missiles):
            his spears break it (each that lands takes Samus's missile's 10, m8-soma-engine-r3.md 4), MP
            refilled when it runs out.
  absorb    The core waits at its target; from under it one jump of his absorbs it (pose 0x5F), Samus's High Jump bit
            is set (gEquipment +0xC bit 0), and after MARS's message RIGHT moves him again.
  Mutation: SOMA_BOSS_MUTATE=zazabi (SOMA_MUT_ZAZABI: his attacks pass through Zazabi as before the repair) fails
            fight.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import samus_mode as SM

import sram_trace as T  # noqa: E402

F_X, F_Y, F_POSE, F_DIR = 0x0300125A, 0x0300125C, 0x03001245, 0x03001256
AREA, ROOM, DOOR = 0x0300002C, 0x0300002D, 0x0300002E
F_MODE, F_SUB = 0x03000BDE, 0x03000BE0
DOOR_POS, DOOR_OFFSET = 0x03004E0C, 0x03004E38          # mf gDoorPositionStart, gSamusDoorPositionOffset
SPRITES = 0x03000140                                     # mf gSpriteData[24], 0x38 each
EQUIP = 0x03001310                                       # mf gEquipment: +0xA beamStatus, +0xC suitMisc
SOMA_ON, SOMA_ABIL, SOMA_HP, SOMA_MP = 0x03006000, 0x03006022, 0x03006030, 0x03006032
SOUL_DEALT = 0x0300620E                                  # combat.c struct Cmb +0xE
BOSS = 0x03006480                                        # boss.c struct Boss: +4 zHits, +6 zMissed, +8 bossHits
SUB_LOADING_ROOM, SUB_PLAYING = 3, 2
POSE_ABSORBED, POSE_RESTING = 0x5F, 0x5E
CHARGE_CORE, CHARGE_EYE = 0x56, 0x29
ZAZABI, ZAZABI_PART, HJ_CORE, HJ_SHELL = 0x4B, 0x5A, 0x44, 0x5E


def sprites(t):
    d = t.mem(SPRITES, 24 * 0x38)
    out = []
    for i in range(24):
        s = d[i * 0x38:(i + 1) * 0x38]
        if not s[0] & 1:
            continue
        out.append({"i": i, "id": s[0x1D], "sec": bool(s[0x34] & 0x80), "pose": s[0x24], "w3": s[0x30],
                    "slot0": s[0x1E], "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "hp": s[0x14] | s[0x15] << 8})
    return out


def find(t, sid, sec=False, **kw):
    for s in sprites(t):
        if s["id"] == sid and s["sec"] == sec and all(s[k] == v for k, v in kw.items()):
            return s
    return None


def to_station(t, p, P, want):
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 1, P, "New as SOMA")
    for _ in range(400):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
            break
    t.run(30)
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    SM.talk(p, SM.MINA_X)
    SM.go_yes(p, P, "yes")
    rel = SM.release(t)
    want(rel["room"] == [0, 0] and t.read(SOMA_ON, 8), "not at the station as Soma: %r", rel)


def numbers_k(name):
    import re
    h = open(os.path.join(C.projconfig.ROOT, "src", "soma", "numbers.h")).read()
    return int(re.search(r"#define %s (\d+)" % name, h).group(1))


def warp(t, area, door):
    """Load area's room through its door, as Fusion's door code does; the room reached."""
    t.write(AREA, 8, area)
    t.write(DOOR, 8, door)
    t.write(DOOR_POS, 16, 0)
    t.write(DOOR_OFFSET, 16, 0)
    t.write(F_SUB, 16, SUB_LOADING_ROOM)
    for _ in range(400):
        t.run(1)
        if t.read(F_SUB, 16) == SUB_PLAYING and t.read(AREA, 8) == area:
            break
    t.run(10)
    return [t.read(AREA, 8), t.read(ROOM, 8)]


def to_x(t, x, maxf=400):
    for _ in range(maxf):
        cur = t.read(F_X, 16)
        if abs(cur - x) <= 8:
            break
        t.keys("RIGHT" if cur < x else "LEFT")
        t.run(1)
    t.keys("none")


def hold(t, keys, n):
    t.keys(keys)
    t.run(n)
    t.keys("none")


def kite(t, target, frames, lo=100, hi=260, refill=False):
    """Fight the sprite target() returns with his red soul: face it, back-dash (L) when nearer than lo, throw (UP+B)
    when between lo and hi. Ends when target() returns None; the frames it took, or None."""
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i
        if refill and t.read(SOMA_MP, 16) < 12:
            t.write(SOMA_MP, 16, 80)
        kk = "none"
        if i % 2 == 0:
            dx = tg["x"] - t.read(F_X, 16)
            face_r = bool(t.read(F_DIR, 16) & 0x10)
            if face_r != (dx > 0):
                kk = "RIGHT" if dx > 0 else "LEFT"
            elif abs(dx) < lo:
                kk = "L"
            elif abs(dx) <= hi and (i // 2) % 6 == 0:
                kk = "UP+B"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    return None


def absorb(t, want, tag, r):
    """Jump at the waiting core (already under it): absorbed, then A until RIGHT moves him."""
    hold(t, "A", 24)
    seen = None
    for i in range(60):
        c = [s for s in sprites(t) if s["pose"] == POSE_ABSORBED and not s["sec"]]
        if c:
            seen = i
            break
        t.run(1)
    r[tag + "_absorbed_after"] = seen
    want(seen is not None, "%s: the jump did not absorb the core: %r", tag, sprites(t))
    t.run(120)
    for i in range(60):
        hold(t, "A", 3)
        t.run(9)
        x0 = t.read(F_X, 16)
        hold(t, "RIGHT", 6)
        if t.read(F_MODE, 16) == 1 and abs(t.read(F_X, 16) - x0) >= 4:
            r[tag + "_free_after"] = i + 1
            break
    want(r.get(tag + "_free_after") is not None, "%s: MARS's message did not free him", tag)


def charge(t, want, r, out):
    r["room"] = warp(t, 1, 82)
    want(r["room"] == [1, 40], "the warp did not reach Sector 1 room 40: %r", r["room"])
    hold(t, "LEFT", 4)
    to_x(t, 500)
    formed = None
    for i in range(300):
        hold(t, "B" if i % 12 < 3 else "none", 1)
        if find(t, CHARGE_CORE):
            formed = i
            break
    r["formed_after"] = formed
    want(formed is not None, "ball: the statue did not become the Charge Beam Core-X: %r", sprites(t))
    t.run(150)
    t.write(SOMA_HP, 16, 9999)      # m8 49: the fight measures his damage on the boss scale, not his survival
    # m8-soma-engine-r3 4 (lane E's E10): a new Soma's spear (STR 10, INT 11) takes what Samus's normal missile takes,
    # numbers.h SOMA_RED_MISSILE, from a boss's sprite as from any other. The bot reaches the eye about three times
    # before it settles in a corner where the spear does not reach it (measured), so the eye's health is set to what
    # three landed spears take (30)
    worth, k = numbers_k("SOMA_RED_MISSILE"), 1
    eye = find(t, CHARGE_EYE, True)
    if eye:
        t.write(SPRITES + eye["i"] * 0x38 + 0x14, 16, min(33, worth * 3 // k))
    d0, b0, hp0 = t.read(SOUL_DEALT, 16), t.read(BOSS + 8, 16), t.read(SOMA_HP, 16)
    took = kite(t, lambda: find(t, CHARGE_EYE, True) if (find(t, CHARGE_EYE, True) or {}).get("hp") else None, 3000,
                refill=True)        # m8 49: four spears must land now; the bot misses about half its throws
    e = r["eye"] = {"frames": took, "dealt": t.read(SOUL_DEALT, 16) - d0, "boss_hits": t.read(BOSS + 8, 16) - b0,
                    "hp": [hp0, t.read(SOMA_HP, 16)], "core": find(t, CHARGE_CORE)}
    t.shot(os.path.join(out, "charge-1-eye.png"))
    want(took is not None and e["hp"][1] > 0, "eye: the eye outlived the fight or killed him: %r", e)
    e["spear_worth"], e["k"] = worth, k
    e["rule"] = worth * e["boss_hits"] // k            # (a remainder left in the slot before may add one)
    want(e["boss_hits"] == 3 and e["dealt"] in (e["rule"], e["rule"] + 1),
         "eye: the spears did not take Samus's missile's %d (/ %d) each: %r", worth, k, e)
    rest = None
    for i in range(600):
        t.run(1)
        c = find(t, CHARGE_CORE)
        if c and c["pose"] == POSE_RESTING:
            rest = c
            break
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    to_x(t, rest["x"])
    t.run(4)
    beam0 = t.read(EQUIP + 0xA, 8)
    absorb(t, want, "charge", r)
    r["beam_status"] = [beam0, t.read(EQUIP + 0xA, 8)]
    t.shot(os.path.join(out, "charge-2-absorbed.png"))
    want(r["beam_status"][1] & 1 and not beam0 & 1, "absorb: the Charge Beam bit was not set: %r", r["beam_status"])


def zazabi(t, want, r, out):
    r["room"] = warp(t, 2, 40)
    want(r["room"] == [2, 18], "the warp did not reach Sector 2 room 18: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (SomaState +0x22 bit 2)
    hold(t, "RIGHT", 10)
    to_x(t, 330)
    hold(t, "RIGHT+A", 20)
    hold(t, "RIGHT", 1)
    hold(t, "RIGHT+A", 24)
    hold(t, "RIGHT", 80)
    r["landed"] = [t.read(F_X, 16), t.read(F_Y, 16)]
    want(r["landed"][1] == 1343 and r["landed"][0] > 600, "wall: he did not get over into the arena: %r", r["landed"])
    t.write(SOMA_HP, 16, 9999)
    formed = None
    for i in range(400):
        t.run(1)
        if find(t, ZAZABI):
            formed = i
            break
    want(formed is not None, "fight: Zazabi did not form: %r", sprites(t))
    steps, last, h0 = [], None, t.read(BOSS + 4, 16)
    died = None
    for i in range(9000):
        z = find(t, ZAZABI)
        if z is None or z["hp"] == 0:
            died = i
            break
        if last is None or z["hp"] > last:     # (it forms with 1 before its 100)
            last = z["hp"]
        elif z["hp"] < last:
            steps.append(last - z["hp"])
            last = z["hp"]
        x = t.read(F_X, 16)
        y = t.read(F_Y, 16)
        kk = "none"
        if z["pose"] in (0x1B, 0x1C) and z["w3"] == 0:
            if abs(z["x"] - x) > 24:
                kk = "RIGHT" if z["x"] > x else "LEFT"
            m = find(t, ZAZABI_PART, True, slot0=0)
            if m and m["y"] >= y - 240 and i % 4 == 0:
                kk = "B" if kk == "none" else kk + "+B"
        elif abs(z["x"] - x) < 192:
            kk = "LEFT" if z["x"] > x else "RIGHT"
            if x < 600 or x > 1700:
                kk = "RIGHT" if x < 600 else "LEFT"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    if last and died is not None:
        steps.append(last)
    f = r["fight"] = {"frames": died, "steps": steps, "his_hits": t.read(BOSS + 4, 16) - h0,
                      "outside_window": t.read(BOSS + 6, 16), "hp_lost": 9999 - t.read(SOMA_HP, 16)}
    t.shot(os.path.join(out, "zazabi-1-fight.png"))
    want(died is not None and f["his_hits"] == 10 and all(s == 10 for s in steps),
         "fight: Zazabi did not die by ten hits of 10 from him: %r", f)
    if died is None:
        return
    shell = None
    for i in range(600):
        t.run(1)
        shell = find(t, HJ_SHELL, True)
        if shell:
            break
    want(shell is not None, "core: the High Jump Core-X's shell did not come: %r", sprites(t))
    d0 = t.read(SOUL_DEALT, 16)
    took = kite(t, lambda: (find(t, HJ_SHELL, True) if (find(t, HJ_SHELL, True) or {}).get("hp") else None), 3000,
                refill=True)
    c = r["core"] = {"frames": took, "dealt": t.read(SOUL_DEALT, 16) - d0}
    want(took is not None and c["dealt"] >= 40, "core: his spears did not break the shell: %r", c)
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, HJ_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    to_x(t, rest["x"])
    t.run(4)
    misc0 = t.read(EQUIP + 0xC, 8)
    absorb(t, want, "zazabi", r)
    r["suit_misc"] = [misc0, t.read(EQUIP + 0xC, 8)]
    t.shot(os.path.join(out, "zazabi-2-absorbed.png"))
    want(r["suit_misc"][1] & 1 and not misc0 & 1, "absorb: the High Jump bit was not set: %r", r["suit_misc"])


def run(check, which, mut_define):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BOSS_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {mut_define[mut]: 1} if mut in mut_define else None
    img, _ = C.build_variant("soma-boss" + ("-mut-" + mut if defines else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defines, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    try:
        to_station(t, p, P, want)
        which(t, want, res, out)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


MUT = {"k": "SOMA_MUT_BOSS_K", "zazabi": "SOMA_MUT_ZAZABI", "red": "SOMA_MUT_RED_OLD"}


def soma_boss_charge(check="soma-boss-charge"):
    return run(check, charge, MUT)


def soma_boss_zazabi(check="soma-boss-zazabi"):
    return run(check, zazabi, MUT)


CHECKS = {"soma-boss-charge": soma_boss_charge, "soma-boss-zazabi": soma_boss_zazabi}
