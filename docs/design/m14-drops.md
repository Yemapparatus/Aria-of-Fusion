# M14: enemy drops, and what R1 left of the foreign items (round R2, lane D, 2026-11-22)

The lead's decisions (`00-lead-directives.md`):

- 2026-11-21: "Enemies can hold any item, use Aria's drop rates always"; Samus's kills in the castle give drops, souls
  included.
- 2026-11-22: "A Samus item in an enemy drop comes once only. Aria's own drops keep repeating, as in vanilla."
- 2026-11-22: "At New, each hero's starting items go into that hero's own record, whoever starts the game."

This is lane D of round R2 (`m14-randomizer.md` 8 and 9; the shared notes' `R2-ram.md`). It also does the rest of lane
F's list (`m14-foreign-items.md` 9 and 11). Claims are tagged VERIFIED (measured or read in this session, how said),
INFERRED or ASSUMED. Addresses are vanilla. Everything ran in mGBA 0.10.5 with its HLE BIOS through
`tools/sram_trace.py`. Nothing ran on hardware.

## 1. Results in one page

- **Each Aria enemy drops the seed's item at Aria's own rate.** Any item of either game can be dropped: a soul, an
  Aria item, weapon or armour, or a Samus item. The SeedSpec's drop locations (lane L's `aria.drop.0xNN`, one per
  enemy whose record names a soul) are the enemy's **soul slot**. When the seed's item does not drop, Aria's own item
  roll follows, as in vanilla.
  - The roll is Aria's soul roll, read from the code and written out in C. VERIFIED: 192 deaths of the Bat, each from
    a set random number, give the same drop, the same soul and the same random number afterwards, whether the drop
    comes through Aria's own code or ours. The 192 cover luck as the game has it and raised, and the soul owned and
    not. Check `drops-castle` R.
- **The four bosses whose soul is certain** (Headhunter, Death, Legion, Balore: rarity 0, their soul given by
  `sub_080D7308`) give the seed's item, still certain. It carries the boss's flag, so taking it ends the fight as
  absorbing the soul does. VERIFIED (`drops-castle` B).
- **A Samus item at a drop is taken once.** Each drop slot has a bit in the shared block's new drops row. Taking the
  item sets the bit. While the bit is set, the slot is empty and Aria's own item roll runs. The bit joins the
  checkpoint at a save, and a death drops it. Aria's own things keep repeating. VERIFIED: the Skeleton's Missile Tank
  was taken, then 48 more deaths and 24 after a save and a death dropped no Samus item (`drops-castle` K).
