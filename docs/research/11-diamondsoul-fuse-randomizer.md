# 11. The Fuse randomizer and the engines diamondsoul wraps

Research report for the combined Metroid Fusion + Aria of Sorrow randomizer project (bootstrap phase).
Topic: what the Fuse Aria of Sorrow randomizer is, how it patches the ROM, what diamondsoul adds on top, and what
the new project can and cannot reuse.

**Path convention.** `$DS` = `<diamondsoul>` (absolute). Every `$DS/...` path below
is absolute after that substitution. Line numbers are given as `:N` or `:N-M`.

**Tags.** VERIFIED = read in a file in the tree or measured here (read-only). INFERRED = my reasoning or a claim the
diamondsoul docs themselves mark as inferred. Nearly all facts below come from diamondsoul's own reverse-engineering
documents (`$DS/docs/re/*.md`), which in turn tag their own claims; where diamondsoul says INFERRED, I keep INFERRED.
Nothing was run inside diamondsoul except `ls`, `grep`, `wc`, `head`, `sed`, `cat` and `python3 -I` JSON reads.

---

## Bottom line

* **Fuse = fusecv's "Aria of Sorrow Randomizer 2"**, a browser app (https://aosrando.surge.sh/, beta at `/beta/`),
  distributed only as a minified Webpack 4 + React 16.7 + Scala.js 1.5.1 fullOpt bundle. diamondsoul pins the beta
  page version `20260913` (sha256 `91937f97...51bf`, 1,945,925 bytes). **No source code, no licence.** diamondsoul
  only records that "the site owner confirmed the author's permission for the public site" (2026-10-23), with no quote
  or link. VERIFIED: `$DS/vendor/PERMISSIONS.json:5-16`, `$DS/vendor/README.md:11`, `$DS/docs/re/fuse-pipeline.md:20`.
* **diamondsoul never modifies or re-implements Fuse's randomizer.** It evaluates the unmodified bundle with one
  injected accessor line (`window.__fuseRE=function(__s){return eval(__s)}`), then calls minified internals such as
  `ne(new Zt(...))`. Every change to Fuse logic would mean either porting Fuse stages to new code or patching an
  obfuscated, closed bundle. VERIFIED: `$DS/docs/FUSE-ENGINE.md:3-12,54-66,96-117`, `$DS/docs/ARCHITECTURE.md:18-26`.
* **Logic model (very well documented, reusable as knowledge):** 118 item locations (fixed room-entity addresses),
  18 progression tokens mapped to soul/item codes, 25 derived "skills" (`Skills$.go`), 17 flags, and two logic
  engines: a DSL of requirement expressions (`.def`, `item_XX`, `ar_item_XX`) and 13 graphml area graphs (295 nodes,
  499 paths) with `s:`/`t:`/`f:` edge labels. VERIFIED: `$DS/docs/re/fuse-logic.md:26-41,45-73,76-171,172-392`.
* **ROM patching:** fixed-address hook stubs (`ldr rX,[pc]; bx rX; .word`), direct table writes (enemy table
  `0x080E9644`, room entities, door records, shop lists, string table `0x08506B38`), an in-bundle Thumb assembler, and
  an "AppendLink" ELF linker for its own C fixes. All Fuse free space is fixed at `0x08651200`-`0x087ABFFF` (26
  regions; the last, `0x0870F000`-`0x087ABFFF`, is a bump allocator). VERIFIED: `$DS/docs/re/fuse-patches.md:12-23,47-86`.
* **The most valuable reusable artefact for a combined ROM is Fuse's relink data:** a complete map of Aria's 22,896
  cross-function Thumb BL sites and 36,384 32-bit ROM-pointer locations, plus the code/data boundaries (code
  `0x080000C0`-`0x080E0334`, data to `0x086511E8`). Fuse uses these lists to re-lay the whole vanilla ROM. diamondsoul
  extracted them to `$DS/vendor/fuse/relink-data/relink-data.json` and has its own byte-identical TypeScript port of
  the relinker (`$DS/src/engines/fuse/relink/`). INFERRED: the same lists are the key ingredient for moving Aria's code
  and data to a different ROM base (for example the upper 16 MiB of a 32 MiB combined ROM). They are fusecv's
  third-party data, covered only by the same unquoted permission. VERIFIED (data and counts):
  `$DS/vendor/fuse/relink-data/manifest.json`, `$DS/docs/re/fuse-patches.md:369-417`.
* **diamondsoul's own layers** (all its own code except vendored templates): a QoL re-implementation (CopperSoul QoL
  by dacoyaqi; templates extracted from dacoyaqi's bundle), the DiamondSoul boss-mod layer (our own Thumb asm, armips
  v0.11.0, fixed 128 KiB block `0x087B0000`-`0x087CFFFF`, a writer that refuses any write outside its allocation map
  and checks the expected vanilla instruction at every site), a palette layer (JonataGuitar / Masked Dedede palette
  mods) and a fixed-address relink adapter. VERIFIED: `$DS/docs/ARCHITECTURE.md:18-26`, `$DS/docs/DIAMONDSOUL-DESIGN.md:155-180,774-892`.
* **Can the Aria side be built on Fuse?** Not as a codebase. Fuse has no item type for a foreign item (codes are
  `(type<<8)|index`, types 1-8 only), no notion of a second character, no cross-game transition, an enemy randomizer
  limited to Aria ids `[0,106)`, and all of it is minified Scala.js with no licence. **Reuse its knowledge, not its
  code:** location table, requirement maps, skill abstraction, door/area tables, free-space map, hook-site map, RNG
  and seed handling. diamondsoul's engine patterns (allocation map + expect-checked writer + template build + headless
  mGBA tests) are a good model and are the lead's own code. INFERRED (assessment).
* **Inventory needed by the new logic is fully in the tree:** 118 locations with entity addresses, areas, graph nodes
  and normal/hard requirements (`$DS/docs/re/fuse-logic.md:268-393`), progression codes (`:119-131`), the full soul
  lists (`$DS/docs/re/qol-blobs/enums.json`), area door table (`:639-690`), treasure tiers (`:569-598`).

---

## 1. What Fuse is

### 1.1 Identity, author, origin, form

