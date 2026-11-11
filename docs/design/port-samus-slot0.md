# Aria's player slot: the contract a foreign hero must keep, and a third hero

Spike SP-06 for architecture AD-13 (one-hour push, 2026-11-11). Everything here ran in mGBA 0.10.5 with its HLE BIOS,
never on hardware. Addresses are vanilla Aria USA (`A2CE`) unless marked "combined".

## What was built

| Piece | Where |
|---|---|
| Access watcher: a libmgba driver that records every load and store to slot 0 (`0x020004E4`, `0x84` bytes) and to the hero byte `0x02013266`, per instruction (PC), per phase, with a guessed context and call chain | `tools/spikes/samus-slot0/slot_watch.c` |
| Route driver: new game, walk and fight in the first rooms, pause, teleport to Dance Hall 03-20, walk through the ordinary door into save room 03-21, save at the statue | `tools/spikes/samus-slot0/census.py ROM TAG [vanilla|combined|dummy]` |
| Per-field summary of a census | `tools/spikes/samus-slot0/summarise.py CSV` |
| Third hero, test only | `src/kernel/testhooks/samus-dummy/` (`--test-hooks samus-dummy`) |

Outputs: `build/samus-slot0/vanilla/` (Soma, vanilla ROM) and `build/samus-slot0/dummy/` (the dummy, combined image
built with `--test-hooks samus-dummy --boot-selector`): `census.csv`, `log.json`, screenshots `p1..p6b`.

Run (each session about 5 s of wall time, under the 60 s limit):

```sh
python3 tools/spikes/samus-slot0/census.py "roms/aria-of-sorrow-usa/<rom>.gba" vanilla
python3 tools/build_combined.py --test-hooks samus-dummy --boot-selector --out-dir build/samus-slot0/img
python3 tools/spikes/samus-slot0/census.py build/samus-slot0/img/combined.gba dummy dummy
python3 tools/spikes/samus-slot0/summarise.py build/samus-slot0/vanilla/census.csv
```

## 1. The census: who touches slot 0

VERIFIED by the watcher on the vanilla ROM over one route (6,700 frames: two rooms of the Castle Entrance with zombie
hits, HP 320 to 299, a room change, the pause menu, a teleport, a door, a statue save; 452 distinct PCs). Note the
route is short: bosses, water, soul pickups, items, cutscene scripts and death were not visited.

Context matters more than the raw count. Soma's own code is cvaos `src/code/code_08014548.c` onward, roughly
`0x08014548`-`0x08021494` (INFERRED from the cvaos file split, the update pointers `0x0801B0D9` and `0x0801FEF9`, and
the call chains; the watcher's stack heuristic misfiles Soma's deep collision callbacks as "outside", so the table
below sorts by PC range). Everything outside that range is the engine, and its accesses are the contract.

Engine readers and writers of slot 0, by field (offsets from `0x020004E4`):

| Field | Engine readers (PC) | Engine writers (PC) | Meaning (INFERRED unless said) |
|---|---|---|---|
| `+0x00` update | `0x08000B8E`, `0x08000BEA` entity loops | player init | non-zero = slot alive; called each frame (VERIFIED, disassembly) |
| `+0x04` second routine, `+0x08` next index | `0x08000BF0`, `0x08000BFC` ordered pass | Soma's create | `+4` is `0x08021495` for Soma; it reads `+0x40/+0x44` |
| `+0x0A` | `0x08021310`, `0x080236BE` | - | state byte other systems test |
| `+0x10` flags (u32) | `0x08021326`, many in Soma's code | - | movement/state flags |
| `+0x0F`, `+0x1E`, `+0x34` | `0x08022172` | `0x08022176`, `0x08021522` | written by another entity during the save phase (statue) |
| `+0x40`/`+0x42` screen x (16.16) | camera/map `0x08011448`, `0x08011A56`, door loader `0x080102D4`-`0x08010896`, `GetEntityRoomX` `0x08002188`, enemies `0x08042D9A`, `0x0805D13A`, `0x080126F0`, `0x0804D9FA` | scroll pass `0x08000F9A` | the position the whole engine uses (VERIFIED: the door and map code read it) |
| `+0x44`/`+0x46` screen y | same set (`0x080021A8`, `0x08042D8C`, ...) | scroll pass `0x08000FA0` | as above |
| `+0x48`, `+0x4C`, `+0x50` | `0x08021316`, `0x0805D112`, door `0x08010318`, `0x0801032E` | enemy `0x0805D10A`, `0x0805D10E` | velocity x, y (16.16); enemies write knockback |
| `+0x58`-`+0x5B` | `0x08000BA0`, `0x08000F8C`, the sprite system | - | facing / draw flags |
| `+0x64`-`+0x6F` | animation step `0x0803EC42`-`0x0803F322` (called by Soma, `0x0801CEBA`) | same | sprite and animation state |
| `+0x70`-`+0x76` hit record | hit test `0x080421DC`-`0x08042200`, `0x080428BC`, `0x08042598` | hit `0x08041D98`, post step `0x080426D2` | `+0x72` flags (bit 2, bit 4 skip), `+0x74..+0x76` last three attacker ids |
| `+0x78`-`+0x7A` | post step `0x080426C0`-`0x080426E8` | `0x080426C8`, hit `0x08041E00` | per-entity post step (all entities, `0x080426B0`) |
| `+0x80` | `0x0804253A` (after a hit) | - | |

