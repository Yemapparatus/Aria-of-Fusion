#!/usr/bin/env python3
"""Hero-state spike: measure what makes each hero and check the proposed shared-block layout fits.

Evidence for docs/design/port-hero-state.md. Run from the repository root:

    python3 tools/spikes/hero-state/hero_state.py

What it does (no emulator, no writes outside build/hero-state/):
1. Fusion. Reads the user's Fusion ROM (roms/metroid-fusion-usa/*.gba) and checks that the literal pool of
   SramWrite_ToEwram (vanilla 0x0807F450) names the RAM sources this script expects, in order. The table SAVE_MAP
   below (save-file offset, RAM source, size, owner) was read by hand from the disassembly of that routine; the check
   makes sure the table and the ROM agree. Only addresses are printed, never ROM bytes.
2. Fusion's `struct Equipment` size, parsed from ref/mf/include/structs/samus.h.
3. Aria. Parses ref/cvaos/include/structs/ewram.h `struct EwramData_unk1325C` (the 0x190-byte player block that
   SaveData_SaveSlotToSram writes first) and lists every field with its owner (hero or world).
4. Builds the proposed shared-block layout (one 0x400 copy) and asserts it fits.

Output: build/hero-state/summary.json and a printed report.
"""
import glob
import json
import os
import re
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "hero-state")

# --- 1. Fusion save file (0x1200 bytes), as SramWrite_ToEwram fills it --------------------------------------------
# (offset in the save file, size, RAM source or None, name, owner). Owner: hero = Samus's own; world = the station's;
# derived = recomputed; transient = position/animation state the arrival replaces; file = bookkeeping.
SAVE_MAP = [
    (0x00, 0x10, None, "magic string (copied from ROM 0x08582200)", "file"),
    (0x10, 0x04, None, "checksum (sum of all 0x480 words)", "file"),
    (0x14, 0x04, None, "checksum complement", "file"),
    (0x18, 0x04, 0x03000014, "gGameCompletion", "world"),
    (0x1C, 0x01, 0x03000B90, "byte at 0x03000B90", "world"),
    (0x1D, 0x01, 0x0300002C, "gCurrentArea", "transient"),
    (0x1E, 0x01, 0x0300002D, "gCurrentRoom", "transient"),
    (0x1F, 0x01, 0x0300002E, "gLastDoorUsed", "transient"),
    (0x20, 0x01, 0x0300001B, "gAbilityCount (MARS: LastAbility, a message index)", "hero"),
    (0x21, 0x01, 0x03000B87, "gEventCounter (MARS: event 0 'none')", "world"),
    (0x22, 0x01, 0x03000B88, "gPreviousNavigationConversation", "world"),
    (0x23, 0x01, 0x03000B89, "gPreviousCutscene", "world"),
    (0x24, 0x01, 0x03000031, "gMinimapX", "transient"),
    (0x25, 0x01, 0x03000032, "gMinimapY", "transient"),
    (0x26, 0x02, 0x03000060, "gSoundEventCounter", "world"),
    (0x28, 0x02, 0x03000062, "gPreviousSoundEvent", "world"),
    (0x2A, 0x01, 0x0300004D, "byte at 0x0300004D", "world"),
    (0x2B, 0x01, 0x0300001D, "gSecurityHatchLevelBackup", "world"),
    (0x2C, 0x14, 0x03000124, "gCamera", "transient"),
    (0x40, 0x10, 0x03001224, "gBg0..gBg3 X/Y positions (8 halfwords, 0x03001224-0x03001232)", "transient"),
    (0x50, 0x08, 0x03000033, "gNumberOfNeverReformBlocks", "world"),
    (0x58, 0x08, 0x0300003B, "gNumberOfCollectedTanks (MARS: PermanentUpgrades, 4 bytes)", "hero"),
    (0x60, 0x2C, 0x03001244, "gSamusData (pose, position, weaponHighlighted at +8, ...)", "transient"),
    (0x8C, 0x0C, 0x030012D8, "gSamusAnimationInfo", "transient"),
    (0x98, 0x0C, 0x030012E4, "gSamusEcho", "transient"),
    (0xA4, 0x10, 0x030012F0, "gSamusEnvironmentalEffects", "transient"),
    (0xB4, 0x10, 0x03001300, "16 bytes at 0x03001300 (SamusTimers tail, MARS)", "transient"),
    (0xC4, 0x10, 0x03001310, "gEquipment", "hero"),
    (0xD4, 0x02, 0x03001348, "gPreventMovementTimer", "transient"),
    (0xD6, 0x01, 0x0300134A, "gDisableDrawingSamusAndScrollingFlag", "transient"),
    (0xD8, 0x02, 0x030006AE, "gAtmosphericStabilizersOnline (MARS: MiscProgress+2)", "world"),
    (0xDA, 0x02, 0x030006B0, "MiscProgress +4", "world"),
    (0xDC, 0x02, 0x030006B2, "MiscProgress +6", "world"),
    (0xDE, 0x02, 0x030006B4, "MiscProgress +8 (MARS: major locations)", "world"),
    (0xE0, 0x02, 0x030006B6, "MiscProgress +0xA", "world"),
    (0xE2, 0x01, 0x030006B8, "gMissileHatchDestroyed (MARS: story flags)", "world"),
    (0xE3, 0x01, 0x030006B9, "gWaterLowered", "world"),
    (0xE4, 0x04, 0x03000138, "gInGameTimer", "world"),
    (0xE8, 0x08, 0x030019D0, "music words (built from 0x030019D0 fields)", "transient"),
    (0xF0, 0x10, None, "end marker (copied from ROM 0x085821F8)", "file"),
]
# Literal pool of SramWrite_ToEwram, in ROM order (vanilla Fusion USA). Addresses only.
POOL_START = 0x0807F70C
POOL_EXPECTED = [
    0x0858225C, 0x03000B8D, 0x08582200, 0x03000014, 0x03000B90, 0x0300002C, 0x0300002D, 0x0300002E, 0x0300001B,
    0x03000B87, 0x03000B88, 0x03000B89, 0x03000031, 0x03000032, 0x03000060, 0x03000062, 0x0300004D, 0x0300001D,
    0x03000124, 0x03001224, 0x03001226, 0x03001228, 0x0300122A, 0x0300122C, 0x0300122E, 0x03001230, 0x03001232,
    0x03000033, 0x0300003B, 0x03001244, 0x030012D8, 0x030012E4, 0x030012F0, 0x03001310, 0x03001348, 0x0300134A,
    0x030006AE, 0x030006B0, 0x030006B2, 0x030006B4, 0x030006B6, 0x030006B8, 0x030006B9, 0x03000138, 0x085821F8,
]