| Fact | Value | Source | Tag |
|---|---|---|---|
| Name | "Aria of Sorrow Randomizer 2" (page title) | `$DS/research/fuse/index.html:5` | VERIFIED |
| Author | fusecv | `$DS/research/fuse-data/credits.txt:2`, `$DS/vendor/PERMISSIONS.json:7` | VERIFIED |
| Origin | Credits say abyssonym wrote "the original rando", which was "heavily referenced"; the original item requirements and offsets were copied from it. LagoLunatic's DSVEdit was used for anti-softlock map edits | `$DS/research/fuse-data/credits.txt:2-4` | VERIFIED (paraphrased) |
| History | Changelog Update 1 dated 2020-03-18; Update 102 dated 2026-09-13 | `$DS/research/fuse-data/changelog.txt` (first and last lines) | VERIFIED |
| Form | Single-page web app; ROM processed fully client side. Webpack 4 + React 16.7 + Scala.js 1.5.1 fullOpt; Scala.js core = webpack module 3 | `$DS/docs/re/fuse-pipeline.md:20` | VERIFIED |
| Version pinned by diamondsoul | beta page version `20260913` (changelog Update 102); sha256 `91937f9711b60d2c1a1d1ff901e20f6f4c89c5b16391c5b7a2283ffd7fbb51bf`, 1,945,925 bytes; previous `20260531` copy in `$DS/research/fuse-20260531/` | `$DS/vendor/PERMISSIONS.json:6`, `$DS/vendor/README.md:11` | VERIFIED |
| Input ROM | USA Aria (8 MiB). Validation is a custom weighted checksum `h=0x12345678; h+=(int8(b[i])+1)*(i+1)`, expected `0x8EC1D811`; mismatch only warns. No header, code or CRC check. diamondsoul additionally checks CRC32 `35536183` | `$DS/docs/re/fuse-pipeline.md:22,82-96`, `$DS/docs/ARCHITECTURE.md:86` | VERIFIED |
| Output | `aosrand_<seed>.gba` blob download; **no spoiler file**, the only placement record is the dev console log; no IPS/BPS output | `$DS/docs/re/fuse-pipeline.md:28,332-347` | VERIFIED |
| Extracted pieces | 38 webpack modules `$DS/research/fuse-modules/m00.js`-`m37.js`; data modules decoded into `$DS/research/fuse-data/` (13 graphml maps m04-m16, 7 ELF objects m17-m23, address lists, changelog, FAQ, credits, option help, two logic DSL files); prettified bundle `$DS/research/pretty/fuse.js` | `$DS/docs/FUSE-ENGINE.md:156-163` | VERIFIED |

### 1.2 Licence and redistribution as recorded

* No licence text exists anywhere for Fuse: `grep -il licen` over `$DS/research/fuse-data`, `$DS/research/sdk` finds
  nothing; the bundle is minified. VERIFIED (grep).
* `$DS/vendor/PERMISSIONS.json:5-29`: components `fuse-engine` (the unmodified bundle) and `fuse-relink-data` (the
  BL/pointer lists) both `permissionGranted: true`, date 2026-10-23, `confirmedBy: "the site owner"`, evidence
  "The site owner confirmed the author's permission for the public site. A link or quote can be added here." So the
  permission is (a) for diamondsoul's **public site**, (b) second-hand, (c) without a quote. VERIFIED.
* `research/**` is "neverPublish" (`$DS/vendor/PERMISSIONS.json:132-136`); a public build only ships `vendor/` content
  whose component has permission (`$DS/docs/PUBLIC-RELEASE.md:7-14`). VERIFIED.
* diamondsoul itself: `package.json` has `"private": true`, no licence file in the root listing. VERIFIED
  (`$DS/package.json:3`, `ls $DS`).
* **For the new project (INFERRED):** nothing recorded authorises using Fuse's bundle, its graphml/DSL logic data or
  its relink lists in a different project. Treat all fusecv material as "ask fusecv first"; treat diamondsoul's own
  code as the lead's (the lead offered it).

### 1.3 What it randomizes (41 options + seed)

Full option table with keys, defaults and values: `$DS/docs/re/fuse-pipeline.md:120-166` (also
`$DS/docs/re/fuse-settings.md:98-421`, machine-readable `$DS/docs/re/fuse-settings.json`). VERIFIED. Grouped:

| Area | Options (share-link keys) |
|---|---|
| Progression logic | `logic` (11 values, default `AreaTechTiers2`), `nodupes`, `panther` (Black Panther placement policy), `backdash` (start with Gravekeeper ability) |
| Map | `area` = Vanilla / AreaRandom / AreaRandomLite / DoorRandom; `boss` = Vanilla / Dead-endShuffle |
| Enemies | `enemy` (id-range shuffle, 7 values), `enemystat`, `enemypartial`, `souldrop`, `souldroprate`, `soulGuaren`, `itemdroprate`, `dropOnce` |
| Items and equipment | `itempool` (Standard / AllSouls / NoSouls), `weight` (depth weighting exponent), `weaponstat`, `consumstat` (new in 20260913), `startweap`, `startarm`, `startacc`, `startyellow` |
| Shop | `startshop`, `shopprice`, `shopSouls`, `soulPrice` |
| Win condition / gates | `grahm` (BookSouls / AllBosses / SoulBossObjectives / NoCheck), `reqallsouls` |
| QoL and difficulty | `levelexp`, `telestart`, `mapassist`, `majctr` (soul compass), `kicker`, `noww` (block wrong warp), `hidePickups`, `obfPickups`, `chaos` (Double / Spiral), `eyes`, `bigtoss` |
| Cosmetic | `palette`, `music` (pitch) |

30 presets (IronSoul, CopperSoul2024, CopperSoul2026, tournament sets, ...): `$DS/docs/re/fuse-pipeline.md:168-205`. VERIFIED.

Always-on behaviours regardless of options: random starting red soul (25 candidates), random Dracula souls (one red,
one blue, one yellow; Graham check), enemy item-drop shuffle, Hammer shop shuffle, anti-manip RNG seed write, a set
of vanilla crash fixes. VERIFIED: `$DS/docs/re/fuse-patches.md:92-118`.

### 1.4 How logic is represented

**Item codes.** 16-bit `(type << 8) | index`; type 1 money, 2 consumable, 3 weapon, 4 armor/accessory, 5 red
(bullet) soul, 6 blue (guardian) soul, 7 yellow (enchanted) soul, 8 grey (ability) soul. VERIFIED:
`$DS/docs/re/fuse-logic.md:20`.

