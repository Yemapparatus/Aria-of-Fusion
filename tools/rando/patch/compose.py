"""A SeedSpec composed into the image's seed data (round R2, lane P, step 7; docs/design/m14-patcher.md 7).

    sources(spec, layout, crossings_raw, fusion_base, aria) -> (texts, report)
        the seed tables' texts (asmtables.py OWNS: both crossing tables from the seed's links, Soma's start from his
        start items, the castle's and the station's pickup tables from the seed's locations), and what of the seed
        the image does not hold yet (report "unsupported")
    patch_seed(fusion, aria, bundle, relink, base_patch, spec) -> (image, report)
        the whole patch path for a seed: MARS's writes (mars.py), the sources, make.make_image()

The build (tools/build_combined.py with a SeedSpec) calls the same sources() and mars.seeded_base(), so the command
line's image and the build's are the same bytes.

Where each kind of location goes (SeedSpec section 2):
    station spot, Samus's item or a keycard or a Metroid    MARS's location data (mars.py)
    station spot, Soma's thing or a castle item (a book)    the station's table (tools/soma_pickups.py), MARS "NONE"
    castle pickup, Samus's item or a Metroid                the castle's table (tools/samus_pickups.py)
    castle pickup, anything else                            the castle's table says Aria's own; the room entity holds
                                                            the thing (castle_writes)
    one of the castle's three candles (CANDLE_FLAGS)        made a room pickup with a flag of its own (castle_writes),
                                                            then held as a castle pickup is
    enemy drop                                             lane D's drops table (not this module)
"""
import os
import sys

_TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import aria_doors  # noqa: E402
import crossings  # noqa: E402
import layout as layoutlib  # noqa: E402
import samus_pickups  # noqa: E402
import soma_pickups  # noqa: E402

from . import PatchError  # noqa: E402

# MARS's major locations by number (its schema's valid_sources, in its order; tools/soma_pickups.py MAJOR_IDS is by
# the same number)
MARS_SOURCES = ("MAIN_DECK_DATA", "ARACHNUS", "CHARGE_CORE_X", "LEVEL_1", "TRO_DATA", "ZAZABI", "SERRIS", "LEVEL_2",
                "PYR_DATA", "MEGA_X", "LEVEL_3", "ARC_DATA_1", "WIDE_CORE_X", "ARC_DATA_2", "YAKUZA", "NETTORI",
                "NIGHTMARE", "LEVEL_4", "AQA_DATA", "WAVE_CORE_X", "RIDLEY", "BOILER", "ANIMALS", "AUXILIARY_POWER")
SOMA_KINDS = {"item", "weapon", "armor", "red soul", "blue soul", "yellow soul", "ability soul", "special"}
# What the patcher cannot hold yet (docs/design/m14-patcher.md 12): the same list as the generator's placement rule
# (tools/rando/gen/data/patcher.json; tests/test_patch.py checks they agree). An unheld location may hold only the
# generator's filler (FILLER, pool.json "filler"), which the patcher leaves out (the place keeps Aria's own thing). Any
# other location the image cannot hold makes the patcher refuse the seed: a seed never loses an item. The charged
# swing may lie at a castle pickup since lane D's castle table row for it (m14-drops.md 4: "gets": "Charged Swing"):
# no location prefix keeps "special" things out any more (SPECIAL_NOT_AT empty, as gen/data/patcher.json).
UNHELD = frozenset()
# Lane D, 2026-11-26 (the lead: money bags at the Arena's top hallway, the Eastern Reservoir's boat room behind the Arc
# Demon, the Dance Hall's dead end; where the spoiler log named the filler): Fuse's three candle locations, which the
# patcher used to leave as Aria's candles (their vanilla money bags), are made room pickups holding the seed's thing,
# as Fuse writes such a location (fuse-logic.md 7: entity +5 := 4, +8 := a flag from its pool 160..191): each takes
# the flag CANDLE_FLAGS[id], no vanilla pickup's (castle_writes checks). Lane D2, 2026-11-26 (the lead's one pool: any
# thing at any check): every thing may stand there, Samus's, a keycard, a Metroid and the charged swing too. The
# castle's table gets a row for each candle by its flag (castle_doc "made", tools/samus_pickups.py rom_pickups), and
# for such a thing the entity becomes a room pickup of kind 2 holding the filler (HAND_BACK): Aria's create hands a
# pickup of a kind below 5 to sub_08044054 (cvaos sub_0800F1FC case 4), whose gate makes the table's Fusion item
# instead, for either hero with --one-pool (src/samus/pickups.c pk_may), so the filler is never shown.
# PATCH_MUTATE=candles-kept (the candles check's breakage): the candles are left as they were.
CANDLE_FLAGS = {"aria.loc.item_73": 160, "aria.loc.item_74": 161, "aria.loc.item_75": 162}
SPECIAL_NOT_AT = ()
FILLER = {"hero": "soma", "kind": "item", "name": "Potion"}
HAND_BACK = 0x200          # the filler's Fuse code (aria.200: kind 2, an item; index 0, the Potion; tests check it)


