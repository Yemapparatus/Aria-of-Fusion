#!/usr/bin/env python3
"""Assemble the combined 32 MiB image.

    python3 tools/build_combined.py [--units all|none|fusion|aria|fusion,aria] [--out-dir build/<variant>]
                                    [--cold-boot-arrival ID] [--test-hooks NAME[,NAME]] [--define NAME=VALUE]...
                                    [--no-save-layer] [--fusion-base vanilla|mars|mars-demo]
                                    [--start-arrival ID] [--boot-selector] [--links FILE]
                                    [--start-arrival-samus ID] [--start-arrival-soma ID] [--cold-boot-hero HERO]
                                    [--no-hero-screen] [--hero-units] [--samus-pickups SEED]
                                    [--soma-pickups SEED] [--one-pool] [--swap-rule RULE] [--seedspec FILE]
                                    [--seed-tables FILE]

Needs build/aria/aria-relocated.bin from tools/reloc_aria.py (`make aria-reloc`).

Image (addresses from layout.json):
  0x08000000  Fusion, unchanged except header word 0 (`b kernel_boot`) and the guarded patches of the applied units
  0x08800000  Aria relocated by ARIA_DELTA (its own header copy there is inert data), plus guarded patches
  0x09000000  the kernel unit (src/kernel), always applied
  regions     the hook units chosen with --units (src/fusion -> fusion_hooks, src/aria -> aria_hooks) and the
              test-only units chosen with --test-hooks (src/kernel/testhooks/<name> -> test_hooks)
  0x097E0000  the seed region (layout.json "seed"): the header, both engines' crossing tables, Soma's start and
              the pickup tables, written by tools/rando/patch after assembly (the units link their labels)
  elsewhere   0xFF

Options:
  --units              hook units to apply (default all). With none, the image behaves as the v0 boot selector did:
                       the kernel's only engine patch (Fusion's L+R gate) is inert without a pending arrival.
  --out-dir            output folder under build/ (default build/): <dir>/combined.gba, <dir>/combined.json, and
                       the intermediates in <dir>/units/ and <dir>/gen/. Use one folder per variant.
  --cold-boot-arrival  the kernel starts this arrival at power-on instead of the screen: "aria:0" (Aria's normal
                       boot), "fusion:1", "aria:dance-hall-03-23" (by name) or a number such as 0x8001. A test and
                       measurement option (S7): it bypasses the screen and keeps rule D3 (every power-on is a new
                       adventure in file 1).
  --start-arrival      where a new adventure begins (New on the screen, and a death before the first save). Default:
                       the cold-boot arrival if one is given (and is an arrival point, not a normal boot), else
                       layout.json front_end.start_arrival (fusion:s1-west-tube).
  --start-arrival-samus, --start-arrival-soma
                       where a new adventure with that hero begins (New asks which hero; docs/design/m3-hero-kernel.md).
                       Defaults: layout.json front_end.start_arrival_samus (fusion:s1-west-tube) and _soma
                       (aria:dance-hall-03-20), except that the start arrival above (--start-arrival, or the cold-boot
                       arrival) replaces the default of the hero whose world it is in. The default hero (the screen's
                       cursor) is the native hero of the start arrival's engine: Samus for Fusion, Soma for Aria.
  --cold-boot-hero     samus or soma: the hero of the new adventure a cold-boot arrival starts (test option; default
                       the native hero of the cold-boot arrival's engine).
  --no-hero-screen     New does not ask which hero and the file lines do not name one: New begins with the default
                       hero. For checks written before the hero question (tools/emu_checks/_common.py build_variant
                       passes it unless a check asks for the question).
  --hero-units         build the hero units src/samus (region samus_unit) and src/soma (soma_unit) into the image.
                       Off by default until the engine tracks fill them.
  --samus-pickups      a seeds/ file (seeds/samus-pickups.json): the Samus playtest mode's pickups, every castle room
                       pickup a Fusion item while she is the hero (tools/samus_pickups.py; docs/design/m7-samus-pickups.md).
                       Needs --hero-units and a MARS base. Without it the image is byte for byte what it was.
  --boot-selector      no screen: with no cold-boot arrival, power-on runs the v0 boot selector (SELECT held starts
                       Aria, else Fusion) and the cold-boot rule D3, as before the front end. For test images that
                       need either game's own title and file select. Implied by --no-save-layer.
  --links              the links file (default crossings/links.json). `make demo` uses crossings/links-demo.json,
                       which adds the demo's way to a castle save statue (docs/design/m1-crossing-prototype.md, A).
  --test-hooks         test-only units (tools/emu_checks use them), e.g. fusion-to-aria.
  --soma-pickups       a seeds/ file (seeds/soma-pickups.json): the Soma playtest mode's pickups, every station tank
                       spot one of Aria's things while he is the hero (tools/soma_pickups.py; docs/design/m8-soma-pickups.md).
                       Needs the hero units and a MARS base (MARS's item code is hooked). Its `start` (souls owned
                       from New: Grave Keeper) is written on his record when New starts as Soma, before --soma-start's.
  --one-pool           the combined randomizer's one item pool (docs/design/m14-foreign-items.md): a pickup always
                       goes to its owner. The castle table (--samus-pickups) and the station table (--soma-pickups)
                       name each spot's one item for both heroes, and an item of the hero not in play goes into the
                       foreign record of the kernel's shared block (version 2 there) until its owner is built in play.
                       Needs --hero-units, a MARS base and both tables (AOF_ONE_POOL).
  --seedspec           a SeedSpec (python3 -m tools.rando generate; docs/design/m14-seedspec.md): the seed the image is
                       made from. The writers of tools/rando/patch (TABLES) fill the seed region's tables from it;
                       its swap rule is the image's. Without it they write what an image without a seed needs (the
                       header, docs/design/m14-patcher.md), and every byte outside the seed region is what it was.
  --seed-tables        a SeedSpec handed only to the seed region's writers (tools/rando/patch TABLES), for test images
                       (the integration, R2 batch 1; docs/design/m14-patcher.md 7): its swap rule is the image's and
                       the writers fill their tables from it (lane D's drops and first records), while the links,
                       Soma's start, both pickup tables and the Fusion base stay the caller's (--links,
                       --soma-start, --samus-pickups, --soma-pickups, --fusion-base), as --seedspec worked before R2
                       step 7. Not with --seedspec, which composes the whole randomizer image from the seed.
  --define             extra build define for every unit (as --defsym / -D), e.g. AOF_TEST_HANDOVER_FRAME=200.
  --fusion-base        the Fusion ROM to build on (layout.json "fusion_bases", tools/fusion_base.py): vanilla (the
                       default) or mars (MARS's 0.14.1 base patch applied to the verified ROM at build time; needs the
                       local patch file named by MARS_BASE_PATCH). Guards, engine symbols and unit code paths follow
                       the base (docs/design/m1-mars-base.md).
  --no-save-layer      leave the kernel's save layer out (AOF_SAVE_LAYER = 0 and no patch of group "save"): the
                       image then treats the save chip exactly as the two vanilla games do, which is what the
                       baseline and hand-over checks compare frame for frame with vanilla. Default: save layer on.

The header stays valid: Nintendo logo and title/code/complement are Fusion's, the complement is recomputed and
checked (it covers 0xA0-0xBC, which word 0 is not part of).

The save layer (docs/design/m1-shared-save.md) shares the 32 KiB save chip: layout.json "save" gives the rows, the
build generates <out>/gen/aof_save_layout.h and .inc from it, and the kernel's patches of group "save" confine each
engine to its rows.

What the image does at power-on (combined.json "boot"): "front-end" (no cold-boot arrival, save layer on, no
--boot-selector: the kernel's new/continue screen, docs/design/m1-front-end.md), "arrival" (a cold-boot arrival) or
"selector" (the v0 selector). Every unit gets AOF_FRONT_END = 1 only in a front-end image, and AOF_START_ARRIVAL.
Every unit also gets AOF_START_ARRIVAL_SAMUS, AOF_START_ARRIVAL_SOMA, AOF_DEFAULT_HERO (0 Samus, 1 Soma),
AOF_COLD_BOOT_HERO, AOF_HERO_SCREEN and AOF_HERO_UNITS; and AOF_SAMUS_MODE
(--samus-mode, the Samus playtest mode: layout.json samus_mode, docs/design/m7-samus-mode.md; only such images get the
patches of group "samus-mode"); and AOF_SHIP_DEPART with the arrival ids AOF_MODE_DEPART_ARRIVAL and
AOF_SHIP_LANDING_ARRIVAL (the ship's departure and the flight after the Omega: layout.json ship, docs/design/m14-swap.md
10; --samus-mode implies it, --ship-depart gives it to any image with the hero units), with AOF_WAY_BACK and
AOF_MODE_RETURN_ARRIVAL (Mina's and Arikado's way back to the station, layout.json ship.return_arrival; R2, lane GF);
and AOF_GOAL_FUSION (the station's goal, docs/design/m14-goal-station.md: in every image with --seedspec, --seed-tables
or --samus-mode on a MARS base), with AOF_GOAL_SEED where it comes from a SeedSpec, either option (the Metroid
message's total and its Graham line).

The seed region (layout.json region "seed" and "seed"; docs/design/m14-patcher.md): every unit gets AOF_SEED_<TABLE>
and AOF_SEED_<TABLE>_SIZE for each table, and AOF_SEED_<TABLE>_<FIELD> for the fields its writer lists; after the
image is assembled (units, patches, header) the writers of tools/rando/patch TABLES fill their tables, each confined
to its own; combined.json "seed" names the SeedSpec (or null) and the writers.

A front-end image also carries the title art (tools/title_art.py from art/title.json; docs/design/m6-title-screen.md)
at the start of region front_art, whose address every unit gets as AOF_FRONT_ART; combined.json "front_art" gives its
facts (null in every other image, where the region keeps the fill byte).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crossings  # noqa: E402
import hammer_text  # noqa: E402
import fusion_base as fbase  # noqa: E402
import layout  # noqa: E402
import patchspec  # noqa: E402
import projconfig  # noqa: E402
from rando import patch as seedpatch  # noqa: E402
from rando.patch import asmtables  # noqa: E402
from rando.patch import image as seedimage  # noqa: E402
import samus_pickups as samus_pickups_lib  # noqa: E402
import soma_pickups as soma_pickups_lib  # noqa: E402
import savelayout  # noqa: E402
import title_art  # noqa: E402
import units as unitlib  # noqa: E402
import verify_roms  # noqa: E402

KEY_BITS = {"A": 0, "B": 1, "SELECT": 2, "START": 3, "RIGHT": 4, "LEFT": 5, "UP": 6, "DOWN": 7, "R": 8, "L": 9}
HOOK_UNITS = ("fusion", "aria")
HERO_NAMES = ("samus", "soma")       # hero 0, 1: the native heroes of engine 0 (Fusion) and 1 (Aria)
SWAP_RULES = ("never", "save-rooms", "anywhere")  # the seed's swap rule, by value (kernel.h KERNEL_SWAP_*; m14-swap.md 4,
# m15-swap-anywhere.md: "anywhere" is the pause menu's Swap, R2 playtest lane SW)
LIMITATIONS = ("Each engine is confined to its rows of the save chip. Leaving through a crossing writes the hero's live "
               "copy and an arrival resumes from it (docs/design/m1-shared-save.md section 16). The kernel has "
               "checkpoints (commit, restore, the new/continue screen; docs/design/m1-front-end.md): a castle statue "
               "or station save records both heroes, a death or Continue returns to it, a soft reset reaches the "
               "screen; a crossing does not save. Endings are unchanged. Emulator-verified only.")
LIMITATIONS_ARRIVAL = (" Built with a cold-boot arrival: every power-on (and a BIOS soft reset) starts a new adventure in "
                       "file 1 at that arrival (rule D3); the screen is not shown.")
LIMITATIONS_NO_SAVE = ("Built with --no-save-layer: each game uses the save chip as if alone, and every crossing "
                       "destroys the other game's saves.")
NO_ARRIVAL = 0xFFFF


class BuildError(RuntimeError):
    pass


def arm_b(src, dst):
    """ARM `b dst` placed at src (always-condition). Reach is +-32 MiB."""
    off = dst - (src + 8)
    if off & 3 or not (-(1 << 25) <= off < (1 << 25)):
        raise ValueError("ARM branch out of range: 0x%08X -> 0x%08X" % (src, dst))
    return 0xEA000000 | ((off >> 2) & 0xFFFFFF)


def decode_arm_b(word, src):
    """Target of an always-condition ARM `b` at src; ValueError if word is not one."""
    if word >> 24 != 0xEA:
        raise ValueError("not an ARM b instruction: 0x%08X" % word)
    off = word & 0xFFFFFF
    if off & 0x800000:
        off -= 0x1000000
    return src + 8 + off * 4


def header_complement(hdr):
    """GBA header checksum byte 0xBD: -(sum of 0xA0..0xBC) - 0x19, mod 256. The BIOS refuses a wrong value."""
    return (-(sum(hdr[0xA0:0xBD]) + 0x19)) & 0xFF


def soma_start_writes(path, extra=()):
    """Byte writes (offset in Aria's player block, value) from a seeds/ Soma start file (seeds/soma-demo-100.json):
    each soul from `first` to `last` of a kind owned `count` times (one nibble per soul, soul 0 in the low nibble),
    then the plain bytes. `extra`: writes made first, which the file's own bytes replace (the --soma-pickups seed's
    `start`, tools/soma_pickups.py start_writes). Nothing for no file and no extra."""
    if not path:
        return sorted(dict(extra).items())
    with open(path if os.path.isabs(path) else os.path.join(projconfig.ROOT, path), encoding="utf-8") as f:
        d = json.load(f)
    count = int(d.get("count", 1))
    if not 1 <= count <= 15:
        raise BuildError("soma start: count must be 1-15")
    cells = {}
    for k in d.get("souls", []):
        base = int(k["offset"], 0)
        for n in range(int(k["first"]), int(k["last"]) + 1):
            o = base + n // 2
            cells[o] = (cells.get(o, 0) & (0x0F if n & 1 else 0xF0)) | (count << (4 if n & 1 else 0))
    for b in d.get("bytes", []):
        cells[int(b["offset"], 0)] = int(b["value"], 0) & 0xFF
    for o in cells:
        if not 0 <= o < 0x190:
            raise BuildError("soma start: offset 0x%X is outside the player block" % o)
    merged = dict(extra)
    merged.update(cells)
    return sorted(merged.items())


def soma_start_asm(path, extra=()):
    w = soma_start_writes(path, extra)
    what = " and ".join([x for x in (path, "the --soma-pickups seed's start" if extra else None) if x])
    lines = ["@ Generated by tools/build_combined.py from %s. Do not edit." % (what or "no --soma-start"),
             "    .section .rodata.soma_start, \"a\", %progbits", "    .global aria_soma_start_count", "    .balign 4",
             "aria_soma_start_count:", "    .word %d" % len(w), "    .global aria_soma_start", "    .balign 4",
             "aria_soma_start:"]
    lines += ["    .hword 0x%X, 0x%X" % (o, v) for o, v in w]
    return "\n".join(lines) + "\n"


# R2 (lane P, step 7; docs/design/m14-patcher.md 7): the randomizer image's composition. Both heroes and their units,
# the one item pool with both pickup tables, the bare MARS base (a seed adds MARS's per-seed writes), the ship's
# departure and the flight after the Omega, New as Samus at her ship and as Soma at the castle's start (SeedSpec
# "starts"), the header the lead chose (2026-11-21). The swap rule, the links and every table come from the seed.
# Mina's and Arikado's way back (group samus-mode) is lane GF's to move out of the Samus playtest mode.
RANDO_OPTIONS = {"units": "all", "hero_units": True, "one_pool": True, "fusion_base": "mars", "ship_depart": True,
                 "start_arrival_samus": "fusion:md-docking-bay-ship", "start_arrival_soma": "aria:castle-start-00-00",
                 "header": {"title": "AOF RANDO", "game_code": "AOFE"},
                 # the integration (R2 batch 1): the station's goal (lane GF) in every randomizer image, the release's
                 # bundle too, which is built without a seed (its code must be every seed's image's code)
                 "station_goal": True,
                 # and the castle's side (lane GA, AOF_GOAL; the coordinating session, R2 batch 2): both sides of the
                 # goal in every randomizer image
                 "goal": True}
# The release's bundle is built without a seed; its tables are then the playtest ones (any seed's labels lie where
# these lie: tools/rando/patch/asmtables.py CAPACITY).
RANDO_BUNDLE_TABLES = {"samus_pickups": "seeds/samus-pickups.json", "soma_pickups": "seeds/soma-pickups.json"}


def rando_build(out_dir, seedspec=None, bundle=False, quiet=True, **extra):
    """An image of the randomizer's composition: with a SeedSpec the seed's image (the one the patcher makes from
    the release's bundle for the same seed); without one the release's bundle build (bundle=True writes it)."""
    opts = dict(RANDO_OPTIONS)
    if seedspec is None:
        opts.update(RANDO_BUNDLE_TABLES)
    for k in extra:
        if k in opts:
            raise BuildError("the randomizer's composition sets %s itself" % k)
    opts.update(extra)
    return build(out_dir=out_dir, seedspec=seedspec, bundle=bundle, quiet=quiet, **opts)


BUNDLE_SCAN_EXEMPT = {
    ("soma", "SIN"): "floor(256 x sin(2 pi a / 256)) for a = 0..64, written as mathematics in src/soma/combat.c; Fusion's "
                     "own quarter-sine table (vanilla 0x080A4FA8) holds the same values (found by the bundle's scan, "
                     "2026-11-22, R2 lane P)",
}


def write_bundle(out_dir, parts, spec, table_syms, all_defs, L, roms, base, data_base, links, composition, scan=True):
    """R2 (lane P, step 3): <out_dir>/bundle.json, the release's one code bundle (tools/rando/patch/bundle.py), and
    <out_dir>/sources.json, this build's table texts (they hold data computed from the ROMs: build/ only, never
    shipped). Stops if any window of the bundle's binaries is in either ROM or the Fusion base."""
    from rando.patch import bundle as seedbundle
    from rando.patch import romscan
    raw = crossings.load(links=links)
    meta = {"layout": L.raw, "composition": dict(composition, image=spec["image"]),
            "roms": {g: L.games[g]["rom_sha1"] for g in ("fusion", "aria")},
            "fusion_base": {"name": base, "like": data_base, "family": fbase.family(base, L),
                            "patch_sha1": (fbase.info(base, L).get("patch") or {}).get("file_sha1"),
                            "rom_sha1": hashlib.sha1(roms["fusion"]).hexdigest()},
            "defines": {k: "0x%X" % v for k, v in sorted(all_defs.items())},
            "seed_symbols": {s: "0x%08X" % a for t in sorted(table_syms) for s, a in sorted(table_syms[t].items())},
            "release": {"crossings": {e: raw[e] for e in crossings.ENGINES}}}
    # Tables of ours that are mathematics and equal a game's own (found by the scan, each read and named): not scanned,
    # and listed in the bundle with the reason.
    exempt, listed = {}, []
    for (uname, sym), why in BUNDLE_SCAN_EXEMPT.items():
        u = next((x for x in parts["units"] if x["name"] == uname), None)
        if u is None:
            continue
        r = subprocess.run([projconfig.tool(projconfig.load(), "nm"), "-S", os.path.join(out_dir, "units", uname,
                                                                                         uname + ".elf")],
                           capture_output=True, text=True, check=True)
        for ln in r.stdout.splitlines():
            p = ln.split()
            if len(p) == 4 and p[3] == sym:
                lo = int(p[0], 16) - u["base"]
                exempt.setdefault("unit " + uname, []).append((lo, lo + int(p[1], 16)))
                listed.append({"unit": uname, "symbol": sym, "offset": "0x%X" % lo, "bytes": int(p[1], 16),
                               "why": why})
    meta["romscan_exempt"] = listed
    d = seedbundle.dump(parts, meta)
    skipped, hits = {}, {}
    if scan:
        hits = romscan.scan(seedbundle.blobs(d), {"fusion": verify_roms.verified_rom("fusion", projconfig.load(), L),
                                                  "fusion base": roms["fusion"], "aria": roms["aria"]},
                            exempt=exempt, skipped=skipped)
    if hits:
        raise BuildError("the bundle holds ROM bytes (32-byte windows): %s" % json.dumps(hits)[:400])
    d["romscan"] = "scanned" if scan else "not scanned (a check's bundle: never ship it)"
    d["romscan_address_windows"] = skipped     # literal pools of RAM addresses that a game's own pool matches
    with open(os.path.join(out_dir, "bundle.json"), "w") as f:
        json.dump(d, f, indent=0, sort_keys=True)
    with open(os.path.join(out_dir, "sources.json"), "w") as f:
        json.dump(spec["sources"], f, indent=0, sort_keys=True)


