#!/usr/bin/env python3
"""A go-mode save for an image of the Soma playtest mode (docs/design/m12-sax-soma.md 15; the lead, 2026-11-21: "can you
provide me a save file that's set to Go-mode so I can test the final sequence?").

    python3 tools/gomode_save.py [IMAGE] [--seed SEED] [--out SAV] [--level N] [--equip best|new|W,A,X] [--seed-only]
                                 [--souls R,B,Y] [--demo] [--rando SEEDSPEC [--vampire before|after]] [--no-check]
    python3 tools/gomode_save.py --probe [IMAGE]      # the Main Deck rooms next to the Operations Deck: their save pads

IMAGE defaults to build/samus-mode/aria-of-fusion-samus-mode.gba (make samus-mode), or with --demo to
build/demo/aria-of-fusion-demo-mars.gba (make demo-mars); SEED to seeds/soma-pickups.json, the seed the playtest image
was built with; SAV to build/gomode-save/<the image's SHA-1, 12 digits>.sav. The .sav is the 32 KiB save chip (as mGBA
keeps it beside a ROM of the same name); it is never committed.

--demo (lane SX, 2026-11-22: the SO-X ending's playtest, docs/design/m14-sox.md 11): the image is the MARS demo's
(`make demo-mars`: the seeded MARS base, both hero units, the demo's links and starts), which has no Mina and no ship.
Step 1 is then New as SOMA in the castle corridor 00-00 (the demos' start, every soul owned and the ability souls on),
and the trip of step 2 is the heroes check's (session M, demo_world.py): the walk to the statue of 00-36 (its save),
back into 00-04 and out of its left door, the crossing onto Sector 1's elevator room 1/41; the ability souls are put
back as the start had them after the walk (the route switches them off). Go mode is the seed's own (the MARS demo
seed's required Metroid count is 0: m12-sax-soma.md 15.1). The seed (SEED) still gives its things and the charged swing.
--rando SEEDSPEC (lane I3, batch 16, 2026-11-27; docs/design/m14-integration.md 20.6): IMAGE is a randomizer seed's
image (`make rando SEED=n`, the same bytes as the page's) and SEEDSPEC that seed's seedspec.json. The playtest image has
no goal (no Graham requirement, no seal, and Aria's barrier keeps Julius's door while Graham stands), so the finale the
seeds have is played on a seed's image: make_rando gives the same full save, then Graham's defeat (Aria's boss flag
bit 0 and event 58, the kernel's world flag GRAHAM), crosses by one of the seed's links onto the station, holds the
seed's required Infant Metroids (the scattered ones and the vampire one), and saves in room 44. Session C is the same.
--vampire before|after (with --rando; the lead: "a save that allows me to check and pickup the vampire metroid"):
make_vampire's save at the Top Floor's statue (09-22) instead, the seed's Graham souls equipped and its scattered
Metroids held, Graham standing (before) or beaten (after); Session V (check_vampire) Continues there, fights Graham
(before), walks into 09-00 and takes the vampire Metroid.
--souls R,B,Y: his red, blue and yellow souls equipped, as Aria's equipped bytes (player block +0x0D-0x0F: red and
yellow the list index + 1, blue its own index, 0 none; e.g. 46,3,7 Valkyrie, Black Panther, Succubus), each owned
first; without it they stay New's. Session C then also confirms them in his record and his live state (combat.c Cmb +5,
struct Guard +1, struct Water +0), and Malphas's double jump in his live abilities (soma.c +0x22 bit 2) when his
record has Malphas switched on.

Session M (one tracer session from a blank chip, mGBA through tools/sram_trace.py):
  1. FILE 1, NEW, SOMA: the castle's start (00-00).
  2. Everything the seed places, given into Aria's player block as the Soma unit's pickups give it (src/soma/pickups.c
     give: items, weapons and armour counted up to 9, a soul's owned nibble up to 9 with its second set's, an ability
     soul switched on; the seed's `start` souls are the new game's own already), and the seed's "special" thing (the
     charged swing) into the castle's copy of his record's status byte (src/aria/doppel.c struct Dg +0xF); then
     Mina's question, Yes, the station: his record is built from both (as the round-3 checks give a weapon).
  2a. The full save (the default; the lead, 2026-11-21: "Go mode save: Give Soma all souls, all equipment, all items,
     Hundred% save"; --seed-only gives what the seed places alone): besides the seed's, every soul of Aria's lists owned
     (red 0-54, blue 1-24, yellow 0-34, ability 0-5: each nibble at least 1), the six ability souls switched on, every
     weapon (59), armour and accessory (45) at least once, every item of Aria's list at Aria's maximum (FULL_ITEMS: 9,
     the count Aria's pickup code stops at and the unit's give() keeps, for the 25 consumables; 1 for the seven
     key items, the Skull Key, the three Ancient Books and the three castle maps, of which Aria has one each). Among
     them (the lead, 2026-11-21: "Add the Hard Mode and Boss Rush items and Chaos Ring to the 100% file"; 2a gave them
     already, every weapon and armour index): the five things Aria gives only in its Hard Mode, its three Boss Rush
     prizes and the Chaos Ring (soma_pickups.extra_things, read from the Aria ROM), named in the result (`extras`).
  2b. His level (the lead, 2026-11-21: "Level 30, best gear on"; --level N, default 30): Aria's experience for it, f(N)
     = N (N + 1) (3N + 8) (cvaos sub_08033CAC: level L rises while the experience reaches f(L + 1)), and the figures
     Aria's level-up gives on the way from New's (maximum HP + 12 a level; maximum MP, STR and CON from Aria's tables by
     level / 5; INT from its table but + 1 at a level divisible by 4; LCK + 1), the tables read from the Aria ROM
     (0x080E1DCC STR, 0x080E1DE0 CON, 0x080E1DF4 INT, 0x080E1E08 MP; the Soma unit's hero.c level_up is the same rule);
     HP and MP at the new maxima. His gear (--equip best, the default): of what he then holds, the weapon whose ATK plus
     STR (record +0xA, +0xC) is the highest, the body armour (Aria's armour list 0-24) and the accessory (25-44) whose
     ATK + STR + DEF + CON / 2 (+0xA, +0xC, +0xB, +0xD: what each adds to his ATK and DEF, combat.c sc_bal's rule) is
     the highest, the first in Aria's order on a tie; --equip new keeps New's, --equip W,A,X names Aria's indexes. His
     red, blue and yellow souls stay New's, for the lead to choose.
  3. Fusion's side as the seed's spots leave it once taken (pickups.c: MARS's own call runs at each spot, and what it
     gave Samus is put back): every MARS major location's bit (MiscProgress +8: the bosses and their Core-X, the data
     rooms, the security rooms, the three consoles, whose story flags +0xC go with them), every minor location the
     seed names collected (TanksCollected; with the full save every one of MARS's 103 minor locations,
     MinorLocations_Len, whatever the seed names), and every security level (gEquipment +0xD, MARS's bits). Go mode is the
     image's own (m12 15: the playtest images need no infant Metroid); no infant Metroid is given.
  4. His HP and MP at their maxima, the Operations Deck's save room (Main Deck room 44) by its door, onto the pad, standing still until
     the pad takes him, A at "Save data?": the station's own save (the kernel's commit, src/kernel).
  5. The chip is read and written to SAV.
Mutations (GOMODE_SAVE_MUTATE): noextras, 2a without the nine Hard Mode, Boss Rush and Chaos Ring things, fails Session
C (`extras_ok`, `full_missing`); listcap, the save made and Continued on an image of the playtest options built with
SOMA_MUT_EQUIP_LIST_CAP (his EQUIP lists without the things from index 36 on), fails Session C's menu step.
Session C (unless --no-check): a fresh session with SAV, Continue on the new/continue screen: he arrives in that save
room (Fusion's loading pose, then play), as Soma, with his record as saved (what he holds, with the full save every soul,
weapon, armour and accessory and every item at 2a's count, the charged swing, his
level, experience, maxima and stats as 2b gave them, his equipment; with the full save the nine of 2a's Hard Mode, Boss
Rush and Chaos Ring things each held, by name, and found in his menu: off the pad, START, EQUIP, the cursor moved onto
each in its slot's list, menu_find), and the unit's figures from them (combat.c struct
Bal: ATK, DEF, STR, INT as sc_bal's rule gives them for that level and gear); he walks RIGHT through its door,
the recharge room (81) and into the Operations Deck (13) by its bottom-left door: the SA-X boss waits there; put on the
top-left ledge (where the elevator brings him and the SA-X's own test wakes it; from the floor he would climb), it shows
itself and the SA-X's Soma (src/soma/mirror.c) takes it. Results in build/gomode-save/result.json; exit 0 when both hold.
"""
import argparse
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fusion_base  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

