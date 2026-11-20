#!/usr/bin/env python3
"""Build crossings/boundary-facts.json from the boundary documents.

Fusion rows are transcribed by hand from docs/design/m2-boundaries-fusion.md, m2-boundaries-elevators.md,
port-mars-bounds.md (verifier-corrected), port-hero-gates.md and port-terrain-fit.md. Aria rows come from the
block-grid walk output build/hero-gates/aria_gates.json (port-hero-gates.md, sides corrected as in its section 7)
plus the emulator results quoted in the documents.

Usage: python3 tools/spikes/bounds-facts/make_facts.py [--gates build/hero-gates/aria_gates.json]
Writes crossings/boundary-facts.json. No ROM bytes: only names, numbers and requirement words.
"""
import argparse
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[3]

FAREA = {0: "Main Deck", 1: "Sector 1 (SRX)", 2: "Sector 2 (TRO)", 3: "Sector 3 (PYR)",
         4: "Sector 4 (AQA)", 5: "Sector 5 (ARC)", 6: "Sector 6 (NOC)"}
AAREA = {"00": "Castle Corridor", "01": "Chapel", "02": "Study", "03": "Dance Hall", "04": "Inner Quarters",
         "05": "Floating Garden", "06": "Clock Tower", "07": "Underground Reservoir", "08": "The Arena",
         "09": "Top Floor", "10": "Forbidden Area"}

# Samus ability -> Soma counterpart (port-hero-gates.md section 4; the soul choices are open design).
# Power Bombs: Mandragora or Bomber Armor (the lead, 2026-11-19, m8-soma-souls.md 7.10); no end of the facts asks
# for them today, so the word is in no row.
SOMA_OF = {"morph": "slide", "bombs": "soul:bomb", "missiles": "soul:missile",
           "pbombs": "soul:power-bomb (Mandragora, Bomber Armor)",
           "screw": "soul:screw", "speed": "soul:speed (Black Panther)", "space": "giant-bat",
           "hijump": "hippogryph", "gravity": "skula",
           # the lead, 2026-11-19 (b380b82, m8-soma-souls.md 7.4): his logical Wave Beam, these twelve souls only
           "wave": "soul:wave-beam (Altair, Arachne, Axe Armor, Beam Skeleton, Demon Lord, Legion, Lightning Doll, Nightmare, Siren, Tiny Devil, Valkyrie, Creaking Skull)"}
SAMUS_OF = {"slide": "morph", "hippogryph": "hijump", "malphas": "hijump", "bat": "space"}

D_FUS = "m2-boundaries-fusion.md"
D_ELV = "m2-boundaries-elevators.md"
D_MARS = "port-mars-bounds.md"
D_GATE = "port-hero-gates.md"
D_FIT = "port-terrain-fit.md"
D_ARIA = "m2-boundaries-aria.md"


def need(value, tag, source, note=""):
    """value: [] nothing, list of abilities/security words, 'impossible', or 'unknown'."""
    d = {"needs": value, "evidence": tag, "source": source}
    if note:
        d["note"] = note
    return d


def soma_from(samus):
    """Translate a Samus requirement into Soma terms (model-translated, INFERRED)."""
    if isinstance(samus["needs"], str):
        return need("unknown", "model", samus["source"], "Samus row is not a requirement list; Soma not measured")
    out = [[SOMA_OF.get(y, y) for y in x] if isinstance(x, list) else SOMA_OF.get(x, x) for x in samus["needs"]]
    return need(out, "model", samus["source"] + " + " + D_GATE + " s4 (translated)",
                "Samus's needs translated by the gate table; Soma not walked here")


# name: (area, partner area, kind, facing arriving, samus_arrive, samus_leave, disagreement, soma overrides)
F = {}


def fus(name, area, partner, kind, facing, s_arr, s_leave, disagree="", soma_arr=None, soma_leave=None):
    F[name] = dict(world="fusion", areas=[FAREA[area], FAREA[partner]], kind=kind, facing=facing,
                   samus={"arrive": s_arr, "leave": s_leave},
                   soma={"arrive": soma_arr or soma_from(s_arr), "leave": soma_leave or soma_from(s_leave)},
                   disagreement=disagree)