Soma's own code writes most of `+0x10`-`+0x2C`, `+0x48`-`+0x54`, `+0x68`-`+0x6F` every frame; a foreign hero owns
those. Full per-PC data: `build/samus-slot0/vanilla/census.csv` (columns phase, ctx, pc, lr, kind, width, offset,
count, first, last, chain).

Engine routines a hero's own update must call, because Soma's update calls them and nothing else does (camera and
hurtbox VERIFIED by running the dummy without and with them; the animation step INFERRED from Soma's call):

- **Camera.** The camera does not follow slot 0 by itself. Soma's update scrolls it (the three calls of cvaos
  `sub_0800ED24`): `sub_0803FBBC(1, dx<<16, dy<<16)` scrolls BG1, `sub_08000F60(1)` moves every entity's screen
  position by the scroll, `sub_0800D288()` streams room tiles. Without them the dummy walked off screen (screen x 281)
  and the room never scrolled.
- **Animation.** `sub_0803F17C(entity)`, called at `0x0801CEBA`.
- **Hurtbox.** `sub_08042584()`, called at `0x0801CEBE`: writes the player hurtbox `0x03001A50` that enemies test.
  Without it enemies never hit the hero.
- **Collision.** cvaos `sub_08001A00(room x, room y)` returns the tile attribute byte of a room pixel; bit 1 = solid
  (VERIFIED: `0` above the first room's floor, `3` inside it). `sub_08001C1C`, `sub_08001E58`, `sub_08001F3C` are built
  on it; `sub_08001F3C` alone returned 0 on a plain floor (it answers a slope/ceiling question, not "solid"), so it is
  the wrong routine for a floor test. Room position = BG1 scroll + screen position (`0x08002188`, `0x080021A8`).

## 2. The third hero

The player-init routine `0x0801487C` reads the hero byte twice: `update[hero]` from the literal at `0x080149D0` (vanilla
table `0x084F10B4`) for `GetEntitySlot(0, 0, update)`, then `create[hero](slot 0)` from the literal at `0x080149D8`
(table `0x084F10AC`). VERIFIED by disassembly.

The test unit repoints both literals (two guarded word patches) to three-entry tables of ours:

- `create`: entries 0 and 1 call through Aria's own table at run time, so the Aria unit's `arrival-player-init` wrapper
  on entry 0 still runs; entry 2 is the dummy's create.
- `update`: Soma `0x0801B0D9`, Julius `0x0801FEF9`, the dummy.

The dummy's create runs Soma's create first (so every field the engine reads has Soma's defaults: hit record, sprite,
the `+4` routine) and then takes `+0x00`. Its update: d-pad left/right 2 px a frame, UP jumps (5 px a frame, gravity
0.25 px a frame squared, at most 4), a 12 by 28 px box, floors, walls and steps up to 15 px from `sub_08001A00`,
position in `+0x40/+0x44`, velocity in `+0x48/+0x4C`, then the camera calls, the animation step and the hurtbox
routine. HP is Aria's own (`0x0201327A`).

For the test, a mailbox (EWRAM `0x0203F810` = `0x53414D44`, written by the driver at file select) makes create entry
0 set the hero byte to 2 and build the dummy. After that the byte is 2, so any later player init goes through table
entry 2 by itself.

## 3. What the dummy showed

Run: `census.py build/samus-slot0/img/combined.gba dummy dummy` (combined image, Aria booted with SELECT).

| Test | Result |
|---|---|
| Selector | VERIFIED: hero byte 2, slot 0 update = our routine (combined `0x0900C08B`), one dummy create, 2,497 dummy updates, no crash in 4,195 frames |
| Walk, floors, stairs | VERIFIED: walked right through the first rooms and up the entrance stairs into another room (map `0x0A87`, further than the scripted Soma got) |
| Camera follows | VERIFIED: screen x stays at 120 while the room scrolls (screenshot `p2`) |
| Door transition | VERIFIED: walked through Dance Hall 03-20's right door into save room 03-21 (room pointer changed, menu state back to 1) |
| Statue | VERIFIED: the statue offered "Save the game?" (screenshot `p6a`), A was pressed through, play continued (`p6b`); the save sector/room bytes became 3/21, and the save chip changed in 63 bytes (chip offsets `0x4A1A`-`0x4E88`, the kernel's Aria rows) where vanilla Soma's save changed 62 (`0x001D`-`0x0488`), read byte by byte before and after. NOT verified: that the save loads back as the dummy |
| Pause | VERIFIED: pause opened and closed |
| Enemy targets and damages it | VERIFIED: HP 320 to 298 on the route (Soma lost 21 on the same route); the hit routine recorded hits in slot 0 (`0x08041D98` wrote `+0x74` four times, `0x08041E00` wrote `+0x78`); the statue then refilled HP to 320. Only after the dummy called the hurtbox routine below: without it, no hit was ever recorded and HP stayed 320 |
| Visible | The box is not invisible: Soma's last sprite frame stays drawn, animated by the step above |

How damage works (VERIFIED by the two dummy runs and disassembly): enemies' hit test `0x08041D54(attacker)` takes the
player through the player pointer that player init stores (EWRAM base + `0x13110`), and the overlap test
`0x080417A0` compares the attacker's box with a player hurtbox rectangle in IWRAM `0x03001A50` (s16 x0, y0, x1, y1,
screen pixels; a zero-width rectangle never hits). `sub_08042584()`, which Soma's update calls right after the
animation step (`0x0801CEBE`), writes that rectangle from slot 0's position, facing `+0x58` and box index `+0x73`
(measured for Soma at screen (120, 143): (114, 111)-(126, 139)). HP is lowered by engine code, not by the hero's
update: the dummy has no damage code and still lost HP. Which instruction writes HP was not traced.

## 4. Readers of the hero byte found live

All are byte loads followed by `cmp #0`, except two copies. With the byte at 2, each takes the "not Soma" (Julius)
branch.

| PC | Seen in | What it does | Third hero |
|---|---|---|---|
| `0x0800C14E` | every frame | main game-mode loop: if not Soma, a flag fix-up (`&= ~1` when both low bits set) | Julius path; harmless in the run |
| `0x0800C214` | every frame | main loop: if not Soma, skips a block (branch to `0x0800C592`) | Julius path; likely the soul/menu handling |
| `0x08013A24` | route | if not Soma, tests bit 1 of a word at `+0x60` of its base pointer | Julius path |
| `0x0802186A` | vanilla only | Soma's soul code | not reached by the dummy |
| `0x080236B4` | save | if not Soma, branch | Julius path |
| `0x0800F34C` | dummy only | if not Soma, branch to `0x0800F446` | Julius path |
| `0x080135F0` | save | copies the byte into the save | stores 2; a load restores 2 |
| `0x080D81C6`, `0x03002164`, kernel `ksram_aria_copy` | save | block copies (save data) | data only |
| `0x08033DB2`, `0x08033E76` | not seen live | the task's hidden readers: `cmp #0` on the same byte (as `+0x0A` of the save block `0x0201325C`) | Julius path |

So for a third hero every known reader behaves as for Julius (VERIFIED for the ones that ran; the others by
disassembly). Two consequences: the Julius branches (no soul menu, Julius's pause and HUD behaviour) apply to Samus
unless patched; and any reader that indexes a two-entry table by the byte (the init routine's two literals are the
only ones found) reads past the table at 2. Not searched: readers that only run at new game, death, Boss Rush,
the ending or Julius mode's own scripts; a static scan of all loads of `0x02013266` (both as an absolute literal and as
`+0x0A` of `0x0201325C`) is still owed.

## 5. What Samus's adapter must write into slot 0 each frame

From the census and the dummy (INFERRED as a minimum; each item is what some engine routine reads):

1. `+0x40/+0x44`: screen position, 16.16, integer at `+0x42/+0x46`, the feet point (about 3 px above the first solid
   row). Doors, the map, camera and enemies read it; the scroll pass rewrites it, so read it back each frame.
2. `+0x48/+0x4C`: velocity 16.16; read knockback from it after an enemy writes it.
3. `+0x00` stays the update routine; `+0x04` keeps Soma's second routine unless Samus draws differently.
4. `+0x10` flags and `+0x0A`: keep values Aria's other systems accept (Soma's idle values are a safe default).
5. `+0x58`-`+0x5B` facing and draw flags; `+0x64`-`+0x6F` animation state through Aria's animation step, or the
   adapter's own sprite with these fields left consistent.
