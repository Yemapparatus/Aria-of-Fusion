# M7: the lead's sixth play report, taken up (2026-11-16)

The lead played the Samus playtest mode (`make samus-mode`, `m7-samus-mode.md`) up to Graham and reported in
`00-lead-directives.md` (its section of 2026-11-16, with the answers of the same day). The lead's instruction for the
list: "Finish that full testing list and report back. If you have questions, use your best judgement. Try to keep it
lean". Each item below says what was measured, what was changed, and the check that judges it (and the mutation the
check fails on).

## 1. Her damage: beams x 2, missiles x 1/2

**Decided by the lead.** Until now one scale, `SHOT_S` 3, turned every hit's Fusion (MARS) damage into the attack
Aria's own damage step receives (`m5-samus-castle.md` 7). `weapons.c` `shot_attack` now gives beams (types 0-9, the
charged ones, and the flare, 15) x 6 and missiles (10-14, and the diffusion flake, 18) x 3/2; bombs, power bombs and
contact keep x 3. What doubles or halves is the attack; Aria's step takes the enemy's defence off it as for Soma, so
against an enemy with defence the damage moves by a little more than the factor (INFERRED from the step's formula).

Check `samus-damage-mars-demo`, extended: after the beam hits, she is given missiles, arms them (R) and hits a zombie
of 00-03. VERIFIED (2026-11-16): her beam (MARS beam damage 5) handed over 30, her missile (MARS 45) 67, and Aria
drew 66 against defence 1, its own step's figure. Mutation `scale` (`SM_MUT_DAMAGE_SCALE_ONE`, one x 3 for
everything): beam 15 and missile 135, both judgments fail.

## 2. The departure: the ship pulling out, without the station

**The lead:** "The cutscene video shows the station crashing when I prefered the beginning when the ship pulls out".
The ending's first scene (mf `ending_cutscene.c`, `EndingBslCrashing`) starts the station falling on its first frame
and strikes SR388 (sub-stage 2) about 210 frames in, while the close-up ship waits 240 frames before it pulls out
(read; measured: the impact at 213 frames into sub-stage 1). So no cut of the scene shows the ship without the
station. **Best judgement taken:** the station's three sprites (types 1-3: the station, its re-entry plasma, its
debris) are ended on every frame, the two ships fly out over the planet alone (the small one from about 150 frames,
the close-up one from 240), and the hand-over follows the frame the second ship has left (about 5.5 s of scene).
`src/fusion/crossing.c` `fusion_mode_depart_frame`. VERIFIED by pictures (`tools/spikes/samus-mode/departure.py`,
build/samus-mode-departure/): at 160 frames the small ship, at 260 the close-up ship, at 300 the planet alone; no
station in any. Measured on the way: a sprite whose type alone is cleared is still run and drawn; the scene's loops go
by the live bit (+0x18 bit 0), so both are cleared.

Check `samus-mode`, departure judged anew: at least 250 frames of the leaving sub-stage, no station sprite (types 1-3,
or any live entry but the ships) on any frame after the scene's set-up, no impact, the hand-over within 20 frames of
both ships gone. VERIFIED: 323 frames, 0 station frames, no impact, hand-over 20 frames after. Mutation `station`
(`FUSION_MUT_KEEP_STATION`, the cut of 2026-11-15): 225 station frames and the impact, fails.
