"""MARS's per-seed writes for the Fusion half (round R2, lane P, step 5; docs/design/m14-patcher.md 5).

MARS's own patcher (mars-patcher, GPL-3.0, the MARS Team) writes a seed's data into Fusion: the item at every major
and minor location, the Metroid count, the starting items, the seed hash, and its base patch first. It runs here in
the same Python, never as a child process: mars_patcher.mf.patcher.patch_mf() is called directly on a ROM held in
memory. That path does not validate the patch data with jsonschema (mars_patcher.patcher.patch() does, and jsonschema
needs referencing and rpds-py, a Rust extension); it needs only mars_patcher itself, frozendict and typing-extensions,
all pure Python. The patcher reads its own package's data files (its location list, minimap edits, small patches),
which ship with it; the player's ROM and the base patch come in as bytes.

The caller puts the patcher's source folder (config key MARS_PATCHER, `src/`) and its packages on sys.path first.

    patch_data(seedspec)                         MARS's patch data for a SeedSpec (pure; no MARS import)
    seeded_base(fusion, base_patch, data)        the seeded Fusion base ROM (bytes)
"""
import builtins
import contextlib
import hashlib
import io

from . import PatchError

MAJORS, MINORS = 23, 103            # MARS's schema takes exactly these many (mars_patcher/mf/data/schema.json)
MARS_METROIDS_MAX = 20              # its required_metroid_count: 0-20 (the same schema)
SEED_HASH_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# MARS's minor-spot pictures that are named as its items (schema valid_item_sprites, mars_patcher ItemSprite; the
# same names as ItemType's but for NONE and ICE_TRAP, which have no picture of their own)
MINOR_SPRITES = frozenset(
    "LEVEL_0 MISSILES MORPH_BALL CHARGE_BEAM LEVEL_1 BOMBS HI_JUMP SPEED_BOOSTER LEVEL_2 SUPER_MISSILES VARIA_SUIT "
    "LEVEL_3 ICE_MISSILES WIDE_BEAM POWER_BOMBS SPACE_JUMP PLASMA_BEAM GRAVITY_SUIT LEVEL_4 DIFFUSION_MISSILES "
    "WAVE_BEAM SCREW_ATTACK ICE_BEAM MISSILE_TANK ENERGY_TANK POWER_BOMB_TANK INFANT_METROID".split())


def seed_hash(spec):
    """MARS's 8-character seed hash on the file screen ([0-9A-Z]{8}): from the seed code, so it names the seed."""
    n = int.from_bytes(hashlib.sha1(str(spec.get("seed_code") or spec.get("seed")).encode()).digest()[:8], "big")
    out = ""
    for _ in range(8):
        n, r = divmod(n, 36)
        out += SEED_HASH_CHARS[r]
    return out