6. `+0x70`-`+0x7A` hit record and `+0x73` box index: leave the engine's writes alone. Damage reaches HP
   `0x0201327A` through engine code (VERIFIED with the dummy); knockback, invulnerability frames and a hurt pose are
   the hero's to read from the hit record and velocity.
7. Call each frame: the camera scroll triple, `sub_08042584()` for the hurtbox (or write `0x03001A50` directly with
   Samus's box), and, if Aria's sprite is used, `sub_0803F17C`.
8. Hero byte: 2 (or whatever value the selector gives Samus), knowing every reader treats it as Julius.

## Not done

- Loading the dummy's save back; knockback and invulnerability after a hit (the dummy ignores both); the HP writer.
- A static scan for all hero-byte readers.
- The dummy's own invisible sprite (it shows Soma's frame).
- No emulator check under `tools/emu_checks/` (research task).

## What other files should now say

- `docs/design/architecture.md` AD-13 / SP-06: the selector extends cleanly to a third entry by repointing the two
  literals at `0x080149D0` and `0x080149D8`; a foreign hero's update must itself scroll the camera
  (`sub_0803FBBC`, `sub_08000F60`, `sub_0800D288`) and publish its hurtbox (`sub_08042584` or `0x03001A50`);
  `sub_08001A00` bit 1 is the floor and wall test; doors, the statue and enemy damage need nothing else.
