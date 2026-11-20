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
            down; otherwise he keeps 3 blocks away. Since m8 59 Zazabi grabs him as it grabs Samus: while held he is
            given Buer and presses R (only Buer frees him), and Buer is taken away when he is spat out. Zazabi dies
            within 9,000 frames, every one of its health steps was 10 (ZAZABI_DAMAGE_RECEIVED), and boss.c counted ten
            hits.
  core      Its Core-X (sprite 0x44, the High Jump core) comes in its shell (secondary 0x5E, 40 HP, weak to missiles):
            his spears break it (each that lands takes Samus's missile's 10, m8-soma-engine-r3.md 4), MP
            refilled when it runs out.
  absorb    The core waits at its target; from under it one jump of his absorbs it (pose 0x5F), Samus's High Jump bit
            is set (gEquipment +0xC bit 0), and after MARS's message RIGHT moves him again.
  Mutation: SOMA_BOSS_MUTATE=zazabi (SOMA_MUT_ZAZABI: his attacks pass through Zazabi as before the repair) fails
            fight.
Round 3 (m8-soma-bosses.md 8): the bosses after Zazabi, in the playtest image (Soma's pickups too, so that the
absorbed Core-X gives the spot's thing; the seed's thing is read from lane P's tables and must be exactly what his
record gains). HP 9999 once each fight starts; Malphas's double jump poked (the Quarantine Bay's). The bot (spear_bot)
throws his red soul when a spear thrown now would meet the target on its course.

