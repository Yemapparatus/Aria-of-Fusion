# M4 Samus's life in the castle: her death, her figures, the pause screen, what she collects, statues

> **After the integration (2026-11-11, `m3-heroes.md` section 7).** Merged with samus-weapons and sound: her second
> dying palette row is shown through Aria's OBJ row 5 (Fusion's row 1 as the weapons piece maps it), not through
> the beam row 15, and `samus_life.py` compares rows 6 and 5 and each entry's palette row; what Aria does to the MP
> word is added to her missile count as a difference (she fires missiles now); her dying sound plays (Fusion's own
> request through the gates) and is cut by the restore after about 227 frames. `heroes_play.py` reads her energy
> after the statue's save, as section 10 asked. The decisions of section 7 still wait for the lead.

Stage 4 of the hero ports, builder "samus-life" (2026-11-11). It repairs the parts of `m3-samus-in-aria.md` section 7
that are about her life rather than her moves or weapons (items 3 to 7 there), under the two provisional rules of the
newest section of `00-lead-directives.md`: nothing a hero collects is lost, and while Samus plays the castle the screen
shows her own figures and the pause screen does not present Soma as the hero in play.

Code: `src/samus/life.c`, `src/samus/life.s` (new), small edits in `src/samus/samus.c` and `src/aria/crossing.c`.
Check: `tools/emu_checks/samus_life.py`. Scratch scripts: `tools/spikes/samus-life/`; their outputs and every
screenshot named here are under `build/samus-life/` and `build/sl/` (git-ignored).