def is_filler(item):
    return all(item.get(k) == v for k, v in FILLER.items())


def unheld(spec):
    """The locations of a seed the image cannot hold, from the SeedSpec alone (no ROM): [{location, item, why}].
    Empty for every seed the generator makes (tests/test_patch.py, seeds 1-40)."""
    out = []
    for loc in spec["locations"]:
        ref, it = loc["ref"], loc["item"]
        why = None
        if loc["id"] in UNHELD and not is_filler(it):
            why = "an unheld location (a candle, not a room pickup) holds a pool item"
        elif it["kind"] == "special" and SPECIAL_NOT_AT and loc["id"].startswith(SPECIAL_NOT_AT):
            why = "a special thing at a castle pickup"
        elif ref.get("engine") == "fusion" and ref.get("mars") == "major" and not it.get("mars") and \
                ref["source"] == "ARC_DATA_2":
            why = "one of Soma's things at MARS's ARCData2, which MARS never gives"
        elif ref.get("engine") == "fusion" and not it.get("mars") and it["kind"] not in SOMA_KINDS:
            why = "kind %s at a station spot" % it["kind"]
        if why:
            out.append({"location": loc["id"], "item": it["name"], "why": why})
    return out


def arrival_name(ref):
    """'fusion/md-docking-bay-ship' (SeedSpec) -> 'fusion:md-docking-bay-ship' (crossings.parse_arrival)."""
    return ref.replace("/", ":", 1)


def links_model(spec, layout, crossings_raw):
    """The crossing model with the seed's links (SeedSpec "links", a links file of crossings/README.md)."""
    raw = {e: crossings_raw[e] for e in crossings.ENGINES}
    raw["links"] = spec.get("links") or {"links": []}
    try:
        return crossings.resolve(raw, layoutlib.Layout(layout))
    except crossings.CrossingError as e:
        raise PatchError("the seed's links: %s" % e)


def soma_start_text(writes):
    lines = ["@ Generated by tools/rando/patch/compose.py from the SeedSpec's start. Do not edit.",
             "    .section .rodata.soma_start, \"a\", %progbits", "    .global aria_soma_start_count", "    .balign 4",
             "aria_soma_start_count:", "    .word %d" % len(writes), "    .global aria_soma_start", "    .balign 4",
             "aria_soma_start:"]
    lines += ["    .hword 0x%X, 0x%X" % (o, v) for o, v in writes]
    return "\n".join(lines) + "\n"


def _aria(rom):
    a = aria_doors.Aria.__new__(aria_doors.Aria)
    a.b = bytes(rom)
    return a


ENTITY_KINDS = {2, 3, 4, 5, 6, 7, 8}   # a room pickup's subtype: 2 item, 3 weapon, 4 armour, 5-8 red, blue, yellow,
#                                       ability soul canister; Fuse's item codes are subtype << 8 | index (SeedSpec "id")