soma-boss-serris   Sector 4 room 42 through door 26. On the third platform Serris comes; the bot from the platform;
            Serris dies; every health step but the last 4 or more (the boss scale: Fusion's stun timer 17) and each
            followed by its immune bit (its speed-boosting phase, as after Samus's missile); it hurt him; the Speed
            Booster Core-X's shell (50) broken by spears; a jump from the platform's end absorbs the core: Black
            Panther in his record, the box, MARS bit 6; he moves after.
            Mutation SOMA_BOSS_MUTATE=r3 (SOMA_MUT_BOSS_R3: Serris off boss.c's list): steps of 1-2, no reaction
            (lane B's measurement, before lane E's E10). Since E10 (merged in round 3's integration) a red soul takes
            Samus's missile's 10 from any sprite, so the mutation's steps are 10 and Serris reacts; it fails by
            boss.c's count of boss hits (0), which the fight now also wants to cover every step.
soma-boss-megax    Sector 6 room 13 through door 25, the Broadsword (heavy: a charged beam to Fusion) equipped in the
            castle before the trip. Over the platforms the Varia Core-X comes; facing Mega-X he keeps swinging; Mega-X
            dies, steps 4 or more, each followed by its immune bit; the shell (180) broken by spears; onto the middle
            block by the double jump, a jump under the core absorbs it: Galamoth, MARS bit 9; he moves after.
            Mutation SOMA_BOSS_MUTATE=k: 3 a swing, no reaction, Mega-X outlives 9,000 frames.
soma-boss-wide     Sector 3 room 25 through door 50. Down to the scientist; his swings make it the Wide Core-X; the
            eye (150) killed by spears, steps 4 or more; the core absorbed by a double jump from the floor: Hrunting
            and (since 2026-11-19, m8-soma-mode.md 62) Mandragora, MARS bit 0xC; he moves after. Mutation
            SOMA_BOSS_MUTATE=k: steps of 1-2 (lane B, before E10); since E10
            the spears take 10 on either scale and the mutation fails by boss.c's count of boss hits (0).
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
GUARD, SOMA_MP = 0x030061C4, 0x03006032                  # combat.c struct Guard (+0 on, +1 blue soul); his MP
ZAZ = 0x03006790                                         # soma.c struct Zaz +0: Zazabi holds him (m8 59)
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
                    "slot0": s[0x1E], "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "hp": s[0x14] | s[0x15] << 8,
                    "st": s[0] | s[1] << 8, "pr": s[0x34], "isft": s[0x2C] & 0x7F})
    return out


def find(t, sid, sec=False, **kw):
    for s in sprites(t):
        if s["id"] == sid and s["sec"] == sec and all(s[k] == v for k, v in kw.items()):
            return s
    return None


def to_station(t, p, P, want, weapon=None):
    """weapon (round 3): an index of Aria's weapon table, owned and equipped in his player block in the castle before
    Mina's question (cvaos ewram unk_1325C: +0x0C the equipped weapon, +0x58 + n its count), so that his record, and
    the unit's figures at the arrival (m8-soma-mode.md 47), have it."""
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
    if weapon is not None:
        t.write(ARIA_PLAYER + 0x58 + weapon, 8, 1)
        t.write(ARIA_PLAYER + 0x0C, 8, weapon)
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
    grabs, held = 0, False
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
        if t.read(ZAZ, 8):
            # m8 59 (the lead, 2026-11-19): Zazabi grabs him as it grabs Samus, and only Buer frees him: Buer given and
            # R pressed while held; taken away again once he is spat out (below), so the fight is his swings' alone
            grabs += 1 if not held else 0
            held = True
            t.write(REC + 0x10 + 0xF8 + 2, 8, t.read(REC + 0x10 + 0xF8 + 2, 8) | 1)
            t.write(REC + 0x10 + 0x0E, 8, 4)
            t.write(GUARD + 1, 8, 4)
            t.write(SOMA_MP, 16, 200)
            t.keys("R" if i % 8 == 0 else "none")
            t.run(1)
            continue
        if held:
            held = False
            t.write(REC + 0x10 + 0x0E, 8, 0)
            t.write(GUARD + 1, 8, 0)
            t.write(GUARD, 8, 0)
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
    f = r["fight"] = {"frames": died, "steps": steps, "his_hits": t.read(BOSS + 4, 16) - h0, "grabs": grabs,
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


# ---------------------------------------------------------------- round 3 (m8-soma-bosses.md 8): the bosses after Zazabi

PK_SEED = "seeds/soma-pickups.json"
MAJORS = 0x030006AC + 8                 # MARS MiscProgress.MajorLocations
REC = 0x0203E800                        # hero.c's record buffer (Aria's player block from +0x10)
SOMA_DEF = 0x030064D6                   # combat.c struct Bal +2: his DEF (m8-soma-mode.md 47)
SERRIS, SB_CORE, SB_SHELL = 0xA6, 0x45, 0x5F
SERRIS_DYING = (0x47, 0x48, 0x49, 0x4A) # mf SERRIS_POSE_DYING_INIT .. TURNING_INTO_X: its death
SERRIS_PLATFORM = (2140, 2276)          # room 4/42's third platform (blocks 33-35, row 11; feet at y 703), less 7 px a
                                        # side: Serris comes when he stands there (mf SerrisGetCurrentSamusPlatform)
MAJOR_SERRIS = 6                        # MARS MajorLocation_Serris


def pos(t):
    return t.read(F_X, 16), t.read(F_Y, 16)


def spear_path(x, y, right, n=40):
    """Where his spear will be (combat.c sc_soul_throw, sc_souls_step), in Fusion sub-pixels: from the whole pixel he
    stands on, 12 px in front and 27 px up; it stands still on the throw's frame, then moves 4 px a frame forward with a
    fall speed of -1 px a frame growing by 1/8 px each frame. (frames after the press, x, y)."""
    sx, sy, vy = (x // 4) * 4 + (48 if right else -48), (y // 4) * 4 - 108, -4.0
    out = []
    for f in range(1, n + 1):
        vy += 0.5
        sy += vy
        sx += 16 if right else -16
        out.append((f + 1, sx, sy))
    return out


def aim(t, tg, prev, right):
    """Would a spear thrown now, facing right (or not), meet the sprite tg, its last frame's move kept up? Its box
    (14 x 4 px half-sizes) against the sprite's hitbox, taken as a boss's +-10 px."""
    x, y = t.read(F_X, 16), t.read(F_Y, 16)
    vx, vy = (tg["x"] - prev["x"], tg["y"] - prev["y"]) if prev and prev["i"] == tg["i"] else (0, 0)
    if abs(vx) > 64 or abs(vy) > 64:            # a jump (Serris back at its spawn point): no prediction
        vx = vy = 0
    for f, sx, sy in spear_path(x, y, right):
        if abs(sx - (tg["x"] + vx * f)) < 90 and abs(sy - (tg["y"] + vy * f)) < 50:
            return f
    return None


def spear_bot(t, target, frames, keep=None, refill=True, room=None, near=120):
    """A player's way with a fast boss: throw the red soul (UP+B, a fresh press) whenever a spear thrown now would meet
    target() (a sprite dict, or None once the fight is over), turning to it first; with keep=(lo, hi) he walks back
    between those x when he strays (a platform). With room=(lo, hi), the floor's ends, a target that sits on him (a
    Core-X follows him at his height; nearer than `near` sub-pixels across) is left by a back-dash away from it, or,
    with a wall at his back, by walking under it to the other side. His MP refilled when it runs out (refill).
    Returns (frames taken or None, throws)."""
    prev, held, throws, cross = None, False, 0, 0
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i, throws
        if refill and t.read(SOMA_MP, 16) < 12:
            t.write(SOMA_MP, 16, 80)
        x = t.read(F_X, 16)
        right = bool(t.read(F_DIR, 16) & 0x10)
        kk = "none"
        dx = tg["x"] - x
        if cross:
            cross -= 1
            kk = "RIGHT" if cross_r else "LEFT"
        elif keep and not keep[0] <= x <= keep[1]:
            kk = "RIGHT" if x < keep[0] else "LEFT"
        elif room and abs(dx) < near and tg["x"] > -1000 and i % 2 == 0:
            if (dx > 0) != right:
                kk = "RIGHT" if dx > 0 else "LEFT"
            elif room[0] + 160 < x < room[1] - 160:
                kk = "L"                                    # the back-dash, away from what he faces
            else:
                cross, cross_r = 60, dx > 0                 # a wall behind him: under it to the other side
        elif not held:
            want_r = tg["x"] > x
            if aim(t, tg, prev, want_r) is not None:
                kk = "UP+B" if want_r == right else ("RIGHT" if want_r else "LEFT")
        held = kk == "UP+B"
        throws += held
        t.keys(kk)
        t.run(1)
        prev = tg
    t.keys("none")
    return None, throws


def watch_health(t, sid, rec, sec=False):
    """A target() wrapper's bookkeeping: each fall of the sprite's health (the steps) and whether, within 40 frames,
    it turned immune to projectiles (properties bit 6, a boss's reaction to a missile)."""
    s = find(t, sid, sec)
    if s is None:
        return None
    f = t.frame()
    if rec.get("last") is not None and s["hp"] < rec["last"]:
        rec["steps"].append({"took": rec["last"] - s["hp"], "f": f, "isft": s["isft"], "immune_after": None})
    for st in rec["steps"]:
        if st["immune_after"] is None and s["pr"] & 0x40 and f - st["f"] <= 40:
            st["immune_after"] = f - st["f"]
    rec["last"] = s["hp"]
    return s


def soma_hits(t, rec):
    """His HP's falls (the damage he took), for the record: each fall with his DEF."""
    hp = t.read(SOMA_HP, 16)
    if rec.get("hp") is not None and hp < rec["hp"]:
        rec.setdefault("falls", []).append(rec["hp"] - hp)
    rec["hp"] = hp


def spot_thing(spot):
    """The seed's things at a major spot (lane P's tables): [(kind, index)], the box's first page, the bytes they add.
    Since round 4 (m8-soma-pickups.md 23) the page is lane P's model: one thing's name and its description's first
    line; several (the Wide Core-X's Hrunting and Mandragora since 2026-11-19, m8-soma-mode.md 62) their names."""
    from . import soma_pickups_major as PM
    import soma_pickups as SP  # noqa: E402
    seed = SP.load(PK_SEED)
    aria = SP.aria_rom()
    gets, nm = SP.resolve_gets(seed, aria), SP.names(aria)
    k = [i for i, s in enumerate(seed["spots"]) if s.get("spot") == spot]
    things = gets[k[0]]
    adds = {}
    for t in things:
        for o, v in PM.expected_bytes(*t).items():
            adds[o] = adds.get(o, 0) + v
    lines = PM.box_model(things)[0]                    # lane P, round 4: the box's first page (its model,
    return things, lines, adds                          # tools/soma_pickups.py box_pages; m8-soma-pickups.md 23)


def given(t, want, r, tag, spot, bit, exp):
    """After the absorption: MARS's bit, the box, and his record changed by exactly the spot's thing (lane P's rule,
    m8-soma-pickups.md 10)."""
    from . import soma_pickups_major as PM
    rec0 = r.pop("_rec0")
    t.run(2)
    rec1 = bytes(t.mem(REC, 0x200))
    pk, text = PM.pk_state(t, r, "box")                  # lane P, round 4: the first page, read while it showed
    text = text or []
    skip = set(range(0x10 + 0x1E, 0x10 + 0x22))            # current HP and MP (the Core-X refills them)
    diff = {i: (rec1[i] - rec0[i]) & 0xFF for i in range(0x10, 0x200) if rec0[i] != rec1[i] and i not in skip}
    r[tag + "_given"] = {"major_bit": bool(t.read(MAJORS, 32) >> bit & 1), "text": text[:2],
                         "record_changed": {"+0x%X" % (i - 0x10): "%02x->%02x" % (rec0[i], rec1[i]) for i in diff}}
    want(r[tag + "_given"]["major_bit"], "%s: MARS's MajorLocations bit %d was not set", tag, bit)
    want(diff == exp[2], "%s: his record changed %r, wanted the spot's %r (%r)", tag, r[tag + "_given"]["record_changed"],
         {"+0x%X" % (i - 0x10): v for i, v in exp[2].items()}, exp[0])
    want(text[:2] == exp[1], "%s: the box said %r, wanted %r", tag, text[:2], exp[1])


def serris(t, want, r, out):
    exp = spot_thing("Serris")
    r["spot"] = exp[1]
    r["room"] = warp(t, 4, 26)
    want(r["room"] == [4, 42], "the warp did not reach Sector 4 room 42: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    hold(t, "LEFT", 10)
    to_x(t, 2208)
    started = None
    for i in range(300):
        t.run(1)
        z = find(t, SERRIS)
        if z and z["pose"] not in (0x55, 0x56):
            started = i
            break
    r["started_after"] = started
    want(started is not None, "start: Serris did not come with him on the third platform: %r", find(t, SERRIS))
    me = {"hp": None}
    t.write(SOMA_HP, 16, 9999)          # m8 49: the fight measures what each does to the other, not his survival
    hh = {"steps": [], "last": None}
    b0, d0 = t.read(BOSS + 8, 16), t.read(SOUL_DEALT, 16)

    def head():
        soma_hits(t, me)
        s = watch_health(t, SERRIS, hh)
        if s is None or s["hp"] == 0 or s["pose"] in SERRIS_DYING:
            return None
        if s["st"] & 0x8000 or s["pr"] & 0x40:        # under the floor, or immune (its speed-boosting phase)
            return dict(s, x=-9999)
        return s

    took, throws = spear_bot(t, head, 9000, keep=SERRIS_PLATFORM)
    f = r["fight"] = {"frames": took, "throws": throws, "steps": hh["steps"],
                      "boss_hits": t.read(BOSS + 8, 16) - b0, "dealt": t.read(SOUL_DEALT, 16) - d0,
                      "his_falls": me.get("falls", []), "his_def": t.read(SOMA_DEF, 16), "at": list(pos(t))}
    t.shot(os.path.join(out, "serris-1-fight.png"))
    want(took is not None, "fight: Serris outlived 9,000 frames of his spears: %r", f)
    want(f["steps"] and all(st["took"] >= 4 for st in f["steps"][:-1]),
         "fight: a spear took less than 4 (the boss scale; Fusion's stun timer 17 wants more than 3): %r", f["steps"])
    want(f["steps"] and all(st["immune_after"] is not None for st in f["steps"][:-1]),
         "fight: Serris did not react to a hit (immune, its speed-boosting phase) as to a missile: %r", f["steps"])
    # the integration of round 3: since lane E's E10 a red soul takes the missile's figure (10) from any sprite, so the
    # steps above hold with Serris on boss.c's list or off it; boss.c's own count says the list took it
    want(f["steps"] and f["boss_hits"] >= len(f["steps"]),
         "fight: boss.c did not count his hits on Serris as a boss's (its list): %r", f)
    want(f["his_falls"], "fight: Serris never hurt him")
    if took is None:
        return
    shell = None
    for i in range(400):
        t.run(1)
        shell = find(t, SB_SHELL, True)
        if shell:
            break
    want(shell is not None, "core: the Speed Booster Core-X's shell did not come: %r", sprites(t))
    d1 = t.read(SOUL_DEALT, 16)
    took, throws = spear_bot(t, lambda: (find(t, SB_SHELL, True) if (find(t, SB_SHELL, True) or {}).get("hp")
                                         else None), 4000)
    c = r["core"] = {"frames": took, "throws": throws, "dealt": t.read(SOUL_DEALT, 16) - d1, "at": list(pos(t))}
    want(took is not None and c["dealt"] >= 50, "core: his spears did not break the shell (50): %r", c)
    if took is None:
        return
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, SB_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    # The core waits over the gap left of the third platform (the Serris blocks' place), 80 px over the platform's
    # top: from the platform's left end a jump to the left with the double jump, steered under it.
    to_x(t, SERRIS_PLATFORM[0])
    t.run(4)
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], "LEFT")
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_SERRIS, os.path.join(out, "serris-2-box.png"), r, "box")
    given(t, want, r, "serris", "Serris", MAJOR_SERRIS, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


def free_after(t):
    """After the message: in play, and RIGHT (or LEFT) moves him. The x moved, or None."""
    t.run(30)
    for kk in ("RIGHT", "LEFT"):
        x0 = t.read(F_X, 16)
        hold(t, kk, 12)
        if t.read(F_MODE, 16) == 1 and abs(t.read(F_X, 16) - x0) >= 4:
            return [kk, t.read(F_X, 16) - x0]
    return None


ARIA_PLAYER = 0x0201325C                # Soma's player block in the castle (cvaos ewram unk_1325C)
BROADSWORD = 18                         # Aria's weapon 18 (class 1, heavy): the placement's Sector 2 room 9
VARIA, MEGA_X, MEGA_SHIELD, VARIA_SHELL = 0x46, 0x78, 0x4A, 0x60
MAJOR_MEGA = 9                          # MARS MajorLocation_MegaCoreX


def swing_bot(t, target, frames, reach=1024):
    """His weapon against a big flying boss: face target() (a sprite dict, or None once the fight is over) and swing
    (B, 3 frames in 12, as a player keeps swinging) while it is within reach sub-pixels. Returns frames taken or
    None."""
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i
        x, y = pos(t)
        right = bool(t.read(F_DIR, 16) & 0x10)
        kk = "none"
        if (tg["x"] > x) != right:
            kk = "RIGHT" if tg["x"] > x else "LEFT"
        elif abs(tg["x"] - x) < reach and abs(tg["y"] - (y - 56)) < reach and i % 12 < 3:
            kk = "B"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    return None


def megax(t, want, r, out):
    exp = spot_thing("Mega Core-X")
    r["spot"] = exp[1]
    r["room"] = warp(t, 6, 25)
    want(r["room"] == [6, 13], "the warp did not reach Sector 6 room 13: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    r["weapon"] = {"record": t.read(REC + 0x10 + 0x0C, 8), "his_atk": t.read(0x030064D4, 16)}
    want(r["weapon"]["record"] == BROADSWORD, "his record does not wear the Broadsword: %r", r["weapon"])
    # From the left door's ledge (row 21) over the room's platforms (blocks 9-11, then 15-18, then 22-24): the
    # Varia Core-X comes when he is within 4 blocks of it either way (mf VariaSuitAbilityWaitingToSpawn).
    to_x(t, 350)
    came = None
    for x0, x1 in ((9, 11), (15, 18), (22, 24)):
        jump_to(t, x0 * 64 + 12, (x1 + 1) * 64 - 12)
        v = find(t, VARIA)
        if v and v["pose"] != 0x37:
            came = list(pos(t))
            break
    for i in range(120):
        v = find(t, VARIA)
        if came or (v and v["pose"] != 0x37):
            came = came or list(pos(t))
            break
        t.run(1)
    r["came_at"] = came
    want(came is not None, "start: the Varia Core-X did not come: %r", find(t, VARIA))
    me = {"hp": None}
    t.write(SOMA_HP, 16, 9999)
    hh = {"steps": [], "last": None}
    b0, w0, k0 = t.read(BOSS + 8, 16), t.read(0x03006066, 16), t.read(0x03006069, 8)

    def body():
        soma_hits(t, me)
        s = watch_health(t, MEGA_X, hh, True)
        if s is None:
            hh["last"] = None
        return None if s is None or s["hp"] == 0 else s

    for i in range(200):                    # it grows to its size first (mf VariaSuitAbilitySpawning)
        m = find(t, MEGA_X, True)
        if m and m["st"] & 0x8000 == 0:
            break
        t.run(1)
    took = swing_bot(t, body, 9000)
    f = r["fight"] = {"frames": took, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0,
                      "swing_dealt": t.read(0x03006066, 16) - w0, "kills": t.read(0x03006069, 8) - k0,
                      "his_falls": me.get("falls", []), "at": list(pos(t))}
    t.shot(os.path.join(out, "megax-1-fight.png"))
    want(took is not None, "fight: Mega-X outlived 9,000 frames of his heavy swings: %r", f)
    want(f["steps"] and all(st["took"] >= 4 for st in f["steps"][:-1]),
         "fight: a heavy swing took less than 4 (the boss scale): %r", f["steps"])
    want(f["steps"] and all(st["immune_after"] is not None for st in f["steps"][:-1]),
         "fight: Mega-X did not react to a hit (immune for 60 frames) as to a charged shot: %r", f["steps"])
    want(f["his_falls"], "fight: Mega-X and its shields never hurt him")
    if took is None:
        return
    shell = None
    for i in range(600):
        t.run(1)
        shell = find(t, VARIA_SHELL, True)
        if shell and not shell["st"] & 0x8000:
            break
        shell = None
    want(shell is not None, "core: the Varia Core-X's shell did not open to his attacks: %r", sprites(t))
    d1, hs = t.read(SOUL_DEALT, 16), {"steps": [], "last": None}
    took, throws = spear_bot(t, lambda: ((lambda s: None if s is None or s["hp"] == 0 else
                                          (dict(s, x=-9999) if s["pr"] & 0x40 else s))
                                         (watch_health(t, VARIA_SHELL, hs, True))),
                             9000)
    c = r["core"] = {"frames": took, "throws": throws, "dealt": t.read(SOUL_DEALT, 16) - d1, "steps": len(hs["steps"]),
                     "at": list(pos(t))}
    want(took is not None and c["dealt"] >= 180, "core: his spears did not break the shell (180): %r", c)
    if took is None:
        return
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, VARIA)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    # Under it: the middle block (15-18, row 21, its top at y 1344) is the floor below the target, 64 px over the pit's
    # floor: from beside it a jump and the double jump onto it; then from under the core a jump with the double jump.
    r["onto"] = onto_block(t, 15, 18, 1344)
    want(r["onto"]["y"] == 1343, "absorb: he did not get onto the block under the core: %r", r["onto"])
    walk_under(t, rest["x"])
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], None)
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_MEGA, os.path.join(out, "megax-2-box.png"), r, "box")
    given(t, want, r, "megax", "Mega-X", MAJOR_MEGA, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


megax.weapon = BROADSWORD

SCIENTIST, WIDE_CORE, WIDE_EYE = 0x53, 0x57, 0x55
MAJOR_WIDE = 0xC                        # MARS MajorLocation_WideCoreX
WIDE_PIT = (192, 959)                   # room 3/25's lower floor (blocks 3-14, row 21's top at y 1344)


def wide(t, want, r, out):
    exp = spot_thing("Wide Core-X")
    r["spot"] = exp[1]
    r["room"] = warp(t, 3, 50)
    want(r["room"] == [3, 25], "the warp did not reach Sector 3 room 25: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    hold(t, "LEFT", 200)                # from the right door down the ledges into the room's lower part
    to_x(t, 640)
    sc = find(t, SCIENTIST)
    want(sc is not None and pos(t)[1] == 1343, "the scientist is not there, or he is not on its floor: %r %r", sc,
         pos(t))
    # mf scientist.c: hit (its stun timer 5 or more), the scientist turns, then becomes the Wide Core-X.
    formed = None
    for i in range(400):
        hold(t, "B" if i % 12 < 3 else "none", 1)
        if find(t, WIDE_CORE):
            formed = i
            break
    r["formed_after"] = formed
    want(formed is not None, "start: his swing did not turn the scientist into the Wide Core-X: %r", sprites(t))
    if formed is None:
        return
    me = {"hp": None}
    t.write(SOMA_HP, 16, 9999)
    hh = {"steps": [], "last": None}
    b0, d0 = t.read(BOSS + 8, 16), t.read(SOUL_DEALT, 16)

    def eye():
        soma_hits(t, me)
        e = watch_health(t, WIDE_EYE, hh, True)
        if e is None or e["hp"] == 0:
            return None if (e is None and hh["last"] is not None) or (e and e["hp"] == 0) else dict(
                find(t, WIDE_CORE) or {"i": 99, "x": -9999, "y": 0}, x=-9999)
        if e["st"] & 0x8000:                        # closed: projectiles pass it
            return dict(e, x=-9999) if abs(e["x"] - pos(t)[0]) >= 120 else e
        return e

    took, throws = spear_bot(t, eye, 9000, room=WIDE_PIT)
    f = r["fight"] = {"frames": took, "throws": throws, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0,
                      "dealt": t.read(SOUL_DEALT, 16) - d0, "his_falls": me.get("falls", []), "at": list(pos(t))}
    t.shot(os.path.join(out, "wide-1-fight.png"))
    want(took is not None, "fight: the eye outlived 9,000 frames of his spears: %r", dict(f, steps=len(f["steps"])))
    want(f["dealt"] >= 150 and all(st["took"] >= 4 for st in f["steps"][:-1]),
         "fight: the eye did not take 150 by spears on the boss scale: %r", f)
    # the integration of round 3: with lane E's E10 the spears take 10 a hit on either scale; boss.c's own count says
    # the eye was on the boss scale
    want(f["steps"] and f["boss_hits"] >= len(f["steps"]),
         "fight: boss.c did not count his hits on the eye as a boss's: %r", dict(f, steps=len(f["steps"])))
    want(f["his_falls"], "fight: the Wide Core-X never hurt him")
    if took is None:
        return
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, WIDE_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    walk_under(t, rest["x"])
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], None)
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_WIDE, os.path.join(out, "wide-2-box.png"), r, "box")
    given(t, want, r, "wide", "Wide Core-X", MAJOR_WIDE, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


def jump_to(t, lo, hi):
    """A jump (A held 24 frames) steered to land between x lo and hi; until he stands again."""
    air, still, py = 0, 0, pos(t)[1]
    for i in range(160):
        x = pos(t)[0]
        d = "RIGHT" if x < lo else ("LEFT" if x > hi else None)
        t.keys("+".join(([d] if d else []) + (["A"] if i < 24 else [])) or "none")
        t.run(1)
        y = pos(t)[1]
        air += y != py
        still = still + 1 if y == py else 0
        py = y
        if air and still >= 3:
            break
    t.keys("none")
    t.run(4)


def onto_block(t, b0, b1, top):
    """From the floor beside blocks b0-b1 (whose top is at y top, about 64 px over him) onto them, as a player does:
    1.25 blocks from the nearer end, a jump straight up (A 14 frames), let go, and the double jump toward the blocks
    (Malphas; 4.125 px a frame) held; measured in Mega-X's room (m8-soma-bosses.md 8.2). Facts of the climb."""
    x = pos(t)[0]
    left = abs(x - b0 * 64) < abs(x - (b1 + 1) * 64)
    to_x(t, b0 * 64 - 80 if left else (b1 + 1) * 64 + 80)
    toward = "RIGHT" if left else "LEFT"
    for kk, n in (("A", 14), ("none", 4), (toward + "+A", 16), (toward, 30), ("none", 10)):
        hold(t, kk, n)
    x, y = pos(t)
    return {"x": x, "y": y}


def walk_under(t, cx):
    """Walk (and jump down or up a ledge if need be) until his x is within 8 of cx."""
    for _ in range(4):
        to_x(t, cx)
        if abs(pos(t)[0] - cx) <= 8:
            return
        jump_to(t, cx - 16, cx + 16)


def absorb_jump(t, cx, away):
    """A jump (A held 12 frames), let go, the second jump (Malphas) held, steering toward x cx; until the core is
    absorbed (a primary in pose 0x5F) or he lands again. Facts of the jump."""
    res = {"from": list(pos(t)), "absorbed_after": None}
    top = pos(t)[1]
    for i in range(120):
        x, y = pos(t)
        top = min(top, y)
        d = "LEFT" if x > cx + 8 else ("RIGHT" if x < cx - 8 else None)
        a = i < 12 or 15 <= i < 30
        t.keys("+".join(([d] if d else []) + (["A"] if a else [])) or "none")
        t.run(1)
        if any(s["pose"] == POSE_ABSORBED and not s["sec"] for s in sprites(t)):
            res["absorbed_after"] = i + 1
            break
        if i > 20 and t.read(0x03006002, 8):          # soma.c SomaState +2: on the ground again
            break
    t.keys("none")
    res["top_y"], res["at"] = top, list(pos(t))
    return res


def run(check, which, mut_define, pickups=False):
    """pickups (round 3): the playtest image as make samus-mode builds it, Soma's pickups too, so that a Core-X gives
    the spot's soul or weapon (m8-soma-pickups.md 10)."""
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BOSS_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    if pickups:
        opts["soma_pickups"] = PK_SEED
    defines = {mut_define[mut]: 1} if mut in mut_define else None
    img, _ = C.build_variant("soma-boss" + ("-pk" if pickups else "") + ("-mut-" + mut if defines else ""),
                             units="all", front_end=True, hero_screen=True, hero_units=True, links=sm["links"],
                             defines=defines, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    try:
        to_station(t, p, P, want, weapon=getattr(which, "weapon", None))
        which(t, want, res, out)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


MUT = {"k": "SOMA_MUT_BOSS_K", "zazabi": "SOMA_MUT_ZAZABI", "r3": "SOMA_MUT_BOSS_R3", "heavy": "SOMA_MUT_HEAVY_BEAM",
       "red": "SOMA_MUT_RED_OLD"}


def soma_boss_charge(check="soma-boss-charge"):
    return run(check, charge, MUT)


def soma_boss_zazabi(check="soma-boss-zazabi"):
    return run(check, zazabi, MUT)


def soma_boss_serris(check="soma-boss-serris"):
    return run(check, serris, MUT, pickups=True)


def soma_boss_megax(check="soma-boss-megax"):
    return run(check, megax, MUT, pickups=True)


def soma_boss_wide(check="soma-boss-wide"):
    return run(check, wide, MUT, pickups=True)


CHECKS = {"soma-boss-charge": soma_boss_charge, "soma-boss-zazabi": soma_boss_zazabi,
          "soma-boss-serris": soma_boss_serris, "soma-boss-megax": soma_boss_megax,
          "soma-boss-wide": soma_boss_wide}