# Tubes. Model needs are the lower bound of the block-grid walk; security from the verifier's hatch correction.
fus("s1-s2-tube-s1", 1, 2, "tube", "left",
    need(["morph", "screw", "security-2"], "model", D_MARS, "emulator walk reached only room 1/39 (" + D_FUS + ")"),
    need(["morph", "screw", "security-2"], "model", D_MARS),
    soma_arr=need(["slide", "soul:screw", "security-2"], "model", D_MARS + " + " + D_FIT,
                  "soma-proto walked the tube room standing to the far hatch (emulator, " + D_FIT + ")"))
fus("s1-west-tube", 1, 3, "tube", "right",
    need(["morph", "screw", "space"], "emulator", "m1-mars-base.md 19.3 via " + D_GATE,
         "fresh Samus stops at the Screw Attack blocks in 1/20 (" + D_FUS + "); the model gives only Morph+Screw"),
    need(["morph", "screw", "space", "security-1"], "model", D_MARS + " + m1-mars-base.md 19.3",
         "security-1 via door 42 or security-2 via door 43"),
    disagree="model (Morph, Screw) under-counts the emulator (Morph, Screw, Space Jump); emulator wins")
fus("s1-s3-tube-s3", 3, 1, "tube", "left", need(["screw"], "model", D_GATE + ", " + D_MARS,
    "emulator walk reached room 3/9 only (" + D_FUS + "); heat room"), need(["screw"], "model", D_MARS))
fus("s1-s2-tube-s2", 2, 1, "tube", "right", need(["screw"], "model", D_GATE,
    "emulator: into 2/33, stops against the right wall (" + D_GATE + " s7): consistent"),
    need(["screw"], "model", D_MARS))
fus("s2-s4-tube-s2", 2, 4, "tube", "left", need(["screw"], "emulator", D_MARS,
    "walk_tubes: stopped in room 5 without, through with Screw Attack"), need(["screw"], "emulator", D_MARS))
fus("s2-s4-tube-s4", 4, 2, "tube", "right", need(["screw", "space"], "model", D_GATE, "water room"),
    need(["screw"], "model", D_MARS),
    disagree=D_GATE + " says Screw + Space Jump, " + D_MARS + " says Screw only (both models)")
fus("s3-s5-tube-s3", 3, 5, "tube", "right", need(["bombs", "screw"], "model", D_GATE),
    need("unknown", "model", D_MARS, "'several items or a security level'"),
    disagree=D_GATE + " gives Bombs + Screw; " + D_MARS + " only 'several items or a security level'")
fus("s3-s5-tube-s5", 5, 3, "tube", "left", need([], "emulator", D_GATE + " s7",
    "open: needed shooting the tube hatch, jumping, climbing down a ladder"), need([], "model", D_MARS))
fus("s4-s5-tube-s4", 4, 5, "tube", "right",
    need([["security-4"], ["speed"]], "emulator", D_MARS + " (verifier)",
         "alternatives: security-4 (red hatch, door 48) or Speed Booster (door 53); emulator: hatch stops Samus "
         "without security levels"),
    need([["security-4"], ["speed"]], "emulator", D_MARS + " (verifier)"),
    disagree=D_GATE + " model said nothing; the emulator refuted it (red hatch). " + D_FIT + " unresolved. "
             "MARS never shuffles this tube",
    # round 4 (the lead, 2026-11-19: Hippogryph breaks the Speed Booster blocks struck from straight below; Black
    # Panther the horizontal ones): room 4/23's ten are a column struck from below (m8-soma-pickups.md 26)
    soma_arr=need([["security-4"], ["hippogryph"]], "model", D_MARS + " (verifier) + m8-soma-pickups.md 26",
                  "Speed Booster blocks of 4/23 (51-52, 3-7) struck from below: Hippogryph"),
    soma_leave=need([["security-4"], ["hippogryph"]], "model", D_MARS + " (verifier) + m8-soma-pickups.md 26"))