def check_fusion_pool():
    roms = glob.glob(os.path.join(ROOT, "roms", "metroid-fusion-usa", "*.gba"))
    if not roms:
        return {"status": "skipped", "reason": "no Fusion ROM in roms/metroid-fusion-usa"}
    data = open(roms[0], "rb").read()
    got = [struct.unpack_from("<I", data, POOL_START - 0x08000000 + 4 * i)[0] for i in range(len(POOL_EXPECTED))]
    bad = [(hex(POOL_START + 4 * i), hex(e), hex(g)) for i, (e, g) in enumerate(zip(POOL_EXPECTED, got)) if e != g]
    return {"status": "ok" if not bad else "mismatch", "words": len(got), "mismatches": bad}


def equipment_size():
    src = open(os.path.join(ROOT, "ref", "mf", "include", "structs", "samus.h")).read()
    body = re.search(r"struct Equipment \{(.*?)\};", src, re.S).group(1)
    size = 0
    fields = []
    for t, n in re.findall(r"\b(u8|u16|u32|s8|s16|s32)\s+(\w+);", body):
        w = int(re.sub(r"\D", "", t)) // 8
        size = (size + w - 1) // w * w
        fields.append((hex(size), t, n))
        size += w
    return size, fields


# --- 3. Aria player block ------------------------------------------------------------------------------------------
ARIA_OWNER = {
    "unk_1325C": "unknown (low byte shares Aria's slot-0 lock byte; bits cleared by sub_08021E10/sub_080221B0)",
    "unk_13260": "unknown",
    "currentCharacter": "adventure mode (Soma/Julius), not a hero stat",
    "unk_13267": "unknown (shown on the file select summary)",
    "attackButton": "setting (button set-up)", "jumpButton": "setting (button set-up)",
    "abilityButton": "setting (button set-up)", "guardianButton": "setting (button set-up)",
}