def _fuse_code(item_id):
    """Fuse's item code of an "aria.<hex>" SeedSpec id, or None for any other id: a station item, or one of Soma's
    things with no Fuse code, such as "aria.charged_swing" (tools/rando/gen/items.py SPECIAL_IDS), which no room
    pickup of Aria's can hold (the integration, R2 batch 2: seed 1 put it at one once GA's landing changed the data
    version; before this the build stopped on it)."""
    if not item_id.startswith("aria."):
        return None
    try:
        return int(item_id.split(".", 1)[1], 16)
    except ValueError:
        return None


def castle_writes(spec, aria, unsupported):
    """Aria's own things at the castle's room pickups (lane P's "our Aria pickups", m14-randomizer.md 3): for each
    castle pickup where the seed puts one of Soma's things or a castle item (a book), its room entity's subtype and
    item, as Fuse's randomizer writes them. [(vanilla Aria address, bytes)]; the entity must be a room pickup (type
    4) of the player's ROM. The castle's table says Aria's own there (castle_doc). The three candles (CANDLE_FLAGS)
    are made room pickups first, whatever they hold: type 4 and a flag of their own; then Aria's thing as above, or,
    for a thing the castle's table gives (Samus's, a keycard, a Metroid, the charged swing), the filler (HAND_BACK)."""
    A = _aria(aria)
    out = []
    vanilla_flags = {r["flag"] for r in samus_pickups.rom_pickups(A)}
    for loc in spec["locations"]:
        ref, it = loc["ref"], loc["item"]
        if ref.get("engine") != "aria" or "entity" not in ref:
            continue
        ent = int(ref["entity"], 16)
        table = it["hero"] == "samus" or bool(it.get("mars")) or it["kind"] == "special"
        candle = loc["id"] in CANDLE_FLAGS
        if candle:
            if os.environ.get("PATCH_MUTATE") == "candles-kept":
                continue                               # the breakage: the candle left as it was (its money bag)
            flag = CANDLE_FLAGS[loc["id"]]
            if flag in vanilla_flags or A.b[ent - 0x08000000 + 5] == 4:
                raise PatchError("candle %s: flag %d is a vanilla pickup's, or its entity is a pickup already"
                                 % (loc["id"], flag))
            out.append((ent + 5, bytes([4])))          # a room pickup, with a collected flag of its own
            out.append((ent + 8, flag.to_bytes(2, "little")))
            if table:                                  # the castle's table gives it (castle_doc's row for the flag);
                out.append((ent + 6, bytes([HAND_BACK >> 8])))           # the entity holds the never-shown filler
                out.append((ent + 10, (HAND_BACK & 0xFF).to_bytes(2, "little")))
                continue
        elif table:
            continue                                   # the castle's table (castle_doc): Samus's, a keycard, a Metroid,
            #                                            the charged swing
        if loc["id"] in UNHELD and is_filler(it):
            continue                                   # the candle keeps Aria's own thing (the generator's rule)
        code = _fuse_code(it["id"])                    # None for the charged swing ("aria.charged_swing")
        if code is None or code >> 8 not in ENTITY_KINDS or not (candle or A.b[ent - 0x08000000 + 5] == 4):
            unsupported.append({"location": loc["id"], "item": it["name"], "why": "no room pickup of Aria's holds it "
                                "(%s at an entity of type %d)" % (it["id"], A.b[ent - 0x08000000 + 5])})
            continue
        out.append((ent + 6, bytes([code >> 8])))
        out.append((ent + 10, (code & 0xFF).to_bytes(2, "little")))
    return out