ROOT = projconfig.ROOT
IMAGE = os.path.join("build", "samus-mode", "aria-of-fusion-samus-mode.gba")
DEMO_IMAGE = os.path.join("build", "demo", "aria-of-fusion-demo-mars.gba")
DEMO_STATION = [1, 41]                  # --demo: the crossing out of 00-04's left door rides into Sector 1's room 41
PB_SOULS = 0x0D                         # Aria's player block +0x0D-0x0F: the red, blue and yellow souls equipped
LIVE_SOULS = (0x03006205, 0x030061C5, 0x03006390)   # combat.c Cmb +5, struct Guard +1, soma.c struct Water +0
SOMA_ABIL, ABIL_DJ = 0x03006022, 4      # soma.c SomaState +0x22: bit 2 Malphas's double jump
MALPHAS = 2                             # Aria's ability soul 2 (its bit in the player block's +0x13A)
OUT = os.path.join("build", "gomode-save")
ARIA_PLAYER = 0x0201325C                # Aria's player block (cvaos unk_1325C), his record's +0x10
OWN = {1: 0x38, 2: 0x58, 3: 0x93, 4: 0xC0, 5: 0xF8, 6: 0x112, 7: 0x136}     # pickups.c OWN, by the unit's kind
OWN2 = {4: 0xDC, 5: 0x105, 6: 0x124}
ABIL_ON = 0x13A
REC = 0x0203E800                        # hero.c: his record buffer (Aria's player block from +0x10)
R_CHG = 0x10 + 0x190 + 8                # his record's status byte +8: bit 0 the charged swing (charge.c)
DG_ST8 = 0x0203F2F0 + 0xF               # src/aria/doppel.c struct Dg +0xF: the castle's copy of it, which the castle's
                                        # exit writes into his record (aria_dg_status)
MISC = 0x030006AC                       # MARS MiscProgress: +8 MajorLocations (u32), +0xC StoryFlags (u16)
TANKS = 0x02037200                      # MARS TanksCollected: a bit by minor location index
EQUIP = 0x03001310                      # gEquipment: +0xD MARS's security level bits
STORY_CONSOLES = (1 << 4) | (1 << 5) | (1 << 6)    # MARS StoryFlag_BoilerCooling, _AnimalsFreed, _AuxiliaryPower
MAJORS = 24                             # MARS MajorLocation_MainDeckData .. _AuxiliaryPower
SECURITY_ALL = 0x1F                     # MARS's split security levels (security-unlock.s: the last event's 11111b)
SOMA_ON, SOMA_HP, SOMA_MP = 0x03006000, 0x03006030, 0x03006032
SH_MAXHP, SH_MAXMP = 0x03006128, 0x0300612A
MH_ON = 0x03006C41                      # mirror.c struct Mh +1: the mirror runs the SA-X sprite
SAVE_PAD, SAX_BOSS = 0x1F, 0xC0         # mf PSPRITE_SAVE_PAD, PSPRITE_SA_X_BOSS
INFANTS = 0x0300003B + 3                # MARS PermanentUpgrades +3: the infant Metroids held (goal_station.py)
OPS_DECK = 13                           # Main Deck room 13, the Operations Deck (m12 2)
# The Main Deck rooms whose doors lead into the Operations Deck (tools/fusion_doors.py on the MARS base): room 82 by
# door 194 (to room 13's top-left door 193), 35 by 79, 32 by 20, 81 by 99, 60 by 139. None holds a save pad (--probe).
NEXT_ROOMS = {82: 194, 35: 79, 32: 20, 81: 99, 60: 139}
# The Operations Deck's save room: Main Deck room 44 (0x2C; MARS's name, nonlinear/music.s; its save pad, the room's
# sprite data read by tools/spikes/soma-bosses/rooms.py), by its one door 192, then the recharge room 81 (doors 191 and
# 99) and the Operations Deck's bottom-left door 65 (its floor, x 288, y 1855).
SAVE_ROOM, SAVE_DOOR = 44, 192
PATH = (81, OPS_DECK)                   # the rooms he walks through, RIGHT, from the save room
# mf SaXBossWaitingToAppear (read): the SA-X wakes once Samus's y is more than 5.5 blocks above it (y < 736) and x is
# 20 to 23 blocks left of it (224 < x < 416): room 13's top-left ledge, where its elevator's door 193 brings him.
LEDGE = (288, 703)


