# M15 lane PA: the castle, Samus and the saves (the playtest batch after R2, 2026-11-22)

The lead's notes of 2026-11-22 (`00-lead-directives.md`, "three answers (batch 2 merged), the playtest notes of R2's
seed, and 'swap anywhere'") that this lane answers:

1. "I saved as Samus in the post creaking skull save, and the graphics broke. I then saved again with the broken
   graphics and it crashed", and "I saved as Soma in the final save in the corridor and graphics broke".
2. "The game crashed when I killed an Arc demon in the top galamoth room with Screw Attack", and "Tried to screw attack
   the spinning disc in the manticore room and crashed the game".
3. "Make Aria bosses immune to Screw Attack, except for the first 4 mob enemies (Creaking Skull, Manticore, Great
   Armor, Big Golem)."
4. "I'm still having a bit of lag as Samus in the castle especially as Samus in the big rooms".

Everything ran in mGBA 0.10.5 with its HLE BIOS, through `tools/sram_trace.py`, on the demo images of this branch
(`make demo`, `make demo-mars`) and on the randomizer image of seed 1 (`make rando-bundle`, `python3 -m tools.rando
patch --seed 1`; after batch 3 its code is AOF1-8C6LNtSprtVRMrawSFSKBQA, not the lead's AOF1-Q3qLNtSprtVRMjewNFKKBQA,
because batch 3 changed the data version). Nothing ran on hardware. Addresses are vanilla unless marked. Claims are
tagged **VERIFIED** (measured or read here, with the method), **INFERRED** or **ASSUMED**.

## 1. A save at a castle statue broke the room's graphics, and a second save hung

