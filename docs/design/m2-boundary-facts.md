# M2: what every boundary end asks of a hero

Status: first table, 2026-11-11 (one-hour push). For the seed logic to start from. Not a decision.

The data is `crossings/boundary-facts.json`, built by `tools/spikes/bounds-facts/make_facts.py` and read, validated
and counted by `tools/boundary_facts.py` (`check`, `table`, `counts`; unit tests `tools/tests/test_boundary_facts.py`).
`check` fails when an end named in `crossings/fusion.json` or `crossings/aria.json` has no row.

## 1. What a row says

- One row per end name used in `crossings/*.json`: 34 Fusion ends (14 tube, 6 passage, 14 elevator) and 32 Aria ends
  (transition rooms 00-04 to 10-07), 66 in all. Seven more names are test or demo points (`md-docking-hall`,
  `s1-save-room`, `castle-corridor-00-00`, `dance-hall-03-20`, `save-room-03-21`) or aliases
  (`dance-hall-03-23` = `bound-03-23-right`, `dance-hall-03-23-west` = `bound-03-23-left`); they have rows of kind
  `test point` or `alias` and are left out of every count.
- **Areas**: the first is the end's own area, the one the arriving hero walks into; the second is the area across.
  For an Aria end, `bound-R-left` arrives at R's left edge, so the hero walks right into R's right neighbour
  (`walks_into` in the JSON), as corrected in port-hero-gates.md section 7.
- **arrive**: arriving through the end and walking on into the area. **leave**: coming from the area and leaving
  through the end.
- **needs**: `-` (nothing), abilities joined by `+` (all of them), alternatives joined by `or` (`[[a],[b]]` in the
  JSON), `security-N` (Fusion hatch level), or `unknown` / `disputed` / `impossible`.
- **Evidence** in brackets: `[e]` emulator, `[m]` model (a block-grid walk; a lower bound), `[r]` reading. Each JSON
  entry also names its source document and carries a note.
- **Soma in Fusion** is never measured past the tube room: his rows are Samus's needs translated by the table in
  port-hero-gates.md section 4 (Morph -> slide, Screw -> a soul flagged screw, Bombs -> a soul flagged bomb, Speed ->
  Black Panther flagged speed, Space Jump -> Giant Bat, Hi-Jump -> Hippogryph). INFERRED. Which souls stand for
  Screw, Bombs and the rest is an open design choice. Soma riding a Fusion elevator needs port code
  (port-terrain-fit.md); the elevator rows assume it exists. ASSUMED.
- **Aria leave** entries copy the arrive entry: the castle walk is a symmetric flood fill and does not model one-way
  drops. INFERRED. A ledge that needs Hi-Jump going one way may need nothing the other way.