def aria_block():
    src = open(os.path.join(ROOT, "ref", "cvaos", "include", "structs", "ewram.h")).read()
    body = re.search(r"struct EwramData_unk1325C \{(.*?)\}; /\* size = (0x[0-9A-Fa-f]+) \*/", src, re.S)
    rows = []
    for line in body.group(1).splitlines():
        m = re.match(r"\s*/\* (0x[0-9A-F]+) \*/ (\w+) (\w+)((?:\[[^\]]+\])*);", line)
        if not m:
            continue
        addr = int(m.group(1), 16) + 0x02000000
        name = m.group(3)
        owner = ARIA_OWNER.get(name, "padding/unknown" if name.startswith("pad_") else "hero")
        rows.append({"ewram": hex(addr), "type": m.group(2), "name": name + m.group(4), "owner": owner})
    return int(body.group(2), 16), rows


# --- 4. Shared block proposal --------------------------------------------------------------------------------------
def shared_block(eq_size, aria_size):
    samus_payload = eq_size + 4 + 1 + 1 + 1 + 1 + 8   # gEquipment, PermanentUpgrades, ability count, selection,
    #                                                   flags, status, reserved
    samus_rec = 0x10 + samus_payload                    # 0x10 record header
    soma_rec = 0x10 + aria_size + 0x10                  # header + player block image + statuses/extras
    parts = [
        ("block header", 0x20),
        ("hero state (active hero, where each hero is, swap state)", 0x20),
        ("Samus record", (samus_rec + 0xF) // 0x10 * 0x10),
        ("Soma record", (soma_rec + 0xF) // 0x10 * 0x10),
        ("CGI (not this piece; budget from architecture 3.2)", 0x100),
    ]
    off, out = 0, []
    for name, size in parts:
        out.append({"offset": hex(off), "size": hex(size), "part": name})
        off += size
    return off, out


def main():
    os.makedirs(OUT, exist_ok=True)
    pool = check_fusion_pool()
    eq, eq_fields = equipment_size()
    aria_size, aria_rows = aria_block()
    total, sb = shared_block(eq, aria_size)
    hero_bytes = sum(s for _, s, _, _, o in SAVE_MAP if o == "hero")
    summary = {
        "fusion_save_pool_check": pool,
        "fusion_save_map": [{"offset": hex(o), "size": hex(s), "ram": hex(r) if r else None, "name": n, "owner": w}
                            for o, s, r, n, w in SAVE_MAP],
        "fusion_save_hero_bytes": hero_bytes,
        "fusion_equipment_size": eq,
        "fusion_equipment_fields": eq_fields,
        "aria_player_block_size": hex(aria_size),
        "aria_player_block": aria_rows,
        "shared_block": sb,
        "shared_block_used": hex(total),
        "shared_block_capacity": "0x400",
        "fits": total <= 0x400,
    }
    with open(os.path.join(OUT, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print("Fusion SramWrite_ToEwram literal pool:", pool["status"], pool.get("words", ""), pool.get("mismatches", ""))
    print("struct Equipment size:", eq, "bytes;", ", ".join(f"{o} {n}" for o, _, n in eq_fields))
    print("Fusion save bytes owned by Samus (hero):", hero_bytes)
    print("Aria player block:", hex(aria_size), "bytes,", len(aria_rows), "fields;",
          sum(1 for r in aria_rows if r["owner"] == "hero"), "hero fields")
    for p in sb:
        print("  shared", p["offset"], p["size"], p["part"])
    print("shared block used", hex(total), "of 0x400:", "fits" if total <= 0x400 else "DOES NOT FIT")
    return 0 if pool["status"] in ("ok", "skipped") and total <= 0x400 else 1


if __name__ == "__main__":
    sys.exit(main())