**Reproduced.** The Castle Corridor's save rooms are 00-36, 00-14 (beyond the Creaking Skull's 00-10 and 00-35: the
lead's "post creaking skull save") and 00-31 (the last one) (`tools/rando/logic/data/aria-saves.json`).
`tools/spikes/pa-castle/statue_twice.py` takes the demo image to a save room by Aria's room request, walks to the statue
and saves three times (as Soma, or as Samus after the statue's Swap). On the old code, after the first save the room's
background is gone (a dark field with a few stray tiles), as Soma and as Samus, in 00-14, 00-31 **and 00-36** (every
statue: `swap-statue` saves there but never judged the picture). The second save leaves the statue in state 21 with the
hero held (`gEwramData+0x42C`) for good: the lead's "crashed". The third UP opens nothing. VERIFIED (screenshots
`build/pa-castle/spike/statue-twice-*/`, looked at). With the swap rule `never` (the statue's own prompt) the room is
intact after a save. VERIFIED.

**Cause of the graphics.** The statue's own prompt (`sub_08054280`) sets the text engine's window to (0, 0, 0x29, 2)
and leaves it there; the statue then clears that window (`sub_08040FE0`) in its save path, its state 3 (No, our
Cancel) and its case 99. Lane S's dialogue (`src/aria/swap.c aria_swap_prompt`) drew its own boxes and then **put the
room's text state back**, whose window in a save room is the whole screen (0..40 by 0..20 cells from 0x06005000). The
statue's clears then wiped VRAM 0x06005000-0x0600CFFF, the room's BG tiles among it. VERIFIED: a diff of VRAM after a
save, vanilla prompt against ours (0x06007400-0x0600CC2F differ, ours zero); the tracer's `watch` on 0x06008800 caught
the zeros written by `sub_08040E90` called from `sub_08040FE0` in the save's frame and in case 99's; the text state read
before and after the prompt (`00500006 ... 0000 0000 2800 1400`). So Cancel broke the picture too. INFERRED from the
same clear in state 3, and VERIFIED by the check below (its Cancel step fails on the old code).

**Cause of the hang.** Lane S's case 99 (`aria_swap_keep`) keeps the statue for another save instead of retiring it,
but left the statue as the first save left it. The "saved" sequence waits on flags that the statue's two children
(update `sub_08055070`, made by `Object1CCreate`'s `sub_08054E38`) set in the statue: +0x31 in state 20, +0x32 and
+0x33 in state 21, started by the save's +0x24 bit 1; the children end with the first sequence. At the second save
+0x31..+0x33 were still set and no child was left, so state 21 stayed in its sub-state 0 for ever. VERIFIED (read in
`ref/cvaos` `code_08050A3C.s`; measured: after the first save no child is left, the statue's +0x16, +0x1C, +0x24,
+0x30..+0x33 differ from a fresh statue's, and the second save stops at state 21 with the hold 4).

**Fixed** (`src/aria/swap.c`):

- after drawing, the text engine's window and background colour are left as the statue's own prompt leaves them
  (`aria_text_bg(0)`, `aria_text_window(0, 0, 0x29, 2)`); the room's other text state is still put back;
- case 99 keeps the statue as `Object1CCreate` leaves it: +0x1C (its glow) 0, +0x24 bit 1 clear, +0x16 and
  +0x30..+0x33 0, and its two children made again by the create's own `sub_08054E38` (`symbols.txt`
  `aria_statue_children`).

After the fix: three saves as Soma in 00-14 and 00-31, and three as Samus in 00-14, each with the room intact, the
statue back in state 0 and the hold lifted; the same on the seed 1 image (three saves as Samus in 00-14). VERIFIED
(screenshots looked at; `statue_twice.py` with `IMG=build/rando/1/seed1.gba`).

**Check** `statue-twice-samus` (00-14, Samus after the statue's Swap) and `statue-twice-soma` (00-31): UP, B
(Cancel), then two saves. After each: the room's BG tiles (VRAM 0x06006800-0x0600DFFF) byte for byte as before the
first dialogue; at most 35 % of the picture below the HUD changed (the statue's flame alone changes up to 17 %; the
defect 89 to 93 %); the statue in state 0 with the hold lifted; the save count 1, then 2 (Cancel leaves it); the hero
walks afterwards. Breakages (`AOF_STATUE_MUTATE`), each run, each FAILS both checks (VERIFIED):

| Breakage | Define | Fails at |
|---|---|---|
| `room-window` | `ARIA_MUT_SWAP_ROOM_WINDOW` (the room's window put back, as before) | Cancel and both saves: the tiles changed, 89 % (Samus) and 93 % (Soma) of the picture |
| `stale-statue` | `ARIA_MUT_SWAP_STALE_STATUE` (the statue kept with its flags, as before) | the second save: state 21, the hold 4; the hero does not walk |

`swap-statue`, `swap-statue-mars` and `ship-landing` pass with the fix (VERIFIED).

## 2. The castle froze when Samus's Screw Attack met an Arc Demon or the spinning disc

**Reproduced** with `tools/spikes/pa-castle/screw.py` on the demo image (New as Soma, 00-14's statue, Swap; her Screw
Attack bit given; Aria's room request with the camera set; spin jumps at the target):

- 04-00, the top of the Inner Quarters (the Arc Demon, enemy 0x48; the room beside Chronomage's hall, which needs
  Galamoth's soul: the lead's "top galamoth room" is INFERRED to be it; Arc Demons are also placed in 07-19, 07-25 and
  08-10): the castle froze within two Screw Attacks: Aria's frame counter stood still (195 for 120 frames), the picture
  never changed again;
- 01-06, the Manticore's room: the spinning disc is special object 0x19 (`Object19Update`, two of them, moving); the
  third Screw Attack at it froze the castle the same way.

VERIFIED (both, several runs).

**Cause.** The castle runs in her OAM split (`src/samus/weapons.c` `sw_oam_iw`, ARM code in the Samus unit's IWRAM
range 0x03006400-0x03006F84) for ever: its live code differed from the image's copy in four bytes at
0x03006E60-0x03006E68, which turned the per-tile cell search's `cmp r1, #32` into a no-op, so a frame whose entries
took that path (a busy frame: 61 entries in her list) never left it. VERIFIED (the tracer's watch on the stack showed
one call storing its locals for ever; the IWRAM read back against `objcopy -j .iwram` of the unit's ELF).
**The writer** is the Soma unit's `soma_chg_drop` (round 6, lane C, `src/soma/charge.c`, its state `struct Chg` at
Fusion IWRAM 0x03006E60). Fusion's Samus update, which the Samus unit runs in the castle inside her IWRAM swap, is
routed through the Soma unit's `soma_update`; with Soma off it calls `soma_chg_drop` ("his charge is not hers"), and
in the castle 0x03006E60 is the Samus unit's own code. It wrote five bytes there the frame after her create, at every
boot of the castle with her (each crossing, each swap). VERIFIED (watch on 0x03006400-0x03006F84 from the swap on:
Aria's clear at start-up, the unit's copy, then `soma_chg_drop`'s stores at +0, +3, +1, +8, +4 and nothing else; the
crash is the same cause in both rooms: with the drop allowed again, both freeze; without it, neither does). Lane D met
this class of fault before (`src/soma/pickups.c` `on_station`, "her castle stopped within a second").

**Fixed** (`src/soma/soma.c`, the `!S.on` path of `soma_update`): the drop runs only on the station (REG_IME set: the
Samus unit runs her update with interrupts off, as `on_station` says). Afterwards the IWRAM range is untouched from her
arrival on, the Arc Demon dies to her Screw Attack and the disc takes 14 contacts with the castle running; the same on
the seed 1 image. VERIFIED.

**Checks** `samus-screw-arc` (04-00: the Arc Demon's HP set to 1 before each try, until it is gone) and
`samus-screw-disc` (01-06: six tries at a disc, then six at the Manticore, whose HP must fall, which is also note 3's
exemption): the castle never stops (Aria's frame counter moves on at least a third of the frames of each try and of the
120 after), and her IWRAM code reads as the image's copy at the end. Breakage `castle-drop`
(`SOMA_MUT_CHG_DROP_CASTLE`, the drop in the castle again): `samus-screw-arc` fails (37 game frames in 120, the IWRAM
differs), `samus-screw-disc` fails (0 game frames in a try), `samus-screw-bosses` fails (the IWRAM differs). VERIFIED.

**Seen on the way, not changed:**

- A screw hit takes far more than an Arc Demon has (500 HP to -227 in one contact) and its body stays alive for some
  frames at negative HP before its death runs. Aria's own; VERIFIED (measured), not a fault found.
- The unit's guard of its IWRAM image (`sm_iw_ready`) checks only the two sentinel words, so a write into the middle
  goes unseen. A checksum each frame would cost scanlines she does not have (section 4); the new checks hold the whole
  range against the image instead.
- Aria's room request into 04-01 at y 700 (camera 600) froze Aria on a black screen; at y 640 it does not. A camera
  past the room's end, which no door gives: an artifact of the probe, INFERRED.

### 2.1 The lead's second report (2026-11-23): not reproduced

The lead, on a seed from the page (m1 as of batch 6, which holds the fix above): "Arc Demon causes a crash when killed
with Screw Attack" and "Many Screw Attack multi hit kills in the castle causing crashes". Run on m1 at 51266aa merged
(e84dd9d), on seed 1 of `python3 -m tools.rando patch` (AOF1-4OKLNtSprtVRMk42MFOKBQA) with `tools/spikes/pa-castle/
screw.py` and `spree.py` (New as Soma, the statue's Swap, her Screw Attack; Aria's room request with the camera on the
spot):

| Run | Rooms | What | Result |
|---|---|---|---|
| `screw.py` | 04-00 | the Arc Demon, its HP as it is, 12 tries | dead in 5 tries; the castle ran on |
| `spree.py` | 04-00, 08-09, 04-01, 10-05, 07-25, 00-03 | spin jumps right and left, 600 frames a room | 2 Arc Demons and about 15 enemies killed, no stop (at most 2 frames in a row without Aria's frame counter moving) |
| `spree.py`, Aria's luck at its top | the same, 900 frames a room | kills roll their drops through lane D's code more often | the same, 15 rolls |
| `spree.py`, the Space Jump | 04-00, 07-19, 07-25, 08-10, 08-09, 00-03, 00-05 | space-jumping Screw Attacks across each room, 900 frames | 3 Arc Demons and about 30 enemies killed, 29 drop rolls, no stop |

Her IWRAM code read as the image's copy after every room, so the charge drop's fault is not back on this path (no
other writer there since the fix: the watch of section 2). VERIFIED. **Not reproduced.** What differs from the lead's
game and was not run: a New as Samus that reaches the castle by a crossing (here she comes in by the statue's swap;
both are a boot of Aria with her create, INFERRED to be the same for her IWRAM), the page's own bundle, her whole kit
(here only the Screw Attack and the Space Jump), the swap anywhere, and the lead's rooms.

**Seen:** her contact hit an enemy again while its HP was already below 0 (the Arc Demon from -70 to -298). Changed
in 2.2.

**Check** `samus-screw-spree` (`tools/emu_checks/samus_spree.py`): lane D's seed image (`drops.seed_build`, seed 1 of
the generator in its seed tables, the one item pool, both pickup tables, the bare MARS base); New as Soma, the swap,
her Screw Attack and Space Jump, Aria's luck at its top; 04-00 and 07-25 (an Arc Demon each), 08-09 and 00-03, 300
frames of space-jumping Screw Attacks each. Judged: no 60 frames in a row standing still and at least a third of
Aria's frames in each room, both Arc Demons dead, at least 10 contact hits and 4 drop rolls, her IWRAM code as the
image's copy. Measured: 13 hits, 4 rolls, both Arc Demons dead, the longest stand 2 frames. Breakage
`AOF_SPREE_MUTATE=castle-drop` (`SOMA_MUT_CHG_DROP_CASTLE`): fails (her IWRAM code differs from the image's copy; in
these four rooms no frame of hers took the broken path, so it did not freeze). VERIFIED.

**Asked:** the lead's save file from just before a crash, or the seed code, the starting hero and the room, would let
the crash be replayed exactly.

### 2.2 Her hits on dying enemies (the coordinating session's lead, 2026-11-23)

**What Aria does.** Aria's player attack reaches an enemy only through the enemy's own update calling Aria's collision
step (vanilla 0x080421AC; `m5-samus-castle.md` 30). A death changes the enemy's update to its death routine, which
sets +0x72 bit 2 ("the player's attack cannot reach me") in its first frame. Soma's weapon therefore never touches a
dying enemy (INFERRED from those reads and the measurement below).

**What hers did.** Her hit pass runs in her update, before the enemies' updates. In the frame after her kill, a body
already in its death routine was neither an enemy by `sf_enemy` (its update no longer its table's) nor gated by bit
2 yet, so the pass took it for an object with a hit handler and hit it again. Measured with
`tools/spikes/pa-castle/dying.py`: a zombie in 00-03 (update 0x0887A9ED) hit at HP -131, a frame after it died. The
Arc Demon was also hit again through its orbs (parts with HP 0 and a handler of their own, which pass a hit on to the
body): in 07-25 the demon went from -70 to -184 after its death. VERIFIED. Each kill still rolled its drops once in
these runs; whether some enemy's death routine breaks on a second hit is not shown. The coordinating session's
suspicion for the lead's crashes, INFERRED.

**Fixed** (`src/samus/weapons.c` `enemy_box`, which every weapon of hers asks): an entity whose HP is below 0 is
dying, and nothing of hers reaches it; nor a part (HP 0) whose body (+0x1C, an entity slot) has HP below 0. A part
with no HP of its own holds 0 and stays reachable while its body lives.

**Check** `samus-screw-spree`, extended: 00-03 (zombies), 04-00 and 07-25 (Arc Demons and their orbs), 07-19 (an Arc
Demon, Medusa Heads, Mermen), 10-05 (Fish Heads' pillars of parts, Harpies), 08-09 (the Arena). In 00-03 and 08-09
every enemy is left 1 HP every 4 frames, so the kills come one after another. Judged every frame, for every slot: no
entity loses HP while its HP is already below 0. Measured: none (14 contact hits, 6 drop rolls, the 07-25 Arc Demon
killed). Breakage `AOF_SPREE_MUTATE=hit-dying` (`SM_MUT_HIT_DYING`: both rules off): it fails (the 07-25 Arc Demon
from -70 to -184). VERIFIED.

### 2.3 The Creaking Skull's bones after its death (the lead, 2026-11-24)

The lead: "Creaking Skull's head is still shootable after death". Measured (`tools/spikes/pa-castle/skull.py`, the
demo image, 00-10, the body left 1 HP and shot): the body (slot 30, enemy 0x21) dies and its slot is emptied (update
0); its thirteen bones stay, each enemy 0x21 with HP 0, a hit handler and +0x1C on the body's emptied slot, and one of
them (+0x72 1, reachable) took 15 of her shots after the death. Section 2.2's rule followed a part to a body below 0
HP, not to an empty slot. **Fixed** (`weapons.c` `enemy_box`): a part whose body's slot is empty is not reached
either. **Check** `samus-skull-bones` (`tools/emu_checks/samus_spree.py`): the body dies to her shots and none hits
anything after; breakage `AOF_SPREE_MUTATE=hit-dying` fails it (12 shots on the bone). VERIFIED.

## 3. Aria's bosses immune to the Screw Attack, but the first four

Built in `src/samus/weapons.c` (`screw_boss_room`, `screw_immune`, the contact loop of `sw_hit_pass`):

- Aria's bosses are enemy ids 0x6A-0x70: Headhunter, Death, Legion, Balore, Julius, Graham, Chaos (the lead's
  diamondsoul `rom-facts.json` "bosses" and the enemy table's last seven; VERIFIED by reading). The lead's four
  exceptions are ordinary enemy ids (Creaking Skull 0x21, Manticore 0x36, Great Armor 0x3C, Big Golem 0x45), so they
  take it as before.
- A boss's parts carry its id (Death's scythe 0x6B; the Manticore's and the Arc Demon's parts their own ids;
  `tools/spikes/pa-castle/scan.py`, VERIFIED), and a part with no HP of its own hands a hit to its boss. So while a
  boss (an Aria enemy by its id's own update, id 0x6A or more) is in the pass, the Screw Attack (pose 30) reaches no
  entity with a boss's id and none with no HP.
- Unchanged: her shots, bombs and power bombs, the pseudo screw (the charged spin), the shinespark and the Speed
  Booster's contact, and her protection while she screws (the unit's `CONTACT_HOLD`: Aria's contact damage does not
  reach her in the Screw Attack, from any enemy, as before). See the questions.

**Check** `samus-screw-bosses` (06-07, Death's room: six spin jumps at his scythe): neither the scythe's HP (2000) nor
his body's (2444) moves, and at least three tries were Screw Attacks. Breakage `bosses` (`SM_MUT_SCREW_BOSSES`): the
scythe falls to -64 in two tries and is gone, and the check fails. `samus-screw-disc` holds the exemption: the
Manticore 190 -> killed by the Screw Attack. VERIFIED.

### 3.1 The lead's answer 8: every contact of hers, and a boss's touch hurts her

The lead (2026-11-22, `00-lead-directives.md`, answer 8, "Yes, Yes"): the same bosses are immune to the charged spin
(the pseudo screw), the shinespark and the Speed Booster too, and a boss's touch hurts Samus while she screws.

Built in `src/samus/weapons.c` (`sw_hit_pass`'s contact branch):

- **Every contact of hers.** While a boss is in the pass, the whole contact branch (the Screw Attack, pose 30; the
  shinespark, pose 36; the Speed Booster's flag; the pseudo screw) reaches no entity with a boss's id and none with no
  HP, as the Screw Attack alone did before. Her shots, bombs and power bombs are unchanged.
- **His touch.** In such a room her contact poses no longer hold Aria's invulnerability counter of the player up
  (`CONTACT_HOLD`, which kept Aria's `DamagePlayer` off her for any contact while she was in a damaging pose), so
  Aria's own collision step decides each touch, as it does for Soma. Outside a boss's room the hold is as before. A
  smaller enemy in a boss's room that she screws through can then touch her too (INFERRED; none was met).

**Check** `samus-screw-bosses`, extended (06-07, Death's room):

- six Screw Attacks at his scythe: neither HP moves, and his touch lands on her **on a frame that follows one in the
  Screw Attack's pose** (88 energy lost so; judged on such frames only, because his sickles hurt her between tries
  in any build);
- four pseudo screws (her Screw Attack taken off for them, her Charge Beam given, B held 80 frames and through a
  spin jump at him; her shots taken out each frame and the charge dropped before B is let go, so only her body can
  reach him; charge 64 and the spin's poses 0x0A/0x0B seen): neither HP moves;
- four Speed Booster runs (Fusion's flag, gSamusData+6, set each frame of a run at him): neither HP moves.

Breakages (`AOF_SCREW_MUTATE`; `AOF_SCREW_ONLY` runs one phase alone), each run, each FAILS (VERIFIED):

| Breakage | What fails |
|---|---|
| `bosses` (`SM_MUT_SCREW_BOSSES`: no immunity, the hold as before) | the scythe killed by the Screw Attack in two tries; his touch never lands while she screws |
| `bosses` with `AOF_SCREW_ONLY=pseudo` | the pseudo screw takes the scythe from 2000 to 1658 (its hits 1, 1, 1, 1) |
| `bosses` with `AOF_SCREW_ONLY=boost` | the Speed Booster takes the scythe from 2000 to 1355 |
| `boss-hold` (`SM_MUT_BOSS_HOLD`: the immunity kept, the hold as before) | his touch never lands while she screws (0 lost on such frames; her energy falls only after) |

Not run: the shinespark itself (it is the same branch, pose 36, INFERRED); a boss other than Death.

## 4. Samus's lag in the big rooms

**Measured** with `tools/spikes/pa-castle/bigrooms.py` (the MARS demo image, New as Samus, her kit; Aria's room
request with the camera on the spot; per room 120 frames standing, 120 running, 120 running and firing every 4 frames;
Aria's frame counter against emulated frames; her update's mean and its nine segments from the unit's own counters,
scanlines of 228) and the tracer's profiler (`prof`, named by `tools/spikes/samus-speed/funcmap.py`).

- In rooms without much going on she is at full speed everywhere: 00-00, 00-05, 01-06, 04-01, 07-19, 03-01, 10-05
  standing and running (100 %, a few 99 %). VERIFIED.
- **The lag is firing among enemies in the big rooms**: 08-09 (the Arena, 26-34 entities) 77.5 % and 69 %, 07-25 80 to
  85 %, 07-19 94 %, 01-06 with the Manticore 96 %, 00-05 98 %. Her update there is 90 to 117 scanlines: the swap 21
  (in 8.9, out 11.7 to 12.8), Fusion's projectiles 17 to 22, her collision 13 to 23, Aria's scrolling and streaming for
  her 8 to 15, the hit pass 9 to 13, Fusion's physics 7.5 (11.7 to 13.4 in 08-09's water), graphics 4. Aria's own work
  also grows with the room: scrolling shifts all 208 entity slots each frame (`sub_08000F60`, about 6 scanlines while
  she runs in 08-09) and updates them (`sub_08000B64`); that is Aria's, the same for Soma. VERIFIED (profiles of 08-09,
  07-25 and 00-05).
- **What grows with the room is hers:** the collision bridge (00-05: `floor_solid_px` 4.5, `cell` 4.5, `plat_top` 2.4,
  Aria's cells 1.9, `stair_snap` 1.5, `shape_surface` 1.1, `slope_off` 1.1 scanlines a frame while running), and, once
  she has frozen enemies, `plat_top` 9.1 and `sf_plats` 5.1 (08-09, firing her MARS beam with the Ice Beam).

**Cut** (`src/samus/samus.c`, `src/samus/freeze.c`; the same answers, the old code kept under a define for the
measurement):

| Cut | Where |
|---|---|
| `plat_top` reads nothing when there is no box; her body's extent once a call and only when a frozen box is listed; a box's rows before its columns | `samus.c` (`SM_MUT_PLAT_TOP_OLD`: the loop of before) |
| `floor_solid_px` and `clip_at` call the box and shape tests only when a box or a shape exists (as the crate and the boat already were) | `samus.c` |
| `sf_plats` walks its 40 records once, keeping the nearest boxes in order, instead of once for each box taken | `freeze.c` (`SM_MUT_SF_PLATS_OLD`) |
| the cell cache's hit counter (CTL+0xEC, a store in EWRAM for each of 15 to 50 hits an update, read by no check) only in an image built with `SM_CELL_HITS` | `samus.c` |

One difference from before: the old walk tested "already taken" with `used >> i` for records up to 39, which for 32 and
more cannot work in 32 bits, so a frozen record from the 33rd on could be listed more than once; the new walk lists each once (INFERRED from
reading; 33 frozen enemies at once is not a case that occurs).

**Before and after** (her update's mean, scanlines; speed; the same rooms and keys; enemies make each run a little
different, so single figures move by a few scanlines and percent):

| Room, phase | Before | After |
|---|---|---|
| `samus-speed-mars-demo`, 00-00 running and firing every 4 frames (the check's budget 84) | 83.9 (max 93) | **80.9** (max 90) |
| `samus-speed-mars-demo`, 00-03 beam every 15 (three zombies) | 84.6 % | 97.1 % |
| `samus-speed-mars-demo`, the hit pass (budget 6.5) | 6.4 | 6.5 |
| 00-00 standing / running / firing | 54.8 / 55.2 / 83.3 | 53.0 / 53.0 / 80.3 |
| 00-05 standing / running / firing (collision) | 63.1 / 64.8 / 95.3 (19.6 / 20.9 / 20.9) | 58.1 / 59.2 / 89.0 (14.5 / 15.3 / 15.4) |
| 07-25 standing / running / firing, speed firing | 53.3 / 63.2 / 97.2, 80 % | 51.5 / 60.3 / 92.7, 85 % |
| 08-09 firing, speed | 117.4, 69 % | 106.7, 64 % (a different run of its enemies: physics 13.4 against 7.7, she was in its water) |

VERIFIED (`build/pa-castle/bigrooms/base` and `after`; `samus-speed-mars-demo` before the cuts in
`build/pa-speed-before`, after in `build/test`). The checks of her floor, platforms, frozen enemies (four), shape,
stairs, walls, water, waterfall, ledges, spikes, gears, cells, events and speed pass on the cut build (VERIFIED).

**What is left** (largest first; none is a cheap cut, each needs RAM or a study):

- **The swap, about 21 scanlines every frame**, nearly all DMA of the IWRAM windows between EWRAM and IWRAM (about
  5.4 KiB each way, twice). Narrowing the windows is a study of which of Fusion's variables her update uses
  (`m5-samus-speed.md` 10.5).
- **Fusion's projectile update and drawing**, 17 to 22 with her full beam: the game's own work for each shot.
- **Her collision bridge**, still 8 to 19: it runs from the cartridge. Its hot part (the cell cache's lookup and the
  pixel tests) in IWRAM would save about 2 to 4 scanlines, but the unit's IWRAM range has 148 bytes left; and a larger
  cell cache (16 entries now; 15 to 21 misses an update while she fires among enemies) needs EWRAM. **Asked** (below).
- Aria's own work grows with the room for either hero; Soma runs these rooms at full speed because his update costs
  far less than hers.

### 4.1 Follow-up: the bigger cell cache, built and measured, not kept

The coordinating session granted EWRAM 0x0203F200-0x0203F2BF (192 B) for it (R2-ram.md). Built as a 64-entry cache
(an 8 x 8 block of cells, entries 0-47 in the grant and 48-63 in the 16 words at 0x0203F760; the same keys, emptied at
the start of every update as before, so the same answers). Measured on the MARS demo:

| | 16 entries (5f8c65c) | 64 entries |
|---|---|---|
| `samus-speed-mars-demo`, running and firing, her update | 80.9 (max 90) | 81.4 (max 90) |
| the same, lookups of Aria's cells an update: standing / beam / missiles | 11.0 / 13.8 / 10.0 | 10.0 / 12.0 / 8.0 |
| bigrooms misses an update, firing: 00-00 / 00-05 / 07-25 / 08-09 | 15.0 / 15.6 / 20.7 / 17.0 | 15.0 / 14.6 / 19.4 / 16.6 |
| bigrooms update, firing: 00-00 / 00-05 / 07-25 / 08-09 | 80.3 / 89.0 / 92.7 / 106.7 | 80.9 / 89.2 / 92.8 / 107.0 |

VERIFIED. Nearly every miss is a cell's first lookup in that update (the cache starts empty each update, which is
what keeps its answers right when a wall breaks or the room changes), so four times the entries saves one or two
lookups an update and the larger clear costs more than they did. **Not committed; the grant can go back to the
pool.** What would help is a cache that lives across updates, which needs a sure sign of every change to Aria's cells
(a room change, and every routine of Aria's that writes the collision map, such as a breaking wall): a patch site or a
study of those routines, not RAM.

### 4.2 Follow-up: is there IWRAM for about 300 bytes more of her code?

`tools/spikes/pa-castle/iwram_free.py`: a canary pattern over everything above her image, 0x03006F84-0x03007BFF, then
a scenario played without Aria booting again, then the range read back (every CPU, DMA or BIOS write shows), with the
tracer's watch naming the code of any store below 0x03007800. Scenarios, on both demo images (MARS and vanilla), with
her kit and the Screw Attack: 00-05 running and firing (stairs, the pool), 08-09 firing among its enemies (the Ice
Beam freezing them), 06-07 Death (beam and Screw Attack at his scythe), 01-06 the Manticore's fight (missiles, Screw
Attack), a power bomb in 00-03, her pause screen, a statue save in 00-14 (save 1 made through the dialogue).

| Scenario | lowest word written, MARS demo | vanilla demo |
|---|---|---|
| 00-05 | 0x03007B50 | 0x03007BE8 |
| 08-09 | 0x03007B18 | 0x03007B58 |
| 06-07 | 0x03007BC8 | 0x03007BC8 |
| 01-06 | 0x03007B54 | 0x03007B18 |
| power bomb | 0x03007B30 | 0x03007B38 |
| pause | 0x03007B88 | 0x03007B90 |
| statue save | none below 0x03007C00 | (not run) |

VERIFIED. Every word written was the stack's (no CPU store below 0x03007800 in any scenario), and the deepest was
0x03007B18; 0x03006F84-0x03007B17 (2,964 B) stayed untouched. With the earlier studies (`m5-samus-speed.md` 9.1: Aria
loads no address there but newlib's `errno` and `end`; the start-up's title and file select reach 0x03007B00),
**proposed:** the Samus unit's IWRAM range grows from 0x03006400-0x03006FFF to **0x03006400-0x030071FF** (512 B more,
`src/samus/unit.json` "iwram"), leaving 2,328 B between its end and the deepest stack measured. Its guard stays as it
is: a range found disturbed (the stack reaching the tail's sentinel) runs the cartridge copies. **Not taken**: waiting
for the coordinating session's yes. Not run: Julius mode, a game over, a boss beyond these two, Soma (Aria's own hero,
measured by `port-ram-watch.md`).

### 4.3 Follow-up: her cell reader in IWRAM, built and measured, the range given back

The coordinating session granted 0x03007000-0x030071FF on three conditions (a canary check over 0x03007200-0x030077FF,
a clear gain or the range back, a row in `m3-heroes.md` 6). Built: the cell lookup and Aria's cell read as one body
(`cell_body`, with `aria_cell_fast_body` inlined), a Thumb copy in the cartridge and an ARM copy in IWRAM (`cell_iw`,
552 bytes; the image to 0x030071AC); the copy chosen once an update (`sm_iw_ok` into a spare byte of the cell reader's
own block, +0x2D, cleared by the draw hook); a miss for Aria's own routine through a register. The same answers:
`samus-cells-mars-demo` and `samus-speed-mars-demo` pass, the lookups an update unchanged (11.0 / 13.8 / 10.0).

| | cartridge (a56cfce) | IWRAM |
|---|---|---|
| `samus-speed-mars-demo`, running and firing, her update | 80.9 (max 90) | 79.6 (max 89) |
| bigrooms firing, her update: 00-00 / 00-05 / 07-25 | 80.3 / 89.0 / 92.7 | 79.0 / 88.3 / 90.6 |
| bigrooms running, her update: 00-05 / 07-25 | 59.2 / 60.3 | 59.6 / 59.7 |
| bigrooms, the collision segment, running: 00-05 / 07-25 | 15.3 / 12.2 | 16.2 / 12.0 |
| profile, 00-05 running: the cell reader, scanlines a frame | 6.3 (`cell` 4.4, `aria_cell_fast` 1.8) | 6.5 (`cell_iw`) |

VERIFIED (`build/pa-iw`, `build/pa-castle/bigrooms/iw`, `prof05c`). The reader is no faster from IWRAM: its time is
the data it reads (the cache's words and Aria's room metadata in EWRAM, the collision table in the cartridge), not the
cartridge's instruction fetches, which Aria's prefetch already makes cheap. 1 to 2 scanlines firing and nothing
running is not the clear gain asked for. **Not committed; the range 0x03007000-0x030071FF is given back** (so no
canary check and no `m3-heroes.md` row were added; the measurement of 4.2 stays as evidence for a later use).
What is left of her collision cost is the number of questions (the bridge probes pixel by pixel: `floor_solid_px`
about a hundred times an update in 00-05), which only a change of how her feet and walls are found would cut.

## 4a. The Top Floor's wrecking ball from behind, with the Wave Beam (2026-11-23)

The lead: "Samus wave beam should allow breaking the top floor dead end wrecking ball from behind, ensure the logic
accounts for this." Lane D found it did not work (`m14-drops.md` 0): the ball takes a hit only while the hero is
within 80 px across of it (Aria's rule, which `src/samus/candles.c` `balls` copied for her shots), and behind the wall
of 09-18 she stands 84 px from it.

- **Built** (`candles.c`, `BALL_WIN`): for her shots the window is 96 px each way across (Soma's weapon is in his
  hand; her Wave Beam goes through the wall). Nothing else changes: Aria's own push (`ball_hit`) from that side adds
  0x300 on every other hit (by the side the ball is on, Aria's three cases) and takes 0x60 on the others, so the swing
  builds more slowly than from the front.
- **Measured** (`samus-balls-behind-mars-demo`, the MARS demo, her kit's beams 0x1F; 09-18 at x 156 against the wall,
  facing left, B every 12 frames): the swing's speed rises (756 after the first hit, about 7000 by frame 260), and the
  wall breaks at frame 352. From the front (`samus-balls-mars-demo`) it still breaks as before. VERIFIED.
- **Breakage** `SAMUS_BALLS_MUTATE=window80` (`SM_MUT_BALL_WINDOW_80`, Aria's 80 px): the swing never moves and the wall
  stands. VERIFIED.
- **Logic** (`tools/rando/logic/world.py` `_samus_wave_wreck`): the edge from `aria:TopFloor/Door_3` (the door to the
  Clock Tower, behind the wall) to `aria:TopFloor/17` (the ball's side) asks, for Samus, `aria.event.top_wreck` or
  `fusion.WaveBeam` (her copy, the edge's `req_by`); the way back and Soma are as before. Unit test
  `TestSamusWaveWreck` (her with the Wave Beam passes, without it not, Soma not); mutation `wave_wreck_off` fails it.
  The logic's sources change the data version, so seed 1's code is now AOF1-06OLNtSprtVRSjQzSlWKBQA (beatable by
  both heroes, `python3 -m tools.rando generate --seed 1`); seeds 1-40 hold every location (`EveryLocationHeldTest`,
  run again on the final sources).

## 5. Not reproduced, not done

- The lead's exact rooms and seed: the seed's code changed with batch 3's data version, so seed 1 here is
  AOF1-8C6LNtSprtVRMrawSFSKBQA. The notes' causes are in code the seed does not change; notes 1 and 2 were run on the
  seed 1 image too and pass there (VERIFIED). The "top galamoth room" is INFERRED to be 04-00.
- The lead's "crashed" on the second save as Samus is INFERRED to be the hang above (the castle runs on but the hero is
  held for ever); no other crash was seen in three saves as each hero.
- Note 4 was not measured on the vanilla demo (her kit there has no full beam) nor in a boss fight beyond 01-06.

## 5a. The suite

`make test JOBS=10` at 24a494b (m1 at 8ee230b merged): 400 unit tests OK; 443 of the 444 emulator checks that
`tools/test_emu.py --list` names passed. `soma-walk` stopped with "the session stopped: tracer exited" at goal 22 of 25:
the run took 81 minutes with three lanes on the laptop, and its 50-second walk ran past the tracer's limit. Run alone
afterwards it passes (50.2 s). VERIFIED.

## 6. Resources

No new RAM, no new patch site, no OBJ tile or palette row. One engine symbol added to `src/aria/symbols.txt`
(`aria_statue_children`, vanilla 0x08054E38, a function the unit calls). New test defines only: `ARIA_MUT_SWAP_ROOM_WINDOW`,
`ARIA_MUT_SWAP_STALE_STATUE`, `SOMA_MUT_CHG_DROP_CASTLE`, `SM_MUT_SCREW_BOSSES`, `SM_MUT_PLAT_TOP_OLD`,
`SM_MUT_SF_PLATS_OLD`, `SM_CELL_HITS`. The speed spike's `cells_cached_made` reads CTL+0xEC, which counts nothing now
unless the image is built with `SM_CELL_HITS`.

## 7. Questions for the lead

1. **The bosses and the Screw Attack:** immune to the Screw Attack proper only, or to the pseudo screw (the charged
   spin jump), the shinespark and the Speed Booster's contact too? And should a boss's contact still not hurt her while
   she screws (as now, for every enemy), or hurt her through it? (Answered 2026-11-22, "Yes, Yes": both; built, 3.1.)
2. **More speed for Samus** needs one of: (a) about 300 bytes more IWRAM for her collision bridge (the range would move
   its end towards the deepest stack seen, 0x03007B00); (b) 192 bytes of EWRAM to grow her cell cache from 16 to 64
   entries; (c) a study narrowing the swap's windows (no resource, but its own lane). Which, if any? (Answered by the
   coordinating session: (b) granted, built and measured, no gain, not kept (4.1); (a) measured and proposed (4.2);
   (c) later. (a) was then granted, built and measured, no clear gain, given back (4.3).)

## 10. Batch 14 (the lead's notes of 2026-11-26): the Clock Tower's ceiling spikes

The lead: "In the lower clock tower, post Skula check, the downward facing spikes on the ceiling do no damage to
Samus". `tools/spikes/pa-castle/ceiling_scan.py` found the Clock Tower's ceiling spikes: in 06-21, 06-23 and 06-24
(and 06-02, 06-05, 06-06) two rows of spike cells (0x04: no solid side, a hurting effect) hang under a solid ceiling,
over a shaft with gear platforms and wall spikes (`room_map.py`, read). VERIFIED.

- **Measured** (`tools/spikes/pa-castle/ceiling_hit.py`, the MARS demo): a jump from 06-21's gear into the spikes does
  hurt her (2 hits, 22 frames counted), because her head passes up through the spike rows and the cell above her head
  is one of them. But a jump that carries her head to the solid row stops it there, inside the spikes, and the cell
  above her head is then the solid one: nothing is taken while she stays pressed there. VERIFIED (the check's pressed
  case below, which the old rule fails). Aria's own hero is hurt by such a cell anywhere in a column at his x from his
  feet up (cvaos 0x0801B158-0x0801B1FC: the cells from his y - 4 upward; read). Soma lost HP jumping in 06-21
  (measured: 320 to 109 over 400 frames of jumps; INFERRED from his column rule that the ceiling's cells are among
  what hurt him).
- **Fixed** (`samus.c` `spike_check`): in the air, her column is asked too, a cell at a time from her head down to her
  waist, besides the cell above her head; as Aria asks its hero's. Only in the air, so it costs nothing on foot.
- **Check** `samus-ceiling-mars-demo`, extended: 06-21 at x 100, her head put on the solid row and Fusion's y speed set
  upward for 20 frames (so no rise through the spikes catches them first): within those frames the spikes are taken,
  a hit is given and her energy falls. Breakage `SAMUS_CEILING_MUTATE=head` (`SM_MUT_CEILING_HEAD_ONLY`, the cell above
  her head alone): no hit while pressed. VERIFIED.
- **Not shown:** that this is the very spot the lead met. If it is not, the room and how she met them would help.

## 11. Batch 14: Samus stuck on the stairs of the Floating Garden's Golem room

The room is 05-13 (Golem, enemy 0x35; `aria-drops.json`). Its stairs: the two long staircases from the doors (x 64
and 696, y 416) down to the floor at y 576, and the short ones up to the Golem's block (x 296-456, y 400-464), each a
band of 1:1 slope cells over solid cells over a slanted underside (0x43 and 0x47 cells) with open space below
(`room_map.py`, read). `tools/spikes/pa-castle/stairs.py` (the MARS demo, New as Samus, her feet put on the spot, keys
held): up and down both short staircases, down and back up both long ones, across the Golem's block, a spin jump into
the right staircase's underside from below, the crouch on it. She never stuck: the only stops were the Golem's and
the floor enemies' hits. VERIFIED. (Two early runs that stood still were the probe's own camera placement: Soma stood
still the same way there.) **Not reproduced; nothing changed.** Asked: which stairs, and what she was doing (running
with the Speed Booster, in the ball, landing from a jump, after a hit).

## 12. Batch 14: the stormy towers' sky

The lead: "In the Stormy Towers section of Quarters, there's a few broken graphics in the background sky".

- **Measured** (`tools/spikes/pa-castle/sky.py`: VRAM's BG half, the BG palette and registers in 04-00, Soma against
  Samus): 04-00's sky is BG2 in mode 1, an affine layer with 8-bit tiles on char base 0, where the HUD's BG0 tiles live
  (DISPCNT 0x1F01, BG2CNT char base 0). Two things of ours draw into BG0 tiles there: the Doppelganger mark (tile 0x38,
  0x06000700, `src/aria/doppel.c`) and the castle's compass digits (tiles 0x39-0x3A, 0x06000720-0x0600075F,
  `src/aria/compass.c`). Both test the shown layers only before drawing, and while the room comes in BG2 is set up on
  char base 0 before it is shown: as Soma on the demo image the mark's glyph sat in the sky's tile; on a seed image the
  compass's digits did (for either hero). VERIFIED (byte for byte against the other hero's VRAM, and the tracer's
  watch on the tiles: stores from both units' code while 04-00 came in).
- **Fixed** (`doppel.c` `hud_place_ok`, `compass.c` `place_ok`): a layer set up on char base 0 (its BGxCNT set)
  counts whether or not it is shown yet, and nothing is written outside play (gEwramData+0x64 1). After the fix
  Soma's and Samus's char base 0 are the same byte for byte in 04-00, with castle_palette `aria` and `symphony`
  (seed 1 patched with each; Symphony's seed code AOF1-vG6LNtSpVkpOLC7JSY0vSMxJLSlJVbJSKq7MLcjIz6tUqtVRSk02MVGKBQA). VERIFIED.
  Not our OBJ tiles, not MARS art, not the recolour.
- **Check** `soma-stormy-sky` (`tools/emu_checks/castle_sky.py`, lane D's seed image with seed 1's tables: the mark and
  the compass both there): the mark is beside the HUD in 00-00; no store of our code reaches 0x06000700-0x0600075F
  while 04-00 comes in and plays (Aria's own loader's 48 stores are its sky's). Breakage `AOF_SKY_MUTATE=shown-only`
  (`ARIA_MUT_DG_MARK_SHOWN_ONLY`, both tests as before): 24 stores, from both units. VERIFIED. `compass`,
  `doppel-castle`, `doppel-castle-mars-demo` and `doppel-castle-r5` pass with the change.

## 13. Batch 14: a frozen Wooden Golem's platform

The lead: "I froze a Wooden Golem and it had a clipdata that was way too tall". Measured (`tools/spikes/pa-castle/
golem.py`, the MARS demo, 03-26, two shots of her Ice Beam): the golem's body (enemy 0x22) uses one hitbox entry
(0x1C) all through its animation, 16 x 61 px, the same for its attack and for the player's (VERIFIED over 400 frames
near it); her frozen platform is that box, [199, 130] to [214, 190]; the frozen sprite is drawn from about y 135 to 191
(measured from the screenshot), so the platform's top is about 5 px above the drawn top. The golem's eleven parts
freeze with it but have no box (their entries are 0 x 0). Another frozen enemy beside it (enemy 0x20) is 16 x 40 by
its own box, which is its sprite's height. VERIFIED. Soma has no freeze to compare with. **Not reproduced as "way too
tall"; nothing changed.** Asked: which room, and what she did with it (stood on it, jumped onto it, walked into it).