**Progression tokens** (`logic.Progression$`, 18): Backdash, Slide, DoubleJump, Kicker, HighJump, TimeStop, Float,
GiantBat, Panther, Undine, Skula, Rush, Book1-3, DracSoul1-3. Their codes (VERIFIED `$DS/docs/re/fuse-logic.md:119-131`):

| Code | Item | Token | Code | Item | Token |
|---|---|---|---|---|---|
| 601 | Flying Armor (blue) | Float | 801 | Gravekeeper (grey) | Backdash |
| 602 | Giant Bat (blue) | GiantBat | 802 | Skeleton Blaze (grey) | Slide |
| 603 | Black Panther (blue) | Panther | 803 | Malphas (grey) | DoubleJump |
| 701 | Undine (yellow) | Undine | 804 | Kicker Skeleton (grey) | Kicker |
| 702 | Skula (yellow) | Skula | 805 | Hippogryph (grey) | HighJump |
| 612/613/614 | Devil / Manticore / Curly (blue) | Rush (one, weighted 2/1/3) | 806 | Galamoth (grey) | TimeStop |
| 21a/21b/21c | Ancient Book 1/2/3 | Book1-3 | seed | 3 Dracula souls (red `0x501+rand(55)`, blue `0x604+rand(21)`, yellow `0x703+rand(33)`) | DracSoul1-3 |

**Engine A: requirement DSL** (`$DS/research/fuse-data/logic-defs-b.txt` = "normal", 256 lines;
`logic-defs-a.txt` = "hard", 158 lines). Grammar: `.def NAME EXPR`, `item_XX EXPR`, `ar_item_XX EXPR` (area-rando
override); `EXPR` = `|`-separated alternatives of `&`-joined terms; a term is a previously defined name, `*`, or a hex
item code. `.prefer` lines are dead data. Named defs include `bat`, `hippogryph`, `malphas`, `swim`, `reservoir`,
`inner_corridor`, `dracula`, `chaos`, 68 per-door `<area>_door_<n>_in/_out` traversal defs. Used by the classic,
VeryRandom, ForwardFeed routers and by **every** logic's location-depth weighting. VERIFIED:
`$DS/docs/re/fuse-logic.md:76-171`. Example line (data): `.def malphas 803|hippogryph`
(`$DS/research/fuse-data/logic-defs-b.txt:5`).

**Engine B: graph logic** (default `AreaTechTiers2*`). 13 graphml files (m04-m16: arena, cemetary, chaotic,
chapel, clocktower, dancehall, entrance, forbidden, gardens, quarters, reservoir, study, topfloor). Node = (area,
`mainText`); edge `upText` = `&`-joined sections `s:` skills, `t:` triggers, `f:` flags, each a comma AND-list;
parallel edges are OR; `isDirect="true"` = one-way. BFS from `(InnerCorridor, "Start")`. VERIFIED:
`$DS/docs/re/fuse-logic.md:172-266`.

**Skills** (25, derived from placed progression + flags; this is the abstraction layer between items and map):
`fl_s`, `fl`, `dj`, `bump`, `fl_ml`, `fl_l`, `p_clmb`, `kick`, `bckdsh`, `bd_door`, `wtr_low`, `wtr_high`, `wtr_rush`,
`swim`, `fly`, `fly_high`, `slide`, `bat`, `time`, `br_fl`, `br_ceil`, `b_info`, `grahm_sreq`, `boss`, `init`. Full
rule table: `$DS/docs/re/fuse-logic.md:207-238`. VERIFIED.

**Flags** (17): `map_v`/`map_a`, `l_norm`/`l_hard`/`l_exp` (difficulty = tricks tier), Graham modes
`g_bs`/`g_no_bs`/`g_ab`/`g_no_ab`/`g_someb`, `en_v`/`en_r`, `br_allow`, `seq_br` (easy sequence breaks), `loc_clc`,
`loc_hard` (never set), `null`. **Tricks are represented by difficulty flags** gating both skill derivation rules
(e.g. `kick` needs `l_hard`) and graph edges. VERIFIED: `$DS/docs/re/fuse-logic.md:240-252`.

**Triggers** (`t:`): 8 boss triggers, `forb_button`, `top_wreck`, `grahm_precond`, `grahm_beat`. VERIFIED: `:254-266`.

**Routers / placement algorithms**: AreaTechTiers2* (tiered area waves with ×4 weight growth, forced first item,
duplicates for Panther/Skula/Backdash/books/GiantBat↔HighJump), classic AreaTechTiers, VeryRandom (shuffle until
`item_71` reachable), ForwardFeed, unexposed HybridProgression. Progression weights e.g. Malphas 65, Flying Armor 75,
Galamoth 6. Then 12 decoy souls, then a 20-tier treasure pool placed best-first onto locations weighted
`trunc(100*(depth+1)^w)`. VERIFIED: `$DS/docs/re/fuse-logic.md:397-633`.

---

## 2. How Fuse patches the ROM

### 2.1 Pipeline and seed

* Seed: signed int32; RNG = `scala.util.Random(new java.util.Random(seed))`, **one stream** for all 47+ stages, so any
  stage that draws differently shifts all later ones. RNG consumption order:
  `$DS/docs/re/fuse-logic.md:893-929`. Second RNG only for the naming-screen checksum markers. VERIFIED:
  `$DS/docs/re/fuse-pipeline.md:209-235`.
* Share link: `?seed=<n>&v=20260913&key=value&...`, no percent-decoding; unknown values fall back to default; Obscure
  options appear only when non-default. VERIFIED: `$DS/docs/re/fuse-pipeline.md:100-118`.
* Stage order of `Randomizer.randomize` (`ne`, pretty 1931-5309): clone ROM, seed, allocator, Dracula souls, area
  rando, boss shuffle, Grahm objectives, enemy rando, soulGuaren, door rando, router, item pool, **write placements**,
  soul shuffle, Grahm patch, starting soul, CharInit hook, shop, enemy drops, anti-manip, starting equipment, room
  patches, ..., fixes, palette, music, ChecksumDisplay last. Table: `$DS/docs/re/fuse-pipeline.md:256-312`. VERIFIED.
