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