fus("s4-s5-tube-s5", 5, 4, "tube", "left", need(["speed"], "model", D_GATE + ", " + D_MARS,
    "emulator: stops at x 1310 in a flooded corridor (" + D_FUS + "): consistent"),
    need(["speed"], "model", D_MARS),
    # round 5 (m8-soma-pickups.md 29): room 5/50 read by tools/soma_logic.py tube (beside and below told apart)
    soma_arr=need(["soul:speed (Black Panther)"], "model", "tools/soma_logic.py tube (m8-soma-pickups.md 29)",
                  "from the tube's door 123 to door 115 the way meets two Speed Booster walls beside him (columns 16 "
                  "and 19, rows 15-18): Black Panther; the column struck from below (17-18, 9-14) leads only into "
                  "a closed chamber above, so Hippogryph opens nothing here"),
    soma_leave=need(["soul:speed (Black Panther)"], "model", "tools/soma_logic.py tube (m8-soma-pickups.md 29)"))
fus("s4-s6-tube-s4", 4, 6, "tube", "left", need(["morph"], "model", D_GATE + ", " + D_MARS,
    "emulator walk reached 4/45 only (" + D_FUS + ")"), need(["morph"], "model", D_MARS))
fus("s4-s6-tube-s6", 6, 4, "tube", "right", need(["bombs", "screw"], "model", D_GATE),
    need("unknown", "model", D_MARS, "'several items or a security level'"),
    disagree=D_GATE + " gives Bombs + Screw; " + D_MARS + " only 'several items or a security level'")
fus("s5-s6-tube-s5", 5, 6, "tube", "right", need(["screw", "security-3"], "emulator", D_MARS,
    "Screw VERIFIED by walk_tubes; level-3 hatch on room 30 door 67 is model (INFERRED level)"),
    need(["screw", "security-3"], "emulator", D_MARS))
fus("s5-s6-tube-s6", 6, 5, "tube", "left", need(["screw"], "emulator", D_MARS, "walk_tubes 6 84"),
    need(["screw"], "emulator", D_MARS))

# One-block passages: arrival is in morph-ball pose.
fus("md-s2-passage-md", 0, 2, "passage", "right (ball)",
    need(["bombs"], "emulator", D_FUS + ", " + D_FIT,
         "stuck in the tunnel against blocks; " + D_FIT + " reads them as shot blocks (0x5B), which a ball can "
         "only break with bombs (INFERRED)"),
    need(["morph"], "model", D_MARS),
    disagree=D_FUS + " ASSUMED bomb blocks; " + D_FIT + " reads shot blocks; both agree a fresh Samus is stuck",
    soma_arr=need("unknown", "model", D_FIT, "Soma arrives standing or sliding: low form only, shot blocks "
                  "need a weapon hit; not walked"))
fus("md-s2-passage-s2", 2, 0, "passage", "left (ball)",
    need(["bombs"], "model", "m2-boundary-facts.md s3 (build/bounds-facts/tro24) + " + D_GATE,
         "staying in ball pose she drops down the one-block shaft and walks out to 2/56 with nothing, then stops in "
         "2/56 at x 1182 (600 frames of LEFT with jumps and shots); the model says 2/56 needs Bombs. " + D_FUS +
         "'s vine-pit stop came from unmorphing before the shaft"),
    need(["morph", "bombs"], "model", D_MARS, D_FIT + ": one way (crumble block over the shaft): may be impossible"),
    disagree=D_FUS + " (blocked in 2/24) vs " + D_FIT + " (walks out to 2/56): both right; it depends on staying "
             "in ball pose. Resolved in m2-boundary-facts.md s3")
fus("md-s2-passage-b-md", 0, 2, "passage", "right (ball)",
    need([], "emulator", D_FUS, "rolls out, walks on through 0/59 to 0/58"), need(["morph"], "model", D_MARS))
fus("md-s2-passage-b-s2", 2, 0, "passage", "left (ball)",
    need("unknown", "emulator", D_FUS, "walks on to 2/60 and dies (energy 0); model: room 60 needs Bombs (" + D_GATE + ")"),
    need(["morph", "bombs"], "model", D_MARS, D_FIT + ": one way (crumble block): may be impossible"))