* "Anti-manip": random u32 written to `0x080041A4` (INFERRED: the game's boot RNG seed literal).
  `$DS/docs/re/fuse-pipeline.md:25,223`.
* Name-entry "checksum markers": 12 (x,y) pairs at `0x08701400` from a hash of the output ROM, drawn on the naming
  screen through a hook at `0x080064E8`. This is how racers compare ROMs. `$DS/docs/re/fuse-pipeline.md:225-234`. VERIFIED code.

### 2.2 Write primitives

| Primitive | Detail |
|---|---|
| Rebase | every hard-coded address goes through `rebase.w(addr)` (identity unless a relink set is loaded) |
| Direct writes | u8/u16/u32 LE (`hs.Zc/Qe/Eb`) |
| Thumb assembler | in-bundle `armthumb.ArmContext`; hook stub `ldr rX,[pc,#0]; bx rX; .word code+1` (8 B if 4-aligned, 10 B otherwise; some use `mov pc,rX`); 202 distinct assembled blocks, 55 hook sites at vanilla addresses across 136 traced configs |
| AppendLink | links Fuse's own GCC 14.2.1 `-mthumb -O1` ELF objects (m17-m23) into free space without moving anything; `append redirect ADDR Rn` writes a long jump at the vanilla function |
| ReplaceLink | user relink patches only (`.o`/`.tar`): re-lays the whole ROM |
| IPS | user patches before/after randomizing; IPS only, no BPS/UPS |

VERIFIED: `$DS/docs/re/fuse-patches.md:12-23,36-45,267-299`.

### 2.3 Free space owned by Fuse (all fixed; Fuse never checks it is empty)

Vanilla data ends at `0x086511E8`. VERIFIED table `$DS/docs/re/fuse-patches.md:47-86`; summary:

| Range | Use |
|---|---|
| `0x086511E8`-`0x086511FF` | unused by Fuse (24 B); ReplaceLink appends its symbol lists here |
| `0x08651200`-`0x086FEFFF` | Double Chaos relocated entity lists (`chaos=Double`) |
| `0x086FF000`-`0x0870EFFF` | 24 fixed per-feature slots (StartTeleport `0x086FF000`, ShopSouls `0x08700000`, CharInitHook `0x08700C00`, RequireAllSouls `0x08701000`, ChecksumDisplay `0x08701400`, WrongWarpReset `0x08701800`, PickupsEncode `0x08702000`, MajorCounter `0x08702400`, BaloreKnockback `0x08702800`, EnemyGuarenteeSoul `0x08702C00`, enemy name strings `0x08704000`, Grahm objectives `0x08708000`, ChaosEyeRespawn `0x0870A400`, HidePickups `0x0870A800`, WoodenDoorFailsafe `0x0870AC00`, BuerBaelFix `0x0870AE00`, DropOnceOnly `0x0870B000`, BonePillarFix `0x0870B200`, MinotaurFix `0x0870B400`, FlameSpawnFix `0x0870B600`, GraphicsAllocFixes `0x0870B800`, LevelExperiance `0x0870D000`, TempHitboxFix `0x0870DC00`, weapon names `0x0870E000`) |
| `0x0870F000`-`0x087ABFFF` | `gbautils.RomAllocator(0x0870F000, 0x9D000)`; contents move with options; observed end `0x0870F38C` (CopperSoul2026, 20260913) |
| `0x087AC000`+ | not written by Fuse (CopperSoul QoL data starts here) |

Machine-readable: `$DS/docs/re/fuse-rom-usage.json` (34,068 patched ranges; regenerated from the real ROM with the
20260913 bundle over 137 configurations, meta in the file). VERIFIED (python read).

### 2.4 Tables and code it rewrites (selected; full catalogue `$DS/docs/re/fuse-patches.md:88-266`)

| What | Address / layout | Notes |
|---|---|---|
| Item placement | 118 room entities (12-byte records): `+6` u8 := item type, `+10` u16 := item index; if `+5` (entity kind) ≠ 4 (pickup) set it to 4 and `+8` := pickup flag from pool 160..191 | real ROM: 115 of 118 are already pickups, 2 kind-2 and 1 kind-3 entities are converted (`$DS/docs/re/golden/rom-facts.json` `facts.itemLocations`) |
| Room entity list | room `+20` → 12-byte records `x,y,+4 ordinal,+5 kind (1 enemy, 4 pickup),+6 subtype,+7,+8 param1,+10 param2`, terminator x=y=0x7FFF | `$DS/docs/re/fuse-logic.md:935-937` |
| Room header | `+8` layers, `+16` gfx/palette list, `+20` entities, `+24` door array, `+28` door count, `+34` map position | `:937` |
| Door record | 16 B: `+0` u32 destination room, `+4` s8 screen x (−1 = left edge), `+5` s8 screen y, `+6/+8/+10/+12` u16 (INFERRED destination position/camera) | `:938` |
| Map cell → area | `0x08116650`, u16 per cell `(area<<6)|sub`, index `x+64*y` | `:939` |
| Enemy data | `0x080E9644`, 36 B × 113: drops `+8/+10`, HP `+12`, soul rarity `+18`, ATK `+19`, DEF `+20`, soul type−5 `+23`, soul index `+24`, weak `+26`, resist `+28` | `:940` |
| Consumables / weapons / armor | `0x08505B3C` (16 B), `0x08505D3C` (28 B × 59), `0x085063B0` (20 B × 45) | `:941-943` |
| String table | `0x08506B38` (strings `[1,0]...[6,10]`; #123+i weapon text, #374-376 Graham book texts, #605+i enemy names) | `:945` |
| Shop | item table `0x085269FC` (130 × 4 B, BE u16), stock lists `0x08526C04..`, pointer table `0x08526C68` | `:946-947` |
| Song table | `0x0827CD38` (MP2K, 8 B per song) | `:948` |
| Starting gear / soul | `0x08014576`/`0x08014610` weapon, `0x0801457E`/`0x08014614` armor, `0x0805D006`/`0x0805D014` soul | `:949-950` |
| Graham check | `0x080D4CEA`-`0x080D4D1C` | `:951` |
| New-game init hook | `0x080145E4` → `0x08700C00`, writes RAM `0x02000340` flags, `0x0201331C` red souls, `0x02013290` gold, `0x020132EF+i` armor, `0x02013392` ability souls, `0x0201336E` yellow souls | `$DS/docs/re/fuse-patches.md:139` |

RAM addresses Fuse's generated code uses (meanings INFERRED by diamondsoul): `0x0200037E` boss-defeated flags,
`0x0201331C` red soul bits (4 bits per soul), `0x02013354` blue, `0x0201336E` yellow, `0x02013392` ability souls,
`0x020132B4+i` weapon inventory, `0x020132EF+i` armor inventory, `0x02013290` gold. `$DS/docs/re/fuse-logic.md:957`.

### 2.5 How items, souls and enemies are placed

* **Items/souls at locations:** router places progression; 12 decoy souls (4 rounds red/blue/yellow) at uniformly
  random free locations; remaining `118 − N` locations get the tiered pool weighted by location depth. Souls are
  placed as ordinary item codes (type 5-8) in pickup entities, so a pickup can be a soul. VERIFIED:
  `$DS/docs/re/fuse-logic.md:558-633`.
* **Enemy souls:** `souldrop=Random` swaps soul bytes `+23/+24` between enemies 0..109 (Fisher-Yates), enemies
  110-112 untouched; Dracula soul drop rarity is improved. `:756-764`.
* **Enemy item drops:** always reshuffled; encoded drop `1-32` consumable, `33-91` weapon, `92-136` armor. `:766-773`.
* **Enemy rando:** BFS over rooms from `0x0850EF9C` and `0x0852320C`; each distinct enemy id in a room is mapped to
  a random id in `[id−minus, id+plus] ∩ [0,106)` with blacklists (`yD = {3,33,40,54,60,69,81,106-112}`; ids
  `1,14,20,44,57` only swap among themselves; stackable limits for `8`, `65`), entity params rewritten per id.
  Real ROM: 339 rooms, 833 enemy entities, 793 randomizable, 725 doors. VERIFIED:
  `$DS/docs/re/fuse-logic.md:724-745`, `$DS/docs/re/golden/rom-facts.json` `facts.enemyRandoGraph`.
* **Area rando:** 34 door definitions in 14 areas (`et().qD`, door + partner record addresses, Lite tier 0-4);
  spanning tree from `inner_corridor`, then random pairing; writes door fields `+0,+6,+8,+10,+12` (keeps screen
  position `+4/+5`); logic gets per-area requirement alternatives. Door rando: BFS pairs all left/right edge doors and
  swaps record contents, no logic. Boss shuffle: 6 dead-end boss rooms swap door records. VERIFIED:
  `$DS/docs/re/fuse-logic.md:637-721`.

### 2.6 Relink system (Fuse's "GBA Re-link Patching")

* Two linkers: AppendLink (built-ins, nothing moves) and ReplaceLink (user objects; re-lays code
  `[0x080000C0,0x080E0334)` and data `[0x080E0334,0x086511E8)`, rewrites every pointer in addrlist-b, every BL in
  addrlist-a and one ARM branch at `0x080E0330`; output 8/16/32 MiB). `#ident` commands: `code/data append|insert|replace`,
  `delete`, `hook`, `retarget`, `list create/add`, `shared`, `removable`, `append redirect`. Symbols `_thumb_XXXXXXXX`,
  `_rom_XXXXXXXX`, `_arm_XXXXXXXX` name vanilla addresses. Only `R_ARM_ABS32` and `R_ARM_THM_CALL` relocations; no
  `.data` (mutable) sections; `.bss` never placed. VERIFIED: `$DS/docs/re/fuse-patches.md:285-417`.
* fusecv's SDK readme (`$DS/research/sdk/readme.txt`) recommends `arm-none-eabi-gcc -mcpu=arm7tdmi -mtune=arm7tdmi
  --data-sections -mthumb -mthumb-interwork -O1` (GCC 14.2.rel1). VERIFIED.
* addrlist-a = 22,896 BL sites `0x080001FE`-`0x080E030C`; addrlist-b = 36,384 pointer locations
  `0x080001EC`-`0x08651154` (10,231 in literal pools, 26,153 in data). Sorted unique uppercase hex. Byte-identical in
  20260531 and 20260913. VERIFIED: `$DS/docs/re/fuse-patches.md:409-417`, `$DS/vendor/fuse/relink-data/manifest.json`.
* Known latent bug: appended relink data collides with Double Chaos free space after 24 bytes. `$DS/docs/re/fuse-patches.md:22,403-407`.

---

## 3. What diamondsoul adds on top

Pipeline (`generateCombined`): identify ROM (CRC32 `35536183` + Fuse checksum) → QoL then Fuse (default) or Fuse then
QoL → palette merge → DiamondSoul last → marker re-stamp. Relink objects are refused together with QoL, palette or
DiamondSoul (all use fixed addresses). VERIFIED: `$DS/docs/ARCHITECTURE.md:84-106`.

| Layer | Source | Who owns the code | What it changes in the ROM | How |
|---|---|---|---|---|
| Fuse adapter | `$DS/src/engines/fuse/` (`index.ts` 393 lines, `bundle.ts`, `scope.ts`, `xml-lite.ts`, worker) | diamondsoul (adapter); fusecv (bundle) | whatever Fuse writes; nothing more | runs the pinned bundle in an isolated global, mirrors the Randomize click; byte-identical to the original (golden SHA-1s) |
| Relinker port | `$DS/src/engines/fuse/relink/` (~1,700 lines TS) | diamondsoul | re-laid ROM for user `.o/.tar` | TypeScript port of ReplaceLink, byte-identical to the original UI path (`$DS/docs/RELINK.md`) |
| QoL engine | `$DS/src/engines/qol/` + `$DS/vendor/qol/*.json` | diamondsoul code; templates are dacoyaqi's bytes extracted from the CopperSoul QoL bundle (sha256 `2a3abb45...3b7d`) | 22 features (mute BGM, play as Shanoa, starting stats, suspend, Doppelganger, auto-equip, bans, gear reset at boss kill, save-heal limits, in-game tracker, Weapon Box, all bosses, Mina/Hammer limits, down-to-save, softcore, HoD quicksave); banner at `0x087AC000` + pointer `0x08507888` always | two bump allocators: **code at `0x08113DF0`** (unused German bestiary text in the USA ROM; observed to `0x08114B1E`) and **data at `0x087AC000`** (observed to `0x087AD9EB`); BL hooks into allocated code | `$DS/docs/QOL-ENGINE.md:24-103`, `$DS/docs/re/qol-engine.md:39,150-153` |
| Palette | `$DS/src/engines/palette/` + `$DS/vendor/palettes/` | diamondsoul code; patches are JonataGuitar's (BPS v1.0) / Masked Dedede's (IPS + 50 sprite-sheet edits) | palette lists, 50 LZ77 sprite sheets | applies the mod to the clean ROM, then merges only 16-bit colors no other stage touched; own BPS/IPS/LZ77 code | `$DS/docs/PALETTES.md:1-40`, `$DS/docs/ARCHITECTURE.md:26,91-97` |
| DiamondSoul layer | `$DS/src/engines/diamond/`, `$DS/src-asm/diamond/`, `$DS/src/core/diamond/` | diamondsoul (own Thumb asm), except `roomEffects` (port of Xanthus's Reprise modifiers, no licence, permission recorded) and Kaizo Graham (fusecv's objects linked unchanged) | boss-fight mods (Spiral DVD Chaos, desperation snake, enemy speed, boss challenges, double bosses, Headhunter all forms, Death sickles, Legion corpses, second Julius, weapon/armor per boss kill, curse damage, Scimitar curse, JB-X, Kaizo Graham, boss gym) | see below |

**DiamondSoul engine mechanics** (VERIFIED: `$DS/docs/DIAMONDSOUL-DESIGN.md:155-280,774-892`):

* Fixed 128 KiB ROM block `0x087B0000`-`0x087CFFFF` (verified zero in the clean ROM), fixed per-module slots; header
  at `0x087B0000` (`DSOUL` signature, layout version, mod bitfield, settings hash, credit pointer); credit text slot
  `0x087BC000`. Leaves `0x087D0000+` free for Xanthus's XanHooks / Reprise conventions.
* Frame dispatcher: replaces the HP-display entity's update literal `0x08043104` (vanilla `0x0804306D`) with
  `ds_dispatch|1`; runs a 16-entry hook table every frame inside `UpdateEntities` slot 0x16. Input-lock stamp stub at
  `0x080009A0`.
* BL trampolines in the end of the unused **French string block** `0x08107530`-`0x081075BF` (BL-reachable from
  vanilla code, since `0x087Bxxxx` is beyond ±4 MiB). DS code calls vanilla via veneers.
* EWRAM state block `0x0203F000`-`0x0203F7FF` (free at run time INFERRED; no code literal above `0x02037B78`).
* Own RNG: mulberry32 seeded by FNV-1a of `"DiamondSoul/<tag>/<Fuse seed>"`, one stream per mod; Fuse's stream is
  never touched.
* Writer refuses writes outside `layout.json`, checks the expected vanilla instruction (`.expect` in asm source) at
  every site, checks the DS block is zero and no third-party frame hook exists; `ds-alloc-check.mjs` checks the map
  against all 34k Fuse write ranges and all QoL variants.
* Templates: `node tools/build-diamond.mjs` assembles `src-asm/diamond` with armips (local `$DS/.tools/armips/v0.11.0`)
  into JSON templates with relocation holes; the browser never assembles.
* Fixed-address relink adapter (`$DS/src/engines/diamond/relinkAdapter/`, ~1,460 lines): links relink objects into
  a region without moving anything, emulating `hook`/`code replace` with redirect stubs plus thunks that replay
  displaced instructions. `$DS/docs/DIAMONDSOUL.md:2704-2756`.
* Headless test emulator: mGBA built from the pinned official source (`$DS/.tools/mgba/0.10.5`), Lua scenarios under
  `$DS/tools/emu/`. `$DS/docs/ARCHITECTURE.md:57,135`.

Free-space picture of a full diamondsoul output (VERIFIED from the above):
Fuse `0x08651200`-`0x087ABFFF`; QoL data `0x087AC000`-~`0x087AD9EB`, QoL code `0x08113DF0`-~`0x08114B1E`;
DiamondSoul `0x087B0000`-`0x087CFFFF`; trampolines `0x08107530`-`0x081075BF`; free (INFERRED) `0x087D0000`-`0x087FFFFF`
modulo Xanthus conventions, and `0x08652000`-`0x086FEFFF` when Double Chaos is off.

---

## 4. Building the Aria side of the new randomizer on Fuse or diamondsoul

### 4.1 Structural obstacles

| Obstacle | Detail | Tag |
|---|---|---|
| Closed, minified source | Scala.js fullOpt, short identifiers renamed between builds (20260531 → 20260913 renamed nearly all; `se`, `Gc` reused with new meanings). diamondsoul maintains a 16-step update procedure just to keep calling it | VERIFIED `$DS/docs/FUSE-ENGINE.md:96-117,119-247` |
| No licence | only a second-hand, unquoted permission for diamondsoul's public site | VERIFIED `$DS/vendor/PERMISSIONS.json:5-29` |
| Single global RNG stream, hard-coded stage order | any new stage shifts every later roll; Fuse seed compatibility would be lost the moment logic changes | VERIFIED `$DS/docs/re/fuse-logic.md:893-896` |
| Fixed absolute addresses everywhere | all Fuse constants assume Aria at `0x08000000` (with relink rebasing as the only exception) | VERIFIED `$DS/docs/re/fuse-patches.md:36-45` |
| 8 MiB input normalisation | Fuse truncates/pads input to 8 MiB; a combined ROM cannot be fed to it as is | VERIFIED `$DS/docs/re/fuse-pipeline.md:21` |
| Item model | item types 1-8 only; no "foreign item" type; souls live in RAM bitfields | VERIFIED `$DS/docs/re/fuse-logic.md:20,957` |
| Logic model | items→skills rules are hard-coded in `Skills$.go`; graph files are embedded in the bundle | VERIFIED `:207-238`, `$DS/docs/FUSE-ENGINE.md:88-94` |

**Conclusion (INFERRED):** the Aria side should be a **new randomizer** (own code, own seed format) that reuses
Fuse's *documented knowledge*. Running Fuse's bundle as a black box first and then post-processing (diamondsoul's
approach) is possible only for an "Aria-only stage" and would still leave Fuse's own logic unaware of Samus,
foreign items and cross-game doors. diamondsoul's *patterns* (allocation map, expect-checked writer, template build,
golden/oracle tests, headless mGBA) transfer well and are the lead's own code.

### 4.2 (a) Placing foreign items (a Fusion ability found in the castle)

What exists: location = pickup entity (12 B) with `+6` type, `+10` index, `+8` pickup flag; Fuse converts non-pickup
entities and assigns flags from the 160..191 pool (32 spare flags, 3 used on the real ROM). VERIFIED
`$DS/docs/re/fuse-logic.md:631-633`, `$DS/docs/re/golden/rom-facts.json`.

What would be needed (INFERRED):
* A new item type (e.g. type 9) or a reserved index range of an existing type, plus a hook in Aria's pickup collect
  path that, for that type, sets a bit in a shared cross-game inventory (RAM or SRAM area both games' code can read)
  and shows a message/icon instead of calling the vanilla handler. The pickup-handling code was not located in this
  tree; Fuse hooks related to pickups are at `0x0800F238` / `0x0800F346` / `0x0800F36C` / `0x0800F6E0` / `0x080448DA`
  (PickupReserveSlots, PickupsEncode) and `0x08044174` (HidePickups icon) and are good starting points.
  `$DS/docs/re/fuse-patches.md:130,155,161`.
* Icons: item icons come from the pointer table `0x084F1060` (64 per sheet, 16×16 4bpp); a Fusion item icon would
  need new tiles. `$DS/docs/re/fuse-logic.md:944`.
* Pickup flags: the 32-entry pool (160..191) is Fuse's convention; a new randomizer can choose its own range but
  must keep flags unique per location (flag bitfield `0x02000360`, INFERRED from the m20 description,
  `$DS/docs/re/fuse-patches.md:276`).
* Logic: foreign items must map into the skill layer (4.5).

### 4.3 (b) Connecting rooms/areas to the other game through transitions

What exists: door records are 16-byte entries in the room's door array (`+0` u32 destination room pointer);
Fuse's area rando table lists 34 inter-area door records with their vanilla partners and tiers; door rando shows how
to find all left/right edge transitions by BFS. VERIFIED `$DS/docs/re/fuse-logic.md:637-702,938`.
What would be needed (INFERRED): a destination value that the door-transition code recognises as "switch game"
(for example a sentinel room pointer to a dummy room whose load hook triggers the game switch), plus saving the
Aria state and entering Fusion at a chosen door. The Aria door-transition routine itself is not documented in the
Fuse docs; diamondsoul's JB-X work documents the room-load site `LoadRoomEntities` end at `0x0800F71C`
(`$DS/docs/DIAMONDSOUL-DESIGN.md:854`) and `TeleportPlayer` usage (`:68`), which are candidate entry points. The
`StartTeleport` feature (`0x08000220` hook → `0x086FF000`) is an existing example of forcing a room change from code
(`$DS/docs/re/fuse-patches.md:149`). Logic: area-rando already composes per-area requirement alternatives from door
pairs (`:683-688`), which generalises to cross-game edges.

### 4.4 (c) Enemy randomization

Fuse's enemy rando only permutes Aria enemy ids within Aria rooms (ids `0..105`, blacklists, per-id param rules).
VERIFIED `$DS/docs/re/fuse-logic.md:726-745`. Cross-game enemies (Fusion X-parasites in the castle) would require
porting enemy AI, graphics and palettes between engines, which Fuse does nothing toward (INFERRED). Within-game
shuffles can reuse Fuse's rules (blacklist, stackable limits, parameter fix-ups) as a reference. diamondsoul's
`ds_spawn` (`Load_Entity 0x0800F1FD` on a 12-byte record built in RAM) shows how to spawn an Aria entity from code
(`$DS/docs/DIAMONDSOUL-DESIGN.md:221-226`).

### 4.5 (d) Logic that depends on the played character

Fuse has no character concept (QoL's "play as Shanoa" is a separate cosmetic/moveset patch, not modelled in logic;
`$DS/docs/QOL-ENGINE.md:55,78`). VERIFIED. But Fuse's graph logic already separates **items → skills → edges**:
edges require abstract skills (`fly`, `dj`, `slide`, `swim`, `br_fl`, `wtr_high`, ...), and skills are derived by a
rule table with difficulty flags. INFERRED design consequence: a character-dependent logic can keep the graphs and
replace the rule table with one per character (Soma: `Skills$.go` rules; Samus: e.g. Space Jump → `fly`, Speed
Booster/Screw Attack → break-block skills), or add a character flag (`f:soma` / `f:samus`) on edges that only one
moveset can traverse. The 13 graphml files are fusecv's data (embedded in the bundle, extracted to
`$DS/research/fuse-data/m04.graphml`-`m16.graphml`) and are not licensed for reuse.

### 4.6 What diamondsoul's engine layer offers for this

Reusable (the lead's own code): Fuse adapter pattern (black-box run + accessor), the relink port, the fixed-address
relink adapter (link C objects without moving the ROM), the DiamondSoul writer/allocation-map/pre-check design, the
armips template pipeline, the ChecksumDisplay port, mGBA headless harness, the golden/oracle test discipline.
Not reusable without permission: Fuse bundle and data, QoL templates (dacoyaqi), Xanthus-derived room effects,
fusecv's Kaizo Graham objects, palette patches.

---

## 5. Aria progression inventory and location pool (as Fuse models it)

### 5.1 Progression items

See the table in 1.4 (18 tokens). Weights for placement order (v2 and classic routers): Giant Bat 7, Hippogryph 7,
Malphas 65, Skeleton Blaze 30, Gravekeeper 25, Panther 10, Flying Armor 75, Undine 20, Skula 20, Rush 15, Kicker 20,
Galamoth 6, Book 1/2/3 8 each. VERIFIED `$DS/docs/re/fuse-logic.md:423-435`.

Ranges Fuse uses for souls (VERIFIED `$DS/docs/re/fuse-logic.md:160,564,602`): red `0x501`-`0x537` (55),
blue `0x601`-`0x618` (24), yellow `0x701`-`0x723` (35), grey `0x801`-`0x806` (6). Names by index, from the QoL
bundle's enum (`$DS/docs/re/qol-blobs/enums.json`, index = low byte of the code; VERIFIED python read):

* **Red (bullet) 1-55:** Winged Skeleton, Bat, Skeleton, Merman, Axe Armor, Skull Archer, Killer Fish, Blue Crow,
  Zombie Soldier, Ghost, Siren, Tiny Devil, Durga, Rock Armor, Student Witch, Arachne, Fleaman, Evil Butcher, Waiter
  Skeleton, Altair, Mudman, Cockatrice, Werewolf, Harpy, Une, Needles, Man-Eater, Ukoback, Fish Head, Disc Armor,
  Nightmare, Slime, Dryad, Ripper, Werejaguar, Weretiger, Biphron, Mandragora, Beam Skeleton, Skull Millione, Giant
  Skeleton, Gladiator, Demon Lord, Flame Demon, Lightning Doll, Valkyrie, Bomber Armor, Red Minotaur, Legion, Balore,
  Killer Doll, Nemesis, Killer Mantle, Kyoma Demon, Chronomage.
* **Blue (guardian) 1-24:** Flying Armor, Giant Bat, Black Panther, Buer, Witch, Giant Ghost, Final Guard, Great
  Armor, Catoblepas, Bone Pillar, Cagnazzo, Big Golem, Shadow Knight, Creaking Skull, Medusa Head, Persephone, Alura
  Une, Devil, Manticore, Curly, Sky Fish, Imp, Alastor, Death.
* **Yellow (enchanted) 1-35:** Undine, Skula, Zombie Officer, Iron Golem, Dead Warrior, Peeping Eye, Succubus, Flesh
  Golem, Tsuchinoko, Giant Worm, Wooden Golem, Zombie, Lubicant, Headhunter, Basilisk, Erinys, Mimic, Arc Demon,
  Poison Worm, Ectoplasm, Gargoyle, Skeleton Knight, Minotaur, Golem, Triton, White Dragon, Quezlcoatl, Gorgon, Dead
  Crusader, Red Crow, Lilith, Bael, Stolas, Ghost Dancer, Gremlin.
* **Grey (ability) 1-6:** Gravekeeper, Skeleton Blaze, Malphas, Kicker Skeleton, Hippogryph, Galamoth
  (`$DS/docs/re/fuse-logic.md:123-128`).
* **Key items:** Ancient Books 1-3 (`0x21a`-`0x21c`), Skull Key `0x219`, Castle Maps 1-3 `0x21d`-`0x21f`
  (`$DS/docs/re/fuse-logic.md:129,596`).

Starting soul candidates (25 red): `$DS/docs/re/fuse-logic.md:818`. Treasure-pool tiers for every non-progression
item (money `0x100`-`0x106`, consumables `0x200`-`0x218`, weapons `0x300`-`0x33a`, armor/accessories
`0x400`-`0x42c`): `$DS/docs/re/fuse-logic.md:569-598`.

### 5.2 Location pool

118 locations `item_00`-`item_75`, each with the room-entity address, area, graph node, Fuse label, normal and hard
requirements and area-rando override: **full table at `$DS/docs/re/fuse-logic.md:272-391`** (VERIFIED there by
runtime dump). Per area (graph inventory `:176-191`): InnerCorridor 20, Chapel 12, Study 11, DanceHall 9 (+1 candle),
InnerQuarters 8, FloatingGardens 6, ClockTower 5, Reservoir 21 (incl. EasternReservoir), Cemetary 4, Arena 8,
TopFloor 9, Forbidden 2, Chaotic 3. Real ROM: 115 are pickup entities, 3 are other entity kinds converted by Fuse.
Area enum (14): InnerCorridor, Chapel, Study, DanceHall, InnerQuarters, FloatingGardens, ClockTower, Reservoir, Arena,
TopFloor, Forbidden, Chaotic, Cemetary, EasternReservoir (`:49`). Vanilla inter-area door pairs (17 + Chaotic link):
`:266`. Location depth weights at default `weight=2.5`: `:610-629`.

Not modelled as locations by Fuse: enemy soul drops (shuffled separately), enemy item drops, shop stock.

---

## What this means for the new project

1. **Write a new Aria randomizer core; do not fork Fuse.** Copy the *model* (locations, tokens, skills, flags,
   triggers, depth weighting) into our own data files written in our own format, ideally re-derived from the ROM and
   our own play knowledge where licensing is unclear. Ask fusecv before copying graphml/DSL data or relink lists
   verbatim. (INFERRED recommendation.)
2. **Use the skill layer for two characters.** Keep "items → skills → map edges"; give each character its own
   derivation rules and add character flags on edges. Foreign items become new tokens that feed the same skills.
3. **Combined ROM layout:** Fuse and diamondsoul assume Aria at `0x08000000` and use `0x08651200`-`0x087CFFFF`.
   If Aria stays at the ROM base, Fusion must move; if Aria moves, the BL/pointer site lists from Fuse's relink data
   are the most complete pointer map available (INFERRED; needs fusecv's permission and a validation pass for pointers
   outside the lists, e.g. computed or compressed ones).
4. **Do not stack on Fuse's output** if Aria will be relocated or extended: Fuse's free space, hook sites and
   allocator are only valid at the original base. A clean design owns its free-space map from the start (Aria has
   ~1.7 MiB after `0x086511E8` inside 8 MiB; the French string block and German bestiary text are known BL-reachable
   donor areas in the USA ROM).
5. **Adopt diamondsoul's safety practices:** an allocation map, expect-checked hook sites, deterministic per-feature
   RNG streams that never shift other features, oracle and golden-hash tests, a headless mGBA runner.
6. **Seed/link compatibility with Fuse is not a goal worth keeping** (a single java.util.Random stream with fixed
   stage order); define our own seed and settings encoding.

## Open questions

1. Licence/permission: will fusecv allow reuse of the location table, DSL/graphml logic and the relink BL/pointer
   lists in a different project (the recorded permission covers diamondsoul's public site only, second-hand)?
2. Are the relink lists complete enough to relocate Aria to a non-zero ROM base (pointers built at run time, pointers
   inside compressed data, ARM code in IWRAM, `0x080E0330` style ARM branches)? fusecv's readme says they were found
   by a tool plus manual checks; diamondsoul only verified them within the relink use case.
3. Where is Aria's pickup-collect routine and the door-transition routine (needed for foreign items and game
   switching)? Not documented in the Fuse docs; check `$DS/docs/re/diamond/aos-kb.md` and
   `$DS/docs/re/diamond/aos-symbols.json` (Xanthus-derived labels, private).
4. Which 3 of the 118 locations are not pickup entities in the real ROM (kind 2 ×2, kind 3 ×1), and what are they
   (likely candles or boss soul drops)? `$DS/docs/re/golden/rom-facts.json` gives only the histogram.
5. Is the EWRAM range `0x0203F000`-`0x0203F7FF` really free in Aria at run time (diamondsoul marks it INFERRED), and
   could it host a cross-game state block?
6. Does a combined ROM need Fuse's always-on vanilla crash fixes (Buer/Bael, Bone Pillar, Minotaur, graphics-slot
   leaks, Nemesis, Disc Armor)? They are behaviourally documented in `$DS/docs/re/fuse-patches.md:92-118,503-516` and
   could be re-implemented independently.
