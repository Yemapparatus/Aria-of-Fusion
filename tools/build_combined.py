#!/usr/bin/env python3
"""Assemble the combined 32 MiB image.

    python3 tools/build_combined.py [--units all|none|fusion|aria|fusion,aria] [--out-dir build/<variant>]
                                    [--cold-boot-arrival ID] [--test-hooks NAME[,NAME]] [--define NAME=VALUE]...
                                    [--no-save-layer] [--fusion-base vanilla|mars|mars-demo]
                                    [--start-arrival ID] [--boot-selector] [--links FILE]
                                    [--start-arrival-samus ID] [--start-arrival-soma ID] [--cold-boot-hero HERO]
                                    [--no-hero-screen] [--hero-units] [--samus-pickups SEED]
                                    [--soma-pickups SEED] [--one-pool] [--swap-rule RULE] [--seedspec FILE]

Needs build/aria/aria-relocated.bin from tools/reloc_aria.py (`make aria-reloc`).

Image (addresses from layout.json):
  0x08000000  Fusion, unchanged except header word 0 (`b kernel_boot`) and the guarded patches of the applied units
  0x08800000  Aria relocated by ARIA_DELTA (its own header copy there is inert data), plus guarded patches
  0x09000000  the kernel unit (src/kernel), always applied
  regions     the hook units chosen with --units (src/fusion -> fusion_hooks, src/aria -> aria_hooks) and the
              test-only units chosen with --test-hooks (src/kernel/testhooks/<name> -> test_hooks)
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
and AOF_GOAL_FUSION (the station's goal, docs/design/m14-goal-station.md: in every image with --seedspec or
--samus-mode on a MARS base), with AOF_GOAL_SEED where it comes from --seedspec (the Metroid message's total and its
Graham line).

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
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crossings  # noqa: E402
import fusion_base as fbase  # noqa: E402
import layout  # noqa: E402
import patchspec  # noqa: E402
import projconfig  # noqa: E402
from rando import patch as seedpatch  # noqa: E402
import samus_pickups as samus_pickups_lib  # noqa: E402
import soma_pickups as soma_pickups_lib  # noqa: E402
import savelayout  # noqa: E402
import title_art  # noqa: E402
import units as unitlib  # noqa: E402
import verify_roms  # noqa: E402

KEY_BITS = {"A": 0, "B": 1, "SELECT": 2, "START": 3, "RIGHT": 4, "LEFT": 5, "UP": 6, "DOWN": 7, "R": 8, "L": 9}
HOOK_UNITS = ("fusion", "aria")
HERO_NAMES = ("samus", "soma")       # hero 0, 1: the native heroes of engine 0 (Fusion) and 1 (Aria)
SWAP_RULES = ("never", "save-rooms")  # the seed's swap rule, by value (kernel.h KERNEL_SWAP_*; docs/design/m14-swap.md 4)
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
          swap_rule=None, ship_depart=False, seedspec=None):
    """Build one image variant. Returns the info dict also written to <out_dir>/combined.json.

    ship_depart: the ship's departure and the flight after the Omega (layout.json ship; docs/design/m14-swap.md 10):
    defines AOF_SHIP_DEPART with AOF_MODE_DEPART_ARRIVAL and AOF_SHIP_LANDING_ARRIVAL and applies the patches that name
    it. samus_mode implies it. Needs the hero units and the save layer (the ship's prompt is theirs). Since R2 (lane
    GF) it also gives Mina's and Arikado's way back to the station and the ship's release there: AOF_WAY_BACK with
    AOF_MODE_RETURN_ARRIVAL (layout.json ship.return_arrival), and the patches that name AOF_WAY_BACK.

    The station's goal (R2, lane GF; docs/design/m14-goal-station.md): every image with a seedspec or samus_mode, on a
    MARS base, defines AOF_GOAL_FUSION and applies the patches that name it; with a seedspec also AOF_GOAL_SEED (the
    Metroid message's total is the seed's count, its second line says to defeat Graham while the seed asks for him).

    Patches may name the seed region's table and field addresses (AOF_SEED_<TABLE>, AOF_SEED_<TABLE>_<FIELD>) as
    data symbols, for a literal pointed at a table's byte.

    swap_rule: the seed's swap rule (docs/design/m14-swap.md 4), one of SWAP_RULES: "save-rooms" (the default: a save
    room's dialogue offers the swap, in images with the hero units) or "never"; None: the SeedSpec's, else
    "save-rooms". The kernel's byte kernel_swap_rule_byte holds it (define AOF_SWAP_RULE); combined.json "swap_rule"
    names its value and address.

    seedspec: a SeedSpec (a dict, or a path to its JSON) the image is made from (docs/design/m14-patcher.md): the
    writers of tools/rando/patch get it. None: an image without a seed.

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
    selector, or the cold-boot arrival); True = required (an error if the image cannot have it)."""
    out_dir = os.path.abspath(out_dir or projconfig.BUILD)
    if not projconfig.under_build(out_dir):
        raise BuildError("refusing to write outside build/: %s" % out_dir)
    cfg, L = projconfig.load(), layout.load()
    base = fusion_base or fbase.default(L)
    try:
        roms = {"fusion": fbase.rom(base, cfg, L), "aria": verify_roms.verified_rom("aria", cfg, L)}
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
    local_continue = int(fe["local_continue"], 0)
    local_resume = int(fe.get("local_resume", "0x7FFD"), 0)
    local_resume_left = int(fe.get("local_resume_left", "0x7FFC"), 0)
    if start & 0x7FFF == 0 or any(a & 0x7FFF == 0 for a in hero_start):
        raise BuildError("a start arrival must be an arrival point, not a normal boot (local 0)")
    if cold_boot_hero in (None, ""):
        cold_hero = (cold >> 15) if cold != NO_ARRIVAL else default_hero
    elif str(cold_boot_hero).lower() in HERO_NAMES:
        cold_hero = HERO_NAMES.index(str(cold_boot_hero).lower())
    else:
        raise BuildError("--cold-boot-hero must be samus or soma")
    if isinstance(seedspec, str):
        try:
            with open(seedspec if os.path.isabs(seedspec) else os.path.join(projconfig.ROOT, seedspec),
                      encoding="utf-8") as f:
                seedspec = json.load(f)
        except (OSError, ValueError) as e:
            raise BuildError("seedspec: %s" % e)
    if seedspec is not None:
        rule = seedspec.get("swap_rule")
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
    goal_fusion = (seedspec is not None or bool(samus_mode)) and fbase.family(base, L) == "mars"
    # ... and from a seed only: the Metroid message's total and its Graham line (AOF_GOAL_SEED; only a seed asks for
    # Graham, and without one the total stays MARS's own)
    goal_seed = goal_fusion and seedspec is not None
    if swap_rule not in SWAP_RULES:
        raise BuildError("--swap-rule must be one of %s" % ", ".join(SWAP_RULES))
    can_front = bool(save_layer) and cold == NO_ARRIVAL
    if front_end and not can_front:
        raise BuildError("the front end needs the save layer and no cold-boot arrival")
    front = can_front if front_end is None else bool(front_end)
    boot = "front-end" if front else ("arrival" if cold != NO_ARRIVAL else "selector")
    counts = crossings.counts(model)
    for eng in ("fusion", "aria"):
        if counts[eng] >= min(local_continue, local_resume, local_resume_left):
            raise BuildError("%s has %d arrivals: local indexes reach front_end.local_continue" % (eng, counts[eng]))
    ho = L.raw["handover"]
    all_defs = {"AOF_TOKEN": int(ho["token"], 0), "AOF_TOKEN_SALT": int(ho["token_salt"], 0),
                "AOF_HANDOVER_SYNC_LINE": int(ho["sync_line"]),
                "AOF_ARRIVALS_FUSION": counts["fusion"], "AOF_ARRIVALS_ARIA": counts["aria"],
                "AOF_COLD_BOOT_ARRIVAL": cold, "AOF_BOOT_KEY_MASK": 1 << KEY_BITS[L.boot_selector["key"]],
                "AOF_SAVE_LAYER": 1 if save_layer else 0, "AOF_FRONT_END": 1 if front else 0,
                "AOF_START_ARRIVAL": start, "AOF_LOCAL_CONTINUE": local_continue,
                "AOF_LOCAL_RESUME": local_resume, "AOF_LOCAL_RESUME_LEFT": local_resume_left,
                "AOF_START_ARRIVAL_SAMUS": hero_start[0], "AOF_START_ARRIVAL_SOMA": hero_start[1],
                "AOF_DEFAULT_HERO": default_hero, "AOF_COLD_BOOT_HERO": cold_hero,
                "AOF_HERO_SCREEN": 1 if hero_screen else 0, "AOF_HERO_UNITS": 1 if hero_units else 0,
                "AOF_SAMUS_MODE": 1 if samus_mode else 0, "AOF_MODE_DEPART_ARRIVAL": ship_ids[0],
                "AOF_MODE_RETURN_ARRIVAL": mode_ids[1], "AOF_SWAP_RULE": SWAP_RULES.index(swap_rule),
                "AOF_SHIP_DEPART": 1 if ship_depart else 0, "AOF_SHIP_LANDING_ARRIVAL": ship_ids[1],
                "AOF_WAY_BACK": 1 if ship_depart else 0, "AOF_GOAL_FUSION": 1 if goal_fusion else 0,
                "AOF_GOAL_SEED": 1 if goal_seed else 0}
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
    pickups_asm = None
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
    soma_pk_asm, soma_pk_start = None, []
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

    with open(os.path.join(gen, "soma_start_aria.s"), "w") as f:
        f.write(soma_start_asm(soma_start, soma_pk_start))
    if pickups_asm:
        with open(os.path.join(gen, "samus_pickups.s"), "w") as f:
            f.write(pickups_asm)
    if soma_pk_asm:
        with open(os.path.join(gen, "soma_pickups.s"), "w") as f:
            f.write(soma_pk_asm)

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
        extra_src = []
        if not u.test and u.engine in ("fusion", "aria"):
            extra_src.append(os.path.join(gen, "crossings_%s.s" % u.engine))
            if u.engine == "aria":
                extra_src.append(os.path.join(gen, "soma_start_aria.s"))
        if name == "samus" and pickups_asm:
            extra_src.append(os.path.join(gen, "samus_pickups.s"))
        if (name == "soma" or (name == "aria" and one_pool)) and soma_pk_asm:
            extra_src.append(os.path.join(gen, "soma_pickups.s"))
        try:
            b = unitlib.build(u, ubase, limit, cfg, L, all_defs, incs, extra_src,
                              kernel_exports if name != "kernel" else {}, os.path.join(udir, name), data_base)
        except unitlib.UnitError as e:
            raise BuildError(str(e))
        b["base"] = ubase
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

    fus, ari = L.games["fusion"], L.games["aria"]
    img = bytearray(bytes([L.fill]) * L.image_size)
    img[L.offset(fus["base"]):L.offset(fus["base"]) + len(roms["fusion"])] = roms["fusion"]
    img[L.offset(ari["base"]):L.offset(ari["base"]) + len(rel)] = rel
    for b in built.values():
        img[L.offset(b["base"]):L.offset(b["base"]) + b["size"]] = b["bin"]
    if art:
        o = L.offset(art_region["start"])
        img[o:o + len(art[0])] = art[0]

    # Guarded patches of every applied unit (the kernel's included).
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
        report = patchspec.apply(pats, roms, L, img, ctx_for, data_base)
    except patchspec.PatchError as e:
        raise BuildError(str(e))

    # Header: Fusion's, with the entry word redirected to the kernel.
    img[0:4] = arm_b(L.image_base, L.boot_selector["address"]).to_bytes(4, "little")
    img[0xBD] = header_complement(img)
    if img[0x04:0xA0] != roms["aria"][0x04:0xA0]:  # both carry the same Nintendo logo; a mismatch means a bad header
        raise BuildError("header logo check failed")
    if img[0xB2] != 0x96 or header_complement(img) != img[0xBD]:
        raise BuildError("header fixed byte or complement check failed")

    # R2 (lane P): the seed region's writers, after everything else (docs/design/m14-patcher.md)
    try:
        spec = seedpatch.make_spec(seedspec, {"swap_rule": SWAP_RULES.index(swap_rule),
                                              "samus_pickups": bool(pickups_asm), "soma_pickups": bool(soma_pk_asm),
                                              "one_pool": bool(one_pool), "hero_units": bool(hero_units)})
        seed_report = seedpatch.write_all(img, spec, L.raw)
    except seedpatch.PatchError as e:
        raise BuildError("seed tables: %s" % e)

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
                         "address": "0x%08X" % unitlib.sym_value(kernel_exports["kernel_swap_rule_byte"])}
    info["seed"] = {"seedspec": None if seedspec is None else {k: seedspec.get(k) for k in
                                                                 ("seed", "seed_code", "data_version")},
                    "image": spec["image"], "writers": seed_report}
    info["ship"] = ({"depart_arrival": "0x%04X" % ship_ids[0], "landing_arrival": "0x%04X" % ship_ids[1]}
                    if ship_depart else None)
    if pickups_asm:
        info["samus_pickups"] = dict(pickups_info, seed=rel_(samus_pickups_lib.seed_path(samus_pickups)))
    if soma_pk_asm:
        info["soma_pickups"] = dict(soma_pk_info, seed=rel_(soma_pickups_lib.seed_path(soma_pickups)),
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
    ap.add_argument("--seedspec", default=None,
                    help="a SeedSpec file: the seed the image is made from (docs/design/m14-patcher.md)")
    ap.add_argument("--ship-depart", action="store_true",
                    help="the ship's departure and the flight after the Omega (layout.json ship; needs --hero-units;"
                         " --samus-mode implies it)")
    a = ap.parse_args()
    defs = {}
    for d in a.define:
        if "=" not in d:
            raise SystemExit("--define needs NAME=VALUE")
        n, v = d.split("=", 1)
        defs[n.strip()] = int(v, 0)
    try:
        build(a.units, a.out_dir, a.cold_boot_arrival, a.test_hooks, defs, quiet=False,
              save_layer=not a.no_save_layer, fusion_base=a.fusion_base,
              front_end=False if a.boot_selector else None, start_arrival=a.start_arrival, links=a.links,
              start_arrival_samus=a.start_arrival_samus, start_arrival_soma=a.start_arrival_soma,
              cold_boot_hero=a.cold_boot_hero, hero_screen=not a.no_hero_screen, hero_units=a.hero_units,
              soma_start=a.soma_start, samus_mode=a.samus_mode, samus_pickups=a.samus_pickups,
              soma_pickups=a.soma_pickups, one_pool=a.one_pool, swap_rule=a.swap_rule, ship_depart=a.ship_depart,
              seedspec=a.seedspec)
    except BuildError as e:
        raise SystemExit("build_combined: %s" % e)


if __name__ == "__main__":
    main()
