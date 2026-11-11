/* Soma as the visitor in Fusion: every number of decision H4 in one place (docs/design/m3-soma-in-fusion.md 5).
 * Provisional, from port-soma-hud-menu.md section 3 as its verifier corrected it. All tunable; none is seed data yet. */
#ifndef SOMA_NUMBERS_H
#define SOMA_NUMBERS_H

/* A first visit with no valid record: Soma's own new-game HP and MP in Aria's terms. 320 VERIFIED in Aria by the
 * soma-fix stage (port-soma-all.md 2.4); 120 ASSUMED (the test unit's figure, not measured). */
#define SOMA_FRESH_HP 320
#define SOMA_FRESH_MP 120

/* Damage in: Fusion's contact damage (as Fusion measured it for Samus: after her suit, capped by her energy) is read
 * as an Aria ATK and Aria's own rule applied: damage = 2 x c x ATK - DEF, at least 1 (DamagePlayer, vanilla Aria
 * 0x08021654). c = SOMA_DMG_IN_NUM / SOMA_DMG_IN_DEN = 1.0. DEF is not in the record's player block (Aria computes
 * it from equipment), so a fixed DEF stands in: 11, Soma's DEF at level 1 (port-soma-hud-menu.md 3; ASSUMED for any
 * other level). */
#define SOMA_DMG_IN_NUM 1
#define SOMA_DMG_IN_DEN 1
#define SOMA_DEF 11

/* Damage out: Soma's swing ATK (Aria weapon record +0xA) divided by K = 10 into Fusion health, the remainder carried
 * per sprite slot (soma.c swing_hit). Bosses would want K = 3-5 (not built: one K for every sprite). */
#define SOMA_DMG_OUT_K 10

/* The thrown soul's MP cost (soma.c soul_throw). */
#define SOMA_SOUL_MP 5

/* Moves granted to the visitor (soma.c SomaState +0x22: bit 0 back-dash, bit 1 slide, bit 2 double jump). Back-dash and
 * slide are Soma's own moves from the start of Aria (ASSUMED from the game; the soma-fix stage could not start either
 * in its Aria runs, port-soma-all.md 2.4, so this is not measured). The slide is what lets him through Fusion's
 * one-block (16 px) passages: an arrival there starts crouched (14 px) and only a slide moves him. Double jump is a
 * soul (Malphas) and is not granted: the record's soul bits are not read yet. */
#define SOMA_VISITOR_ABILITIES 0x03

#endif