def patch_data(spec):
    """MARS's patch data from a SeedSpec: each station location's item by MARS's name ("NONE" where the seed puts one
    of Soma's things or a castle item, which the station's pickup table gives instead), the Metroid count go mode
    asks, Samus's starting security levels and abilities, the seed hash. The ends of the crossings keep MARS's
    vanilla pairing (no elevator_connections, no sector_shortcuts): our exit hook takes every linked one."""
    majors, minors = [], []
    for loc in spec["locations"]:
        ref = loc["ref"]
        if ref.get("engine") != "fusion":
            continue
        item = loc["item"].get("mars") or "NONE"
        if ref["mars"] == "major":
            majors.append({"source": ref["source"], "item": item, "jingle": "MAJOR"})
        elif ref["mars"] == "minor":
            m = {"area": ref["area"], "room": ref["room"], "block_x": ref["block_x"], "block_y": ref["block_y"],
                 "item": item, "jingle": "MINOR"}
            # The lead's playtest of seed 1 (2026-11-22; m15-playtest-seed.md 1): a tank spot drew the tank it held
            # in vanilla (MARS's minor table keeps its sprite byte unless the data names one), so a Morph Ball looked
            # like a Missile Tank. MARS draws a minor spot's item by its sprite (tank-majors.s LoadTankGfx), and its
            # sprites are named as its items are (ItemSprite, ItemType); Randovania's exporter names each one. A
            # spot of Soma's or a castle item (NONE) keeps its byte: the station's table draws its picture there.
            if item != "NONE":
                if item not in MINOR_SPRITES:
                    raise PatchError("location %s: MARS has no picture for %s" % (loc["id"], item))
                m["item_sprite"] = item
            minors.append(m)
        else:
            raise PatchError("location %s: MARS kind %r" % (loc["id"], ref["mars"]))
    if len(majors) != MAJORS or len({m["source"] for m in majors}) != MAJORS:
        raise PatchError("the SeedSpec has %d major locations, MARS takes %d distinct ones" % (len(majors), MAJORS))
    keys = {(m["area"], m["room"], m["block_x"], m["block_y"]) for m in minors}
    if len(minors) != MINORS or len(keys) != MINORS:
        raise PatchError("the SeedSpec has %d minor locations, MARS takes %d distinct ones" % (len(minors), MINORS))
    levels, abilities = [], []
    for it in spec["starts"]["samus"]["items"]:
        m = it.get("mars") or ""
        if m.startswith("LEVEL_"):
            levels.append(int(m[6:]))
        elif m and not m.endswith("_TANK") and m not in ("INFANT_METROID", "NONE"):
            abilities.append(m)
        elif m:
            raise PatchError("a starting %s is not one MARS can give from New" % m)
    # MARS's schema takes 0-20; with the vampire Metroid (lane V, 2026-11-27) a seed may need 21. MARS's own byte is
    # read by no code of an image made from a seed: its five reads (common.s, messages.s, item-select.s,
    # room-states.s, bosses.s) are pointed at fusion_goal_required and fusion_goal_shown (m14-goal-station.md 2), which
    # take the seed table's count
    data = {"seed_hash": seed_hash(spec),
            "required_metroid_count": min(int(spec["goal"]["metroids"]["required"]), MARS_METROIDS_MAX),
            "locations": {"major_locations": majors, "minor_locations": minors},
            "starting_items": {"security_levels": sorted(set(levels)), "abilities": abilities}}
    return data


@contextlib.contextmanager
def _in_memory(rom_mod, src):
    """mars_patcher.rom reads and writes the ROM through `open`: give it bytes instead, for the two names it is
    handed, while every other file (the patcher's own data) opens as usual."""
    out = {}

    class _Out(io.BytesIO):
        def close(self):
            out["data"] = self.getvalue()
            super().close()

    def _open(path, mode="r", *a, **k):
        if path == "<fusion>":
            return io.BytesIO(bytes(src))
        if path == "<seeded>":
            return _Out()
        return builtins.open(path, mode, *a, **k)
    had = "open" in rom_mod.__dict__
    old = rom_mod.__dict__.get("open")
    rom_mod.open = _open
    try:
        yield out
    finally:
        if had:
            rom_mod.open = old
        else:
            del rom_mod.open


def seeded_base(fusion, base_patch, data):
    """The Fusion base for a seed: MARS's patch_mf on the player's ROM with its base patch (the bytes given) and the
    seed's patch data. The patch data is taken as valid (patch_data() builds it to MARS's schema; the build's own path
    can validate it, tools/mars_seed.py)."""
    try:
        import mars_patcher.mf.patcher as mf_patcher
        import mars_patcher.rom as mars_rom
        from mars_patcher.patching import BpsDecoder
    except ImportError as e:
        raise PatchError("MARS's patcher is not importable (its src/ folder and frozendict on sys.path): %s" % e)
    old_base = mf_patcher.apply_base_patch

    def apply_base(rom):
        rom.data = BpsDecoder().apply_patch(bytes(base_patch), rom.data)
    mf_patcher.apply_base_patch = apply_base
    try:
        with _in_memory(mars_rom, fusion) as out:
            rom = mars_rom.Rom("<fusion>")
            mf_patcher.patch_mf(rom, "<seeded>", data, lambda message, progress: None)
    finally:
        mf_patcher.apply_base_patch = old_base
    if len(out.get("data", b"")) != len(fusion):
        raise PatchError("MARS's patcher gave no ROM back")
    return out["data"]