Everything ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`. **Nothing ran on hardware.** Claims
are tagged VERIFIED (how), INFERRED or ASSUMED. Addresses are vanilla (Aria USA `A2CE`, Fusion USA `AMTE`). No ROM
bytes are in the code, the scripts or this page: addresses, offsets, counts and tile numbers only.

## 1. Results in one page

| Asked | Now | How it was checked |
|---|---|---|
| Every way of reaching 0 energy ends in a death drawn as Samus | Her death is **Fusion's own death animation**, run inside Aria by her update: the yellow flash on a darkening screen, the drift to the middle, the white screen, the suit coming apart, then black, Aria's own end of a death and the kernel's restore. Slot 0 is never handed to Soma's update | VERIFIED: `samus-life` E (energy written to 0, no hit) and D (a zombie's hit at energy 1): 228 frames whose animation state, graphics pointers and palette rows equal Fusion's own death on the station frame for frame; screenshots looked at (section 4) |
| A hit takes only its scaled damage | A zombie that takes 7 off Soma takes 3 off her (k = 1/2 as before), and kills only when that reaches her energy | VERIFIED: `samus-life` C against Soma measured in the same image and in an image without the hero units |
| The HUD shows her energy as the station does, and her missile count | The number in the circle is her energy (57 for 57); the HP bar is energy of max energy; the MP bar is missiles of max missiles; under the bars a missile count and, right of it, a power-bomb count, each only when she owns any | VERIFIED: `samus-life` A (the OAM entries of the number equal those Aria draws for Soma at 57 HP); screenshots |
| The pause screen does not present Soma | The status page says SAMUS, holds her own sprite facing you (read from the Fusion half, its own palette row, in the suit she wears), and its rows read her energy / max, her missiles / max and, when she owns any, power bombs / max. The four stats, ATT and DEF are her kit, switchable there; level, time, gold and EXP are still Soma's and the castle's | VERIFIED: `samus-life` B; screenshot |
| What she collects stays Soma's | Only his HP, MP, their maxima and his status ailments are put back at an exit or a statue. Gold, items, experience, levels stay in his block and reach the chip | VERIFIED with stand-ins for the pickups (values written as Aria's pickup code writes them): `samus-life` F, G |
| A heart or other refill refills her | A rise of the MP word (hearts, mana items, the statue) is missiles, capped at her maximum; a rise of the HP word (potions, the statue) is energy, capped | VERIFIED with stand-ins: F |
| A statue heals whoever saves | Energy, missiles and power bombs are full after a statue save, in RAM and in the checkpoint's record; Soma's own HP and MP are not touched by her save | VERIFIED: G |
| Kernel contract, commit order, clean write trace | Unchanged order (her record before `kernel_save_commit_begin`); every store of both sessions is owned | VERIFIED: `samus-life` ownership, `samus-in-aria*`, `samus-in-aria-edges*` |
| Native hero unchanged | Soma with the hero units plays as without them | VERIFIED: `samus-native-soma`, `soma-native*`, and R0/R1 of `samus-life` (a zombie takes 7 off Soma with and without the unit's hook in Aria's damage routine) |

The same check passes on the `mars` and `mars-demo` bases (`samus-life-mars`, `samus-life-mars-demo`). VERIFIED.

Also found and repaired on the way, because her death could not be drawn without it: **her arm cannon was never
drawn in the castle.** `sm_aria_draw` read the two arm-cannon graphics parts at the wrong offsets of Fusion's
`gSamusGraphicsInfo` (0x30/0x34 and 0x38/0x3C; they are at 0x2C/0x30 and 0x34/0x38, mf `include/structs/samus.h`).
VERIFIED: before, tiles 64.. and 96.. of her tile window were all zero while their sources held 25 non-zero bytes each
(standing, walking, shooting; scratch run in section 8); after, her standing sprite has its arm (screenshot
`build/samus-life/hud/01-start-x3.png`, looked at). This is the weapons builder's ground: see section 10.

## 2. The scheme: her figures are Aria's words, one for one

m3 kept Soma's HP word at twice her energy (capped at his maximum) and scaled a drop back afterwards. That is why the
HUD showed 114 for 57 energy, why a hit of his whole HP killed her whatever her energy, and why energy 0 without a
pending Aria hit did nothing. **I changed the scheme.** While she plays, four words of Soma's player block
(0x0201325C) are hers:

| Word | Holds |
|---|---|
| HP 0x0201327A | her energy |
| max HP 0x0201327E | her max energy |
| MP 0x0201327C | her missiles |
| max MP 0x02013280 | her max missiles (at least 1: Aria's bar code divides by it. ASSUMED needed; not tried with 0) |

Why: every part of Aria that shows or changes a player's vitals then acts on HER numbers with Aria's own code and no
further hook: the HUD number and bars, the pause screen's rows, potions, hearts, the statue's heal, the "HP reached 0"
test of a hit. Soma's own four values wait in the copy of his block taken at her arrival (`VIS_HOST_BLOCK`, as m3) and
are written back before every Aria slot write.

Once a frame, before her swap (`sm_life_sync`), the words are read back: a lower HP word is a hit (Fusion's hurt
pose), a higher one a heal; a changed MP word is missiles; both are capped by HER maxima. A changed MAX word is not
hers: it is a level-up of Soma's (Aria adds 12 to max HP and a table value to max MP, cvaos `sub_08033CAC`, read), so
the difference goes to Soma's kept maxima and the word goes back to hers. Soma's status ailments (block +0x14, 8
bytes: a hit can set poison, curse or stone) are put back to his own each frame: she cannot be poisoned, cursed or
petrified. Decision, section 7.

**The scale of a hit.** With the word equal to her energy, the scale cannot be applied after the fact (a hit of 60 at
energy 57 would be lethal for Aria although it should cost 30). So the one Aria code site of this work is inside
Aria's `DamagePlayer` (0x08021654), at 0x0802173C, where the damage is known and not yet taken: `sm_aria_damage_hook`
(life.s) passes it through `sm_life_scale_hit` (life.c): unchanged for Soma, times 1/2 and at least 1 for her
(`HIT_K_NUM`/`HIT_K_DEN`, unchanged from m3). Aria's subtraction, its `HP <= 0` test and its damage number then use
her real loss. The present provisional scale is kept; Soma's DEF, resistances and equipment still shape the damage
before the scale, as in m3 (suits are not applied).

Her record, the kernel calls and their order are as in m3. Internally her energy is still Fusion's `gEquipment`; the
words are a mirror that Aria's code may write.

## 3. Reproduced first (the tree before this work)

Image built from commit 718e785 (`build/sl/base/images-j0/samus-aria/combined.gba`), script
`tools/spikes/samus-life/baseline.py`, result `build/samus-life/baseline/result.json`. VERIFIED, each measured:

- Energy 57, missiles 7 of 10: the HUD number settles at **114**, the HP word is 114, the MP word 80 (Soma's), no
  second row of digits. Screenshot `hud-energy57.png` (looked at: 114 in the circle, a full green MP bar).
- The pause screen: HP **114/320**, MP 80/80, 42 distinct portrait cells, the name SOMA. Screenshot `pause.png`
  (looked at: Soma's portrait, SOMA, Lv.01).
- Energy written to 0 with no hit pending: slot 0 is handed to Soma's update, the HP word is 0, and for 300 frames
  nothing follows: Aria's state stays 1 (in play), no death, no restore; LEFT still leaves the game in play.
  Screenshot `energy0-after-300.png` (looked at, enlarged: the room, 0 in the HUD's circle, and Soma standing at
  the right edge where she stood).
- A zombie's hit at energy 1 (572 frames after she stops in the corridor): slot 0's update becomes Soma's
  (0x0801B0D8), and the death drawn is **Soma's**: screenshots `hit-death-010.png`, `-040.png`, `-080.png` (looked at:
  Soma in his coat thrown back in a spray of red, falling). Then the restore.
- "A hit at or above Soma's maximum HP kills her whatever her energy" was INFERRED from the m3 code (the word was
  capped at his maximum); I did not stage a 320-point hit. It cannot happen in the new scheme (section 2).

## 4. Her death

**What runs.** At 0 energy, however it got there (`sm_life_dying`): Aria's side of a death is done as its
`DamagePlayer` does it (HP word 0, bit 0x10 of 0x0200042C, `sub_08021E50(7)`, `sub_0800C5A8(0)`), and inside her swap
Fusion is asked for its own death the way Fusion asks itself: `SamusSetPose(hurt request)` with 0 energy sets the
pose DYING, the drift to the middle of the screen and Fusion's dying sub-mode (mf `SamusSetHurtPose`, read). From
then on her update runs what Fusion's dying mode runs (mf `in_game.c`, `SUB_GAME_MODE_DYING`: physics, graphics,
draw; no collision, no projectiles, no keys, no scrolling) until Fusion's own code sets `gMainGameMode` to 8 (game
over). Then Aria's death state takes the frame (0x02000064 = 2), entered at its second stage (below), which clears
the game and selects game mode 5, where the Aria unit calls `kernel_restore_entry` exactly as before.

**What is on the screen** (`sm_life_frame`, once a frame from the unit's VBlank hook):
- the backgrounds go to black over 32 frames, then to white when Fusion's second half begins (its
  `gMonochromeFading` 2), by writing the hardware brightness registers after Aria's own copy of its shadows (Aria's
  shadow registers are not touched);
- no sprite but hers: every other entry of Aria's OAM shadow is disabled before her entries take Soma's place, and
  she is drawn at priority 0, in front of every layer, as Fusion draws its dying Samus. Measured on the way: at
  Soma's priority the darkened foreground pillars of 03-23 covered all but a sliver of her
  (`build/samus-life/death/`, first runs);
- the dying pose's second palette row goes to OBJ row 15 (her beam row) while she dies, and the two small pieces of
  her graphics that Fusion's dying pose copies straight into OBJ VRAM (0x30 bytes at 0x06010900, 0x20 at 0x06010D00)
  are moved to her tile window, Aria's tiles there kept aside and given back.

**Measured.** VERIFIED (`samus-life`, summary `build/sl/final/samus-life/summary.json`):
- Fusion's own death on the station (R2: energy written to 0 in sector 1's west tube room): 229 frames with the pose
  DYING until `gMainGameMode` is 8. In the castle: 228, equal to Fusion's frames 2 to 229 in animation frame, phase,
  palette row, OAM-frame pointer, body and arm-cannon graphics pointers and lengths, and six sampled colours of her two
  palette rows. The one frame of difference is where the death begins inside the frame: on the station Fusion sets the
  pose after that frame's graphics step, in the castle before it. Same on the mars and mars-demo bases.
- 40 and 160 frames into a death from a zombie's hit: the sprite entries the hardware shows are exactly her buffer's
  entries (tile + 0x380, priority 0), her window's body tiles are the graphics her pointers named, OBJ rows 6 and 15
  are her two rows. In the dark half 359 pixels of the screen are lit (her alone); in the white half all 38400 are
  white at the end.
- START pressed during her death does not open the pause screen (Aria's state stays 1).
- From energy 0 to the restore's boot of Aria: about 240 frames; to her standing in play again: about 280 (4.6 s).
- After E she stands at the statue with the saved figures and Soma's gold of the save; after D (no save in that
  session) the adventure starts again, as the kernel does for Soma.

Screenshots looked at: `build/samus-life/death/sheet-a.png` (24 frames, 12 apart: the room darkening with her in
yellow and her echo behind her, yellow Samus alone on black for about two seconds, then the white screen with her
without the suit, fading to nothing, then black) beside `build/samus-life/native-death/sheet.png` (Fusion's own:
the same sequence); `build/sl/final/samus-life/D-dying-dark.png` and `D-dying-white.png` (the same two halves after a
real zombie hit in the corridor); `E-restored.png` (Samus at the statue, HUD 99).

**The echo** in the first frames (a second image trailing her drift) is Fusion's own: its death sets her speed to
half the distance to the middle, the speed-booster counter runs and the echo is drawn (measured on the station: 4 OAM
entries from frame 2 on, two of them three frames behind, still 4 at frame 24 and 2 at frame 36). Kept as Fusion has
it.

**Aria's death state is entered at its second stage.** Its first stage only mutes the music and fades the screen
out, which took about 250 more frames of black (measured, first version); the screen is black already. The second
stage waits for no fade, runs `sub_0800C7A4` (which stops the music) and selects game mode 5. Skipped with the first
stage: `sub_0800EB04`, `sub_080235C8`, `sub_0802DFF0` (not read; ASSUMED clean-up of things the kernel's restore
throws away anyway, since Aria boots afresh) and the mute, so **the castle's music plays through her death** until
the clear. `DEATH_ARIA_STAGE` in life.c is the switch. Decision, section 7.

## 5. Her figures on the HUD and the pause screen

**HUD.** Aria's HP display entity draws the HP word and the bars with its own code; nothing of it is patched. Her
update points the entity's draw (entity +4, a RAM pointer; slots 0x16-0x19, created again with every room) at
`sm_hud_draw`: Aria's own draw first, then her missile count and her power-bomb count with Aria's own digit routines
(`sub_08042C78`, `sub_08042E98`), 57 and 84 pixels right of the number and 10 below it, the way the `samus-hud`
prototype drew a second number. Each count appears only when she owns that weapon (max > 0). At an arrival the
figures Aria's HUD is showing are started at hers (before, the number counted down from Soma's 320 for some seconds:
measured).

Screenshots looked at (`build/samus-life/hud/`, enlarged): `02-energy57-x3.png` (57 in the circle, the red bar a
little over half, an empty MP bar: no missiles yet); `04-pb3of10-x3.png` (57, a green bar at 7 of 10, "7" under the
bar's middle and "3" at its right end); `05-big-x3.png` (four digits fit in the circle, "123" and "3" below).
Not done: no icon or label says which count is which, and energy is one number, not Fusion's tanks.

**The pause screen** (START; the page's layout was measured with `tools/spikes/samus-life/menudump.py`: BG1 holds the
frame, the portrait and the name plate as cells; BG0 the numbers as digit cells 0x3300 + d). Its HP and MP rows are
Aria's own code reading her words. `sm_life_menu` dresses the rest once a frame while that page is up, in VRAM, after
Aria has drawn it, and only when it sees the name plate's cells (BG1 row 8, tiles 0x57-0x5A):
- the portrait's cells (BG1 rows 1-7, columns 1-6) hold her own sprite, the seventh row the plain panel cell
  (below);
- the name plate's four tiles are redrawn as SAMUS in the plate's own two colours with a 5x7 font of our own;
- when she owns power bombs, a third row "PB n/ m" under MP (two of the portrait's tiles carry the label; the digits
  and the slash are the page's own).
Nothing of Aria's code or data changes and nothing is kept: the menu loads its graphics again when it opens.

**Her kit in place of Soma's stats (2026-11-13; the lead's second report: "Soma's level and stats under her name"
and "No ability to access Samus's pause menu from castle").** The four rows that held his STR, CON, INT and LCK, and
the ATT and DEF beside the first two, say nothing about her, so while she plays they hold twelve of her own
abilities, three letters each, read from Fusion's own words in her swap buffer (`gEquipment.beamStatus` +0x0A,
`weaponsStatus` +0x0B, `suitMiscStatus` +0x0C; `mf include/constants/samus.h` for the bits): the letters when a bit
is set, dashes when it is not.

```
CHG WID PLA WAV      charge, wide, plasma, wave
ICE SUP IMS DIF      ice beam, super, ice and diffusion missiles
VAR GRA              the Varia and Gravity suits
SPJ SCR              Space Jump, Screw Attack
```

**She can switch an ability on or off there (2026-11-13).** Aria's status page ignores LEFT, RIGHT, L, R and SELECT
(measured, `tools/spikes/samus-menu`: only UP and DOWN move its own entry cursor), so the kit rows take them: LEFT
and RIGHT walk a marker of ours over the twelve codes and **SELECT** switches the one under it in Fusion's own word.
Her record carries those words across a crossing, so a beam she switches off stays off. Measured: beams 0x1F, SELECT
on CHG gives 0x1E, RIGHT three times and SELECT gives 0x16, LEFT and SELECT 0x12, the rows following each time, and
the game resumes normally when the menu closes.

**Her shot follows the switch (2026-11-13; the lead: "The beam seems to retain a blue sort of wave sprite when all
beams are turned off, it should resemble the basic base beam").** Her shot's tiles are Fusion's own, loaded once at
her arrival for the beam she had then (`samus.c load_proj_gfx`, CTL+0x40 bit 1), so a switch on this page left the
old beam's picture behind. A switch now asks for them again, and her next update - the first frame after the menu
closes - loads them. Measured: with every beam switched off her shot's tile block changes and the shot is the small
basic beam (`tools/spikes/samus-menu`, screenshots `BG-beam-full.png` and `BG-beam-none.png`); the check watches the
flag.

**Where the same thing is on the station.** *Vanilla* Fusion has no such toggle: its status screen only draws
(`mf src/status_screen.c`, whose handler takes only B, L and R to leave) and the equipment toggles are in its
**debug** menu (`mf src/menus/pause_debug.c`). **MARS adds it to the status menu itself**, which is the base the
demo is built on (the lead, 2026-11-13: "the MARS build of Fusion we are using does include equipment swap built
into the equipment menu now"; MARS's own changelog, "Added: Equipment enable/disable functionality to the Samus
status menu", and `ref/mars-fusion-asm/src/nonlinear/item-select.s`, "Repurpose the samus status menu to enable and
disable upgrades"). So on a MARS base the castle page is the same power as the station's menu, with Aria's own keys.

**What she owns, as against what is on.** MARS records it: its `PermanentUpgrades`
(Fusion IWRAM **0x0300003B**: +0 beams, +1 explosives, +2 suits, the same bits as `gEquipment`'s three words;
`ref/mars-fusion-asm/inc/structs.inc`). Her swap carries that range, so the castle sees it: measured 0x1F, 0x3F,
0x7F on the station and the same in the castle after the demo's crossing. The page shows only what she owns, as
MARS's menu does, and SELECT switches only those; an ability she does not own is not drawn at all (measured: with
beams owned 0x0A and all off, the first row shows only WID and WAV, as dashes, and SELECT on CHG changes nothing).
**Carried by her kernel record** (both writers, the castle's `her_to_record` and the station's `native_store`, since
2026-11-11; payload +0x10..+0x12). *Corrected 2026-11-15:* this paragraph said until then that the bytes were zero
after a death, a Continue or a cold boot; that was never measured and is not so. Measured on the MARS demo
(`heroes-mars`): 0x1F, 0x3F, 0x7F at the statue save, after a soft reset's Continue, after her death in the castle
and after a power cycle's Continue; the check now judges it, and its mutation `no-owned` (`SM_MUT_NO_OWNED`: the
record's bytes not applied in the castle) fails it. On a vanilla base the bytes are not MARS's record, and the page
shows all twelve.

The figures those rows held (his) are blanked. One tile holds one letter and is placed in many cells, so the whole
alphabet costs eighteen tiles: the tiles of the six stat labels the page no longer shows (0x54-0x56, 0x5F-0x61,
0x68-0x6D and 0x74-0x79, measured by `tools/spikes/samus-menu/pagedump.py`; the menu's other pages do use the tiles
above 0xA5, so those are not ours - filling them showed through SOUL SET and EQUIP as a blue frame). They are
written on every frame of the page, as the PB label is, because Aria loads its own graphics again whenever the page
opens; **as words, not bytes** (the
GBA drops an 8-bit write to VRAM: the first version of this drew letters that came out as stripes).
Not shown: her bombs, Morph Ball, Hi-Jump and Speed Booster (there is no room: the right of the last two rows is
Aria's divider and its STATUS row). Her level, EXP and the clock stay Aria's, because one level is the party's
(decision H2). No toggling: Fusion's own menu on the station is where her kit is switched (the lead's own route).

**Her portrait (2026-11-13; the lead: "Can you make a little Samus portrait for the image to complete the pause
menu?", then "are you able to make a more detailed looking Samus menu picture with more colors?", and then "Are you
not able to simply copy Samus's facing forward sprite? That would look much better than what you've invented.").**
It is **her own sprite**: the frame Fusion stands her in facing the screen, 24 x 40 px in the middle of the panel
Soma's portrait has, in her own colours, read out of the Fusion half whenever the page draws it. The hand-made
drawing that came before it (48 x 48 in fifteen colours of our own) is gone, and with it
`tools/spikes/samus-menu/portrait.py`. No byte of either game is committed: the unit follows Fusion's own data at
run time, as the rest of this unit does.

*Where she comes from.* mf `sSamusAnim_OnSavePad_Right` (vanilla **0x082CB6B8**), frame 1 - her plain standing
frame, which Fusion's elevator animation points at as well (the same three blobs), so it is a pose and not a step
of either animation. Her graphics are **not compressed**: a blob is two counts in tiles - the upper band and the
lower band of that half of her - and then 8 x 8 4bpp tiles, which Fusion sends to OBJ VRAM at tile 0 (body, upper
band), 20 (legs, upper), 32 (body, lower) and 52 (legs, lower) of a sheet 32 tiles wide (mf
`TransferSamusGraphics`, read). The frame's OAM (0x082CAC42, six pieces) says where each piece of her belongs, and
its pieces are tile-aligned, so a tile of hers is a cell of the picture. The unit reads the animation entry, the
two blobs and the OAM at run time; `tools/fusion_sprite.py` does the same in Python, and the check compares what
the page draws with what it composes (below). VERIFIED: the four ranges - the animation entry (16 B), the body
blob 0x082C6CD4 (482 B), the legs blob 0x0828998C (2 B, empty for this frame) and the OAM (38 B) - hash the same
on **vanilla, mars and mars-demo** (`python3 tools/patchspec.py guard fusion ADDR LEN --base B`, 2026-11-13), so
one address serves every base and the picture is the same picture on all of them.

*Its own palette row.* A cell names the palette row it is drawn with, and the portrait's cells are ours to write,
so the picture does not have to live in the three tones of the page's own row (what the first version did).
Measured with `tools/spikes/samus-menu/palette.py` (VERIFIED, 2026-11-13, one tracer session a page): of the
sixteen rows, the cells of the menu's pages name 1, 2, 3, 4, 6, 7 (status), 8, 10, 12 (SOUL SET), 10 (EQUIP,
ABILITY, CONFIG), 4 and 10 (ITEM USE), 0 and 15 (ENEMY), and the room behind the menu names 0, 1, 2, 4, 6, 13:
**rows 5, 9, 11 and 14 are named by none of them.** The picture takes **row 14**. It is safe to write because the
palette is loaded again at both ends: a sentinel put in all sixteen rows in the room is gone when the menu opens,
and a sentinel put in all sixteen while the menu is up is gone once the room is back (VERIFIED, the same spike),
so nothing of ours outlives the page. Index 1 of the row is the page's **own panel colour**, read from its palette
each frame, so she stands in the panel without a seam; her frame uses **every index but 1** (VERIFIED,
`tools/fusion_sprite.py`: the composed frame uses 2 to 15), which is what leaves that one free.

*It wears the suit she wears* (the lead, 2026-11-13: "If it's possible to have the Samus picture correspond with
the suit she's wearing, that would be ideal. But if not, just stick with the blue fusion design"). Indices 2-15 are
read from mf `gSamusPalette` (Fusion IWRAM 0x03004D28, in her swap buffer) - the palette her sprite itself is drawn
with, which Fusion's `SamusUpdateGraphics` sets from `gEquipment.suitMiscStatus` every frame (mf src/samus.c, read)
and which this unit calls in the castle every frame too. So the picture follows her suit without the unit knowing
anything about suits. VERIFIED (`samus-life` B): with her suit byte set to 0x00, 0x10 and 0x20 in turn and put back,
the picture's fourteen colours are Fusion's own rows for the Fusion suit, Varia and Gravity, read from the ROM
(0x0828DD7C, 0x0828DD9C, 0x0828DDBC). It also follows the suit **a seed gave her**: on the MARS demo she already has
the Gravity suit, so she is purple there and blue on the vanilla demo, matching her sprite in the room in each
(looked at: `build/samus-menu/portrait-zoom.png`, `portrait-zoom-vanilla.png`, `room-zoom.png`, `suit-varia.png`,
`suit-gravity.png`; `tools/spikes/samus-menu/suit_shot.py` takes those three). The same follows for the palettes
Fusion swaps in while she charges a beam or speed-boosts: pausing then leaves the picture in those colours, because
they are the colours her sprite has at that moment. INFERRED from the same routine; not driven in a check.

*Its canvas.* Soma's portrait is 6 x 7 cells (BG1 rows 1-7, columns 1-6; its tiles are 0x62-0x67, 0x6E-0x73,
0x7A-0x85, 0x88-0x8D, 0x94-0x99, 0x9D-0xA2, read off his own page with `tools/spikes/samus-menu`). The picture
takes the upper **six** rows, 36 tiles, 48 x 48 px; the seventh keeps the panel, because three of its tiles are the
page's own "PB" label (0x62, 0x63) and the kit's cursor marker (0x64). That is the whole tile budget of this page:
the menu's other pages own the tiles above 0xA5, and the eighteen stat-label tiles are the kit's letters. Her frame
is 3 x 5 of those cells, so it is centred with 12 px of panel to each side and 4 above and below - not a whole cell,
which is why the unit composes the picture pixel by pixel instead of copying tiles.

*How it is drawn.* The menu loads its own portrait over those tiles whenever the page opens, so the unit compares
three cells of the picture with what it would write there and composes again only then (VERIFIED: opening EQUIP and
coming back to the page shows her again, `build/samus-menu/portrait-back.png`, looked at). The cells and the palette
row are written every frame. Composing costs about 2300 pixels of work once a page-open, inside a menu frame.

Checked, not only looked at: the check reads the 36 tiles out of VRAM, turns them into 48 rows of palette indices
and compares them **row for row with the frame it composes from the Fusion ROM itself** (`tools/fusion_sprite.py`),
so what is judged is her sprite as the game holds it, not our record of it. Looked at as well
(`tools/spikes/samus-menu/portrait_shot.py [zoom] [vanilla|mars]`, which puts the built image in the castle and
keeps `portrait-page.png`, `portrait-zoom.png` - the 48 x 48 at 7x -, `portrait-back.png` and `portrait-enemy.png`;
`tools/spikes/samus-menu/fusion_art.py` is the survey of what pictures of her the Fusion half holds, which is how
this frame was chosen over the status screen's green schematic and the pause screen's own sprites).

What the page shows now, exactly (the check's own screenshot `build/test/samus-life/B-pause.png`, looked at; the
same page with the demo's own figures is `build/samus-menu/portrait-page.png`): top left she stands facing you
in the panel, under her SAMUS and "Lv.01"; in the box HP 57/ 99 with its bar, MP 7/ 10 with its
bar, PB 3/ 10, then her four kit rows, STATUS/GOOD, TIME, RATE, GOLD; below, the menu list
(SOULSET, EQUIP, ITEM USE, ABILITY, SLEEP, CONFIG, ENEMY) and EXP 0 / NEXT 84. The level and EXP are
Soma's; the labels HP and MP are Aria's art and still say HP and MP. Before: `build/samus-life/baseline/pause.png`.

Opening and closing leaves her energy, missiles, power bombs, Soma's own four values and the rest of his block as
they were, and the kit rows read what her own words say (the check pokes beams 0x0B, weapons 0x0A, suit 0x24 and
reads "CHG WID --- WAV", "--- SUP --- DIF", "--- GRA", "SPJ ---" off the page). VERIFIED (`samus-life` B). The other pages (EQUIP, ITEM USE, SOULSET, ABILITY, ENEMY) are **not dressed by us**:
they are untouched code and act on Soma's things. They were opened once each while she plays, for the palette
measurement above (`tools/spikes/samus-menu/palette.py`, a screenshot of each under `build/samus-menu/`): each drew
its own page. With her palette row written, coming back from EQUIP brings her portrait back and ENEMY - the page
whose whole background names palette row 0 - draws as it always did (`portrait-back.png`, `portrait-enemy.png`,
looked at). A potion used from ITEM USE adds to the HP word and caps it at the
max word (cvaos `sub_08021FEC`, read), which are hers, so it heals her: INFERRED; the check uses the same change of
the word as a stand-in, not the menu.

### 5.1 Her own defence, and the suits (2026-11-13)

The lead: "I think we ideally want to try and match the Fusion approach, where the Varia suit and Gravity suit
change the damage modifiers of all the enemies. We don't need to write custom damage modifiers, but each suit
should probably come with a boost to Samus's defense stat."

That is exactly what the patch does, and it needs no table of ours. Aria's hit on the player is
`max(1, (ATK * 4 - DEF * 2) >> 1)`, that is `2 * ATK - DEF`, through the player's own `currentDEF` (cvaos
**0x020131F0**, read in `sub_08021654` at 0x08021704; VERIFIED by reading the decompilation's own asm and the ROM
bytes at that address). A second patch site in that routine (`samus-life-aria-defence`, vanilla **0x08021710**,
right after the load) asks `sm_life_defence` which defence this hit is taken through:

- **Soma**: Aria's own `currentDEF`, unchanged, so nothing of his moves (the check measures this: a zombie takes
  the same off him with the hero units in the image as without them, R0 against R1).
- **Samus**: `DEF_BASE 11`, plus **20 for the Varia Suit and 20 for the Gravity Suit**, independent of each other
  and adding up, so she has 31 with either one and 51 with both (the lead, 2026-11-13: "Varia and Gravity should
  each be an independent +20 in the rando", because a seed hands them out as two separate pickups in either order).
  The suit is Fusion's own `gEquipment.suitMiscStatus` bit 4 and bit 5, read from her swap buffer.

`DEF_BASE` is Soma's own defence at level 1 (11, read off his page), so she starts level with him, and Aria's own
formula then gives the suits Fusion's own shape: against the median regular enemy (ATK 33, so 2 * ATK = 66) she
takes 55 with no suit, 35 with one and 15 with both, before the halving, which is **1.00, 0.64 and 0.27** --
Fusion's own 60 / 30 suit reduction within a few percent, with no damage modifiers written anywhere. The halving of `sm_life_scale_hit` (decision H4)
stays until energy tanks are in the pool, because 99 energy against Soma's 320 HP is the other half of that sum.
Anything the castle ever lets her wear (Aria's own armour and accessories, which the lead means to mix into the
pool) is a further term in the same routine.

**Checked** (`samus-life` S3, a session of its own): in the zombies' corridor of 00-00, one hit in each of the four
suit states -- none, Varia, Gravity, both -- her suit byte set and the defence the unit used recorded. The first hit -- no suit, where her defence
equals Soma's own -- gives Aria's `2 * ATK` for those zombies (18), and each suit is then judged against **Aria's
own formula** for the defence the unit used, not against any record of ours; the session also checks the player's
resist mask is 0, so the plain path is the one running. Measured: defence 11, 31, 31 and 51, and hits of 7, 1, 1 and 1 for
losses of 3, 1, 1 and 1 -- so either suit alone is worth the same and the two together are the sum of the two
apart, which the session judges. Those zombies are weak enough that every suited hit reaches Aria's floor of 1,
which is why the order itself can only be judged as "no suit takes less than a worse one"; the figures are what
prove each suit. The breakage
`no-defence` (`sm_life_defence` returns Aria's own figure, so the suits do nothing) fails nine of those judgments.

## 6. What she collects, and statues

`sm_life_host` (the visitor's "host" event, before every Aria slot write) no longer puts Soma's whole block back. It
takes her last changes from the words, then writes Soma's own HP, MP, max HP, max MP and ailments. Everything else of
the block is as play left it and goes into the slot.

VERIFIED (`samus-life` F and G, on the chip): after gold 4242, experience 77, one more of item 0 and a level-up's
changes (level +1, max HP +12, max MP +4) while she played, the crossing's live slot holds gold 4242, experience 77,
the item, level 2, HP 320, MP 80, max HP 332, max MP 84; her record holds energy 99, missiles 10, power bombs 3; she
arrives with the gold still in the block. The statue's committed slot holds HP 320, MP 80 and the gold.

The pickups were stand-ins: the values were written where Aria's pickup, experience and level-up code writes them
(cvaos `PickupItem` kind 1, `sub_08033CAC`, `sub_08022028`/`sub_08021FEC`, read). **No real heart, money bag, drop,
soul or kill was collected in a run.** INFERRED that they behave the same, because they write the same words; a soul
or an item with a side effect on Soma's stats is ASSUMED harmless and not tried.

**Refills (decision).** One for one: a point of MP refill is a missile, a point of HP refill a point of energy,
capped at her maxima. With no missile tank a heart gives nothing. Power bombs are refilled only by a statue.

**Statues.** Aria's statue fills the HP and MP words to their maxima itself before it saves (measured with the
`no-statue` mutation: energy and missiles were full without our code), which are hers; `sm_life_statue` (a new
visitor event 3, called by `aria_native_save` before her record is written) makes that explicit and adds the power
bombs. Soma's own HP and MP in the saved slot are as he was left: her save does not heal him.

## 7. Decisions the lead may want to overrule

1. **The scheme changed** from the doubled stand-in to "the four words are hers" (section 2). The damage scale stays
   k = 1/2, at least 1; no suit reduction.
2. **Her death is Fusion's**, echo and white flash included, on a black and then white screen, with every other
   sprite and the HUD hidden. About 4 seconds, then about 0.6 s to play.
3. **Aria's own fade of a death is skipped** (4 more seconds of black saved); the castle music therefore plays
   through her death and stops at the clear. Muting it at the start is a sound matter (the sound builder's).
4. **Refill conversion** 1 MP = 1 missile, 1 HP = 1 energy; hearts do nothing for power bombs.
5. **A statue fills energy, missiles and power bombs** and does not heal Soma when she saves.
6. **A level-up while she plays raises Soma's maxima, not hers**, and does not change his current HP or MP.
7. **She is immune to Aria's status ailments** (poison, curse, stone): they are Soma's and are put back each frame.
8. **The pause screen keeps Soma's level and EXP** under the name SAMUS. His stats are her kit, which she can
   switch there, and his portrait is hers (2026-11-13). The labels stay HP and MP; power bombs get a PB row.
9. **The HUD's counts have no icons**; they appear only for weapons she owns.
10. **The arm-cannon offsets were corrected** in `sm_aria_draw` (section 1), in the weapons builder's ground.

## 8. Costs, RAM, sites

- Unit size: 9772 bytes at 0x09020000 (was 6184). VERIFIED (build info).
- Per frame: one pass over four words and 8 bytes, and three slots for the HUD's pointer, before her swap; not timed
  separately (her update's scanline counters were not re-read. ASSUMED a scanline or two). While she dies, the
  VBlank hook walks Aria's 128 OAM entries once. While the pause page is up, about 200 bytes of VRAM a frame.
- Aria code patched: **0x0802173C**, 8 bytes, long jump through r3, guard in `src/samus/patches.json`
  (`samus-life-aria-damage`). Inert for Soma (R0/R1).
- EWRAM used: **0x0203F600-0x0203F75F** (`LIFE`: state and counters 0x00-0x27, kept tiles 0x40-0x8F, the pause
  screen's six tiles 0xA0-0x15F), in the area the unit already uses (0x0203F400-0x0203F5FF), zero at every boot of
  Aria. ASSUMED free as that area is.
- Aria RAM written while she plays: the four words and the ailments (block +0x14..+0x25), the HUD's shown figures
  0x02000404-0x0200040B once per boot, the HP display entity's draw pointer, at her death 0x02000064/65 and bit 0x10
  of 0x0200042C; hardware BLDCNT/BLDY and OAM while she dies; BG0/BG1 cells and six BG tiles while the pause page is
  up; `PROJ_PALBUF` (her beam palette buffer) while she dies.
- Test switches (zero in play): `LIFE`+1 bit0 the m3 death, bit1 no pause dressing, bit2 the m3 host rule.

## 9. The check and its mutations

`python3 tools/test_emu.py samus-life` (about 13 s; also `samus-life-mars`, `samus-life-mars-demo`). Five tracer
sessions: R0 (Soma, image without the hero units: a zombie's hit), R1 (Soma, the test image: HUD at 57 HP, pause
screen, the same zombie), R2 (Fusion's own death on the station), S1 (A figures, B pause, F collecting and a crossing,
G statue, E death without a hit and the restore), S2 (C a real hit, D a killing hit and the restore). What is compared
with the game itself: the HUD's entries with Aria's for Soma; the pause page's cells with Soma's page; the damage with
what the same zombie takes off Soma; her death with Fusion's own, frame by frame.

`AOF_LIFE_MUTATE=<name> python3 tools/test_emu.py --out build/sl/mut-<name> samus-life`. VERIFIED (2026-11-11, each
run; results in `build/sl/mut-*/samus-life/summary.json`):

| Mutation | Breaks | Result |
|---|---|---|
| `no-scale` | `sm_life_scale_hit` returns at once | FAIL C: the zombie took 7 off her, not 3 |
| `old-death` | the m3 death (slot 0 to Soma's update) | FAIL E (no death of her own, 0 dying frames, no restore) and D (Soma's update, not her dying pose) |
| `host-m3` | the m3 rule: his whole block back | FAIL F (live slot gold 0, experience 0, level 1), G (slot gold 0), E |
| `host-off` | `sm_life_host` does nothing | FAIL F and G: the slots hold HP 99, MP 10, her figures, as Soma's |
| `no-statue` | `sm_life_statue` does nothing | FAIL G: power bombs 1 of 10 after the save, in RAM and in the record |
| `no-menu` | the pause page is not dressed | FAIL B: Soma's portrait cells, his name tiles, no PB row |
| `no-defence` | `sm_life_defence` returns Aria's own figure, so her suits do nothing | FAIL S3, nine judgments (2026-11-13): the defence of each of the four hits is Soma's own 11, not hers, and every suited hit takes 7 for a loss of 3 where Aria's own formula for her defence gives 1 |
| `no-portrait` | `sm_life_portrait` does nothing | FAIL B, ten judgments (2026-11-13): Soma's portrait cells and his graphics are on her page, all 48 rows of the picture differ from the frame composed from the ROM, her palette row is not written (all zero, so the background is 0x0000 against the page's own panel colour 0x0003), it does not match her sprite's palette in any of the three suits, and the row below the picture holds his tiles |
| `no-hud` | the HUD's draw is not replaced | FAIL A: no second row of digits |

The older checks changed with the rules (`samus_in_aria.py`, `samus_edges.py`): the gold she picks up is now kept
(B, D, H), 40 off the word is 40 energy (E, H), the statue heals her (C), and her death keeps her update (D).

### 9.1 The whole suite, and two expected failures

`make test-unit`: 164 tests OK. `make guards`: every guard ok on every base (the new one included).
`python3 tools/test_emu.py --jobs 3 --out build/test-all` (89 checks, the three new ones included): **87 PASS, 2
FAIL**: `heroes` and `heroes-mars`, each with the same three problems, all one fact: that check reads her energy
(a mark, 23) BEFORE the statue save and expects the checkpoint's record, the state after her death and the state
after Continue to hold 23. With "a statue heals whoever saves" they hold 99, her maximum: `record_energy 99`,
`energy 99` at the statue after the death, `energy 99` after Continue, room 03-21 each time. Every other assertion
of both checks passes (the crossings, her kit both ways, the station death and the restore, Soma's sessions, every
frame judged, ownership). `tools/emu_checks/heroes_play.py` is not this builder's file: **it needs one line moved**,
`e_save = t.read(EQ_SWAP, 16)` from before `statue(p)` to after it (session S), and its docstring's "her energy as
saved" then means her healed energy. Not re-run with that change. VERIFIED as far as the summaries show
(`build/test-all/heroes/summary.json`, `heroes-mars/summary.json`); the cause is INFERRED from the three numbers.

After the final edits of the check file (the reference R0 and the START assertion) `samus-life` on the three bases
and the seven mutations were run again (`build/sl/final/`, `build/sl/mut-*`); `samus-in-aria` and
`samus-in-aria-edges` still fail under their own mutation `AOF_SAMUS_MUTATE=visitor-off` (no record, she arrives
fresh; the live slot holds her figures as Soma's). VERIFIED. `make demo` and `make demo-mars` build (SHA-1 4a5e017a...
and 69a43d3d...). On the mars-demo image the `heroes-mars` screenshots show her in the castle with her seed's kit:
`S-2-castle.png` (41 in the circle, the check's mark; 10 and 10 under the bars) and `S-5-saved.png` (99, 10, 10 at
the statue, her arm cannon drawn), both looked at.

## 10. For the integrator and the other builders

- `src/samus/samus.c`: `sm_update` (two locals; the m3 death block and the m3 HP-word block replaced by calls into
  life.c; collision, scrolling and the hurt pose made conditional on dying; two calls around
  `sm_SamusCallUpdateGraphics`), `sm_visitor_event` (host event, new event 3, a settle call), `sm_aria_draw` (one
  call at the top; the two arm-cannon `gfx_part` offsets). A weapons builder who corrected the same offsets has the
  same two lines.
- While she dies her update clears Fusion's projectile slots and writes the dying pose's second palette row into
  `PROJ_PALBUF`, which `sm_aria_draw` copies to OBJ row 15. A builder who moves her weapon palettes or draws through
  other rows must keep "entries of Fusion palette row 1 show `PROJ_PALBUF`" true while she dies, or give life.c the new
  place.
- `src/aria/crossing.c`: `VISITOR_STATUE` (3), called first in `aria_native_save`.
- `src/samus/patches.json`, `symbols.txt`: one block each at the end.
- Any other patch inside Aria's `DamagePlayer` at 0x0802173C-0x08021743 collides.
- The demo images change (both have the hero units): `heroes` and `heroes-mars` record a new `image_sha1`.
- `tools/emu_checks/heroes_play.py` must read `e_save` after the statue save (section 9.1); until then `heroes` and
  `heroes-mars` fail on that one fact.
- Sound: nothing is muted or played at her death.

What the shared documents should now say:
- `m3-samus-in-aria.md` section 7: items 3 to 7 are repaired by this page; section 4's rows Damage, Pickups, Saving,
  Dying, Pause menu are superseded; "Soma's HP word stands for her energy in his units" is no longer true.
- `m3-heroes.md` section 5, Samus in the castle: her death is her own; the HUD and pause screen show her figures;
  what she collects stays Soma's; statues heal her; her arm cannon is drawn.
- `00-lead-directives.md`: the two provisional Readings are built as sections 2, 5 and 6 here say; the decisions of
  section 7 wait for the lead.
- `CLAUDE.md` / `README.md`: three more emulator checks (`samus-life`, `-mars`, `-mars-demo`).
- `docs/README.md`: index this page.

## 11. Not done, or not verified

- Nothing on hardware. The death's brightness writes and the pause dressing depend on running after Aria's VBlank
  copy; on hardware the order is the same code path but was not measured.
- No real pickup, drop, soul, kill, level-up or potion from the menu was run (section 6): stand-ins on the words.
- The pause screen's other pages were not opened. A page other than the status page that shows the name plate's
  tiles would show SAMUS too (ASSUMED fine); one that shows the portrait's tiles 0x62-0x63 while she owns power bombs
  would show "PB" in them (not looked for).
- A hit larger than her energy from a boss, spikes, falling, or any Aria damage that does not pass `DamagePlayer`
  (not looked for): it would lower the word unscaled, and still kill her through her own death when it reaches 0.
- Her death in a room that scrolls, at a room's edge, in water, in a boss room, with projectiles alive, or during a
  door transition: only 03-23, the corridor beyond 00-00 and the save room were run.
- Max missiles 0 with the max MP word 0 was never tried (the word is held at 1).
- The music during her death (decision 3). Her sounds: not this piece.
- No Samus portrait on the pause screen; no energy tanks on the HUD.
