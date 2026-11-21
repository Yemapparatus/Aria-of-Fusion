/* Lane S, round 6's playtest batch (docs/design/m12-sax-soma.md 15; the lead, 2026-11-21: "since it was a MARS build
 * with no Metroids or Metroid requirement, the final boss wouldn't spawn").
 *
 * The playtest image (make samus-mode) is built on the bare MARS base, whose RequiredMetroidCount is the base patch's
 * default, 4 of a TotalMetroidCount of 5 (VERIFIED: read in the ROM through MARS's MetroidCountPointer, 0x087FF010).
 * MARS's go mode asks for that many infant Metroids twice: CheckEvent's case 0x63 (the Operations Deck's room state and
 * the event's spritesets, mars-fusion-asm nonlinear/room-states.s) and @CheckSaxShouldSpawn (bosses.s, the SA-X boss's
 * wake). Soma's pickups (seeds/soma-pickups.json) put his things at every station spot, so no Metroid is ever given
 * there and go mode never came. In the playtest images (the samus-mode patch group) MARS's five reads of
 * RequiredMetroidCount (those two, the Metroid pickup's message, messages.s and item-select.s's counts) are pointed at
 * the byte below instead, as a seed whose required count is 0 has it (MARS's patcher writes 0 there for such a seed:
 * the MARS demo base's seed, VERIFIED 0 in its ROM). The pointers are literal-pool words (patches.json
 * fusion-mars-req-metroids-*), the same bytes on the bare and the seeded MARS base. */

#if AOF_SAMUS_MODE   /* (lane I, at the merge: only in the playtest images, the only ones that take the patches, so
                      * that every other image, the vanilla-based demo among them, stays byte for byte as before) */
const unsigned char fusion_required_metroids_none = 0;
#endif