def nib(t, off, i):
    return (t.read(ARIA_PLAYER + off + i // 2, 8) >> (4 if i & 1 else 0)) & 0xF


def give(t, kind, i, rec):
    """pickups.c give() on Aria's player block (castle, before the trip)."""
    if kind == 8:
        rec["special"].append(i)
        return
    if kind < 4:
        a = ARIA_PLAYER + OWN[kind] + i
        c = t.read(a, 8)
        if c < 9:
            t.write(a, 8, c + 1)
        return
    if kind == 5 and i:
        i -= 1
    if nib(t, OWN[kind], i) + (nib(t, OWN2[kind], i) if kind in OWN2 else 0) < 9:
        a = ARIA_PLAYER + OWN[kind] + i // 2
        t.write(a, 8, (t.read(a, 8) + (0x10 if i & 1 else 0x01)) & 0xFF)
    if kind == 7:
        a = ARIA_PLAYER + ABIL_ON + (i >> 3)
        t.write(a, 8, t.read(a, 8) | (1 << (i & 7)))


A_WEAPONS, A_ARMOUR = 0x08505D3C, 0x085063B0     # Aria's weapon (59 x 28 B) and armour (45 x 20 B) records
LV_TABLES = {"str": 0x080E1DCC, "con": 0x080E1DE0, "int": 0x080E1DF4, "mp": 0x080E1E08}   # cvaos sub_08033CAC's
PB_LEVEL, PB_HP, PB_MP, PB_MAXHP, PB_MAXMP, PB_STATS, PB_EXP = 0x1D, 0x1E, 0x20, 0x22, 0x24, 0x26, 0x30
PB_WEAPON, PB_ARMOUR, PB_ACCESSORY = 0x0C, 0x10, 0x11
ARMOURS = 25                            # Aria's armour list: 0-24 body armour, 25-44 accessories


ITEM_MAX, KEY_ITEMS = 9, range(25, 32)  # Aria's item list: 0-24 consumables, 25-31 the key, the books, the maps
MINOR_LOCATIONS = 103                   # MARS MinorLocations_Len (inc/structs.inc)
FULL_SOULS = {4: (0xC0, range(55)), 5: (0xF8, range(24)), 6: (0x112, range(35)), 7: (0x136, range(6))}


EXTRA_AT = {"weapon": 0x58, "armor": 0x93}  # Aria's player block: the weapon and armour counts


def extras_held(b):
    """2a's Hard Mode and Boss Rush things and the Chaos Ring (soma_pickups.extra_things) on a record's player block
    bytes b: {Aria's name: the count held}."""
    nm = SP.names(SP.aria_rom())
    return {nm[k][i]: b[EXTRA_AT[k] + i] for (k, i), _ in SP.extra_things()}


AM, WK = 0x03006780, 0x03001484         # src/soma/amenu.c struct Am (+7 page, +C cursor), struct Wk (+5 entries in the
                                        # list, +6 the first row shown, +0x10 the entries)


def _press(t, k, n):
    t.keys(k)
    t.run(2)
    t.keys("none")
    t.run(n)


def menu_find(t, out):
    """Session C's menu step (the lead, 2026-11-21, of this save: "I didn't see those items in that save";
    m8-soma-pickups.md 51): off the save pad, START, his EQUIP page, and in each slot's list (HAND, BODY, ACCESSORY)
    the cursor moved, as a player moves it, onto each of 2a's nine Hard Mode, Boss Rush and Chaos Ring things: each
    must be an entry of its slot's list, under the cursor and in the rows shown; a picture of each."""
    nm = SP.names(SP.aria_rom())
    want = {}
    for (k, i), _ in SP.extra_things():
        want.setdefault(0 if k == "weapon" else 1 if i < ARMOURS else 2, []).append((i, nm[k][i]))
    t.keys("RIGHT")                     # Continue stands him on the pad, where START is not his menu
    t.run(40)
    t.keys("none")
    t.run(30)
    _press(t, "START", 40)
    _press(t, "DOWN", 8)
    _press(t, "A", 40)
    res = {"page": t.read(AM + 7, 8), "found": {}}
    for slot in range(3):
        if slot:
            _press(t, "DOWN", 8)
        _press(t, "A", 12)
        lst = [t.read(WK + 0x10 + j, 8) for j in range(t.read(WK + 5, 8))]
        for i, name in sorted(want.get(slot, []), key=lambda w: lst.index(w[0]) if w[0] in lst else 999):
            pos = lst.index(i) if i in lst else None
            for _ in range(90 if pos is not None else 0):
                cur = t.read(AM + 0xC, 8)
                if cur == pos:
                    break
                _press(t, "DOWN" if pos // 2 > cur // 2 else "UP" if pos // 2 < cur // 2 else "RIGHT", 6)
            cur, top = t.read(AM + 0xC, 8), t.read(WK + 6, 8)
            res["found"][name] = {"slot": slot, "entry": pos, "cursor": cur, "top": top,
                                  "ok": pos is not None and cur == pos and top <= cur < top + 8}
            t.shot(os.path.join(out, "menu-%s.png" % name.replace("'", "").replace(" ", "-").lower()))
        _press(t, "B", 12)
    _press(t, "B", 40)
    _press(t, "B", 60)
    res["back_in_play"] = t.read(B.F_SUB, 16) == 2
    res["ok"] = (res["page"] == 2 and len(res["found"]) == 9 and all(f["ok"] for f in res["found"].values())
                 and res["back_in_play"])
    return res


def full_item(i):
    return 1 if i in KEY_ITEMS else ITEM_MAX


def give_full(t):
    """2a: every soul owned (nibble at least 1), the ability souls on, every weapon, armour and accessory at least once,
    every item at Aria's maximum (key items one)."""
    for kind, (off, rng) in FULL_SOULS.items():
        for i in rng:
            if not nib(t, off, i):
                a = ARIA_PLAYER + off + i // 2
                t.write(a, 8, t.read(a, 8) | (0x10 if i & 1 else 0x01))
    t.write(ARIA_PLAYER + ABIL_ON, 8, t.read(ARIA_PLAYER + ABIL_ON, 8) | 0x3F)
    for off, n in ((0x58, 59), (0x93, 45)):
        for i in range(n):
            if not t.read(ARIA_PLAYER + off + i, 8):
                t.write(ARIA_PLAYER + off + i, 8, 1)
    for i in range(32):
        t.write(ARIA_PLAYER + 0x38 + i, 8, full_item(i))


def full_ok(b):
    """2a on a record's player block bytes b (0x190): what is wrong, [] when all is there."""
    bad = []
    nb = lambda o, i: (b[o + i // 2] >> (4 if i & 1 else 0)) & 0xF
    for kind, (off, rng) in FULL_SOULS.items():
        miss = [i for i in rng if not nb(off, i)]
        if miss:
            bad.append(("souls", kind, miss[:8]))
    if b[ABIL_ON] & 0x3F != 0x3F:
        bad.append(("ability_on", b[ABIL_ON]))
    for name, off, n in (("weapons", 0x58, 59), ("armour", 0x93, 45)):
        miss = [i for i in range(n) if not b[off + i]]
        if miss:
            bad.append((name, miss[:8]))
    wrong = [(i, b[0x38 + i]) for i in range(32) if b[0x38 + i] != full_item(i)]
    if wrong:
        bad.append(("items", wrong[:8]))
    return bad


def exp_for(n):
    return n * (n + 1) * (3 * n + 8)


def level_figures(arom, n, f):
    """Aria's level-up (cvaos sub_08033CAC) from figures f (level, maxHP, maxMP, STR, CON, INT, LCK) to level n."""
    tab = {k: arom[a - 0x08000000:a - 0x08000000 + 20] for k, a in LV_TABLES.items()}
    lv, hp, mp, st, co, it, lk = f
    while lv < min(n, 99):
        k = lv // 5
        hp += 12
        mp += tab["mp"][k]
        st += tab["str"][k]
        co += tab["con"][k]
        it += tab["int"][k] if lv & 3 else 1
        lk += 1
        lv += 1
    return lv, hp, mp, st, co, it, lk


def s8(v):
    return v - 256 if v & 0x80 else v


def gear_score(rec, weapon):
    """What a record adds to his ATK (weapons), or to his ATK and DEF (armour, accessories), by sc_bal's rule."""
    if weapon:
        return rec[0xA] + s8(rec[0xC])
    return rec[0xA] + s8(rec[0xC]) + rec[0xB] + s8(rec[0xD]) // 2


def best_gear(t, arom):
    """The strongest weapon, body armour and accessory he holds (Aria's player block counts), as Aria's indexes."""
    held = lambda off, n: [i for i in range(n) if t.read(ARIA_PLAYER + off + i, 8)]
    wpn = max(held(0x58, 59), key=lambda i: (gear_score(arom[A_WEAPONS - 0x08000000 + 28 * i:][:28], True), -i))
    arm = held(0x93, 45)
    body = [i for i in arm if i < ARMOURS]
    acc = [i for i in arm if i >= ARMOURS]
    sc = lambda i: (gear_score(arom[A_ARMOUR - 0x08000000 + 20 * i:][:20], False), -i)
    return wpn, (max(body, key=sc) if body else None), (max(acc, key=sc) if acc else None)


def bal_expected(arom, stats, eq):
    """combat.c sc_bal's figures for base stats (STR, CON, INT, LCK) and equipment eq (weapon, armour, accessory)."""
    st, a, d = list(stats), 0, 0
    for i, e in enumerate(eq):
        if e is None or e == 0xFF:
            continue
        r = arom[A_WEAPONS - 0x08000000 + 28 * e:][:28] if i == 0 else arom[A_ARMOUR - 0x08000000 + 20 * e:][:20]
        a += r[0xA]
        d += r[0xB]
        for j in range(4):
            st[j] += s8(r[0xC + j])
    return {"atk": max(0, a + st[0]), "def": max(0, d + (st[1] >> 1)), "str": max(0, st[0]), "intl": max(0, st[2])}


def seed_things(seed, rom):
    """Every (unit kind, index) the seed's spots give, in the seed's order."""
    out = []
    for got in SP.resolve_gets(seed, rom):
        for kind, ix in got:
            out.append((SP.KINDS[kind][3], ix))
    return out


def soma_new(t, p, P):
    """As soma_boss.to_station up to Mina: FILE 1, NEW, SOMA, the opening's text passed, in play at 00-00."""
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


def to_station(t, p, P):
    SM.talk(p, SM.MINA_X)
    SM.go_yes(p, P, "yes")
    return SM.release(t)


def soma_new_demo(t, p, P, r):
    """--demo: FILE 1, NEW, SOMA on a blank chip (the castle corridor 00-00), then the heroes check's walk (session M:
    demo_world.py) to the statue of 00-36, its save, and back into 00-04; the ability souls as the start had them."""
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 1, P, "New as SOMA")
    on = t.read(W.ABILITY_ON, 8)
    W.soma_start_to_statue(p, P, "gomode_save")
    W.statue(p)
    W.soma_statue_to_0004(p, P, "gomode_save")
    t.write(W.ABILITY_ON, 8, on)                # (the route switched them off: demo_world.soma_start_to_statue)
    r["start_ability_on"] = on
    r["castle_room"] = list(W.a_room(t))
    if tuple(r["castle_room"]) != W.ROOM_0004:
        raise SystemExit("gomode_save: the demo's walk did not reach 00-04: %r %r" % (r["castle_room"], P))


def to_station_demo(t, p, P):
    """--demo: LEFT out of 00-04's left door, the crossing and the ride into 1/41."""
    f = W.door_to_station(p, P, "gomode_save 00-04 -> 1/41")
    return {"room": room_of(t), "rode_in": f.get("rode_in"), "entry": f.get("entry")}


def soul_names(nm, sv):
    """Aria's names for equipped bytes (red, blue, yellow): red and yellow the list index + 1, blue its own index."""
    return [nm["red soul"].get(sv[0] - 1) if sv[0] else None, nm["blue soul"].get(sv[1]) if sv[1] else None,
            nm["yellow soul"].get(sv[2] - 1) if sv[2] else None]


def equip_souls(t, sv):
    """His red, blue and yellow souls equipped (Aria's player block +0x0D-0x0F), each owned first (its nibble: the
    equipped byte - 1 for all three, blue's list having no nibble for its unused index 0)."""
    for k, (off, b) in enumerate(zip((OWN[4], OWN[5], OWN[6]), sv)):
        if b and not nib(t, off, b - 1):
            a = ARIA_PLAYER + off + (b - 1) // 2
            t.write(a, 8, t.read(a, 8) | (0x10 if (b - 1) & 1 else 0x01))
        t.write(ARIA_PLAYER + PB_SOULS + k, 8, b)


def owned(t, base):
    """What his record (or Aria's player block, base - 0x10) holds: kinds of items, weapons, armour with a count, souls
    with an owned nibble (both sets), ability souls switched on."""
    b = bytes(t.mem(base, 0x190))
    nibs = lambda o, n: sum(1 for i in range(n) if (b[o + i // 2] >> (4 if i & 1 else 0)) & 0xF)
    return {"items": sum(1 for x in b[0x38:0x38 + 32] if x), "weapons": sum(1 for x in b[0x58:0x58 + 59] if x),
            "armour": sum(1 for x in b[0x93:0x93 + 45] if x), "red": nibs(0xC0, 56) + nibs(0xDC, 56),
            "blue": nibs(0xF8, 26) + nibs(0x105, 26), "yellow": nibs(0x112, 36) + nibs(0x124, 36),
            "ability": nibs(0x136, 8), "ability_on": b[0x13A]}


def room_of(t):
    return [t.read(B.AREA, 8), t.read(B.ROOM, 8)]


def probe(img):
    P, res = [], {}
    os.makedirs(os.path.join(ROOT, OUT), exist_ok=True)
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-probe"), timeout=170)
    p = AP.Play(t, P)
    try:
        soma_new(t, p, P)
        to_station(t, p, P)
        for room, door in NEXT_ROOMS.items():
            got = B.warp(t, 0, door)
            res[room] = {"door": door, "room": got, "sprites": [(s["id"], s["sec"], s["x"], s["y"])
                                                                  for s in B.sprites(t)]}
            res[room]["save_pad"] = any(s["id"] == SAVE_PAD and not s["sec"] for s in B.sprites(t))
    finally:
        t.close()
    print(json.dumps(res, indent=1))
    return res


def onto_pad(t, p, r, maxf=900):
    """In the save room: onto the save pad's platform, standing still until the pad takes him (Fusion's pose 32 on the
    pad), then A at the question; True once the save's text has run."""
    pad = next((s for s in B.sprites(t) if s["id"] == SAVE_PAD and not s["sec"]), None)
    r["pad"] = pad and [pad["x"], pad["y"]]
    if pad is None:
        return False
    B.to_x(t, pad["x"] - 120, 600, hop=True)
    taken = None
    for i in range(maxf):
        x = t.read(B.F_X, 16)
        if abs(x - pad["x"]) > 6 and i < 400:
            kk = ("RIGHT" if x < pad["x"] else "LEFT") + ("+A" if i % 40 < 14 else "")
        else:
            kk = "none"
        t.keys(kk)
        t.run(1)
        if t.read(B.F_POSE, 8) == 32:          # SPOSE_ON_SAVE_PAD
            taken = i
            break
    t.keys("none")
    r["taken_after"] = taken
    if taken is None:
        return False
    t.run(120)
    p.press("A", 2, 0)
    t.run(300)
    return True


def make(img, seed_path, sav, level=30, equip="best", full=True, souls=None, demo=False):
    P, r = [], {"image": img, "image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest(), "seed": seed_path,
                "demo": demo}
    seed = SP.load(seed_path)
    arom = SP.aria_rom()
    frm = fusion_base.rom("mars")
    things = seed_things(seed, arom)
    entries, _ = SP.minor_table(frm, seed, arom)
    minors = list(range(MINOR_LOCATIONS)) if full else [i for i, _, k in entries if k is not None]
    os.makedirs(os.path.dirname(sav), exist_ok=True)
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-make"), timeout=170)
    p = AP.Play(t, P)
    rec = {"special": []}
    try:
        if demo:
            soma_new_demo(t, p, P, r)
        else:
            soma_new(t, p, P)
        for kind, ix in things:
            give(t, kind, ix, rec)
        if 0 in rec["special"]:
            t.write(DG_ST8, 8, t.read(DG_ST8, 8) | 1)  # the charged swing: in the castle's copy, carried by the trip
        r["given"] = len(things)
        soma_figures(t, r, arom, level, equip, full, souls)
        r["release"] = to_station_demo(t, p, P) if demo else to_station(t, p, P)
        if r["release"]["room"] != (DEMO_STATION if demo else [0, 0]) or not t.read(SOMA_ON, 8):
            raise SystemExit("gomode_save: not at the station as Soma: %r %r" % (r["release"], P))
        station_and_save(t, p, P, r, minors, full)
        chip = r.pop("_chip")
    finally:
        t.close()
    if not r.get("saved"):
        raise SystemExit("gomode_save: the station's save did not change the chip: %r" % r)
    with open(sav, "wb") as f:
        f.write(chip)
    r["sav"] = sav
    r["sav_sha1"] = hashlib.sha1(chip).hexdigest()
    return r


def soma_figures(t, r, arom, level, equip, full, souls):
    """2a and 2b in Aria's player block: the full save, his level, his gear, his souls (r gets their records)."""
    r["full"] = full
    if full:
        give_full(t)                            # 2a
        if os.environ.get("GOMODE_SAVE_MUTATE") == "noextras":
            # the check's breakage (m8-soma-pickups.md 50): the full save without the Hard Mode and Boss Rush
            # things and the Chaos Ring, as if 2a had left them out
            for (k, i), _ in SP.extra_things():
                t.write(ARIA_PLAYER + EXTRA_AT[k] + i, 8, 0)
            r["mutation"] = "noextras"
    # his level: Aria's experience and level-up figures (2b)
    f0 = (t.read(ARIA_PLAYER + PB_LEVEL, 8), t.read(ARIA_PLAYER + PB_MAXHP, 16), t.read(ARIA_PLAYER + PB_MAXMP, 16)) \
        + tuple(t.read(ARIA_PLAYER + PB_STATS + 2 * k, 16) for k in range(4))
    lv, hp, mp, st, co, it, lk = level_figures(arom, level, f0)
    t.write(ARIA_PLAYER + PB_LEVEL, 8, lv)
    t.write(ARIA_PLAYER + PB_EXP, 32, max(t.read(ARIA_PLAYER + PB_EXP, 32), exp_for(lv)))
    t.write(ARIA_PLAYER + PB_MAXHP, 16, hp)
    t.write(ARIA_PLAYER + PB_MAXMP, 16, mp)
    t.write(ARIA_PLAYER + PB_HP, 16, hp)
    t.write(ARIA_PLAYER + PB_MP, 16, mp)
    for k, v in enumerate((st, co, it, lk)):
        t.write(ARIA_PLAYER + PB_STATS + 2 * k, 16, v)
    r["level"] = {"from": list(f0), "level": lv, "exp": t.read(ARIA_PLAYER + PB_EXP, 32),
                  "max_hp": hp, "max_mp": mp, "stats": [st, co, it, lk]}
    # his gear (2b)
    if equip == "best":
        eq = best_gear(t, arom)
    elif equip == "new":
        eq = (t.read(ARIA_PLAYER + PB_WEAPON, 8), t.read(ARIA_PLAYER + PB_ARMOUR, 8),
              t.read(ARIA_PLAYER + PB_ACCESSORY, 8))
    else:
        eq = tuple(int(x, 0) for x in equip.split(","))
    for off, e in zip((PB_WEAPON, PB_ARMOUR, PB_ACCESSORY), eq):
        if e is not None:
            t.write(ARIA_PLAYER + off, 8, e)
    nm = SP.names(arom)
    r["equip"] = {"rule": equip, "indexes": list(eq),
                  "names": [nm["weapon"].get(eq[0]), nm["armor"].get(eq[1]) if eq[1] is not None else None,
                            nm["armor"].get(eq[2]) if eq[2] is not None and eq[2] != 0xFF else None],
                  "scores": [gear_score(arom[A_WEAPONS - 0x08000000 + 28 * eq[0]:][:28], True)]
                  + [gear_score(arom[A_ARMOUR - 0x08000000 + 20 * e:][:20], False)
                     if e is not None and e != 0xFF else None for e in eq[1:]]}
    r["expect_bal"] = bal_expected(arom, (st, co, it, lk), eq)
    if souls:
        sv = [int(x, 0) for x in souls.split(",")]
        equip_souls(t, sv)
        r["souls"] = {"bytes": sv, "names": soul_names(nm, sv)}


def station_and_save(t, p, P, r, minors, full, infants=None):
    """Steps 3 and 4 on the station: his record read, MARS's locations and security levels as taken (and, for a seed
    image, the infant Metroids held), room 44 by its door, the pad's save; r["_chip"] the chip after it."""
    r["charged_swing_at_station"] = t.read(REC + R_CHG, 8) & 1
    r["record"] = owned(t, REC + 0x10)
    r["full_missing"] = full_ok(bytes(t.mem(REC + 0x10, 0x190))) if full else None
    t.write(MISC + 8, 32, t.read(MISC + 8, 32) | ((1 << MAJORS) - 1))
    t.write(MISC + 0xC, 16, t.read(MISC + 0xC, 16) | STORY_CONSOLES)
    for i in minors:
        a = TANKS + (i >> 3)
        t.write(a, 8, t.read(a, 8) | (1 << (i & 7)))
    t.write(EQUIP + 0xD, 8, t.read(EQUIP + 0xD, 8) | SECURITY_ALL)
    if infants is not None:
        t.write(INFANTS, 8, infants)
    r["world"] = {"majors": "0x%08X" % t.read(MISC + 8, 32), "story": "0x%04X" % t.read(MISC + 0xC, 16),
                  "minors": len(minors), "security": t.read(EQUIP + 0xD, 8), "infants": t.read(INFANTS, 8)}
    r["room"] = B.warp(t, 0, SAVE_DOOR)
    if r["room"] != [0, SAVE_ROOM]:
        raise SystemExit("gomode_save: the warp did not reach Main Deck room %d: %r" % (SAVE_ROOM, r["room"]))
    t.write(SOMA_HP, 16, t.read(SH_MAXHP, 16))
    t.write(SOMA_MP, 16, t.read(SH_MAXMP, 16))
    chip0 = t.sram()
    ok = onto_pad(t, p, r)
    r["_chip"] = chip = t.sram()
    r["saved"] = ok and chip != chip0
    r["hp_mp"] = [t.read(SOMA_HP, 16), t.read(SOMA_MP, 16)]
    r["charged_swing"] = t.read(REC + R_CHG, 8) & 1
    r["problems_play"] = P + p.violations


def rando_crossing(t, p, P, spec):
    """--rando: out of the castle by one of the seed's crossings to the station. The first link whose exit is a castle
    transition room's own door and whose arrival is on the Main Deck (else anywhere on the station); Soma is put in
    that room by Aria's room request near the door's edge, walks out of it, and the crossing runs as the seed made it
    (the hand-over, then Fusion in play, an elevator's ride-in waited out)."""
    links = [(ln["exit"], ln["arrival"]) for ln in spec["links"]["links"]
             if ln["exit"].startswith("aria/bound-") and ln["arrival"].startswith("fusion/")]
    links.sort(key=lambda x: not x[1].startswith("fusion/md-"))
    if not links:
        raise SystemExit("gomode_save: the seed has no castle door leading onto the station")
    ex, arr = links[0]
    _, sector, room, side = ex.split("/")[1].split("-")
    left = side == "left"
    aria_room_request(t, int(sector), int(room), 40 if left else 216, 120)
    for _ in range(120):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and list(W.a_room(t)) == [int(sector), int(room)]:
            break
    t.run(20)
    p.keys("LEFT" if left else "RIGHT")
    rows, r = p.until(lambda r: r["token"] is not None, 400)
    if r is None:
        p.keys("none")
        raise SystemExit("gomode_save: walking out of %s made no hand-over (room %r)" % (ex, list(W.a_room(t))))
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 400)
    p.keys("none")
    for _ in range(900):                                    # an elevator's ride-in: until he stands in play
        t.run(1)
        if t.read(B.F_SUB, 16) == 2 and t.read(B.F_POSE, 8) not in (23, 61):
            break
    t.run(30)
    return {"exit": ex, "arrival": arr, "room": room_of(t), "soma": t.read(SOMA_ON, 8)}


def make_rando(img, spec_path, sav, level=30, equip="best", souls=None):
    """--rando SEEDSPEC: the endgame save on a randomizer seed's image (make rando, or the page's), whose go mode is the
    seed's: Graham beaten with the seed's three souls (the kernel's world flag GRAHAM) and every Metroid, the scattered
    ones and the vampire one (m14-vampire-metroid.md). Session M: FILE 1, NEW, SOMA (the seed's castle start, 00-00);
    2a and 2b as for the playtest image, and the charged swing; Graham's defeat as Aria keeps it (boss flag bit 0, event
    58: the true ending's path, goal-julius's two writes) and the world flag GRAHAM in the live block (goal-gomode's
    set_world; the station's crossing then makes go mode's count the seed's); out by one of the seed's crossings onto
    the station (rando_crossing); then 3 and 4 with MARS's infant Metroids held at the seed's required count."""
    from emu_checks import goal_castle as GC
    from emu_checks import goal_station as GS
    spec = json.load(open(spec_path))
    need = spec["goal"]["metroids"]["required"]
    P, r = [], {"image": img, "image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest(), "seedspec": spec_path,
                "seed_code": spec["seed_code"], "metroids": spec["goal"]["metroids"]}
    arom = SP.aria_rom()
    os.makedirs(os.path.dirname(sav), exist_ok=True)
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-make"), timeout=170)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        for _ in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1:
                break
        t.run(30)
        r["castle_start"] = list(W.a_room(t))
        soma_figures(t, r, arom, level, equip, True, souls)
        t.write(DG_ST8, 8, t.read(DG_ST8, 8) | 1)          # the charged swing (what ends the mimic's monster)
        t.write(GC.BOSS, 16, t.read(GC.BOSS, 16) | 1)       # Graham beaten, on the true ending's path
        t.write(GC.EVENTS + 4, 32, t.read(GC.EVENTS + 4, 32) | (1 << (58 - 32)))
        GS.set_world(t, GS.WORLD_GRAHAM)
        r["graham"] = {"boss": "%04X" % t.read(GC.BOSS, 16), "world": GS.world(t)}
        r["release"] = rando_crossing(t, p, P, spec)
        if not r["release"]["soma"]:
            raise SystemExit("gomode_save: not at the station as Soma: %r %r" % (r["release"], P))
        r["required_at_entry"] = t.read(GS.REQUIRED, 8)
        station_and_save(t, p, P, r, list(range(MINOR_LOCATIONS)), True, infants=need)
        r["world_after_save"] = GS.world(t)
        chip = r.pop("_chip")
    finally:
        t.close()
    if not r.get("saved"):
        raise SystemExit("gomode_save: the station's save did not change the chip: %r" % r)
    with open(sav, "wb") as f:
        f.write(chip)
    r["sav"] = sav
    r["sav_sha1"] = hashlib.sha1(chip).hexdigest()
    return r


# ---- --vampire before|after (lane I3, batch 16; the lead: "a save that allows me to check and pickup the vampire
# metroid"; docs/design/m14-integration.md 20.7)

TOP_SAVE = (9, 22)                      # the Top Floor's one save room (tools/spikes/i3-endgame/statues.py: its statue
TOP_STATUE_X = 120                      # at x 120; no other room of sector 9 has one)
GRAHAM_ROOM, VAMPIRE_ROOM = (9, 4), (9, 0)
VAMPIRE_FLAG = 10                       # 09-00's canister (vampire_metroid.py FLAG)
VAMPIRE_BOX = 0x7F00 + 32 + 30          # its box's text id, "Vampire Metroid" (vampire_metroid.py T)
FR_METROIDS = 0x0C                      # src/kernel/include/foreign.h: infant Metroids taken in the castle
FR_FORMAT = 1


def set_foreign_metroids(t, n):
    """The live foreign record's infant Metroid count (taken in the castle, not yet in the station's count) set to n,
    the record marked written and valid, the block resealed: as pickups.c leaves it after n takes in the castle."""
    import savelayout
    import zlib
    S = savelayout.load(one_pool=True)
    chip = bytearray(t.sram())
    d = S.parse_directory(bytes(chip))[0]
    a = S.shared_row(d["active"] if d else 0, True)
    if S.unpack_shared(bytes(chip[a:a + S.sb_used])) is None:
        raise SystemExit("gomode_save: no valid live block for the foreign record")
    o = a + S.sb_foreign[0]
    chip[o] = FR_FORMAT
    chip[o + FR_METROIDS] = n
    chip[a + S.sb_state + 2] |= savelayout.FOREIGN_FLAG_VALID
    chip[a:a + 4] = struct.pack("<I", zlib.crc32(bytes(chip[a + 4:a + S.sb_used])) & 0xFFFFFFFF)
    t.sram_load(bytes(chip))


def foreign_metroids(t):
    import savelayout
    from emu_checks import foreign_items as FI
    S = savelayout.load(one_pool=True)
    v, fr = FI.foreign(S, t.sram())
    return fr[FR_METROIDS] if v and fr else 0


def graham_souls(spec):
    from rando.patch import castle_goal
    return [castle_goal.soul_byte(spec, c) for c in ("red", "blue", "yellow")]


def saves_count(t):
    import savelayout
    d = savelayout.load(one_pool=True).parse_directory(t.sram())[0]
    return d and d["saves"][0]


def in_room(t, room, maxf=240):
    for _ in range(maxf):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and tuple(W.a_room(t)) == tuple(room):
            return True
    return False


def make_vampire(img, spec_path, sav, after, level=30, equip="best"):
    """--rando SEEDSPEC --vampire before|after: Soma at the Top Floor's save statue (09-22), saved there by the statue,
    with the same full save, level and gear as the endgame save, Graham's three souls for the seed equipped (the
    equipped bytes the seed's books name: castle_goal.soul_byte), the charged swing, and the seed's scattered Infant
    Metroids held (its required count less the vampire one, in the live foreign record as castle takes leave them).
    before: Graham standing. after: Graham's defeat as make_rando sets it (boss flag bit 0, event 58, world flag
    GRAHAM)."""
    from emu_checks import goal_castle as GC
    from emu_checks import goal_station as GS
    from emu_checks import swap_statue as SST
    spec = json.load(open(spec_path))
    souls = graham_souls(spec)
    scattered = spec["goal"]["metroids"]["required"] - (1 if spec["goal"]["metroids"].get("vampire") else 0)
    P, r = [], {"image": img, "image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest(), "seedspec": spec_path,
                "seed_code": spec["seed_code"], "vampire": "after" if after else "before", "scattered": scattered}
    arom = SP.aria_rom()
    os.makedirs(os.path.dirname(sav), exist_ok=True)
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-make"), timeout=170)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        in_room(t, (0, 0), 400)
        t.run(30)
        soma_figures(t, r, arom, level, equip, True, ",".join(str(b) for b in souls))
        t.write(DG_ST8, 8, t.read(DG_ST8, 8) | 1)          # the charged swing
        if after:
            t.write(GC.BOSS, 16, t.read(GC.BOSS, 16) | 1)
            t.write(GC.EVENTS + 4, 32, t.read(GC.EVENTS + 4, 32) | (1 << (58 - 32)))
            GS.set_world(t, GS.WORLD_GRAHAM)
        set_foreign_metroids(t, scattered)
        aria_room_request(t, TOP_SAVE[0], TOP_SAVE[1], TOP_STATUE_X, 100)
        r["at_statue"] = in_room(t, TOP_SAVE)
        t.run(60)
        r["x"] = W.a_x(t)
        hp = ARIA_PLAYER + PB_MAXHP
        t.write(ARIA_PLAYER + PB_HP, 16, t.read(hp, 16))
        t.write(ARIA_PLAYER + PB_MP, 16, t.read(ARIA_PLAYER + PB_MAXMP, 16))
        n0 = saves_count(t)
        r["dialogue"] = SST.open_dialogue(p)
        SST.save_here(p)
        r["saves"] = [n0, saves_count(t)]
        r["saved"] = bool(r["saves"][1]) and r["saves"][1] != n0
        r["flags"] = {"boss": "%04X" % t.read(GC.BOSS, 16), "event58": (t.read(GC.EVENTS + 4, 32) >> 26) & 1,
                      "world": GS.world(t), "foreign_metroids": foreign_metroids(t),
                      "equipped": [t.read(ARIA_PLAYER + PB_SOULS + k, 8) for k in range(3)], "seed_souls": souls}
        r["record"] = owned(t, ARIA_PLAYER)
        r["charged_swing"] = t.read(DG_ST8, 8) & 1
        r["problems_play"] = P + p.violations
        chip = t.sram()
    finally:
        t.close()
    if not r.get("saved"):
        raise SystemExit("gomode_save: the statue's save did not change the chip: %r" % r)
    with open(sav, "wb") as f:
        f.write(chip)
    r["sav"] = sav
    r["sav_sha1"] = hashlib.sha1(chip).hexdigest()
    return r


def check_vampire(img, sav, r):
    """Session V: Continue from SAV into 09-22 (Soma, the seed's three souls equipped, the scattered Metroids held,
    Graham as saved). before: Aria's room request into 09-04 (the walk 09-22, 09-12, 09-11, 09-01 not made), RIGHT, A
    through his scene; his fight comes with the seed's souls equipped; shortened (his first form's HP 1, Soma walks to
    him and swings; his second form's parts in their lethal states, as vampire_metroid.graham_then_09_00); A until
    event 58 (the true ending's scene). Then (both) from 09-04: LEFT with a jump every 40 frames, 09-04's left door
    above the top of its stairs, into 09-00; Aria's area banner waited out; the item of ours with flag 10 (the vampire
    Metroid), walked to; its box (text id 0x7F3E, "Vampire Metroid") and the foreign record's count, scattered + 1."""
    from emu_checks import drops as D
    from emu_checks import goal_castle as GC
    from emu_checks import goal_station as GS
    from emu_checks import playtest_seed as PS
    from emu_checks import samus_late as SL
    P, c = [], {}
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-check"), timeout=170)
    p = AP.Play(t, P)
    after = r["vampire"] == "after"
    try:
        t.sram_load(open(sav, "rb").read())
        t.cmd("reset")
        AP.wait_screen(p)
        AP.choose(p, "A")
        c["continue"] = AP.launch(p, "aria", "Continue", P)
        in_room(t, TOP_SAVE, 300)
        t.run(30)
        c["room"] = list(W.a_room(t))
        c["flags"] = {"boss": "%04X" % t.read(GC.BOSS, 16), "event58": (t.read(GC.EVENTS + 4, 32) >> 26) & 1,
                      "world": GS.world(t), "foreign_metroids": foreign_metroids(t),
                      "equipped": [t.read(ARIA_PLAYER + PB_SOULS + k, 8) for k in range(3)]}
        t.shot(os.path.join(ROOT, OUT, "vampire-%s-0922.png" % r["vampire"]))
        aria_room_request(t, GRAHAM_ROOM[0], GRAHAM_ROOM[1], 40, 120)
        in_room(t, GRAHAM_ROOM)
        t.run(30)
        if not after:
            L = C.layout.load()
            f1, hand, core = (L.to_combined("aria", a) for a in (GC.FORM1, GC.FORM2_HAND, GC.FORM2_CORE))
            t.keys("RIGHT")
            t.run(60)
            GC.tap(t, "A", 700, 1)
            g = c["graham"] = {"form1_seen": None, "equipped_at_fight": None, "form2": None, "done": None}
            for i in range(3000):
                GC.keep_hp(t, 1) if i % 20 == 0 else None
                k = "A" if i % 8 < 2 else "none"
                for e in SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.GRAHAM and t.read(a + 0x80, 32)):
                    a = SL.P0 + e * SL.SLOT
                    h = t.read(a + 0x80, 32) & ~1
                    if h == f1 and SL.hp(t, a) > 0 and t.read(a + 0x0A, 8) != 5:
                        if g["form1_seen"] is None:
                            g["form1_seen"] = i
                            g["equipped_at_fight"] = [t.read(ARIA_PLAYER + PB_SOULS + j, 8) for j in range(3)]
                        if SL.hp(t, a) > 1:
                            t.write(a + 0x34, 16, 1)
                        hx, gx = AP.AC.sx(t.read(SL.P0 + 0x42, 16)), AP.AC.sx(t.read(a + 0x42, 16))
                        k = ("RIGHT" if gx > hx else "LEFT") if abs(gx - hx) > 28 else ("B" if i % 8 < 2 else "none")
                    if h == hand and g["form2"] is None:
                        g["form2"] = i
                    if g["form2"] is not None and h == hand and t.read(a + 0x0A, 8) == 2:
                        for o, b, v in ((0x34, 16, 0), (0x0A, 8, 0xF0), (0x0B, 8, 0), (0x0C, 8, 0)):
                            t.write(a + o, b, v)
                    if g["form2"] is not None and h == core and i > g["form2"] + 200 and t.read(a + 0x0A, 8) != 0xE0:
                        for o, b, v in ((0x34, 16, 0), (0x0A, 8, 0xE0), (0x0B, 8, 0), (0x0C, 8, 0)):
                            t.write(a + o, b, v)
                        t.write(a + 0x3E, 8, t.read(a + 0x3E, 8) | 2)
                        g["done"] = g["done"] if g["done"] is not None else i
                t.keys(k)
                t.run(1)
                if g["done"] is not None and i > g["done"] + 60:
                    break
            for k2 in range(2400):                  # his true ending's scene, A until event 58
                GC.keep_hp(t, 1) if k2 % 20 == 0 else None
                t.keys("A" if k2 % 8 < 2 else "none")
                t.run(1)
                if (t.read(GC.EVENTS + 4, 32) >> 26) & 1:
                    break
            t.keys("none")
            g["boss"] = "%04X" % t.read(GC.BOSS, 16)
            g["event58"] = (t.read(GC.EVENTS + 4, 32) >> 26) & 1
            g["world"] = GS.world(t)
            GC.tap(t, "none", 120, 1)
        # into 09-00: LEFT, a jump every 40 frames (09-04's left door is above the top of its stairs)
        for i in range(600):
            t.keys("LEFT+A" if i % 40 < 12 else "LEFT")
            t.run(1)
            if tuple(W.a_room(t)) == VAMPIRE_ROOM and t.read(0x02000064, 8) == 1:
                break
        t.keys("none")
        t.run(220)                                  # Aria's area banner ("Top Floor") holds the room's entities
        c["in_0900"] = tuple(W.a_room(t)) == VAMPIRE_ROOM
        mine = [e for e in range(D.POOL[0], D.POOL[1] + 1) if t.read(D.P0 + e * D.SLOT, 32)
                and t.read(D.P0 + e * D.SLOT + 0x30, 8) == VAMPIRE_FLAG and not t.read(D.P0 + e * D.SLOT + 0x59, 8) & 8]
        c["vampire_slots"] = mine
        n0 = foreign_metroids(t)
        taken = None
        if mine:
            a = D.P0 + mine[0] * D.SLOT
            for i in range(600):                    # walk to it (a jump when he stands still) until it is taken
                if not t.read(a, 32) or t.read(a + 0x59, 8) & 8:
                    taken = i
                    break
                hx, vx = AP.AC.sx(t.read(D.P0 + 0x42, 16)), AP.AC.sx(t.read(a + 0x42, 16))
                t.keys(("RIGHT" if vx > hx else "LEFT") + ("+A" if i % 30 < 10 and abs(vx - hx) < 20 else ""))
                t.run(1)
            t.keys("none")
        for _ in range(60):
            if not t.read(PS.BOX_DRAW, 8) and t.read(PS.BOX_ID, 16) >= 0x7F00:
                break
            t.run(1)
        t.run(6)
        t.shot(os.path.join(ROOT, OUT, "vampire-%s-box.png" % r["vampire"]))
        c["take"] = {"taken_after": taken, "box": "0x%04X" % t.read(PS.BOX_ID, 16),
                     "metroids": [n0, foreign_metroids(t)]}
        c["problems_play"] = P + p.violations
    finally:
        t.close()
    sc = r["scattered"]
    c["ok"] = (c["room"] == list(TOP_SAVE) and c["flags"]["equipped"] == r["flags"]["seed_souls"]
               and c["flags"]["foreign_metroids"] == sc and bool(int(c["flags"]["boss"], 16) & 1) == after
               and c["in_0900"] and c["take"]["taken_after"] is not None and c["take"]["box"] == "0x%04X" % VAMPIRE_BOX
               and c["take"]["metroids"] == [sc, sc + 1])
    if not after:
        g = c["graham"]
        c["ok"] = c["ok"] and g["form1_seen"] is not None and g["equipped_at_fight"] == r["flags"]["seed_souls"] \
            and g["event58"] == 1 and int(g["boss"], 16) & 1 == 1
    return c


def check(img, sav, r):
    """Session C: Continue from SAV; the save room, Soma; then the Operations Deck and the SA-X's coming."""
    P, c = [], {}
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-check"), timeout=170)
    p = AP.Play(t, P)
    try:
        t.sram_load(open(sav, "rb").read())
        t.cmd("reset")
        AP.wait_screen(p)
        AP.choose(p, "A")
        c["continue"] = AP.launch(p, "fusion", "Continue", P)
        for _ in range(240):
            t.run(1)
            if t.read(B.F_MODE, 16) == 1 and t.read(B.F_SUB, 16) == 2 and t.read(B.F_POSE, 8) != 61:
                break
        c["room"] = room_of(t)
        c["soma"] = t.read(SOMA_ON, 8)
        c["charged_swing"] = t.read(REC + R_CHG, 8) & 1
        c["record"] = owned(t, REC + 0x10)
        c["full_missing"] = full_ok(bytes(t.mem(REC + 0x10, 0x190))) if r.get("full") else None
        c["extras"] = extras_held(bytes(t.mem(REC + 0x10, 0x190)))
        c["items"] = list(t.mem(REC + 0x10 + 0x38, 32))
        pb = REC + 0x10
        c["level"] = {"level": t.read(pb + PB_LEVEL, 8), "exp": t.read(pb + PB_EXP, 32),
                      "max_hp": t.read(pb + PB_MAXHP, 16), "max_mp": t.read(pb + PB_MAXMP, 16),
                      "stats": [t.read(pb + PB_STATS + 2 * k, 16) for k in range(4)],
                      "hp_mp": [t.read(SOMA_HP, 16), t.read(SOMA_MP, 16)]}
        c["equip"] = [t.read(pb + PB_WEAPON, 8), t.read(pb + PB_ARMOUR, 8), t.read(pb + PB_ACCESSORY, 8)]
        c["souls"] = {"record": [t.read(pb + PB_SOULS + k, 8) for k in range(3)],
                      "live": [t.read(a, 8) for a in LIVE_SOULS]}
        c["malphas"] = {"record_on": (t.read(pb + ABIL_ON, 8) >> MALPHAS) & 1,
                        "live_double_jump": int(bool(t.read(SOMA_ABIL, 8) & ABIL_DJ))}
        c["bal"] = dict(zip(("atk", "def", "str", "intl"), struct.unpack("<4H", bytes(t.mem(0x030064D4, 8)))))
        c["infants"] = t.read(0x0300003B + 3, 8)
        if r.get("full"):
            c["menu"] = menu_find(t, os.path.join(ROOT, OUT))
        # RIGHT through the save room's door, the recharge room, into the Operations Deck (its bottom-left door)
        entered, rooms = None, [room_of(t)]
        last, still, swing, trace, moved = None, 0, 0, [], False
        for i in range(2400):
            # he walks RIGHT; stopped against a shut hatch he swings at it, RIGHT held (not on the way: a long swing
            # would stand him on the recharge room's pad, which takes a hero that stands still)
            x = t.read(B.F_X, 16)
            still = still + 1 if x == last else 0
            if last is not None and x != last:
                moved = True            # (he swings at a hatch only once he has walked to it)
            last = x
            if swing:
                swing -= 1
                kk = "RIGHT+B" if swing > 46 else "RIGHT"
            elif still >= 10 and moved:
                swing, still = 50, 0        # (RIGHT kept held: he stays against the hatch while his blade meets it)
                kk = "RIGHT+B"
            else:
                kk = "RIGHT"
            t.keys(kk)
            t.write(SOMA_HP, 16, 9999)
            t.run(1)
            if i % 60 == 0:
                trace.append((i, room_of(t), x, t.read(B.F_Y, 16)))
            if room_of(t) != rooms[-1]:
                rooms.append(room_of(t))
                moved, last = False, None
            if room_of(t) == [0, OPS_DECK]:
                entered = i
                break
        t.keys("none")
        c["rooms"] = rooms
        c["walk"] = trace[:40]
        c["entered_ops_deck"] = entered
        sax = None
        for i in range(60):
            t.run(1)
            sax = B.find(t, SAX_BOSS)
            if sax:
                break
        c["sax_waiting"] = sax
        # (from the floor he would climb to the top-left ledge, where the SA-X's own test wakes it: he is put there)
        t.run(30)
        t.write(B.F_X, 16, LEDGE[0])
        t.write(B.F_Y, 16, LEDGE[1])
        woke = None
        for i in range(600):
            t.keys("RIGHT" if i < 8 else "none")
            t.write(SOMA_HP, 16, 9999)
            t.run(1)
            if t.read(MH_ON, 8) == 1:
                woke = i
                break
        t.keys("none")
        c["mirror_after"] = woke
        t.shot(os.path.join(ROOT, OUT, "check-fight.png"))
        c["problems_play"] = P + p.violations
    finally:
        t.close()
    lvw = r.get("level", {})
    c["level_ok"] = (c["level"]["level"] == lvw.get("level") and c["level"]["exp"] == lvw.get("exp")
                     and c["level"]["max_hp"] == lvw.get("max_hp") and c["level"]["max_mp"] == lvw.get("max_mp")
                     and c["level"]["stats"] == lvw.get("stats"))
    c["equip_ok"] = c["equip"] == [e if e is not None else 0xFF for e in r.get("equip", {}).get("indexes", [])]
    c["bal_ok"] = c["bal"] == r.get("expect_bal")
    sv = r.get("souls", {}).get("bytes")
    c["souls_ok"] = sv is None or (c["souls"]["record"] == sv and c["souls"]["live"] == sv)
    c["malphas_ok"] = c["malphas"]["live_double_jump"] == c["malphas"]["record_on"]
    c["extras_ok"] = not r.get("full") or (len(c["extras"]) == 9 and all(c["extras"].values())
                                           and c["menu"]["ok"])
    c["ok"] = (c["room"] == [0, SAVE_ROOM] and c["soma"] and c["charged_swing"] == r.get("charged_swing")
               and c["record"] == r.get("record") and c["level_ok"] and c["equip_ok"] and c["bal_ok"]
               and c["souls_ok"] and c["malphas_ok"]
               and not c["full_missing"] and c["extras_ok"]
               and c["rooms"] == [[0, SAVE_ROOM], [0, PATH[0]], [0, PATH[1]]] and sax is not None
               and woke is not None)
    return c


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("image", nargs="?", default=None)
    ap.add_argument("--seed", default=os.path.join(ROOT, SP.SEED))
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--level", type=int, default=30)
    ap.add_argument("--equip", default="best", help="best (the default), new (New's), or W,A,X Aria's indexes")
    ap.add_argument("--seed-only", action="store_true", help="what the seed places alone, not the full save (2a)")
    ap.add_argument("--souls", default=None, help="R,B,Y: his red, blue and yellow souls equipped (Aria's bytes)")
    ap.add_argument("--demo", action="store_true", help="the MARS demo image (make demo-mars): the demo world's trip")
    ap.add_argument("--rando", default=None, metavar="SEEDSPEC",
                    help="IMAGE is that seed's randomizer image (make rando): Graham beaten, every Metroid, go mode")
    ap.add_argument("--vampire", choices=("before", "after"), default=None,
                    help="with --rando: Soma at the Top Floor's statue (09-22), Graham standing or beaten")
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args(argv)
    if a.vampire and not a.rando:
        raise SystemExit("gomode_save: --vampire needs --rando SEEDSPEC")
    if a.rando and not a.image:
        raise SystemExit("gomode_save: --rando needs the seed's IMAGE")
    img = os.path.abspath(a.image or os.path.join(ROOT, DEMO_IMAGE if a.demo else IMAGE))
    if os.environ.get("GOMODE_SAVE_MUTATE") == "listcap":
        from emu_checks import soma_quarantine_bay as Q
        img, _ = Q.build_image("gomode-save", "listcap", {"listcap": "SOMA_MUT_EQUIP_LIST_CAP"}, "mars")
    if a.probe:
        probe(img)
        return 0
    sha = hashlib.sha1(open(img, "rb").read()).hexdigest()
    sav = os.path.abspath(a.out or os.path.join(ROOT, OUT, sha[:12] + ".sav"))
    if a.vampire:
        r = make_vampire(img, os.path.abspath(a.rando), sav, a.vampire == "after", a.level, a.equip)
    elif a.rando:
        r = make_rando(img, os.path.abspath(a.rando), sav, a.level, a.equip, a.souls)
    else:
        r = make(img, a.seed, sav, a.level, a.equip, not a.seed_only, a.souls, a.demo)
    if not a.no_check:
        r["check"] = (check_vampire if a.vampire else check)(img, sav, r)
    with open(os.path.join(ROOT, OUT, "result.json"), "w") as f:
        json.dump(r, f, indent=1, default=str)
    ok = a.no_check or r["check"]["ok"]
    print("%s %s for image %s (sav SHA-1 %s)" % ("OK" if ok else "FAILED", os.path.relpath(sav, ROOT), sha,
                                                  r["sav_sha1"]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