def parse_units(spec):
    """'all' | 'none' | 'fusion' | 'aria' | 'fusion,aria' -> tuple of hook unit names."""
    if spec in ("all", None):
        return HOOK_UNITS
    if spec == "none":
        return ()
    names = tuple(s for s in spec.split(",") if s)
    for n in names:
        if n not in HOOK_UNITS:
            raise BuildError("unknown hook unit %r (choose from all, none, %s)" % (n, ", ".join(HOOK_UNITS)))
    return tuple(n for n in HOOK_UNITS if n in names)


def build(units="all", out_dir=None, cold_boot_arrival=None, test_hooks=(), defines=None, quiet=True,
          save_layer=True, fusion_base=None, front_end=None, start_arrival=None, links=None,
          start_arrival_samus=None, start_arrival_soma=None, cold_boot_hero=None, hero_screen=True, soma_start=None,
          hero_units=False, samus_mode=False, samus_pickups=None, soma_pickups=None, one_pool=False,
          swap_rule=None, ship_depart=False, seedspec=None, bundle=False, header=None, bundle_scan=True,
          seed_tables=None, station_goal=None, goal=False, hammer_text_file=None):
    """Build one image variant. Returns the info dict also written to <out_dir>/combined.json.

    goal: the combined randomizer's goal on the castle side (docs/design/m14-goal-castle.md): defines AOF_GOAL and
    applies the patches that name it (Graham's rolled souls, the books' text and Arikado's message from the seed table
    castle_goal, the sealed room before Julius and the castle's point of no return). Needs the hero units.

    ship_depart: the ship's departure and the flight after the Omega (layout.json ship; docs/design/m14-swap.md 10):
    defines AOF_SHIP_DEPART with AOF_MODE_DEPART_ARRIVAL and AOF_SHIP_LANDING_ARRIVAL and applies the patches that name
    it. samus_mode implies it. Needs the hero units and the save layer (the ship's prompt is theirs). Since R2 (lane
    GF) it also gives Mina's and Arikado's way back to the station and the ship's release there: AOF_WAY_BACK with
    AOF_MODE_RETURN_ARRIVAL (layout.json ship.return_arrival), and the patches that name AOF_WAY_BACK.

    The station's goal (R2, lane GF; docs/design/m14-goal-station.md): every image with a seedspec, seed_tables or
    samus_mode, on a MARS base, defines AOF_GOAL_FUSION and applies the patches that name it; with a SeedSpec (either
    option) also AOF_GOAL_SEED (the
    Metroid message's total is the seed's count, its second line says to defeat Graham while the seed asks for him).

    station_goal: None (the default) for the rule above; True puts the station's goal (AOF_GOAL_FUSION and
    AOF_GOAL_SEED) into the image with or without a SeedSpec (a MARS base): the randomizer's composition (RANDO_OPTIONS)
    sets it, so the release's bundle, built without a seed, has the code of every seed's image (the integration, R2
    batch 1). Not lane GA's `goal` (the castle's side, above).

    Patches may name the seed region's table and field addresses (AOF_SEED_<TABLE>, AOF_SEED_<TABLE>_<FIELD>) as
    data symbols, for a literal pointed at a table's byte.

    swap_rule: the seed's swap rule (docs/design/m14-swap.md 4), one of SWAP_RULES: "save-rooms" (the default: a save
    room's dialogue offers the swap, in images with the hero units), "anywhere" (also the pause menu's Swap, anywhere
    but in the refused windows: docs/design/m15-swap-anywhere.md) or "never"; None: the SeedSpec's, else
    "save-rooms". The seed region's header holds it (AOF_SEED_HEADER_SWAP_RULE, read by kernel_swap_rule(); R2 step
    2, docs/design/m14-patcher.md); combined.json "swap_rule" names its value and address.

    seedspec: a SeedSpec (a dict, or a path to its JSON) the image is made from (docs/design/m14-patcher.md): the
    writers of tools/rando/patch get it. None: an image without a seed. With a seed (R2 step 7) the image has the
    randomizer's composition (RANDO_OPTIONS, which the caller passes: rando_build()), and its data comes from the seed
    as the patcher composes it (tools/rando/patch/compose.py): the Fusion base is the MARS base with MARS's per-seed
    writes (tools/rando/patch/mars.py), the crossing tables have the seed's links, Soma's start and both pickup
    tables are the seed's; links, soma_start, samus_pickups and soma_pickups must then be left out.

    seed_tables: a SeedSpec (a dict, or a path to its JSON) handed only to the writers of tools/rando/patch, for test
    images (the integration, R2 batch 1): its swap rule is the image's and the writers fill their tables from it, while
    links, soma_start, samus_pickups, soma_pickups and the Fusion base stay the caller's (what seedspec did before R2
    step 7). Not with seedspec.

    header: {"title", "game_code"} for the GBA header (the randomizer's "AOF RANDO" / "AOFE"); None keeps Fusion's.

    samus_pickups: a seeds/ file (seeds/samus-pickups.json): the Samus playtest mode's pickups (tools/samus_pickups.py,
    docs/design/m7-samus-pickups.md). Needs the hero units and a MARS base; defines SM_PICKUPS, adds the generated table
    to the Samus unit and applies the patches that name SM_PICKUPS. Without it nothing of the mode is in the image.
    soma_pickups: a seeds/ file (seeds/soma-pickups.json): the Soma playtest mode's pickups (tools/soma_pickups.py,
    docs/design/m8-soma-pickups.md), the mirror of samus_pickups. Needs the hero units and a MARS base; defines
    SOMA_PICKUPS, adds the generated table to the Soma unit and applies the patches that name SOMA_PICKUPS.
    one_pool: the one item pool (docs/design/m14-foreign-items.md): needs both tables; defines AOF_ONE_POOL (the one
    flag the units read), makes the kernel's shared block version 2 with the foreign record, and adds the station
    table to the Aria unit as well (it gives Soma's things to his block in the castle).

    front_end: None = the screen whenever possible (save layer on and no cold-boot arrival); False = never (the v0
    selector, or the cold-boot arrival); True = required (an error if the image cannot have it).

    hammer_text_file: Hammer's lines in 05-07 (lane HD; the lead, 2026-11-26; docs/design/m14-ship-garden.md 8): the
    text file, checked against Aria's box by tools/hammer_text.py (an error names the line and the limit) and compiled
    into the Aria unit (gen/aria_hammer_text.h) in every image with the ship (ship_depart); None: text/hammer-garden.txt.
    The same in every image (not per seed). AOF_ARIA_TEXT (goal or ship_depart) applies the goal-text patch, the tail
    of Aria's string lookup, that serves it."""
    out_dir = os.path.abspath(out_dir or projconfig.BUILD)
    if not projconfig.under_build(out_dir):
        raise BuildError("refusing to write outside build/: %s" % out_dir)
    cfg, L = projconfig.load(), layout.load()
    base = fusion_base or fbase.default(L)
    try:
        roms = {"fusion": fbase.rom(base, cfg, L), "aria": verify_roms.verified_rom("aria", cfg, L)}
        if isinstance(seedspec, str):
            try:
                with open(seedspec if os.path.isabs(seedspec) else os.path.join(projconfig.ROOT, seedspec),
                          encoding="utf-8") as f:
                    seedspec = json.load(f)
            except (OSError, ValueError) as e:
                raise BuildError("seedspec: %s" % e)
        if isinstance(seed_tables, str):    # the integration (R2 batch 1): a SeedSpec for the writers only
            try:
                with open(seed_tables if os.path.isabs(seed_tables) else os.path.join(projconfig.ROOT, seed_tables),
                          encoding="utf-8") as f:
                    seed_tables = json.load(f)
            except (OSError, ValueError) as e:
                raise BuildError("seed_tables: %s" % e)
        if seedspec is not None and seed_tables is not None:
            raise BuildError("--seedspec composes the image from the seed and --seed-tables gives the seed to the "
                             "writers only: give one of them")
        if seedspec is not None:
            # R2 step 7: the seed's Fusion base, MARS's per-seed writes in this process (the patcher's own function)
            if fbase.family(base, L) != "mars" or fbase.like(base, L) != base:
                raise BuildError("an image with a seed is built on the bare MARS base (--fusion-base mars), not %s"
                                 % base)
            if any(x not in (None, "") for x in (links, soma_start, samus_pickups, soma_pickups)):
                raise BuildError("with a seed, the links, Soma's start and the pickups are the seed's: leave out "
                                 "--links, --soma-start, --samus-pickups and --soma-pickups")
            import mars_seed
            from rando.patch import mars as mars_writes
            try:
                roms["fusion"] = mars_seed.seeded(mars_writes.patch_data(seedspec), cfg)
            except (mars_seed.SeedError, seedpatch.PatchError) as e:
                raise BuildError("the seed's Fusion half: %s" % e)
        base_defs = fbase.defines(base, L)
        data_base = fbase.like(base, L)     # the base whose guards and symbols apply (itself, or its "like")
    except fbase.BaseError as e:
        raise BuildError(str(e))
    rel_path = os.path.join(projconfig.BUILD, "aria", "aria-relocated.bin")
    if not os.path.isfile(rel_path):
        raise BuildError("missing %s: run `make aria-reloc` first" % rel_path)
    with open(rel_path, "rb") as f:
        rel = f.read()
    if len(rel) != len(roms["aria"]):
        raise BuildError("%s has the wrong size" % rel_path)
    if seedspec is not None:
        # batch 8 (lane P): the seed's castle palette, applied to the clean Aria before the relocation, as the patcher
        # does (tools/rando/patch/palette.py); every guard is still checked against the clean bytes
        from rando.patch import palette
        import reloc_aria
        value = palette.value_of(seedspec)
        if value != palette.DEFAULT:
            try:
                look = palette.recolour(roms["aria"], value, palette.read_files(projconfig.ROOT))
                sites = reloc_aria.read_relink(projconfig.require(cfg, "ARIA_RELINK_DATA"), L.relink)
                rel = bytes(reloc_aria.relocate(look, sites, L.aria_delta))
            except (seedpatch.PatchError, reloc_aria.RelinkError) as e:
                raise BuildError("the castle palette: %s" % e)
    hook_units = parse_units(units) if isinstance(units, str) or units is None else tuple(units)
    test_hooks = tuple(t for t in (test_hooks.split(",") if isinstance(test_hooks, str) else test_hooks) if t)

    # Crossing data -> generated tables and the per-engine arrival counts the kernel validates against.
    gen = os.path.join(out_dir, "gen")
    try:
        model = crossings.generate(gen, L, links=links)
        cold = NO_ARRIVAL if cold_boot_arrival in (None, "") else crossings.parse_arrival(str(cold_boot_arrival), model)
        fe = L.raw["front_end"]
        if start_arrival not in (None, ""):
            start = crossings.parse_arrival(str(start_arrival), model)
        elif cold != NO_ARRIVAL and cold & 0x7FFF:
            start = cold                    # a cold-boot arrival into a normal boot (local 0) is no start arrival
        else:
            start = crossings.parse_arrival(fe["start_arrival"], model)
        default_hero = start >> 15          # the native hero of the start arrival's engine
        hero_start = []
        for h, opt in ((0, start_arrival_samus), (1, start_arrival_soma)):
            if opt not in (None, ""):
                hero_start.append(crossings.parse_arrival(str(opt), model))
            elif start >> 15 == h:
                hero_start.append(start)
            else:
                hero_start.append(crossings.parse_arrival(fe["start_arrival_" + HERO_NAMES[h]], model))
        # R2 playtest batch 14, lane SW (docs/design/m15-swap-anywhere.md 14): the castle's warp to start arrives here
        warp_castle = crossings.parse_arrival(fe.get("warp_arrival_castle", "aria:castle-corridor-00-00"), model)
        if warp_castle >> 15 != 1 or warp_castle & 0x7FFF == 0:
            raise BuildError("layout.json front_end.warp_arrival_castle must be an Aria arrival point")
        # m14 (R1, lane S2): the ship's departure and the flight after the Omega (layout.json ship); since R2 (lane GF,
        # docs/design/m14-goal-station.md 6) also Mina's and Arikado's way back to the station and the ship's release
        # there (AOF_WAY_BACK, the return arrival), until then the Samus playtest mode's (group "samus-mode") only.
        ship_depart = bool(ship_depart or samus_mode)
        ship_ids, mode_ids = (0, 0), (0, 0)
        if ship_depart:
            sh = L.raw["ship"]
            mode_ids = (0, crossings.parse_arrival(sh["return_arrival"], model))
            ship_ids = (crossings.parse_arrival(sh["depart_arrival"], model),
                        crossings.parse_arrival(sh["landing_arrival"], model))
            for aid, want in zip(ship_ids, (0, 1)):
                rec = model["aria"]["arrivals"][(aid & 0x7FFF) - 1] if aid >> 15 == 1 else None
                if rec is None or rec["values"].get("commit", 0) != want:
                    raise BuildError("layout.json ship: the %s arrival must be an Aria arrival with commit %d"
                                     % ("departure's" if want == 0 else "landing's", want))
    except crossings.CrossingError as e:
        raise BuildError("crossings: %s" % e)
    if ship_depart and not (hero_units and save_layer):
        raise BuildError("the ship's departure (--samus-mode, --ship-depart) needs the hero units and the save layer")
    if goal and not hero_units:
        raise BuildError("the goal (--goal) needs the hero units")
    local_continue = int(fe["local_continue"], 0)
    local_resume = int(fe.get("local_resume", "0x7FFD"), 0)
    local_resume_left = int(fe.get("local_resume_left", "0x7FFC"), 0)
    local_warp = int(fe.get("local_warp", "0x7FFB"), 0)
    if len({local_continue, local_resume, local_resume_left, local_warp}) != 4 or local_warp >= 0x7FFF:
        raise BuildError("front_end: local_continue, local_resume, local_resume_left and local_warp must differ")
    if start & 0x7FFF == 0 or any(a & 0x7FFF == 0 for a in hero_start):
        raise BuildError("a start arrival must be an arrival point, not a normal boot (local 0)")
    if cold_boot_hero in (None, ""):
        cold_hero = (cold >> 15) if cold != NO_ARRIVAL else default_hero
    elif str(cold_boot_hero).lower() in HERO_NAMES:
        cold_hero = HERO_NAMES.index(str(cold_boot_hero).lower())
    else:
        raise BuildError("--cold-boot-hero must be samus or soma")
    writer_spec = seedspec if seedspec is not None else seed_tables     # what the seed region's writers get
    if writer_spec is not None:
        rule = writer_spec.get("swap_rule")
        if not isinstance(rule, int) or not 0 <= rule < len(SWAP_RULES):
            raise BuildError("seedspec: swap_rule %r is not one this build knows (%s)"
                             % (rule, ", ".join("%d %s" % kv for kv in enumerate(SWAP_RULES))))
        if swap_rule not in (None, SWAP_RULES[rule]):
            raise BuildError("--swap-rule %s differs from the SeedSpec's %s" % (swap_rule, SWAP_RULES[rule]))
        swap_rule = SWAP_RULES[rule]
    swap_rule = swap_rule or "save-rooms"
    # R2 (lane GF, docs/design/m14-goal-station.md): the station's side of the goal, go mode on Graham and every Metroid
    # (the table station_goal), the destruct sequence's point of no return and the world flags; in every image made
    # from a seed and in the Samus playtest mode's (whose table, without a seed, asks nothing: go mode with no Metroid),
    # on a MARS base (go mode is MARS's).
    # (the integration, R2 batch 1: "a seed" is either SeedSpec option, --seedspec or --seed-tables; lane GF's checks
    # build with --seed-tables since lane P's step 7)
    if station_goal and fbase.family(base, L) != "mars":
        raise BuildError("station_goal=True needs a MARS base (go mode is MARS's)")
    goal_fusion = ((bool(station_goal) or writer_spec is not None or bool(samus_mode))
                   and fbase.family(base, L) == "mars")
    # ... and from a seed only: the Metroid message's total and its Graham line (AOF_GOAL_SEED; only a seed asks for
    # Graham, and without one the total stays MARS's own)
    goal_seed = goal_fusion and (bool(station_goal) or writer_spec is not None)
    if swap_rule not in SWAP_RULES:
        raise BuildError("--swap-rule must be one of %s" % ", ".join(SWAP_RULES))
    can_front = bool(save_layer) and cold == NO_ARRIVAL
    if front_end and not can_front:
        raise BuildError("the front end needs the save layer and no cold-boot arrival")
    front = can_front if front_end is None else bool(front_end)
    boot = "front-end" if front else ("arrival" if cold != NO_ARRIVAL else "selector")
    counts = crossings.counts(model)
    for eng in ("fusion", "aria"):
        if counts[eng] >= min(local_continue, local_resume, local_resume_left, local_warp):
            raise BuildError("%s has %d arrivals: local indexes reach front_end.local_continue" % (eng, counts[eng]))
    ho = L.raw["handover"]
    all_defs = {"AOF_TOKEN": int(ho["token"], 0), "AOF_TOKEN_SALT": int(ho["token_salt"], 0),
                "AOF_HANDOVER_SYNC_LINE": int(ho["sync_line"]),
                "AOF_ARRIVALS_FUSION": counts["fusion"], "AOF_ARRIVALS_ARIA": counts["aria"],
                "AOF_COLD_BOOT_ARRIVAL": cold, "AOF_BOOT_KEY_MASK": 1 << KEY_BITS[L.boot_selector["key"]],
                "AOF_SAVE_LAYER": 1 if save_layer else 0, "AOF_FRONT_END": 1 if front else 0,
                "AOF_START_ARRIVAL": start, "AOF_LOCAL_CONTINUE": local_continue,
                "AOF_LOCAL_RESUME": local_resume, "AOF_LOCAL_RESUME_LEFT": local_resume_left,
                "AOF_LOCAL_WARP": local_warp, "AOF_WARP_ARRIVAL_CASTLE": warp_castle,
                "AOF_START_ARRIVAL_SAMUS": hero_start[0], "AOF_START_ARRIVAL_SOMA": hero_start[1],
                "AOF_DEFAULT_HERO": default_hero, "AOF_COLD_BOOT_HERO": cold_hero,
                "AOF_HERO_SCREEN": 1 if hero_screen else 0, "AOF_HERO_UNITS": 1 if hero_units else 0,
                "AOF_SAMUS_MODE": 1 if samus_mode else 0, "AOF_MODE_DEPART_ARRIVAL": ship_ids[0],
                "AOF_MODE_RETURN_ARRIVAL": mode_ids[1],
                "AOF_SHIP_DEPART": 1 if ship_depart else 0, "AOF_SHIP_LANDING_ARRIVAL": ship_ids[1],
                "AOF_WAY_BACK": 1 if ship_depart else 0, "AOF_GOAL_FUSION": 1 if goal_fusion else 0,
                "AOF_GOAL_SEED": 1 if goal_seed else 0, "AOF_GOAL": 1 if goal else 0,
                # lane HD (the coordinating session, 2026-11-26): the tail of Aria's string lookup (patch goal-text)
                # serves the goal's text (AOF_GOAL) and Hammer's in 05-07 (AOF_SHIP_DEPART)
                "AOF_ARIA_TEXT": 1 if (goal or ship_depart) else 0}
    # m6: the title art, in front-end images (region front_art; the kernel's screen draws it from AOF_FRONT_ART)
    art_region = next((r for r in L.regions if r["name"] == "front_art"), None)
    if art_region is None:
        raise BuildError("layout.json has no front_art region")
    all_defs["AOF_FRONT_ART"] = art_region["start"]
    art = None
    if front:
        try:
            art = title_art.blob(os.path.join(projconfig.BUILD, "title-art"))
        except (title_art.ArtError, OSError) as e:
            raise BuildError("title art: %s" % e)
        if len(art[0]) > art_region["end"] - art_region["start"]:
            raise BuildError("the title art (%d bytes) does not fit region front_art" % len(art[0]))
    for k, v in base_defs.items():
        all_defs[k] = v
    # R2 (lane P): the seed region's tables, their fields and the writers' constants (layout.json "seed")
    try:
        seed_defs, field_defs = L.seed_defines(), seedpatch.defines(L.raw)
    except (ValueError, seedpatch.PatchError) as e:
        raise BuildError("seed tables: %s" % e)
    for k, v in field_defs.items():
        if k in seed_defs:
            raise BuildError("seed tables: define %s is both a table's and a field's" % k)
        seed_defs[k] = v
    for k, v in seed_defs.items():
        if k in all_defs:
            raise BuildError("seed tables: define %s is already a build setting" % k)
        all_defs[k] = v
    pickups_asm, compose_report = None, None
    soma_pk_asm, soma_pk_start = None, []
    if seedspec is not None:
        # R2 step 7: the seed's tables, composed as the patcher composes them
        from rando.patch import compose
        if not (hero_units and one_pool and save_layer):
            raise BuildError("an image with a seed needs the randomizer's composition (rando_build(): the hero units, "
                             "the one pool, the save layer)")
        try:
            seed_texts, compose_report, seed_model, seed_writes = compose.sources(
                seedspec, L.raw, crossings.load(), roms["fusion"], roms["aria"])
            compose.check_starts(seedspec, model, {HERO_NAMES[h]: hero_start[h] for h in (0, 1)})
        except (seedpatch.PatchError, crossings.CrossingError) as e:
            raise BuildError("the seed: %s" % e)
        if header is not None and dict(header) != dict(seedspec.get("header") or {}):
            raise BuildError("the seed's header %r is not the build's %r" % (seedspec.get("header"), header))
        pickups_asm, soma_pk_asm = seed_texts["samus_pickups"], seed_texts["soma_pickups"]
        pickups_info = soma_pk_info = {"from": "the SeedSpec"}
        all_defs["SM_PICKUPS"] = all_defs["SOMA_PICKUPS"] = 1
    if samus_pickups not in (None, ""):
        if not hero_units:
            raise BuildError("--samus-pickups needs the hero units (--hero-units)")
        if fbase.family(base, L) != "mars":
            raise BuildError("--samus-pickups needs a MARS base (its item graphics and figures are MARS's)")
        try:
            pickups_asm, pickups_info = samus_pickups_lib.asm(samus_pickups, roms["fusion"], one_pool=one_pool)
        except (samus_pickups_lib.PickupsError, OSError, ValueError, KeyError) as e:
            raise BuildError("samus pickups: %s" % e)
        all_defs["SM_PICKUPS"] = 1
    if soma_pickups not in (None, ""):
        if not hero_units:
            raise BuildError("--soma-pickups needs the hero units (--hero-units)")
        if fbase.family(base, L) != "mars":
            raise BuildError("--soma-pickups needs a MARS base (the station's tanks are MARS's item code)")
        try:
            soma_pk_asm, soma_pk_info = soma_pickups_lib.asm(soma_pickups, roms["fusion"])
            soma_pk_start = soma_pickups_lib.start_writes(soma_pickups_lib.load(soma_pickups))
        except (soma_pickups_lib.PickupsError, OSError, ValueError, KeyError) as e:
            raise BuildError("soma pickups: %s" % e)
        all_defs["SOMA_PICKUPS"] = 1
    if one_pool:
        if not (pickups_asm and soma_pk_asm):
            raise BuildError("--one-pool needs both tables (--samus-pickups and --soma-pickups)")
        all_defs["AOF_ONE_POOL"] = 1
    for k, v in (defines or {}).items():
        if k in all_defs:
            raise BuildError("--define %s would override a build setting" % k)
        all_defs[k] = v
    incs = [os.path.join(projconfig.ROOT, "src", "kernel", "include"), gen]
    S = savelayout.load()
    os.makedirs(gen, exist_ok=True)
    for name, asm in (("aof_save_layout.h", False), ("aof_save_layout.inc", True)):
        with open(os.path.join(gen, name), "w") as f:
            f.write(S.header(asm=asm))
    # lane HD: Hammer's lines in 05-07, from the lead's text file (src/aria/text.c includes the header)
    hammer_info = None
    if ship_depart:
        hpath = None
        if hammer_text_file not in (None, ""):
            hpath = hammer_text_file if os.path.isabs(hammer_text_file) else os.path.join(projconfig.ROOT,
                                                                                         hammer_text_file)
        try:
            hdata, hboxes, hname = hammer_text.build(roms["aria"], hpath)
        except (hammer_text.TextError, OSError) as e:
            raise BuildError("Hammer's text: %s" % e)
        with open(os.path.join(gen, "aria_hammer_text.h"), "w") as f:
            f.write(hammer_text.c_header(hdata, hname))
        hammer_info = {"file": hname, "boxes": hboxes, "bytes": len(hdata),
                       "sha1": hashlib.sha1(hdata).hexdigest()}

    # R2 (lane P, step 2): the generated tables are no longer assembled into the units. They are the sources of lane
    # P's seed tables (tools/rando/patch/asmtables.py), written into the seed region after assembly; every unit that
    # used to link a table links its labels as absolute symbols there. gen/ keeps the texts for reading.
    sources = {"crossings_fusion": crossings.emit_asm(model, "fusion"), "crossings_aria": crossings.emit_asm(model, "aria"),
               "soma_start": soma_start_asm(soma_start, soma_pk_start)}
    if seedspec is not None:
        sources = dict(seed_texts)
    if pickups_asm:
        sources["samus_pickups"] = pickups_asm
    if soma_pk_asm:
        sources["soma_pickups"] = soma_pk_asm
    for tname, fname in (("soma_start", "soma_start_aria.s"), ("samus_pickups", "samus_pickups.s"),
                         ("soma_pickups", "soma_pickups.s")):
        if tname in sources:
            with open(os.path.join(gen, fname), "w") as f:
                f.write(sources[tname])
    try:
        table_syms = asmtables.symbols(L.raw, sources)
    except seedpatch.PatchError as e:
        raise BuildError("seed tables: %s" % e)

    def tables_of(name, u):
        """The seed tables unit `name` links (the generated files it assembled before R2)."""
        out = []
        if not u.test and u.engine in ("fusion", "aria"):
            out.append("crossings_" + u.engine)
            if u.engine == "aria":
                out.append("soma_start")
        if name == "samus" and pickups_asm:
            out.append("samus_pickups")
        if (name == "soma" or (name == "aria" and one_pool)) and soma_pk_asm:
            out.append("soma_pickups")
        return out

    known = unitlib.discover(L)
    for t in test_hooks:
        if t not in known or not known[t].test:
            raise BuildError("unknown test hook %r (have: %s)" % (t, ", ".join(n for n, u in known.items() if u.test)))
    udir = os.path.join(out_dir, "units")
    regions = {r["name"]: r for r in L.regions}
    cursor = {}

    def place(u):
        r = regions[u.region]
        base = cursor.get(u.region, r["start"])
        return base, r["end"]

    built = {}
    order = ["kernel"] + list(hook_units) + (list(unitlib.HERO_UNITS) if hero_units else []) + list(test_hooks)
    kernel_exports = {}
    for name in order:
        u = known[name]
        ubase, limit = place(u)
        extra = {sym: (addr, "data") for t in tables_of(name, u) for sym, addr in table_syms[t].items()}
        for kk, v in (kernel_exports if name != "kernel" else {}).items():
            if kk in extra:
                raise BuildError("unit %s: %s is both a kernel export and a seed table's label" % (name, kk))
            extra[kk] = v
        try:
            b = unitlib.build(u, ubase, limit, cfg, L, all_defs, incs, [], extra, os.path.join(udir, name), data_base)
        except unitlib.UnitError as e:
            raise BuildError(str(e))
        b["base"] = ubase
        b["seed_tables"] = tables_of(name, u)
        built[name] = b
        cursor[u.region] = (ubase + b["size"] + 0xFF) & ~0xFF
        if name == "kernel":
            kernel_exports = dict(b["globals"])

    k = built["kernel"]
    if k["base"] != L.boot_selector["address"] or k["globals"].get("kernel_boot", (None,))[0] != k["base"]:
        raise BuildError("kernel_boot must be at 0x%08X (layout.json boot_selector)" % L.boot_selector["address"])
    # The crt0 addresses the kernel names must be where each ROM header's entry branch points.
    for eng, sym in (("fusion", "fusion_crt0"), ("aria", "aria_crt0")):
        want = L.to_combined(eng, decode_arm_b(int.from_bytes(roms[eng][0:4], "little"), 0x08000000))
        if k["engine_symbols"][sym]["value"] != want:
            raise BuildError("src/kernel/symbols.txt %s is not the %s entry point 0x%08X" % (sym, eng, want))

    # Guarded patches of every applied unit (the kernel's included): their bytes, built here (the "asm" and "longjump"
    # kinds assemble), written by image.place() below with the rest of the parts.
    pats = []
    try:
        for name in order:
            pats += [p for p in patchspec.load(known[name].file("patches.json"), known[name])
                     if (save_layer or p.get("group") != "save") and (samus_mode or p.get("group") != "samus-mode")
                     and (not p.get("define") or all_defs.get(p["define"]))]

        # the seed region's table and field addresses as data symbols (R2, lane GF: a literal pointed at a table's
        # byte); the sizes and the writers' constants are not addresses in the region and are left out
        seed_lo = seed_defs.get("AOF_SEED_REGION")
        seed_syms = {} if seed_lo is None else {
            kk: (v, "data") for kk, v in seed_defs.items()
            if seed_lo <= v < seed_lo + seed_defs["AOF_SEED_REGION_SIZE"]}

        def ctx_for(uname):
            b = built[uname]
            syms = {kk: (v["addr"], v["kind"]) for kk, v in b["engine_symbols"].items()}
            for src in (kernel_exports, b["globals"], seed_syms):
                for kk, v in src.items():
                    if kk in syms and syms[kk] != v:
                        raise patchspec.PatchError("unit %s: symbol %s has two values" % (uname, kk))
                    syms[kk] = v
            return patchspec.Context(cfg, syms, os.path.join(udir, uname, "patches"))
        report, patch_parts = patchspec.build_all(pats, roms, L, ctx_for, data_base)
    except patchspec.PatchError as e:
        raise BuildError(str(e))

    # R2 (lane P, step 3): the image from its parts, by the one function the patcher also uses (tools/rando/patch/
    # image.py): both ROMs, the units, the title art, the patches (each guard checked again there), the header with the
    # entry word redirected to the kernel. bundle=True saves the parts as the release's one code bundle.
    parts = {"units": [{"name": n, "base": b["base"], "data": b["bin"]} for n, b in built.items()],
             "art": {"base": art_region["start"], "data": art[0]} if art else None,
             "patches": patch_parts, "entry": L.boot_selector["address"]}
    if header is not None:
        parts["title"], parts["game_code"] = header["title"], header["game_code"]
    try:
        img = seedimage.place(parts, roms["fusion"], rel, roms["aria"], L.raw)
        if seedspec is not None:
            seedimage.write_aria(img, seed_writes, L.raw, parts["patches"])
    except seedpatch.PatchError as e:
        raise BuildError(str(e))

    # R2 (lane P): the seed region's writers, after everything else (docs/design/m14-patcher.md)
    try:
        spec = seedpatch.make_spec(writer_spec, {"swap_rule": SWAP_RULES.index(swap_rule),
                                              "samus_pickups": bool(pickups_asm), "soma_pickups": bool(soma_pk_asm),
                                              "one_pool": bool(one_pool), "hero_units": bool(hero_units)}, sources)
        seed_report = seedpatch.write_all(img, spec, L.raw)
    except seedpatch.PatchError as e:
        raise BuildError("seed tables: %s" % e)
    if bundle:
        write_bundle(out_dir, parts, spec, table_syms, all_defs, L, roms, base, data_base, links,
                     {"front_end": front, "boot": boot, "save_layer": bool(save_layer), "samus_mode": bool(samus_mode),
                      "ship_depart": bool(ship_depart), "hero_screen": bool(hero_screen), "fusion_base": base,
                      "units": list(order), "start_arrival": {HERO_NAMES[h]: hero_start[h] for h in (0, 1)}},
                     scan=bundle_scan)

    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "combined.gba")
    with open(out, "wb") as f:
        f.write(img)
    rel_ = lambda p: os.path.relpath(p, projconfig.ROOT)  # noqa: E731
    info = {"out": rel_(out), "size": len(img),
            "units": {n: dict({"dir": rel_(known[n].dir), "region": known[n].region, "base": "0x%08X" % b["base"],
                               "bytes": b["size"], "elf": rel_(b["elf"]), "test": known[n].test},
                              **({"iwram": {k: "0x%08X" % v for k, v in b["iwram"].items()}} if b.get("iwram")
                                 else {}))
                      for n, b in built.items()},
            "hook_units": list(hook_units), "test_hooks": list(test_hooks),
            "cold_boot_arrival": None if cold == NO_ARRIVAL else "0x%04X" % cold,
            "boot": boot, "start_arrival": "0x%04X" % start,
            "heroes": {"start_arrival": {HERO_NAMES[h]: "0x%04X" % hero_start[h] for h in (0, 1)},
                       "default": HERO_NAMES[default_hero], "cold_boot": HERO_NAMES[cold_hero],
                       "question": bool(hero_screen and front), "units": bool(hero_units)},
            "links": "crossings/links.json" if links in (None, "") else rel_(crossings.links_path(links)),
            "defines": {kk: "0x%X" % v for kk, v in sorted(all_defs.items())},
            "kernel_symbols": {kk: "0x%08X" % unitlib.sym_value(v) for kk, v in sorted(kernel_exports.items())},
            "patches": report, "arrivals": crossings.summary(model),
            "fusion_entry": "0x%08X" % k["engine_symbols"]["fusion_crt0"]["value"],
            "aria_entry": "0x%08X" % k["engine_symbols"]["aria_crt0"]["value"],
            "kernel_boot": "0x%08X" % k["base"], "boot_key_for_aria": L.boot_selector["key"],
            "title": img[0xA0:0xAC].rstrip(b"\0").decode("ascii"), "game_code": img[0xAC:0xB0].decode("ascii"),
            "complement": "0x%02X" % img[0xBD], "save_layer": bool(save_layer),
            "front_art": dict(art[1], base="0x%08X" % art_region["start"]) if art else None,
            "limitations": (LIMITATIONS + (LIMITATIONS_ARRIVAL if boot == "arrival" else "")) if save_layer
            else LIMITATIONS_NO_SAVE}
    info["swap_rule"] = {"rule": swap_rule, "value": SWAP_RULES.index(swap_rule),
                         "address": "0x%08X" % all_defs["AOF_SEED_HEADER_SWAP_RULE"]}
    info["seed"] = {"seedspec": None if seedspec is None else {k: seedspec.get(k) for k in
                                                                 ("seed", "seed_code", "data_version")},
                    "seed_tables": None if seed_tables is None else {k: seed_tables.get(k) for k in
                                                                     ("seed", "seed_code", "data_version")},
                    "report": compose_report,
                    "image": spec["image"], "writers": seed_report,
                    "symbols": {sym: "0x%08X" % a for t in sorted(table_syms) for sym, a in sorted(table_syms[t].items())},
                    "linked": {n: b["seed_tables"] for n, b in built.items() if b["seed_tables"]}}
    info["ship"] = ({"depart_arrival": "0x%04X" % ship_ids[0], "landing_arrival": "0x%04X" % ship_ids[1]}
                    if ship_depart else None)
    info["hammer_text"] = hammer_info
    if pickups_asm:
        info["samus_pickups"] = (dict(pickups_info) if seedspec is not None else
                                 dict(pickups_info, seed=rel_(samus_pickups_lib.seed_path(samus_pickups))))
    if soma_pk_asm:
        info["soma_pickups"] = dict(soma_pk_info, seed=None if seedspec is not None else
                                    rel_(soma_pickups_lib.seed_path(soma_pickups)),
                                    start_writes=["+0x%X = 0x%02X" % w for w in soma_pk_start])
    if one_pool:
        info["one_pool"] = True
    if base != fbase.VANILLA:
        info["fusion_base"] = {"name": base, "family": fbase.family(base, L), "like": data_base,
                               "rom_sha1": hashlib.sha1(roms["fusion"]).hexdigest()}
    with open(os.path.join(out_dir, "combined.json"), "w") as f:
        json.dump(info, f, indent=1)
    if not quiet:
        brief = dict(info)
        brief.pop("kernel_symbols")
        brief.pop("arrivals")
        print(json.dumps(brief, indent=1))
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--units", default="all")
    ap.add_argument("--out-dir", default=projconfig.BUILD)
    ap.add_argument("--cold-boot-arrival", default=None)
    ap.add_argument("--test-hooks", default="")
    ap.add_argument("--define", action="append", default=[], metavar="NAME=VALUE")
    ap.add_argument("--no-save-layer", action="store_true")
    ap.add_argument("--fusion-base", default=None)
    ap.add_argument("--start-arrival", default=None)
    ap.add_argument("--boot-selector", action="store_true")
    ap.add_argument("--links", default=None)
    ap.add_argument("--start-arrival-samus", default=None)
    ap.add_argument("--start-arrival-soma", default=None)
    ap.add_argument("--cold-boot-hero", default=None)
    ap.add_argument("--no-hero-screen", action="store_true")
    ap.add_argument("--hero-units", action="store_true")
    ap.add_argument("--soma-start", default=None, help="a seeds/ file: Soma's souls when New starts as Soma")
    ap.add_argument("--samus-mode", action="store_true", help="the Samus playtest mode (layout.json samus_mode)")
    ap.add_argument("--samus-pickups", default=None,
                    help="a seeds/ file: the Samus playtest mode's pickups (needs --hero-units and a MARS base)")
    ap.add_argument("--soma-pickups", default=None,
                    help="a seeds/ file: the Soma playtest mode's pickups (needs --hero-units and a MARS base)")
    ap.add_argument("--one-pool", action="store_true",
                    help="the randomizer's one item pool, foreign items to their owner (needs both tables)")
    ap.add_argument("--swap-rule", default=None, choices=SWAP_RULES,
                    help="the seed's swap rule (docs/design/m14-swap.md 4); default the SeedSpec's, else save-rooms")
    ap.add_argument("--bundle", action="store_true",
                    help="also write <out>/bundle.json, the one code bundle (docs/design/m14-patcher.md 3)")
    ap.add_argument("--seedspec", default=None,
                    help="a SeedSpec file: the seed the image is made from (docs/design/m14-patcher.md)")
    ap.add_argument("--seed-tables", default=None,
                    help="a SeedSpec file handed only to the seed region's writers (test images; links, starts, "
                         "pickups and the Fusion base stay the caller's); not with --seedspec")
    ap.add_argument("--goal", action="store_true",
                    help="the randomizer's goal on the castle side (docs/design/m14-goal-castle.md; needs --hero-units)")
    ap.add_argument("--ship-depart", action="store_true",
                    help="the ship's departure and the flight after the Omega (layout.json ship; needs --hero-units;"
                         " --samus-mode implies it)")
    ap.add_argument("--hammer-text", default=None,
                    help="Hammer's lines in 05-07 (images with the ship; default text/hammer-garden.txt; "
                         "tools/hammer_text.py)")
    ap.add_argument("--rando", action="store_true",
                    help="the randomizer image's composition (RANDO_OPTIONS; docs/design/m14-patcher.md 7): with "
                         "--seedspec the seed's image, without it the release's bundle build (with --bundle)")
    a = ap.parse_args()
    defs = {}
    for d in a.define:
        if "=" not in d:
            raise SystemExit("--define needs NAME=VALUE")
        n, v = d.split("=", 1)
        defs[n.strip()] = int(v, 0)
    try:
        if a.rando:
            if a.seed_tables:
                raise BuildError("--seed-tables is for test images, not the randomizer's composition (--seedspec)")
            info = rando_build(a.out_dir, seedspec=a.seedspec, bundle=a.bundle, defines=defs or None)
            print(json.dumps({k: info[k] for k in ("out", "title", "game_code", "swap_rule")}, indent=1))
            return
        build(a.units, a.out_dir, a.cold_boot_arrival, a.test_hooks, defs, quiet=False,
              save_layer=not a.no_save_layer, fusion_base=a.fusion_base,
              front_end=False if a.boot_selector else None, start_arrival=a.start_arrival, links=a.links,
              start_arrival_samus=a.start_arrival_samus, start_arrival_soma=a.start_arrival_soma,
              cold_boot_hero=a.cold_boot_hero, hero_screen=not a.no_hero_screen, hero_units=a.hero_units,
              soma_start=a.soma_start, samus_mode=a.samus_mode, samus_pickups=a.samus_pickups,
              soma_pickups=a.soma_pickups, one_pool=a.one_pool, swap_rule=a.swap_rule, ship_depart=a.ship_depart,
              seedspec=a.seedspec, bundle=a.bundle, seed_tables=a.seed_tables, goal=a.goal,
              hammer_text_file=a.hammer_text)
    except BuildError as e:
        raise SystemExit("build_combined: %s" % e)


if __name__ == "__main__":
    main()