Sources: m2-boundaries-fusion.md (walk-on runs), m2-boundaries-elevators.md (rides), m2-boundaries-aria.md (the 32
ends), port-hero-gates.md (block-grid walk per kit, `build/hero-gates/*_gates.json`), port-mars-bounds.md (clip
model with the verifier's locked-hatch corrections), port-terrain-fit.md (box fit; its emulator runs).

## 2. The table

| End | Areas (own / other) | Kind | Faces arriving | Samus arrive | Samus leave | Soma arrive | Soma leave | Disagreement |
|---|---|---|---|---|---|---|---|---|
| md-lab-elev-md | Main Deck / Sector 1 (SRX) | elevator | rides in | security-4 [m] | security-4 [m] | security-4 [m] | security-4 [m] |  |
| md-lab-elev-s1 | Sector 1 (SRX) / Main Deck | elevator | rides in | bombs [m] | bombs [m] | soul:bomb [m] | soul:bomb [m] | yes |
| md-s1-elev-md | Main Deck / Sector 1 (SRX) | elevator | rides in | - [m] | - [m] | - [m] | - [m] |  |
| md-s1-elev-s1 | Sector 1 (SRX) / Main Deck | elevator | rides in | - [e] | - [m] | - [m] | - [m] |  |
| md-s2-elev-md | Main Deck / Sector 2 (TRO) | elevator | rides in | - [m] | - [m] | - [m] | - [m] |  |
| md-s2-elev-s2 | Sector 2 (TRO) / Main Deck | elevator | rides in | - [m] | - [m] | - [m] | - [m] |  |
| md-s2-passage-b-md | Main Deck / Sector 2 (TRO) | passage | right (ball) | - [e] | morph [m] | - [m] | slide [m] |  |
| md-s2-passage-b-s2 | Sector 2 (TRO) / Main Deck | passage | left (ball) | unknown [e] | morph+bombs [m] | unknown [m] | slide+soul:bomb [m] |  |
| md-s2-passage-md | Main Deck / Sector 2 (TRO) | passage | right (ball) | bombs [e] | morph [m] | unknown [m] | slide [m] | yes |
| md-s2-passage-s2 | Sector 2 (TRO) / Main Deck | passage | left (ball) | bombs [m] | morph+bombs [m] | soul:bomb [m] | slide+soul:bomb [m] | yes |
| md-s3-elev-md | Main Deck / Sector 3 (PYR) | elevator | rides in | security-1 [e] | security-1 [m] | security-1 [m] | security-1 [m] | yes |
| md-s3-elev-s3 | Sector 3 (PYR) / Main Deck | elevator | rides in | - [m] | - [m] | - [m] | - [m] |  |
| md-s4-elev-md | Main Deck / Sector 4 (AQA) | elevator | rides in | security-1 [m] | security-1 [m] | security-1 [m] | security-1 [m] | yes |
| md-s4-elev-s4 | Sector 4 (AQA) / Main Deck | elevator | rides in | - [m] | - [m] | - [m] | - [m] |  |
| md-s5-elev-md | Main Deck / Sector 5 (ARC) | elevator | rides in | security-2 [m] | security-2 [m] | security-2 [m] | security-2 [m] | yes |
| md-s5-elev-s5 | Sector 5 (ARC) / Main Deck | elevator | rides in | - [m] | - [m] | - [m] | - [m] |  |
| md-s6-elev-md | Main Deck / Sector 6 (NOC) | elevator | rides in | security-2 [m] | security-2 [m] | security-2 [m] | security-2 [m] | yes |
| md-s6-elev-s6 | Sector 6 (NOC) / Main Deck | elevator | rides in | - [m] | - [m] | - [m] | - [m] |  |
| md-s6-passage-md | Main Deck / Sector 6 (NOC) | passage | left (ball) | security-4 [e] | morph+security-4 [m] | security-4 [m] | slide+security-4 [m] |  |
| md-s6-passage-s6 | Sector 6 (NOC) / Main Deck | passage | right (ball) | space [e] | morph+security-4 [m] | giant-bat [m] | slide+security-4 [m] | yes |
| s1-s2-tube-s1 | Sector 1 (SRX) / Sector 2 (TRO) | tube | left | morph+screw+security-2 [m] | morph+screw+security-2 [m] | slide+soul:screw+security-2 [m] | slide+soul:screw+security-2 [m] |  |
| s1-s2-tube-s2 | Sector 2 (TRO) / Sector 1 (SRX) | tube | right | screw [m] | screw [m] | soul:screw [m] | soul:screw [m] |  |
| s1-s3-tube-s3 | Sector 3 (PYR) / Sector 1 (SRX) | tube | left | screw [m] | screw [m] | soul:screw [m] | soul:screw [m] |  |
| s1-west-tube | Sector 1 (SRX) / Sector 3 (PYR) | tube | right | morph+screw+space [e] | morph+screw+space+security-1 [m] | slide+soul:screw+giant-bat [m] | slide+soul:screw+giant-bat+security-1 [m] | yes |
| s2-s4-tube-s2 | Sector 2 (TRO) / Sector 4 (AQA) | tube | left | screw [e] | screw [e] | soul:screw [m] | soul:screw [m] |  |
| s2-s4-tube-s4 | Sector 4 (AQA) / Sector 2 (TRO) | tube | right | screw+space [m] | screw [m] | soul:screw+giant-bat [m] | soul:screw [m] | yes |
| s3-s5-tube-s3 | Sector 3 (PYR) / Sector 5 (ARC) | tube | right | bombs+screw [m] | unknown [m] | soul:bomb+soul:screw [m] | unknown [m] | yes |
| s3-s5-tube-s5 | Sector 5 (ARC) / Sector 3 (PYR) | tube | left | - [e] | - [m] | - [m] | - [m] |  |
| s4-s5-tube-s4 | Sector 4 (AQA) / Sector 5 (ARC) | tube | right | security-4 or speed [e] | security-4 or speed [e] | security-4 or soul:speed (Black Panther) [m] | security-4 or soul:speed (Black Panther) [m] | yes |
| s4-s5-tube-s5 | Sector 5 (ARC) / Sector 4 (AQA) | tube | left | speed [m] | speed [m] | soul:speed (Black Panther) [m] | soul:speed (Black Panther) [m] |  |
| s4-s6-tube-s4 | Sector 4 (AQA) / Sector 6 (NOC) | tube | left | morph [m] | morph [m] | slide [m] | slide [m] |  |
| s4-s6-tube-s6 | Sector 6 (NOC) / Sector 4 (AQA) | tube | right | bombs+screw [m] | unknown [m] | soul:bomb+soul:screw [m] | unknown [m] | yes |
| s5-s6-tube-s5 | Sector 5 (ARC) / Sector 6 (NOC) | tube | right | screw+security-3 [e] | screw+security-3 [e] | soul:screw+security-3 [m] | soul:screw+security-3 [m] |  |
| s5-s6-tube-s6 | Sector 6 (NOC) / Sector 5 (ARC) | tube | left | screw [e] | screw [e] | soul:screw [m] | soul:screw [m] |  |
| bound-00-04-left | Castle Corridor / Underground Reservoir | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-04-right | Underground Reservoir / Castle Corridor | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-07-left | Castle Corridor / Dance Hall | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-07-right | Dance Hall / Castle Corridor | transition room | left | morph [m] | morph [m] | slide [m] | slide [m] |  |
| bound-00-27-left | Floating Garden / Castle Corridor | transition room | right | morph [m] | morph [m] | slide [m] | slide [m] | yes |
| bound-00-27-right | Castle Corridor / Floating Garden | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-28-left | Underground Reservoir / Castle Corridor | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-28-right | Castle Corridor / Underground Reservoir | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-29-left | Castle Corridor / Top Floor | transition room | right | - [m] | - [m] | - [e] | - [m] |  |
| bound-00-29-right | Top Floor / Castle Corridor | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-30-left | Clock Tower / Castle Corridor | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-30-right | Castle Corridor / Clock Tower | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-32-left | Chapel / Castle Corridor | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-32-right | Castle Corridor / Chapel | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-00-34-left | Inner Quarters / Castle Corridor | transition room | right | morph [m] | morph [m] | slide [m] | slide [m] |  |
| bound-00-34-right | Castle Corridor / Inner Quarters | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-01-13-left | Study / Chapel | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-01-13-right | Chapel / Study | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-02-13-left | Study / Forbidden Area | transition room | right | unknown [m] | unknown [m] | unknown [m] | unknown [m] | yes |
| bound-02-13-right | Forbidden Area / Study | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-03-23-left | Inner Quarters / Dance Hall | transition room | right | morph [m] | morph [m] | slide [m] | slide [m] |  |
| bound-03-23-right | Dance Hall / Inner Quarters | transition room | left | hijump [m] | hijump [m] | hippogryph [m] | hippogryph [m] |  |
| bound-04-15-left | Top Floor / Inner Quarters | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-04-15-right | Inner Quarters / Top Floor | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-06-34-left | Floating Garden / Clock Tower | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-06-34-right | Clock Tower / Floating Garden | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-07-38-left | Underground Reservoir / The Arena | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-07-38-right | The Arena / Underground Reservoir | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-09-24-left | Clock Tower / Top Floor | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-09-24-right | Top Floor / Clock Tower | transition room | left | - [m] | - [m] | - [m] | - [m] |  |
| bound-10-07-left | Forbidden Area / Underground Reservoir | transition room | right | - [m] | - [m] | - [m] | - [m] |  |
| bound-10-07-right | Underground Reservoir / Forbidden Area | transition room | left | - [m] | - [m] | - [m] | - [m] |  |

`*`-marked rows ("Disagreement: yes") carry the disagreement text in the JSON. In short:

| End | Disagreement |
|---|---|
| s1-west-tube | the model's Morph + Screw under-counts the emulator's Morph + Screw + Space Jump (m1-mars-base.md 19.3); emulator taken |
| s2-s4-tube-s4 | port-hero-gates: Screw + Space Jump; port-mars-bounds: Screw (both models) |
| s3-s5-tube-s3, s4-s6-tube-s6 | port-hero-gates: Bombs + Screw; port-mars-bounds: "several items or a security level" (leave set to unknown) |
| s4-s5-tube-s4 | hero-gates model: nothing; the mars-bounds verifier's emulator run: Security Level 4 or Speed Booster. Emulator taken |
| md-s2-passage-md | blocks in the tunnel read as bomb blocks (m2-boundaries-fusion, ASSUMED) or shot blocks (port-terrain-fit); a ball breaks either only with Bombs (INFERRED) |
| md-s2-passage-s2 | two emulator runs disagreed; resolved in section 3 |
| md-s6-passage-s6 | hero-gates: Space Jump (room 20); mars-bounds: Morph + red hatch |
| md-s3..s6-elev-md | hero-gates: nothing (hatches as air); mars-bounds verifier: a locked lobby hatch. S3 tested in section 3 |
| md-lab-elev-s1 | hero-gates: Bombs (room 1/30); mars-bounds: nothing (room 1/31 only). Tested in section 3 |
| bound-00-27-left | hero-gates walk: a 16 px crawl into 05-01 for both heroes; port-terrain-fit: 05-01 is open for Soma, ball-only for Samus |
| bound-02-13-left | the walk finds no exit of 02-14 for either hero; unexplained |

## 3. Three disagreements tested in the emulator

Script `tools/spikes/bounds-facts/walk.py` (cold-boot arrival into one Fusion end, vanilla base, `--units fusion`,
fresh Samus with no items and security 0, a scripted key sequence; outputs and screenshots in
`build/bounds-facts/<run>/`). One run at a time, each under 30 s.

| End | Run | Result | Verdict |
|---|---|---|---|
| md-s2-passage-s2 | `tro24`: LEFT in ball pose with UP taps (port-terrain-fit's sequence), then 600 frames LEFT with jumps and shots, then 300 RIGHT | stays a ball, drops down the one-block shaft to y 1215, walks out into 2/56; stops in 2/56 at x 1182; walks back into 2/24 (final screenshot: bottom of 2/24 by a hatch) | **Both earlier runs are right**: the arrival leads on to 2/56 only if she stays a ball through the shaft; m2-boundaries-fusion's walk unmorphed first and stuck in the vine pit. Beyond 2/56: not left in 600 frames, consistent with the model's Bombs (not proof). VERIFIED (emulator) up to 2/56 |
| md-lab-elev-s1 | `lab-s1`: ride in, 400 LEFT, 600 RIGHT, with jumps and shots | rides into 1/31, walks on into 1/30, stops there at x 545 | supports port-hero-gates (room 1/30 gates the way) over "nothing"; the blocker is not identified in the screenshot. Bombs stays a model claim |
| md-s3-elev-md | `hub-s3`: ride in, 400 LEFT, 600 RIGHT, with jumps and shots | rides into the S3 lobby 0/29, reaches the left and right hatches and opens neither (screenshot: both hatches green, Samus at the right one) | **a fresh Samus cannot leave the S3 lobby**: VERIFIED (emulator). The verifier's correction stands; port-hero-gates' "nothing" is wrong here. The level is not measured: the model says 1, the colour reads green (level 2 in Fusion's scheme, INFERRED) |

Not run: the other three hub lobbies (S4-S6), any Soma walk past a Fusion tube room, any Samus walk in the castle.

## 4. The counts

From `python3 tools/boundary_facts.py counts` (output in `build/bounds-facts/counts.json`). "Open" = needs nothing
in that direction, by whatever evidence the row has (mostly model lower bounds).

| | Ends | Samus: open both ways | Samus: open arriving | Soma: open both ways | Soma: open arriving |
|---|---|---|---|---|---|
| Fusion (station) | 34 | 9 | 10 | 9 | 10 |
| Aria (castle) | 32 | 26 | 26 | 26 | 26 |
| Both | 66 | 35 | 36 | 35 | 36 |

- **Fusion, open both ways (9)**: `md-s1-elev-md`, `md-s2-elev-md`, the six sector-side elevator ends
  `md-s1..s6-elev-s*`, and `s3-s5-tube-s5`. `md-s2-passage-b-md` is open arriving only (leaving needs Morph).
- Emulator evidence among them is thin: `md-s1-elev-s1` and `s3-s5-tube-s5` are emulator-open arriving; every
  leave entry and the other sector-side elevator ends are model results with hatches treated as air, so some may close
  when walked (the S3 lobby did). INFERRED.
- **Every station area has at least one open end** by this count, but only through elevator ends. **No sector tube
  end except S5's `s3-s5-tube-s5` is open**, and **no one-block passage is open both ways**. If the sector-side
  elevator ends close the way the S3 lobby did, S2-S6 may have none: re-walk those six ends first.
- **Aria, open both ways (26 of 32)**, the same 26 for both heroes. The six that are not: `bound-03-23-left`,
  `bound-00-34-left`, `bound-00-07-right`, `bound-00-27-left` (a 16 px crawl: Morph / slide), `bound-03-23-right`
  (Hi-Jump / Hippogryph) and `bound-02-13-left` (unknown).
- **Castle areas with no open end: Dance Hall** (03-13 behind a ledge, 03-14 behind a crawl), for both heroes. The
  Chaotic Realm and the areas with no boundary room have no ends at all.
- Soma's Fusion figures equal Samus's by construction (translated rows), not by measurement.