fus("md-s6-passage-md", 0, 6, "passage", "left (ball)",
    need(["security-4"], "emulator", D_FUS + " + " + D_MARS,
         "stops at a hatch her shots do not open; " + D_MARS + " reads it as red, level 4"),
    need(["morph", "security-4"], "model", D_MARS, D_FIT + ": one way (crumble and screw blocks)"))
fus("md-s6-passage-s6", 6, 0, "passage", "right (ball)",
    need(["space"], "emulator", D_FUS + " + " + D_GATE, "stops at a pillar at x 737; the model says Space Jump"),
    need(["morph", "security-4"], "model", D_MARS),
    disagree=D_GATE + " (room 20: Space Jump) and " + D_MARS + " (Morph + red hatch) name different gates")

# Elevators: the arrival rides in (src/fusion/elevator.c, emulator).
HUB_SEC = {1: [], 2: [], 3: ["security-1"], 4: ["security-1"], 5: ["security-2"], 6: ["security-2"]}
for s in range(1, 7):
    sec = HUB_SEC[s]
    if s == 3:
        arr = need(sec, "emulator", "m2-boundary-facts.md s3 (build/bounds-facts/hub-s3) + " + D_MARS,
                   "security 0: rides in, stopped at both lobby hatches (green in the screenshot) for 1,000 frames; "
                   "the level (1 by the model) is not measured")
    else:
        arr = need(sec, "model", D_MARS + " (verifier)", "the hub lobby's other exits; locked-hatch levels INFERRED")
    fus(f"md-s{s}-elev-md", 0, s, "elevator", "rides in", arr,
        need(sec, "model", D_MARS + " (verifier)"),
        disagree="" if not sec else D_GATE + " said nothing (hatches as air); " + D_MARS + " verifier: a locked hatch")
    if s == 1:
        arr = need([], "emulator", D_GATE + " s7", "rides in to 1/41, walks on 1/2, 1/1, 1/11")
    else:
        arr = need([], "model", D_GATE, "room 2 walked out with nothing; hatches treated as air (lower bound)")
    fus(f"md-s{s}-elev-s{s}", s, 0, "elevator", "rides in", arr,
        need([], "model", D_GATE, "hatches treated as air; the ride itself is the platform"))
fus("md-lab-elev-md", 0, 1, "elevator", "rides in", need(["security-4"], "model", D_MARS + " (verifier)",
    "Restricted Lab exit has a red hatch"), need(["security-4"], "model", D_MARS + " (verifier)"))
fus("md-lab-elev-s1", 1, 0, "elevator", "rides in",
    need(["bombs"], "model", "m2-boundary-facts.md s3 (build/bounds-facts/lab-s1) + " + D_GATE,
         "rides in to 1/31, walks to 1/30 and stops there for 600 frames; the blocker is not identified, the model "
         "says Bombs"),
    need(["bombs"], "model", D_GATE),
    disagree=D_GATE + " model: Bombs (room 30); " + D_MARS + " model: nothing (S1 r31)")

# Fusion test points (not boundary ends).
TEST_POINTS = {
    "md-docking-hall": ("fusion", "test point: Main Deck room 3 hatch, not a boundary end"),
    "s1-save-room": ("fusion", "test point: Sector 1 save room 19, not a boundary end"),
    "castle-corridor-00-00": ("aria", "test point: the new-game room 00-00, not a boundary end"),
    "dance-hall-03-20": ("aria", "demo point: room 03-20 next to the save room, not a boundary end"),
    "save-room-03-21": ("aria", "demo exit: save room 03-21, not a boundary end"),
}
ALIASES = {"dance-hall-03-23": "bound-03-23-right", "dance-hall-03-23-west": "bound-03-23-left"}