def castle_doc(spec, aria, unsupported):
    """The castle's table (tools/samus_pickups.py's document) for a seed: every room pickup of the ROM, Samus's item
    or the infant Metroid where the seed puts one, Aria's own (None) elsewhere; and the three candles the patcher makes
    room pickups (castle_writes), a row each by its flag ("made"; lane D2, 2026-11-26)."""
    A = _aria(aria)
    made = {int(loc["ref"]["entity"], 16): CANDLE_FLAGS[loc["id"]] for loc in spec["locations"]
            if loc["id"] in CANDLE_FLAGS and "entity" in loc["ref"]}
    rows = samus_pickups.rom_pickups(A, made)
    by_flag = {r["flag"]: r for r in rows}
    gets = {}
    for loc in spec["locations"]:
        ref = loc["ref"]
        if ref.get("engine") != "aria" or "entity" not in ref:
            continue
        ent = int(ref["entity"], 16)
        flag, kind = (made[ent], 4) if ent in made else (A.h(ent + 8), A.b[ent - 0x08000000 + 5])
        it = loc["item"]
        # Samus's items, the infant Metroids and (lane D, m14-drops.md 4) the keycards "Level 0" to "Level 4" and
        # Soma's charged swing ("gets": "Charged Swing", his whoever takes it)
        ours = it["hero"] == "samus" or (it["hero"] == "world" and it["kind"] in ("metroid", "keycard")) or \
            it["kind"] == "special"
        if ours and kind == 4 and flag in by_flag:
            # the infant Metroids by one name; lane V (2026-11-27): the vampire Metroid behind Graham by its own
            # (tools/samus_pickups.py METROID: its own colours, taken as an infant Metroid)
            metroid = it["kind"] == "metroid" and it["name"] not in samus_pickups.METROID
            gets[flag] = "Infant Metroid" if metroid else it["name"]
        elif ours:
            unsupported.append({"location": loc["id"], "item": it["name"], "why": "not a room pickup the castle's "
                                "table holds (entity type %d)" % kind})
    return {"name": "the SeedSpec's castle pickups",
            "made": [{"entity": "0x%08X" % e, "flag": f} for e, f in sorted(made.items())],
            "pickups": [{"room": r["room"], "x": r["x"], "y": r["y"], "gets": gets.get(r["flag"])} for r in rows]}


def station_doc(spec, unsupported):
    """The station's table (tools/soma_pickups.py's document) for a seed: each station spot where the seed puts one of
    Soma's things or a castle item; and Soma's start souls."""
    spots = []
    for loc in spec["locations"]:
        ref, it = loc["ref"], loc["item"]
        if ref.get("engine") != "fusion" or it.get("mars"):
            continue
        if it["kind"] not in SOMA_KINDS:
            unsupported.append({"location": loc["id"], "item": it["name"], "why": "kind %s at a station spot" %
                                it["kind"]})
            continue
        if ref["mars"] == "minor":
            spots.append({"area": ref["area"], "room": ref["room"], "x": ref["block_x"], "y": ref["block_y"],
                          "fusion": "NONE", "gets": [[it["kind"], it["name"]]]})
            continue
        n = MARS_SOURCES.index(ref["source"])
        m = soma_pickups.MAJOR_IDS[n] or soma_pickups.SECURITY_SPOTS.get(n)   # the security rooms too (lane P, R2)
        if m is None or m[2] == soma_pickups.NEVER_GIVEN:
            unsupported.append({"location": loc["id"], "item": it["name"], "why": "the station's table has no row "
                                "for MARS's %s" % ref["source"]})
            continue
        spots.append({"area": m[0], "room": m[1], "spot": m[2], "fusion": "NONE", "gets": [[it["kind"], it["name"]]]})
    start = [[it["kind"], it["name"]] for it in spec["starts"]["soma"]["items"] if it["hero"] == "soma"]
    return {"name": "the SeedSpec's station spots", "start": start, "spots": spots}