- **Each hero has a record from New, whoever starts.** The patcher writes both heroes' first records into the seed
  table. Each record holds that hero's new game and the seed's starting items. At New the kernel puts the record of the
  hero who does not start into the fresh block, marked valid. The hero who starts is built by that engine's own new
  game, with the same items. VERIFIED (`drops-first-records`), with both records compared byte for byte with the
  engines' own new games:
  - New as Samus: Soma has his record, Grave Keeper and Kicker Skeleton included. He works on the station before he
    has ever been in the castle (`m14-swap.md` 9.2's gap, closed). In the castle his block is that record.
  - New as Soma: Samus has her record, and a swap into the castle builds her from it.
- **What lane F left, all built and run:**
  - Samus taking Aria's things in the castle gets the "Soma: " box ("Soma: Excalibur") and the soul banner ("Soma:
    Skull Archer"). Both pictures were looked at.
  - A castle-table soul canister broken by Soma gives the table's Fusion item.
  - Keycards may lie in the castle. Whoever takes one, the station has that level from Fusion's next start.
  - His pictures show at the station table's spots while Samus is the hero. She takes them by touch.
  - Her castle drain and his station drain both run.
  - A real statue swap, both ways, runs on a `--one-pool` image.
  - All VERIFIED (section 6).
- **Nothing else changes.** Every new patch is `"define": "AOF_ONE_POOL"`, and every other change is under that
  define or in test-only code. VERIFIED: `make demo` 157cdc80, `make demo-mars` 61c787df and `make samus-mode`
  20c9c9ac are byte for byte lane P's (`m14-patcher.md` 1.4).

## 2. The drops

### 2.1 Aria's death and its drops (cvaos `sub_080683BC`, read)

The death routine takes the enemy's record (`0x080E9644 + 36 id`) and adds its experience. Then it runs one of two
rolls:

1. **The soul roll.** It runs if the rarity (+0x12) and the soul (+0x18) are both non-zero. The threshold is 3; it is 6
   when the player has none of that soul (7 when `0x020000A1` has a bit of 4-7); +8 when `sub_0804B314(1)` answers
   0x28. The range is `n = 8 rarity - ((s16 luck >> 4) - 32)`, at least 16, with luck the u16 at `0x020131F8`. The soul
   drops when `Mod(RNG() >> 2, n)` is below the threshold. A dropped soul ends the routine.
2. **Otherwise, the item roll.** It picks item 1 or 2 at their own chances, or money and hearts.

The bosses Headhunter, Death, Legion and Balore have rarity 0. Their boss code calls `sub_080D7308(x, y, id, flag)`,
which makes the record's soul at once with `+0x30 = flag` and `+0x0B = 2`. Taking such a soul sets bit `flag` of
`0x0200037E` and clears bit 1 of `0x0200042C` (cvaos `0x08044544`). That ends the fight. VERIFIED (read; the 0x42C bit
measured in B).

### 2.2 As built (`src/samus/drops.c`, `drops_hook.s`; `--one-pool` only)

- **Site `drops-kill`, 0x08068488** (granted): `sm_drop_kill(enemy, record, x, y)` looks up the enemy's entry in the
  seed table. There are three outcomes:
  - Kind 0, or a table without drops: Aria's own code, untouched.
  - Otherwise the roll of 2.1 with the record's own rarity:
    - a soul: "owns none" is Aria's soul count;
    - an Aria item: his count of it in the block (+0x38, +0x58, +0x93);
    - a Samus item: always "none". While its bit is set the slot is empty: no roll, and Aria's item roll follows.
  - The thing dropped is made where Aria makes the soul:
    - a soul by `sub_0804459C`;
    - an Aria item by `sub_08044054(x, y, 0xFF, global id, 0)`, as the enemy's own item drop does;
    - a Samus item as one of ours (`pickups.c` `sm_pk_drop`: state bit 6, its once-flag index at +0x32). It falls to
      the floor as Aria's own drop does.
  - One random number is used, as Aria uses one.
- **Site `drops-boss`, 0x080D7310** (granted): `sm_drop_boss` makes the seed's thing with the boss's flag (+0x30,
  +0x0B = 2), as Aria makes the soul. The take ends the fight: Aria's own touch for an Aria thing, `pk_drop_boss` for
  ours. A Samus item already taken, or nothing at all, sets the boss's flag at once.
- **Taking a Samus drop** (`pickups.c` `sm_pk_touch` -> `drops.c` `sm_drop_claim`) checks the slot's bit and then sets
  it (`kernel_drop_take`). A copy made while the bit was clear and found taken goes, giving nothing. Then it is her own
  take (her kit) or the foreign record's (`pk_foreign_take`), as for a table pickup.
- **Samus's kills** run the same routine: her hits call the enemy's own handler, which calls the death (`samus.c`). Not
  measured with her as the killer (INFERRED from the code: nothing in the routine depends on the hero).

### 2.3 The seed table `drops` (`tools/rando/patch/drops.py`; `layout.json` seed, 0x097E8000, 8 KiB)

| Offset | Size | What |
|---|---|---|
| +0x000 | 1 | version 1 |
| +0x001 | 1 | bit 0 the drops, bit 1 Samus's first record, bit 2 Soma's (`AOF_SEED_DROPS_HAVE_*`) |
| +0x002 | 2 | entries: 113 (Aria's enemy table) |
| +0x010 | 0x30 | Samus's first record (a whole record with its CRC; `port-hero-records.md`) |
| +0x040 | 0x1B0 | Soma's first record |
| +0x200 | 4 x 113 | by enemy id: `u8 kind, u8 a, u16 b`. Kind 0 = the enemy's own; 1 = soul (a type 0-3, b the 1-based soul as the record's +0x18); 2 = Aria item (b the global id 1-136); 3 = Samus item (a MARS's upgrade id, b its once-flag index, the enemy id); 4 = nothing |

The writer turns each drop location's item into an entry: souls by Fuse's code, items by kind and index, Samus items by
MARS's enum. It refuses world items and the charged swing, which the generator never puts at drops: they are needed. It
writes the table only in one-pool images. Every other image keeps the fill byte. It uses the standard library only and
holds no ROM byte. VERIFIED: unit tests `tools/tests/test_drops.py` (10), including the generator's seed 1, which has
110 entries.

### 2.4 The drops row (the shared block, version 3)

Written as `R2-ram.md` gives it, `layout.json` `save.shared_block.one_pool`:

- version 3, used 0x2C0;
- foreign 0x220/0x40;
- drops_taken 0x260/0x40, 512 bits, no valid flag;
- world 0x2A0/0x08 (lanes GA and GF, their API).

`tools/savelayout.py` defines `AOF_SAVE_SHARED_DROPS_OFF/_SIZE` and `AOF_SAVE_SHARED_WORLD_OFF/_SIZE`, as lane GF's
copy does. The kernel adds `kernel_drop_taken(i)`, which reads the copy the hero calls read, and
`kernel_drop_take(engine, i)`, which ORs the bit into the live block through `sb_update`, as `kernel_hero_write`
writes. Both are compiled into one-pool kernels only. A version 2 chip on a version 3 image is refused, as a version 1
chip is. VERIFIED: unit tests `OnePoolBlockModelTest`; the bit read from the chip, live and committed (`drops-castle`
K).

## 3. Each hero's first record at New

- **Where:** `src/kernel/save.c` `sb_fresh` and `first_record`. In a one-pool image whose table holds them, a fresh
  block holds the other hero's first record, valid. `sb_is_fresh` expects that flag. This covers New, the cold-boot
  rule, a death before the first save, and a fresh block made for an old chip.
- **Soma's record:** Aria's new game as the player block holds it once he is in play (all VERIFIED: measured at New as
  Soma, every byte compared on each run):
  - level 1; HP 320, MP 80 (current and maximum); STR 10, CON 12, INT 11, LCK 9;
  - the first weapon and armour owned and worn, no accessory;
  - the soul sets 0xFF;
  - the default buttons;
  - the opening's first red soul, owned and worn;
  - then the seed's starting items, written as `soma_pickups.start_writes` writes a start.
  A blue soul's nibble follows `soma_pickups`' blue index (Fuse's index; INFERRED, no blue soul is a start item in any
  seed yet).
- **Samus's record:** MARS's `StartingItems` read from the image (MARS address 0x0828D2AC), copied as MARS's
  `NewGameInit` copies it. Her missiles' maximum equals the start's current missiles. VERIFIED: equal to her equipment
  and PermanentUpgrades at New as Samus.
- **Measured** (`drops-first-records`, VERIFIED):
  - New as Soma: his block at the first frame of play equals the table's record. Her record is valid from New and is
    the table's. Samus swapped into the castle (the probe) was built from it.
  - New as Samus: her equipment equals her table record. His record is valid and is the table's. Swapped in on the
    station (the probe), he has his record and his start souls owned. In the castle his block is that record.

## 4. What lane F left (`m14-foreign-items.md` 9, 11)

- **"Soma: " for Aria's pickups and souls taken by Samus.**
  - Site `soma-box`, 0x0800EF98 (granted): Aria's pickup box, replaced whole by `somabox.c` `sm_item_box`. Its four
    callers are the pickup touch's money, item, weapon and armour cases. While she is the hero, the text is composed as
    "Soma: " + Aria's string into the granted buffer and shown as id 0x7F40, which the text gate answers.
  - Site `soma-soul-banner`, 0x0800E708: a soul's banner. While she is the hero, the name's id is marked, and the text
    gate answers it once, composed.
  - VERIFIED: `foreign-boxes`; pictures `build/test/foreign-boxes/box.png` and `banner.png` looked at. Money boxes get
    the prefix too (question 4).
- **The castle table's canister broken by Soma.** Site `drops-canister`, 0x080448F0, measured inside the granted range.
  A canister the castle table names gives its Fusion item (`sm_pk_from_canister`, as hers does). Any other canister
  gives Aria's own soul. VERIFIED (`foreign-canister`: 00-05's canister gives the table's Missiles, and Soma's take puts
  them in the foreign record).
- **Keycards in the castle.**
  - `tools/samus_pickups.py` accepts "Level 0"-"Level 4" (MARS ids 1, 5, 9, 12, 19, drawn with their own graphics and
    MARS's palette 1) with `--one-pool`.
  - Either hero's take sets the foreign record's new levels byte (+0x2D), and the box names the level alone
    ("Security Level 2").
  - At every start of Fusion, whoever is the hero, `fusion_foreign_drain` ORs the byte into SamusUpgrades +0x0D and
    `SecurityLevelFlash`, as MARS's `ObtainUpgrade` does.
  - VERIFIED (`foreign-keycards`: Soma takes Level 2, Samus takes the Metroid in 00-05; on the station security 0x05
    and MARS's Metroid count 1; picture `level-box.png` looked at).
- **His pictures at station spots for Samus.** `soma_pk_room_pictures` now shows the BG picture while she is the hero
  (`--one-pool`). The canister drawn whole, its break and its hits stay his. She takes a pictured spot by touch, as any
  station item, into the foreign record (question 3). VERIFIED (`foreign-pictures`: Sector 4 room 23's spot slot shows
  picture code 135, not MARS's tank tiles, and her touch takes it). By data only: the screenshot shows the room's name
  banner, not the spot.
- **Not run in R1, now run:**
  - Her castle drain (`foreign-drains` D1: Soma takes her Missile Tank, she is swapped in, missiles 5/5);
  - His station drain (D2: Samus takes his spot, he is swapped in on the station with his record of New, the suit is
    his, the bit cleared);
  - A Metroid taken by Samus in the castle (`foreign-keycards`);
  - A real statue swap both ways on a `--one-pool` image (`foreign-swap`: judged as crossings; Samus built from her
    record of New; the swap back gives his record's block).

## 5. Test support

`src/kernel/testhooks/hero-probe` (test only) gains command 0x30 CALL. It calls the function at EWRAM 0x0203E980 with
the five words after it, the fifth on the stack. A number far from the others was chosen, so other lanes' new commands
do not meet it.

## 6. The checks and their mutations (VERIFIED, run)

| Check | What | Mutations (each FAILs) |
|---|---|---|
| `drops-castle` | R (192 deaths, ours = Aria's), K (Samus drop taken once, through a save and a death; an Aria weapon drop), B (Death's and Headhunter's drops with the boss's flag) | `DROPS_MUTATE=repeat` (7 problems), `certain` (1), `own` (6) |
| `drops-first-records` | both first records against the engines' new games; Soma on the station before the castle; Samus in the castle from hers | `no-first` (6) |
| `foreign-boxes` | "Soma: Excalibur", "Soma: Skull Archer" | `FOREIGN_R2_MUTATE=no-box` (2) |
| `foreign-canister` | 00-05's canister by Soma | `aria-soul` (1) |
| `foreign-keycards` | Level 2 by Soma, a Metroid by Samus, both on the station | `no-levels` (2) |
| `foreign-drains` | her castle drain, his station drain | `castle` (2), `station` (1) |
| `foreign-swap` | the statue swap both ways on a one-pool image | `same-hero` (2), `no-first` (3) |
| `foreign-pictures` | his picture for her at a station spot | `hers` (1) |

Each check builds its own image. Each session's chip write trace is clean: 0 violations over every recorded store, for
example 77,968 in `foreign-drains` D2. Each check takes about a minute or less. Unit tests: `test_drops.py` (10) and
updated `test_save.py` and `test_samus_pickups.py`.

## 7. Resources taken (all granted, `R2-ram.md`; rows in `m3-heroes.md` 6)

- **Aria patch sites:**
  - 0x08068488 (`drops-kill`, r3);
  - 0x080D7310 (`drops-boss`, r4);
  - 0x080448F0 (`drops-canister`, r4);
  - 0x0800EF98 (`soma-box`, r3);
  - 0x0800E708 (`soma-soul-banner`, r3).
  All are 8 B and `"define": "AOF_ONE_POOL"`.
- **Aria EWRAM:**
  - 0x0203DCF1-0x0203DCFF, the drops' diagnostics. This is lane F's former reserve, passed to lane D.
  - 0x0203F2B8-0x0203F2E7, the composed "Soma: " text.
- **Seed region:** table `drops` 0x097E8000-0x097E9FFF.
- **Save chip:** the block's version 3 rows. The drops row is mine. The world row is laid out only; lane GF owns its
  API.
- **Foreign record:** +0x2D-+0x2F (the levels), from its reserved bytes.
- **None:** no Fusion IWRAM, no OBJ tile, no palette row.

## 8. Not done, not run, open

- **The drop rate with Samus as the killer:** not measured (INFERRED the same routine). Rolls were run on a stand-in
  enemy through the probe, not by real hits.
- **A Metroid on the station taken by Soma** (MARS's own path): not run, as in R1.
- **The station canister's break animation for Samus:** not built. Her touch takes it (question 3).
- **For lane P:**
  - The seed's Samus starting items must be written into MARS's `StartingItems` (MARS's patcher does that), so that
    her new game and her first record agree. The drops writer reads `StartingItems` from the image, so it must run
    after MARS's per-seed writes.
  - Soma's start (`aria_soma_start`) should come from SeedSpec `starts.soma.items`, so that New as Soma equals his first
    record. `drops-first-records` sets its SeedSpec's start to the station table's to match until then.
- **For lane I:**
  - The block's version 3 edit is in both D's and GF's branches; keep one.
  - The probe's CALL is 0x30.
  - CLAUDE.md's counts: 10 unit tests (`test_drops.py`) and 8 emulator checks from this lane.

## 9. Questions for the lead (each with my recommendation)

1. **The rate of a non-soul item at a drop.** I use the enemy's soul roll. "Owns none" means, for an Aria item, his
   count of it, and for a Samus item, always until it is taken; after that, never. *Recommendation: keep.*
2. **The bosses' drops** (Headhunter, Death, Legion, Balore) are certain, as their souls are. An item there falls to
   the floor and must be walked to; the fight ends when it is taken. *Recommendation: keep.* The alternative is the
   generator putting only souls there.
3. **A soul canister at a station spot** shows its picture for Samus, and she takes it by touch, as every station item.
   It has no break animation for her. *Recommendation: keep.* Her shot breaking it would need her draw to run his
   canister's sequence.
4. **"Soma: " on every Aria pickup box while Samus is the hero**, money included ("Soma: $50"). *Recommendation:
   keep.*
5. **Keycard box wording:** "Security Level 2", with no hero's name, as the Metroid's. *Recommendation: keep.*
