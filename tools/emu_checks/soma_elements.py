"""Lane R, round 5: the station's enemies' weaknesses and resistances to his attacks' elements (docs/design/
m11-soma-elements.md; the lead's table, 00-lead-directives.md 2026-11-19 "after round 4" and "round 5's questions
answered"; src/soma/elements.c).

What each step wants is computed here, independently of src/soma: the lead's table as the directives give it (TABLE,
BOSSES below) and Aria's own rule as measured in the castle (tools/spikes/soma-elements/aria_rule.py: rule() below),
from the attack's elements read in the user's Aria ROM (the weapon's record +0x10, the red soul's +0x0C) and the blue
souls' as measured there (BLUE_EL).

Every check: the soma-life image (hero units, the test unit hero-probe) built with SOMA_EL_TEST (elements.c then lets
one sprite slot answer for another owner id: the bosses' stand-in, below). One tracer session: New with SOMA; his
record from Aria's own player block, the weapons used owned; a hand-over to Sector 1's save room; then a warp (a door
of the area's save room, room 1, put into Fusion's last door with a room load) into each area the check covers. He is
held where he arrived (his place, no fall, his HP), and a Hornoad (Fusion's sprite 0x12, an "other enemy") is held at
his chest in front of him, its health 400 and its slot's carried remainder 0 before each attack. His figures are put
so that the hits are large (struct Bal: ATK 200, INT 200), and the hit's figure read where the unit keeps it (the
swing's worth, soma.c WeapState +2), so the expected Fusion damage is rule(worth) // 10 (+ a Curse weakness's quarter
of 400, by the same multiplier).

Steps (each: the Fusion damage the held sprite took on its first hit, the effect index the unit gave the hit (struct El
+0), the hit's song, sound.c's last: Aria's song of that index when 2 or more, no element song otherwise; and where the
room has a free sprite graphics slot, the effect drawn with that index, elemfx.c):
  A soma-elements (the Main Deck and Sector 1):
    md       Main Deck, the Hornoad (every other enemy: weak to Sword): Durandal (Slash) x1.25, n 1; Vjaya (Thunder)
             x1, n 4; Mystletain (Slash + Holy) x1.25 n 1 (a Slash weakness wins); Rahab's Sword x1.25 n 1, no song.
    zombie   a Zombie (0x37) held instead (weak to Sword and Holy): Mystletain x2 n 6, the holy song; Durandal x1.25.
    pirate   a ground Space Pirate (0x73) held (weak to Dark, Holy, Curse; Fusion's own weakness is to the charged beam,
             so his charged swing alone since 2026-11-21 (lane C: B held 70 frames and let go, its figure x 3; heavy
             weapons before)): Dainslef (Slash + Dark) x2 n 5; Claimh Solais (Slash + Holy) x2 n 6; Muramasa (Slash +
             Curse) x1 + a quarter of its health; the Broadsword x1 (no Sword weakness).
    bossmd   the stand-in (the Hornoad's slot given the owner id): Yakuza 0x51 (Laevatain x2 n 2; Kaladbolg x1 since
             batch 15, the Main Deck resisting nothing, half before), the SA-X 0xC0 and the Omega Metroid 0xC3 (Rahab's Sword x2 n 3, the ice song; Durandal x1).
    milican  Milican's Sword (Slash + Stone): the Hornoad (weak to freezing) is hurt (x1.25) and frozen with Fusion's
             freeze (its freeze timer over 200, struct El's count); a Ripper (0x88: weak to freezing, not to his sword)
             frozen and not hurt.
    s1       Sector 1, the Hornoad (weak to Sword): Laevatain x1.25 n 1 (weak first, Aria's order); Vjaya x1; the Silver
             Gun's shot (Slash; his thrown weapon) x1.25; the Winged Skeleton's spear (Slash, a red soul) x1.25.
    s1pirate a Space Pirate in Sector 1 (the class rule everywhere, the lead's answer): Dainslef x2 n 5, the
             Broadsword x1 (not the sector's Sword weakness). s1zombie: a Zombie there, Mystletain x2 n 6.
    boss1    the stand-in: Ridley 0xCB (Durandal x1.25; Laevatain x1.25, weak first; Mandragora's blast (Flame alone)
             x1 since batch 15, Sector 1 resisting nothing, half before).
  B soma-elements-b (Sectors 2 and 3):
    s2       the Hornoad (weak to Fire): Laevatain x2 n 2, the fire song; Durandal x1; Mandragora's blast (Flame, a red
             soul) x2; Buer's wheels (Flame, a blue soul) x2.
    kihunter a ground Kihunter (0x5C) held (Sector 2's Fire, and Curse): Muramasa x1 + a quarter.
    s2pirate a Space Pirate in Sector 2: Dainslef x2, the Broadsword x1.
    boss2    the stand-in: Arachnus 0x3A (its own row, here where the sector's would differ: Durandal x1.25, Laevatain
             x1.25 n 1), Nettori 0x54 (Laevatain x2; Rahab's Sword x1 since batch 15, half before), Zazabi 0x4B (the sector's: Laevatain x2),
             the Charge Core-X 0x56 (neutral: Laevatain x1, n 2).
    s3       Sector 3 (weak to Ice, resists Fire): Rahab's Sword x2 n 3; Laevatain half n 0, no song; Mandragora's
             blast half.
    boss3    the stand-in: B.O.X. 0x62 (Sector 3's Ice since 2026-11-26: Rahab's Sword x2 n 3; Vjaya x1; Laevatain half,
             n 0, Sector 3 resisting Fire since batch 15).
  C soma-elements-c (Sectors 4, 5 and 6):
    s4       Sector 4 (weak to Thunder, resists Fire and Ice): Vjaya x2 n 4; Rahab's Sword half n 0, no song (the
             lead's "unless they resist ice"); Laevatain half.
    boss4    the stand-in: Serris 0xA6 (the sector's: Vjaya x2, Rahab's Sword half).
    s5       Sector 5 (weak to Fire, resists Ice): Laevatain x2; Rahab's Sword half.
    boss5    the stand-in: Nightmare 0xCE (Sector 5's Fire since 2026-11-26, and its Ice resistance since batch 15:
             Laevatain x2 n 2; Mystletain x1; Vjaya x1; Kaladbolg x1 (no Dark resistance now); Rahab's Sword half).
    s6       Sector 6 (weak to Holy, resists Dark): Mystletain x2 n 6; Kaladbolg half n 0.
    s6pirate a Space Pirate in Sector 6: Dainslef x2 n 5 (its Dark weakness, where the sector resists Dark); Muramasa
             x1 + a quarter.
    boss6    the stand-in: B.O.X. 2 0x55 (Sector 6's Holy since 2026-11-26: Mystletain x2 n 6; Vjaya x1; Kaladbolg
             half, Sector 6 resisting Dark since batch 15), Mega Core (the Varia Core-X 0x46: the sector's,
             Mystletain x2).
soma-elements[-b|-c]-mars-demo: the same on the MARS demo base (skipped without the MARS patch).

The bosses' stand-in: the bosses cannot each be fought within a run, so the Hornoad's slot answers for the boss's
owner id (struct El +0xC slot, +0xD id; only in images built with SOMA_EL_TEST). This proves the table's row for that
id on the real damage path in the boss's own area; not the boss's own fight (its Fusion weakness, its scale), which
lane B's fights cover.

Mutations (SOMA_ELEMENTS_MUTATE; each a define of the unit and must make its step fail):
  none     SOMA_EL_MUT_NONE: no element does anything (every step with a weakness or resistance).
  slash    SOMA_EL_MUT_SLASH_X2: a Slash weakness doubles (md, s1, boss1).
  resist   SOMA_EL_MUT_NO_RESIST: nothing is resisted (s3, s4, s5, s6, boss3, boss5, boss6).
  curse    SOMA_EL_MUT_NO_CURSE: Curse adds nothing (pirate, kihunter).
  md, s1 .. s6   SOMA_EL_MUT_AREA=n: that area's rule not applied (its step).
  zombie, pirate, arachnus, ridley, yakuza, sax, omega, nettori, corex, box, nightmare, box2
           SOMA_EL_MUT_ID=id: that id's row not applied (its step).
  pcurse, kihunter  the same with SOMA_EL_MUT_ADD: the pirates' (0x73) or the Kihunters' (0x5C) Curse row (pirate,
           kihunter).
  classmd  SOMA_EL_MUT_CLASS_MAIN_DECK: the classes' rows on the Main Deck only, the sector's rule elsewhere (the
           reading before the lead's answer): s1pirate, s1zombie, s2pirate, s6pirate fail.
  petrify  SOMA_EL_MUT_NO_PETRIFY: Milican's Sword freezes nothing (milican).
  sound    SOMA_EL_MUT_SND_WEAPON: the song by the weapon's own elements, as before (s3, s4: a resisted hit sings;
           bossmd's Kaladbolg on Yakuza too before batch 15).
  fx       SOMA_EL_MUT_FX_WEAPON: the effect index by the weapon's own elements (md, s1, s3).
  soulfx   SOMA_EL_MUT_SOUL_NO_FX: his souls' hits draw nothing (s2).
  bossown  SOMA_EL_MUT_BOSS_OWN: B.O.X., B.O.X. 2 and Nightmare with their own weaknesses of before 2026-11-26
           (Thunder; Thunder; Holy and Thunder), not their sectors' (boss3, boss5, boss6).
  bossres  SOMA_EL_MUT_BOSS_RES_OWN: the bosses' own resistances of before batch 15 under their sectors' weaknesses
           (bossmd, boss1, boss2, boss3, boss5, boss6).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .soma_life import Play, SAVE_ROOM
from .soma_exp import C_spawn
from ._charged import LEAD_MULT, REC_CHG

import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import verify_roms  # noqa: E402

# ---- the lead's table (00-lead-directives.md 2026-11-19), Aria's bits ----
SLASH, FLAME, WATER, THUNDER, DARK, HOLY, CURSE, STONE = 1, 2, 4, 8, 0x10, 0x20, 0x80, 0x100
TABLE = {0: (SLASH, 0), 1: (SLASH, 0), 2: (FLAME, 0), 3: (WATER, FLAME), 4: (THUNDER, FLAME | WATER),
         5: (FLAME, WATER), 6: (HOLY, DARK)}
ZOMBIE, PIRATE_IDS, KIHUNTER_IDS = 0x37, {0x14, 0x73, 0xA2, 0xB3, 0xB4, 0xC8}, {0x5B, 0x5C, 0x5D}
BOSSES = {0x3A: (SLASH, 0), 0x62: (WATER, FLAME), 0x55: (HOLY, DARK), 0x51: (FLAME | HOLY, 0), 0x54: (FLAME, 0),
          0xCE: (FLAME, WATER), 0xCB: (SLASH, 0), 0xC0: (WATER, 0), 0xC3: (WATER, 0), 0x56: (0, 0)}
# (lane SX, batch 14: the lead, 2026-11-26, "All bosses should have the same weakness as the rest of their sector
# enemies": B.O.X. Ice (Sector 3), B.O.X. 2 Holy (Sector 6), Nightmare Fire (Sector 5); they were Thunder, Thunder,
# Holy and Thunder. m14-sox.md 13.2. Batch 15, the lead's "yes": their resistances their sectors' too: B.O.X. Fire,
# B.O.X. 2 Dark, Nightmare Ice (was Dark), Nettori and Ridley none (were Ice, Fire), Yakuza none (was Dark: the Main
# Deck's). m14-sox.md 14.1.)
SAME_AS_SECTOR = {0x4B, 0xA6, 0x46}                     # Zazabi, Serris, Mega Core (the Varia Core-X)


def numbers():
    """numbers.h's figures the unit's red_worth uses (read from the source: they are the unit's own, not the rule)."""
    out = {}
    for line in open(os.path.join(C.projconfig.ROOT, "src", "soma", "numbers.h")):
        f = line.split()
        if len(f) >= 3 and f[0] == "#define" and f[2].isdigit():
            out[f[1]] = int(f[2])
    return out


NUM = numbers()


def swung(d):
    """Lane R, round 6 (m11-soma-elements.md 13): his weapon's hit (a swing, a thrown weapon's shot; soma.c swing_hit) on
    a sprite that is no boss is Aria's figure after the elements x SOMA_SWING_NUM / SOMA_SWING_DEN before K (numbers.h:
    the lead's "scale up the weapon a little", a figure for the lead to judge). A boss's sprites and every soul: as
    before. Checks asserting a swing's exact damage on such a sprite: want swung(rule(...)[0]) // K."""
    return d * NUM["SOMA_SWING_NUM"] // NUM["SOMA_SWING_DEN"]


def table(area, owner):
    """The lead's words: by area; the classes wherever they are (the lead's answer of 2026-11-19 to lane R: Space
    Pirates "Dark and Holy everywhere", zombies "Sword and Holy"); the bosses; Curse added for pirates and Kihunters."""
    w, r = TABLE[area]
    if owner == ZOMBIE:
        w, r = SLASH | HOLY, 0
    if owner in PIRATE_IDS:
        w, r = DARK | HOLY, 0
    if owner in BOSSES:
        w, r = BOSSES[owner]
    if owner in PIRATE_IDS | KIHUNTER_IDS:
        w |= CURSE
    return w, r


def top(e):
    if e & HOLY:
        return 6
    for b in range(5, 0, -1):
        if e & (1 << (b - 1)):
            return b
    return 0


def mult(d, m):
    return d + (d >> 2) if m == 1 else d * 2 if m == 2 else d - (d >> 1) if m == 3 else d


def rule(d, atk, weak, res):
    """Aria's rule, as measured (aria_rule.py): (worth after, n, multiplier, cursed)."""
    w = weak & atk
    cursed = bool(w & CURSE)
    w &= 0x3F
    a = atk & 0x3F
    if w:
        m = 1 if w == SLASH else 2
        return mult(d, m), top(w), m, cursed
    r1 = res & a
    r2 = r1 & ~SLASH
    if a and ((a & ~SLASH) == r2 if r2 else a == r1):
        return mult(d, 3), 0, 3, cursed
    n = top(a)
    return d, 0 if n == 1 else n, 0, cursed


# ---- addresses (vanilla) ----
SOMA_S, SOMA_HP, SOMA_MP = 0x03006000, 0x03006030, 0x03006032
F_X, F_Y, F_DIR, INVINC = 0x0300125A, 0x0300125C, 0x03001256, 0x03001249
AREA, ROOM, DOOR, F_SUB = 0x0300002C, 0x0300002D, 0x0300002E, 0x03000BE0
SPRITES = 0x03000140
SPEAR0 = 0x03006200 + 0x28                               # combat.c struct Cmb sp[0]: +0 on, +4 x, +8 y (sub-px << 8)
W_WEAPON, W_ATK, W_FRAC = 0x03006040, 0x03006042, 0x03006048
BAL = 0x030064D4                                         # combat.c struct Bal: +0 ATK, +4 STR, +6 INT
CMB = 0x03006200                                         # combat.c struct Cmb: +5 the red soul
GUARD = 0x030061C4                                       # combat.c struct Guard: +0 on, +1 the blue soul
EL = 0x03006D40                                          # elements.c struct El
FX = 0x030066C8                                          # elemfx.c struct Efx: +0x18 made, +0x19 dropped, +0x1C last
SND_LAST = 0x03006366                                    # sound.c: the last song started
REC = 0x0203E800
R_WEAPON, R_WINV, R_RED, R_BLUE = REC + 0x10 + 0x0C, REC + 0x10 + 0x58, REC + 0x10 + 0x0D, REC + 0x10 + 0x0E
HIT_SONGS = 0x08526D0C
WEAPONS, RED_SOULS = 0x08505D3C, 0x080E1598
HORNOAD, PIRATE, KIHUNTER, RIPPER = 0x12, 0x73, 0x5C, 0x88
K = 10                                                   # numbers.h SOMA_DMG_OUT_K (the Hornoad is no boss)
# the blue souls' elements as measured in Aria (aria_rule.py MODE=blue)
BLUE_EL = {3: SLASH, 4: FLAME, 9: STONE, 13: SLASH}
W_DURANDAL, W_LAEVATAIN, W_RAHAB, W_VJAYA, W_KALADBOLG, W_MYSTLETAIN = 12, 13, 11, 16, 15, 10
W_MURAMASA, W_MILICAN, W_SILVER_GUN = 33, 8, 56
W_DAINSLEF, W_CLAIMH, W_BROADSWORD = 23, 25, 18                         # heavy (a charged beam to Fusion)
USED = (W_DURANDAL, W_LAEVATAIN, W_RAHAB, W_VJAYA, W_KALADBOLG, W_MYSTLETAIN, W_MURAMASA, W_MILICAN, W_SILVER_GUN,
        W_DAINSLEF, W_CLAIMH, W_BROADSWORD)
SOUL_SPEAR, SOUL_MANDRAGORA, SOUL_BOMBER, BLUE_BUER = 1, 38, 47, 4
NUM_MD_PB, NUM_BUER_BASE = 50, 12                        # combat.c MD_PB_DAMAGE (Fusion's power bomb), BUER_BASE
ROOMS = {0: 8, 1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1}       # the room of each area he is put in (the sectors' save rooms)

MUTS = {"none": ("SOMA_EL_MUT_NONE", 1), "slash": ("SOMA_EL_MUT_SLASH_X2", 1), "resist": ("SOMA_EL_MUT_NO_RESIST", 1),
        "curse": ("SOMA_EL_MUT_NO_CURSE", 1), "petrify": ("SOMA_EL_MUT_NO_PETRIFY", 1),
        "sound": ("SOMA_EL_MUT_SND_WEAPON", 1), "fx": ("SOMA_EL_MUT_FX_WEAPON", 1),
        "soulfx": ("SOMA_EL_MUT_SOUL_NO_FX", 1), "bossown": ("SOMA_EL_MUT_BOSS_OWN", 1),
        "bossres": ("SOMA_EL_MUT_BOSS_RES_OWN", 1)}
for _a, _n in enumerate(("md", "s1", "s2", "s3", "s4", "s5", "s6")):
    MUTS[_n] = ("SOMA_EL_MUT_AREA", _a)
for _n, _id in (("zombie", 0x37), ("arachnus", 0x3A), ("ridley", 0xCB), ("yakuza", 0x51), ("sax", 0xC0),
                ("omega", 0xC3), ("nettori", 0x54), ("corex", 0x56), ("box", 0x62), ("nightmare", 0xCE),
                ("box2", 0x55), ("pirate", 0x73), ("kihunter", 0x5C)):
    MUTS[_n] = ("SOMA_EL_MUT_ID", _id)
MUTS["pcurse"] = ("SOMA_EL_MUT_ID", 0x73)                # with SOMA_EL_MUT_ADD: the pirates' Curse row
MUTS["classmd"] = ("SOMA_EL_MUT_CLASS_MAIN_DECK", 1)     # the classes' rows on the Main Deck only (the old reading)
ADD_MUTS = ("pcurse", "kihunter")


class Aria:
    def __init__(self):
        self.r = verify_roms.verified_rom("aria")

    def u16(self, a):
        return struct.unpack_from("<H", self.r, a - 0x08000000)[0]

    def weapon_el(self, w):
        return self.u16(WEAPONS + 28 * w + 0x10)

    def red_el(self, s):
        return self.u16(RED_SOULS + 16 * s + 0x0C)

    def song(self, n):
        return self.u16(HIT_SONGS + 4 * n + 2)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


class Rig:
    def __init__(self, p, base, want, out):
        self.p, self.t, self.want, self.out = p, p.t, want, out
        self.A = Aria()
        self.rom = fusion_base.rom(base or "vanilla")
        self.slot = None
        self.res = {}
        self.at = None
        self.offset = (8, -24)

    # -- getting there --
    def warp(self, area):
        t = self.t
        door = next(d for d in fusion_doors.doors(self.rom, area) if d["room"] == ROOMS[area])["index"]
        self.drop()
        t.write(AREA, 8, area)
        t.write(DOOR, 8, door)
        t.write(0x03004E0C, 16, 0)
        t.write(0x03004E38, 16, 0)
        t.write(F_SUB, 16, 3)
        for _ in range(400):
            t.run(1)
            if t.read(F_SUB, 16) == 2 and t.read(AREA, 8) == area:
                break
        for _ in range(60):
            self.hold_him()
            t.run(1)
        self.here = (t.read(F_X, 16), t.read(F_Y, 16))
        self.right = bool(t.read(F_DIR, 16) & 0x10)
        return t.read(AREA, 8), t.read(ROOM, 8)

    def hold_him(self, place=False):
        t = self.t
        t.write(SOMA_HP, 16, 300)
        t.write(INVINC, 8, 60)
        t.write(SOMA_MP, 16, 400)
        if place:
            x, y = self.here
            t.write(F_X, 16, x)
            t.write(F_Y, 16, y)
            t.write(SOMA_S + 4, 32, x << 8)
            t.write(SOMA_S + 8, 32, y << 8)
            t.write(SOMA_S + 0x10, 32, 0)

    def spawn(self, sid):
        x, y = self.here
        self.sid = sid
        self.slot = C_spawn(self.t, sid, y - 24 * 4, x + (8 if self.right else -8) * 4)
        return self.slot

    def drop(self):
        if self.slot is not None:
            self.t.write(SPRITES + self.slot * 0x38, 16, 0)
            self.slot = None
        self.t.write(EL + 0x0D, 8, 0)

    def place(self, hp=None):
        t, a = self.t, SPRITES + self.slot * 0x38
        x, y = self.here
        dx, dy = self.offset
        if self.at:
            t.write(a + 4, 16, self.at[0] & 0xFFFF)
            t.write(a + 2, 16, (self.at[1] + 8 * 4) & 0xFFFF)
        else:
            t.write(a + 4, 16, (x + (dx if self.right else -dx) * 4) & 0xFFFF)
            t.write(a + 2, 16, (y + dy * 4) & 0xFFFF)
        t.write(a + 0x26, 8, 8)
        if hp is not None:
            t.write(a + 0x14, 16, hp)
        self.hold_him(True)

    def owner(self, sid):
        """The stand-in: the held sprite's slot answers for owner id sid (SOMA_EL_TEST); 0 none."""
        self.t.write(EL + 0x0C, 8, self.slot)
        self.t.write(EL + 0x0D, 8, sid)

    def figures(self):
        t = self.t
        t.write(BAL, 16, 200)
        t.write(BAL + 6, 16, 200)

    # -- one attack --
    def attack(self, tag, keys, frames, atk, worth=None, settle=24, during=None, area=None, owner=None, hp=400,
               weapon=False, charged=False):
        """keys pressed for 3 frames, then `frames` frames held; returns the first hit's figures and checks them.
        weapon: his weapon's hit (round 6: swung(); the held sprite is no boss to boss.c boss_k, the stand-in too).
        charged: his charged swing's hit (lane C, src/soma/charge.c): the figure times the lead's 3 before swung()."""
        t, A = self.t, self.A
        for _ in range(settle):
            self.place(hp)
            self.figures()
            t.run(1)
        t.write(W_FRAC + self.slot, 8, 0)
        t.write(SND_LAST, 16, 0)
        made0, drop0 = t.read(FX + 0x18, 8), t.read(FX + 0x19, 8)
        asks0 = t.read(EL + 0x16, 8)
        songs, hit = [], None
        t.keys(keys)
        h0 = t.read(SPRITES + self.slot * 0x38 + 0x14, 16)
        for f in range(frames):
            if during:
                during(f)
            elif f == 3:
                t.keys("none")
            self.place()
            t.run(1)
            h = t.read(SPRITES + self.slot * 0x38 + 0x14, 16)
            s = t.read(SND_LAST, 16)
            if s and (not songs or songs[-1] != s):
                songs.append(s)
            if hit is None and h != h0:
                hit = {"f": f, "took": h0 - h, "worth": t.read(W_ATK, 8) if worth is None else worth,
                       "n": t.read(EL, 8), "kind": t.read(EL + 1, 8), "fxlast": t.read(FX + 0x1C, 8),
                       "made": t.read(FX + 0x18, 8) - made0, "dropped": t.read(FX + 0x19, 8) - drop0,
                       "asked": t.read(EL + 0x14, 16), "asks": (t.read(EL + 0x16, 8) - asks0) & 0xFF}
                break
        t.keys("none")
        for _ in range(12):
            self.place()
            t.run(1)
            s = t.read(SND_LAST, 16)
            if s and (not songs or songs[-1] != s):
                songs.append(s)
        r = {"keys": keys, "atk": atk, "songs": songs, "hit": hit}
        self.res[tag] = r
        if hit is None:
            self.want(False, "%s: no hit: %r", tag, r)
            return r
        area = t.read(AREA, 8) if area is None else area
        w, rs = table(area, owner if owner is not None else self.sid)
        d, n, m, cursed = rule(hit["worth"], atk, w, rs)
        if charged:
            d *= LEAD_MULT
        if weapon:
            d = swung(d)
        want_dmg = d // K + (mult(h0 >> 2, m) if cursed else 0)
        r["want"] = {"dmg": want_dmg, "n": n, "m": m, "weak": w, "res": rs, "cursed": cursed}
        self.want(hit["took"] == want_dmg, "%s: took %d, the table and Aria's rule give %d (worth %d, %r)", tag,
                  hit["took"], want_dmg, hit["worth"], r["want"])
        self.want(hit["n"] == n, "%s: the hit's effect index %d, the rule's %d", tag, hit["n"], n)
        elem = {A.song(i) for i in range(2, 7)}
        want_song = A.song(n)                       # every index sings (sound.c soma_snd_hit, 2026-11-20)
        self.want(hit["asks"] and hit["asked"] == want_song, "%s: the hit asked for song %d (%d asks), Aria's of index "
                  "%d is %d", tag, hit["asked"], hit["asks"], n, want_song)
        if n < 2:
            self.want(not set(songs) & elem, "%s: an element song started for index %d: %r", tag, n, songs)
        self.want(hit["made"] or hit["dropped"], "%s: the hit asked for no effect (elemfx.c)", tag)
        if hit["made"]:
            self.want(hit["fxlast"] == n, "%s: the effect drawn has index %d, the rule's %d", tag, hit["fxlast"], n)
        r["fx"] = "made" if hit["made"] else "dropped" if hit["dropped"] else "none"
        return r

    def swing(self, tag, weapon, charged=False, **kw):
        """charged (lane C, 2026-11-21): his charged swing (the item given, B held 70 frames and let go), which alone
        hurts a sprite weak to Fusion's charged beam alone (a Space Pirate: the lead, "Only the charged shot should act
        as charge damage for charge weak enemies"); the press's ordinary swing before it takes nothing from such a
        sprite, so the first hit is the charged one."""
        t = self.t
        t.write(R_WINV + weapon, 8, 1)
        t.write(R_WEAPON, 8, weapon)
        t.write(W_WEAPON, 8, weapon)
        if not charged:
            return self.attack(tag, "B", 50, self.A.weapon_el(weapon), weapon=True, **kw)
        t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)

        def during(f):
            if f == 70:
                t.keys("none")
        return self.attack(tag, "B", 120, self.A.weapon_el(weapon), weapon=True, charged=True, during=during, **kw)

    def red_worth(self, soul):
        """combat.c red_worth (the unit's own figure for a red soul before the elements, E10: numbers.h's constants,
        the soul's multiplier read in Aria's ROM, his STR and INT as struct Bal holds them)."""
        t, A = self.t, self.A
        ms = A.u16(RED_SOULS + 16 * 1 + 0x0A)
        m = A.u16(RED_SOULS + 16 * soul + 0x0A)
        st, it = t.read(BAL + 4, 16), t.read(BAL + 6, 16)
        ref = NUM["SOMA_RED_AT_STR"] * ms // 10 + (NUM["SOMA_RED_AT_INT"] >> 2) + ms * 6
        return (st * m // 10 + (it >> 2) + m * 4 + m * 2) * (NUM["SOMA_RED_MISSILE"] * K) // ref

    def red(self, tag, soul, frames=90, worth=None, follow=False, **kw):
        t = self.t
        t.write(R_RED, 8, soul)
        t.write(CMB + 5, 8, soul)
        self.figures()
        t.run(1)
        if worth is None:
            worth = self.red_worth(soul)

        def during(f):
            if f == 3:
                t.keys("none")
            if follow:                                  # the sprite kept on the soul's place (its first slot)
                for k in range(6):
                    b = SPEAR0 + 0x18 * k
                    if t.read(b, 8):
                        self.at = (t.read(b + 4, 32) >> 8, t.read(b + 8, 32) >> 8)
                        break
        r = self.attack(tag, "UP+B", frames, self.A.red_el(soul), worth=worth, during=during, **kw)
        self.at = None
        for _ in range(300):                # (round 6's batch: a Power Bomb explosion run out before the next step: with
            if not t.read(0x03000110, 8):   # the MARS kit's power bombs Fusion's own blast check stuns what it touches)
                break
            t.run(1)
        for k in range(6):
            t.write(SPEAR0 + 0x18 * k, 8, 0)
        return r

    def blue(self, tag, soul, base, frames=160, **kw):
        t = self.t
        t.write(R_BLUE, 8, soul)
        t.write(GUARD + 1, 8, soul)
        t.write(GUARD, 8, 0)
        self.figures()
        t.run(1)
        worth = base + (base >> 3) * (t.read(BAL + 6, 16) >> 1)        # combat.c blue_worth

        def during(f):
            if f == 3:
                t.keys("none")
        r = self.attack(tag, "R", frames, BLUE_EL[soul], worth=worth, during=during, **kw)
        t.keys("R")                                     # a second R puts Buer away
        t.run(3)
        t.keys("none")
        t.run(10)
        t.write(R_BLUE, 8, 0)
        t.write(GUARD + 1, 8, 0)
        t.write(GUARD, 8, 0)
        return r


def fresh(r, sid, tag):
    """A new held sprite (the last one goes), settled 60 frames where it is held."""
    r.drop()
    r.want(r.spawn(sid) is not None, "%s: no free sprite slot", tag)
    for _ in range(60):
        r.place(400)
        r.t.run(1)


def area(r, a, tag):
    got = r.warp(a)
    r.res[tag + "-room"] = got
    r.want(got == (a, ROOMS[a]), "%s: not in area %d room %d: %r", tag, a, ROOMS[a], got)
    fresh(r, HORNOAD, tag)


def bosses(r, rows):
    for sid, tag, weapons in rows:
        r.owner(sid)
        for w in weapons:
            r.swing("%s-%d" % (tag, w), w, owner=sid)
    r.owner(0)


def milican(r):
    """Milican's Sword (Slash + Stone) on the held Hornoad (weak to freezing): hurt by the rule, and frozen as the Ice
    Missile freezes it (combat.c sc_freeze: freezeTimer 240, the frozen palette row)."""
    t, a = r.t, SPRITES + r.slot * 0x38
    t.write(a + 0x32, 8, 0)
    res = r.swing("milican", W_MILICAN)
    res["frozen"] = {"timer": t.read(a + 0x32, 8), "el_freezes": t.read(EL + 0x0B, 8)}
    r.want(res["frozen"]["timer"] > 200 and res["frozen"]["el_freezes"] == 1,
           "milican: the Hornoad is not frozen by the hit: %r", res["frozen"])
    t.write(a + 0x32, 8, 0)
    t.write(a + 0x20, 8, 0)
    # a Ripper: weak to freezing and not to his sword (a beam): frozen, not hurt (combat.c's ON_FREEZE, m8 61)
    fresh(r, RIPPER, "milican-ripper")
    a = SPRITES + r.slot * 0x38
    t.write(a + 0x32, 8, 0)
    h0, fz = t.read(a + 0x14, 16), 0
    t.keys("B")
    for f in range(50):
        if f == 3:
            t.keys("none")
        r.place()
        t.run(1)
        fz = max(fz, t.read(a + 0x32, 8))
    rip = r.res["milican-ripper"] = {"took": h0 - t.read(a + 0x14, 16), "timer": fz,
                                     "el_freezes": t.read(EL + 0x0B, 8)}
    r.want(rip["took"] == 0 and fz > 200 and rip["el_freezes"] == 2, "milican: the Ripper not frozen alone: %r", rip)
    t.write(a + 0x32, 8, 0)
    fresh(r, HORNOAD, "md")


def session_a(r):
    """The Main Deck and Sector 1."""
    area(r, 1, "s1")
    r.swing("s1-laevatain", W_LAEVATAIN)
    r.swing("s1-vjaya", W_VJAYA)
    r.swing("s1-durandal", W_DURANDAL)
    r.swing("s1-gun", W_SILVER_GUN)
    r.red("s1-spear", SOUL_SPEAR)
    fresh(r, PIRATE, "s1pirate")            # the class rule in Sector 1: Dark, Holy and Curse, not the sector's Sword
    r.swing("s1pirate-dainslef", W_DAINSLEF, charged=True)
    r.swing("s1pirate-broadsword", W_BROADSWORD, charged=True)
    fresh(r, ZOMBIE, "s1zombie")            # Sword and Holy, as the one in Sector 1 room 0
    r.swing("s1zombie-mystletain", W_MYSTLETAIN)
    fresh(r, HORNOAD, "s1")
    bosses(r, ((0xCB, "boss1-ridley", (W_DURANDAL, W_LAEVATAIN)),))
    r.owner(0xCB)
    r.red("boss1-ridley-mandragora", SOUL_MANDRAGORA, worth=NUM_MD_PB * K, owner=0xCB)    # Flame alone: resisted
    r.owner(0)
    area(r, 0, "md")
    r.swing("md-durandal", W_DURANDAL)
    r.swing("md-vjaya", W_VJAYA)
    r.swing("md-mystletain", W_MYSTLETAIN)
    r.swing("md-rahab", W_RAHAB)
    milican(r)
    bosses(r, ((0x51, "bossmd-yakuza", (W_LAEVATAIN, W_KALADBOLG)),
               (0xC0, "bossmd-sax", (W_RAHAB, W_DURANDAL)),
               (0xC3, "bossmd-omega", (W_RAHAB,))))
    fresh(r, ZOMBIE, "zombie")
    r.swing("zombie-mystletain", W_MYSTLETAIN)
    r.swing("zombie-durandal", W_DURANDAL)
    fresh(r, PIRATE, "pirate")              # (a pirate takes nothing from a plain beam: his charged swings, lane C)
    r.swing("pirate-dainslef", W_DAINSLEF, charged=True)
    r.swing("pirate-claimh", W_CLAIMH, charged=True)
    r.swing("pirate-muramasa", W_MURAMASA, charged=True)
    r.swing("pirate-broadsword", W_BROADSWORD, charged=True)
    r.drop()


def session_b(r):
    """Sectors 2 and 3."""
    area(r, 2, "s2")
    r.swing("s2-laevatain", W_LAEVATAIN)
    r.swing("s2-durandal", W_DURANDAL)
    r.red("s2-mandragora", SOUL_MANDRAGORA, worth=NUM_MD_PB * K)
    r.offset = (28, -20)
    r.blue("s2-buer", BLUE_BUER, NUM_BUER_BASE)
    r.offset = (8, -24)
    bosses(r, ((0x3A, "boss2-arachnus", (W_DURANDAL, W_LAEVATAIN)),     # its row, not Sector 2's Fire
               (0x54, "boss2-nettori", (W_LAEVATAIN, W_RAHAB)),
               (0x4B, "boss2-zazabi", (W_LAEVATAIN,)),
               (0x56, "boss2-corex", (W_LAEVATAIN,))))
    fresh(r, KIHUNTER, "kihunter")
    r.swing("kihunter-muramasa", W_MURAMASA)
    fresh(r, PIRATE, "s2pirate")            # the class rule in Sector 2: the Broadsword meets no Fire weakness
    r.swing("s2pirate-dainslef", W_DAINSLEF, charged=True)
    r.swing("s2pirate-broadsword", W_BROADSWORD, charged=True)
    area(r, 3, "s3")
    r.swing("s3-rahab", W_RAHAB)
    r.swing("s3-laevatain", W_LAEVATAIN)
    r.red("s3-mandragora", SOUL_MANDRAGORA, worth=NUM_MD_PB * K)
    bosses(r, ((0x62, "boss3-box", (W_RAHAB, W_VJAYA, W_LAEVATAIN)),))
    r.drop()


def session_c(r):
    """Sectors 4, 5 and 6."""
    area(r, 4, "s4")
    r.swing("s4-vjaya", W_VJAYA)
    r.swing("s4-rahab", W_RAHAB)
    r.swing("s4-laevatain", W_LAEVATAIN)
    bosses(r, ((0xA6, "boss4-serris", (W_VJAYA, W_RAHAB)),))
    area(r, 5, "s5")
    r.swing("s5-laevatain", W_LAEVATAIN)
    r.swing("s5-rahab", W_RAHAB)
    # round 6's playtest batch (m8-soma-souls.md 42.2): Bomber Armor's bomb is Fusion's Power Bomb, Mandragora's 50
    r.red("s5-bomber", SOUL_BOMBER, frames=140, follow=True, worth=NUM_MD_PB * K)
    bosses(r, ((0xCE, "boss5-nightmare", (W_LAEVATAIN, W_MYSTLETAIN, W_VJAYA, W_KALADBOLG, W_RAHAB)),))
    area(r, 6, "s6")
    r.swing("s6-mystletain", W_MYSTLETAIN)
    r.swing("s6-kaladbolg", W_KALADBOLG)
    fresh(r, PIRATE, "s6pirate")            # the class rule in Sector 6: Dark is its weakness, not resisted
    r.swing("s6pirate-dainslef", W_DAINSLEF, charged=True)
    r.swing("s6pirate-muramasa", W_MURAMASA, charged=True)
    fresh(r, HORNOAD, "s6")
    bosses(r, ((0x55, "boss6-box2", (W_MYSTLETAIN, W_VJAYA, W_KALADBOLG)),
               (0x46, "boss6-megacore", (W_MYSTLETAIN,))))
    r.drop()


def session(img, out, want, base, which):
    p = Play(img, out, "tmp-" + which)
    t = p.t
    r = Rig(p, base, want, out)
    try:
        _session(p, t, r, want, which)
    except Exception as ex:  # noqa: BLE001
        want(False, "the session stopped: %r", ex)
    finally:
        t.close()
    return r.res


def _session(p, t, r, want, which):
    if True:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        for w in USED:
            block[0x58 + w] = 1
        want(p.put_record(bytes(block), 300, 400) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        {"a": session_a, "b": session_b, "c": session_c}[which](r)


def soma_elements(check="soma-elements", base=None, which="a"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_ELEMENTS_MUTATE", "")
    name = check + ("-mut-" + mut if mut else "")
    defines = {"SOMA_EL_TEST": 1}
    if mut in MUTS:
        defines[MUTS[mut][0]] = MUTS[mut][1]
        if mut in ADD_MUTS:
            defines["SOMA_EL_MUT_ADD"] = 1
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defines, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want, base, which))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-elements": soma_elements,
          "soma-elements-mars-demo": lambda: soma_elements("soma-elements-mars-demo", "mars-demo"),
          "soma-elements-b": lambda: soma_elements("soma-elements-b", None, "b"),
          "soma-elements-b-mars-demo": lambda: soma_elements("soma-elements-b-mars-demo", "mars-demo", "b"),
          "soma-elements-c": lambda: soma_elements("soma-elements-c", None, "c"),
          "soma-elements-c-mars-demo": lambda: soma_elements("soma-elements-c-mars-demo", "mars-demo", "c")}