def sources(spec, layout, crossings_raw, fusion_base, aria):
    """The seed tables' texts for a SeedSpec, and the report. fusion_base: the seed's Fusion base (MARS's writes
    done); aria: vanilla Aria."""
    unsupported = unheld(spec)
    if unsupported:
        raise PatchError("the seed puts %d item(s) where the image cannot hold them (first: %s, %s: %s); a seed must "
                         "never lose an item" % (len(unsupported), unsupported[0]["location"], unsupported[0]["item"],
                                                 unsupported[0]["why"]))
    model = links_model(spec, layout, crossings_raw)
    texts = {"crossings_fusion": crossings.emit_asm(model, "fusion"), "crossings_aria": crossings.emit_asm(model, "aria")}
    sdoc = station_doc(spec, unsupported)
    try:
        texts["soma_start"] = soma_start_text(soma_pickups.start_writes(sdoc, bytes(aria)))
        texts["samus_pickups"] = samus_pickups.asm(castle_doc(spec, aria, unsupported), bytes(fusion_base),
                                                   _aria(aria), one_pool=True)[0]
        texts["soma_pickups"] = soma_pickups.asm(sdoc, bytes(fusion_base), bytes(aria), all_souls=False)[0]
    except (samus_pickups.PickupsError, soma_pickups.PickupsError, KeyError, ValueError) as e:
        raise PatchError("the seed's pickups: %s" % e)
    writes = castle_writes(spec, aria, unsupported)
    if unsupported:            # what the ROM-free rule above did not foresee: refused all the same
        raise PatchError("the seed puts %d item(s) where the image cannot hold them (first: %s, %s: %s)"
                         % (len(unsupported), unsupported[0]["location"], unsupported[0]["item"],
                            unsupported[0]["why"]))
    report = {"links": len(model["links"]), "station_spots": len(sdoc["spots"]), "soma_start": sdoc["start"],
              "castle_pickups_written": len(writes) // 2,
              "kept_aria_own": sorted(loc["id"] for loc in spec["locations"] if loc["id"] in UNHELD),
              "unsupported": unsupported}
    return texts, report, model, writes


def check_starts(spec, model, start_arrival):
    """The seed's starts must be the bundle's (its units were compiled with them): {hero: arrival id}."""
    for hero in ("samus", "soma"):
        want = crossings.parse_arrival(arrival_name(spec["starts"][hero]["arrival"]), model)
        if int(start_arrival[hero]) != want:
            raise PatchError("the seed starts %s at %s, the bundle at 0x%04X" % (hero, spec["starts"][hero]["arrival"],
                                                                                 int(start_arrival[hero])))
    if sorted(spec["starts"]["select"]) != ["samus", "soma"]:
        raise PatchError("the bundle's character select offers both heroes; this seed offers %s"
                         % ", ".join(spec["starts"]["select"]))


def patch_seed(fusion, aria, bundle, relink, base_patch, spec, palettes=None):
    """The image for a seed from the player's ROMs and the release's bundle: (image, report). MARS's patcher must be
    importable (mars.py). palettes: {castle palette: its patch file's bytes} (palette.read_files), for a seed whose
    castle_palette setting is not Aria's own (batch 8)."""
    from . import make, mars, palette
    from . import bundle as bundlelib
    parts, meta = bundlelib.load(bundle)
    make.check_rom("fusion", fusion, meta["layout"])
    make.check_rom("aria", aria, meta["layout"])
    if meta["fusion_base"]["family"] != "mars":
        raise PatchError("this bundle is not built on a MARS base: it takes no seed")
    if not all(meta["composition"]["image"].get(k) for k in ("one_pool", "samus_pickups", "soma_pickups",
                                                            "hero_units")):
        raise PatchError("this bundle is not the randomizer's composition (one pool, both tables, both heroes)")
    fb = mars.seeded_base(fusion, base_patch, mars.patch_data(spec))
    texts, report, model, writes = sources(spec, meta["layout"], meta["release"]["crossings"], fb, aria)
    check_starts(spec, model, meta["composition"]["start_arrival"])
    look = palette.recolour(aria, palette.value_of(spec), palettes)
    img = make.make_image(fusion, aria, bundle, relink, base_patch, texts, seedspec=spec, fusion_base=fb,
                          aria_writes=writes, aria_look=look)
    report = dict(report, castle_palette=palette.value_of(spec))
    return img, report