def aria_rows(gates):
    rows = {}
    behind = {e["end"]: e["behind"] for e in gates["ends"]}
    for e in gates["ends"]:
        room, side = e["end"].rsplit("-", 1)
        # The script labels the room it walks; the arrival that walks into it is at the opposite edge.
        arr_side = "right" if side == "left" else "left"
        name = f"bound-{room}-{arr_side}"
        facing = "left" if arr_side == "right" else "right"
        src = D_GATE + " (aria_gates.json, " + e["end"] + ")"

        def kitneed(hero, first):
            if first is None:
                return need("unknown", "model", src, f"no exit of {e['behind']} reached by any kit; unexplained")
            k = first.split("-", 1)[1]
            if k == "none":
                return need([], "model", src)
            if hero == "samus":
                return need([k], "model", src)
            return need([k], "model", src)

        sa = kitneed("samus", e["samus_first"])
        so = kitneed("soma", e["soma_first"])
        if e["water_cells"]:
            for d in (sa, so):
                d.setdefault("note", "")
                d["note"] = (d["note"] + "; " if d["note"] else "") + \
                    f"{e['water_cells']} water cells in {e['behind']} (Samus without Gravity untested)"
        sl = dict(sa, note=(sa.get("note", "") + "; " if sa.get("note") else "") +
                  "leave = arrival walk reversed (flood fill is symmetric; one-way drops not modelled)")
        ol = dict(so, note=sl["note"])
        rows[name] = dict(world="aria", areas=[AAREA[e["behind"][:2]],
                                                        AAREA[behind[room + "-" + arr_side][:2]]],
                          kind="transition room", facing=facing, walks_into=e["behind"],
                          samus={"arrive": sa, "leave": sl}, soma={"arrive": so, "leave": ol}, disagreement="")
    # Emulator results and disagreements from the documents.
    r = rows["bound-00-29-left"]
    r["soma"]["arrive"] = need([], "emulator", D_GATE + " s7", "Soma 00-29 to 00-21 to 00-20 in 900 frames")
    r = rows["bound-03-23-right"]
    r["soma"]["arrive"]["note"] = "emulator: 1,500 frames, stopped by two axe armors, not terrain (inconclusive)"
    r = rows["bound-00-34-left"]
    r["soma"]["arrive"]["note"] = "emulator: 900 frames sliding, stayed in 04-16; consistent, not proof"
    r = rows["bound-00-27-left"]
    r["disagreement"] = (D_GATE + " model: Soma needs a 16 px slide into 05-01; " + D_FIT +
                         " says 05-01 is open for Soma and ball-only for Samus")
    r = rows["bound-02-13-left"]
    r["disagreement"] = "the walk finds no exit of 02-14 for either hero; " + D_ARIA + " has the end working as a door"
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gates", default=str(ROOT / "build/hero-gates/aria_gates.json"))
    ap.add_argument("--out", default=str(ROOT / "crossings/boundary-facts.json"))
    a = ap.parse_args()
    gates = json.load(open(a.gates))
    ends = {}
    ends.update(F)
    ends.update(aria_rows(gates))
    for n, (w, c) in TEST_POINTS.items():
        ends[n] = dict(world=w, kind="test point", note=c)
    for n, t in ALIASES.items():
        ends[n] = dict(world="aria", kind="alias", alias_of=t)
    doc = {
        "comment": "What each boundary end asks of a hero (seed-logic starting point). Built by "
                   "tools/spikes/bounds-facts/make_facts.py from the documents named in each entry; read with "
                   "tools/boundary_facts.py. needs: [] = nothing; a list = all of these; a list of lists = any one "
                   "of these sets; 'unknown', 'disputed' or 'impossible'. evidence: emulator, model or reading. "
                   "arrive = arriving through the end and walking on into its area; leave = coming from the area "
                   "and leaving through the end. Model needs are lower bounds. Soma rows in Fusion are Samus's "
                   "needs translated by port-hero-gates.md section 4 unless the source says emulator.",
        "ends": dict(sorted(ends.items())),
    }
    pathlib.Path(a.out).write_text(json.dumps(doc, indent=1) + "\n")
    print("wrote", a.out, len(ends), "rows")


if __name__ == "__main__":
    main()
