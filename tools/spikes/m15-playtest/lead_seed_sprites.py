"""Spike (lane PC, 2026-11-22; docs/design/m15-playtest-seed.md 1): a SeedSpec (default: the lead's seed 1,
AOF1-Q3qLN..., as `python3 -m tools.rando patch --seed 1` wrote it at m1 552148d into build/rando/1/) through today's
tools/rando/patch/mars.py patch_data and MARS's own patch_mf, in process: every minor spot's item and sprite byte.

    python3 tools/spikes/m15-playtest/lead_seed_sprites.py [SEEDSPEC]
"""
import json
import os
import struct
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import projconfig  # noqa: E402
import mars_seed  # noqa: E402
from rando.patch import mars  # noqa: E402
cfg = projconfig.load()
mars_seed.importable(cfg)
spec = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(projconfig.BUILD, 'rando', '1', 'seedspec.json')))
print(spec['seed_code'])
fusion = open(projconfig.require(cfg, "FUSION_ROM"), 'rb').read()
bp = open(projconfig.path(cfg, "MARS_BASE_PATCH"), 'rb').read()
rom = mars.seeded_base(fusion, bp, mars.patch_data(spec))
arr = struct.unpack_from('<I', rom, 0x7FF004)[0] - 0x08000000
ITEMS = ("NONE", "LEVEL_0", "MISSILES", "MORPH_BALL", "CHARGE_BEAM", "LEVEL_1", "BOMBS", "HI_JUMP",
         "SPEED_BOOSTER", "LEVEL_2", "SUPER_MISSILES", "VARIA_SUIT", "LEVEL_3", "ICE_MISSILES", "WIDE_BEAM",
         "POWER_BOMBS", "SPACE_JUMP", "PLASMA_BEAM", "GRAVITY_SUIT", "LEVEL_4", "DIFFUSION_MISSILES", "WAVE_BEAM",
         "SCREW_ATTACK", "ICE_BEAM", "MISSILE_TANK", "ENERGY_TANK", "POWER_BOMB_TANK", "ICE_TRAP", "INFANT_METROID")
SPR = ("EMPTY",) + ITEMS[1:27] + ("ANONYMOUS", "SHINY_MISSILE_TANK", "SHINY_POWER_BOMB_TANK", "INFANT_METROID")
n = bad = 0
for i in range(103):
    o = arr + 16 * i
    it, sp = ITEMS[rom[o + 5]], SPR[rom[o + 6]]
    if it != "NONE":
        n += 1
        if it != sp:
            bad += 1
            print("still wrong", i, it, sp)
    if (rom[o], rom[o + 1]) in ((4, 0x0D), (0, 0x32), (1, 0x2B)):
        print("lead's room", rom[o], hex(rom[o + 1]), it, sp)
print("MARS items at minor spots", n, "drawn as another", bad)
