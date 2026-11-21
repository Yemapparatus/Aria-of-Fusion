#!/usr/bin/env python3
"""Lane P, round 6's playtest batch (m8-soma-pickups.md 46; the lead, 2026-11-21: "The Giant Skeleton, Quetzacotl etc
pickup message has bad text"; the coordinating session: audit every soul's pickup text). Every soul's box and every
canister's, as tools/soma_pickups.py box_pages lays them out from the user's Aria ROM (the unit's text matches it:
soma-pickup-box, soma-canisters-a/b, soma-pickups-playtest), read for what can go wrong:

  - a description cut at the unit's 96 characters (TXT_MAX), or one with a byte the unit drops (not ASCII, not one of
    Aria's codes it maps: 0x06 a line break, 0x0B-0x0E the action buttons, 0x0F, 0x10 up and down);
  - Aria's button codes (shown as the station's B, A, L, R) and pad codes (Up, Down) in a description;
  - a line wider than the box (224 px) in its font;
  - a canister drawn small (its names in Aria's small font): its rows per line;
  - the lead's own texts (src/soma/texts.c) in place of Aria's.

    python3 tools/spikes/soma-pickups/text_audit.py          # prints the findings; writes build/soma-pickups/text-audit.json

Reads the ROMs only; nothing kept but the report under build/.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

import fusion_base  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402

DROPPED_OK = {0x06, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10}


def raw_desc(rom, kind, n):
    i = SP.DESC[kind] + n
    if i in SP.OVERRIDES:
        return SP.OVERRIDES[i], True
    p = struct.unpack_from("<I", rom, SP.STRINGS - 0x08000000 + 4 * i)[0] - 0x08000000
    raw = rom[p:p + 200]
    if raw[:1] == b"\x01":
        raw = raw[2:]
    return raw[:raw.index(b"\x0A")] if b"\x0A" in raw else raw, False


def main():
    rom = SP.aria_rom()
    widths = SP.char_widths(fusion_base.rom("mars"))
    nm = SP.names(rom)
    seed = SP.load()
    gets = SP.resolve_gets(seed, rom)
    out = {"souls": [], "canisters": []}
    for kind in SP.SOUL_KINDS:
        for n in sorted(nm[kind]):
            raw, own = raw_desc(rom, kind, n)
            d = SP.thing_desc(rom, kind, n)
            f = {"kind": kind, "n": n, "name": nm[kind][n], "desc": d, "lead's text": own}
            odd = sorted({c for c in raw if (c < 0x20 or c >= 0x7F) and c not in DROPPED_OK})
            if odd:
                f["dropped bytes"] = [hex(c) for c in odd]
            if len(d) >= 96:
                f["cut at 96"] = True
            codes = [c for c in raw if 0x0B <= c <= 0x10]
            if codes:
                f["codes"] = ["BALR"[c - 0x0B] if c <= 0x0E else ("Up", "Down")[c - 0x0F] for c in codes]
            pages = SP.box_pages(rom, widths, [(kind, n)], nm)
            small = SP.box_small(rom, widths, [(kind, n)], nm)
            f["pages"] = pages
            f["small"] = bool(small)
            if small:
                f["rows"] = SP.small_lines(rom, small)
            wide = [x for p in pages for x in p if not small and SP.text_width(widths, x) > SP.BOX_W]
            if wide:
                f["too wide"] = wide
            out["souls"].append(f)
    for k, (r, g) in enumerate(zip(seed["spots"], gets)):
        if len(g) < 2 or not all(kind in SP.SOUL_KINDS for kind, _ in g):
            continue
        small = SP.box_small(rom, widths, g, nm)
        c = {"row": k + 1, "where": SP.where(r), "pages": SP.box_pages(rom, widths, g, nm), "small": bool(small)}
        if small:
            c["rows"] = SP.small_lines(rom, small)
        out["canisters"].append(c)
    path = os.path.join(projconfig.BUILD, "soma-pickups", "text-audit.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w"), indent=1)
    flagged = [f for f in out["souls"]
               if set(f) & {"dropped bytes", "cut at 96", "too wide", "codes"} or f["lead's text"]]
    print("%d souls, %d drawn small; %d flagged:" % (len(out["souls"]), sum(f["small"] for f in out["souls"]),
                                                     len(flagged)))
    for f in flagged:
        print("  %s %d %s: %r %s" % (f["kind"], f["n"], f["name"], f["desc"],
                                     {k: v for k, v in f.items() if k in ("dropped bytes", "cut at 96", "too wide",
                                                                          "codes", "lead's text")}))
    print("%d canisters, %d drawn small:" % (len(out["canisters"]), sum(c["small"] for c in out["canisters"])))
    for c in out["canisters"]:
        if c["small"]:
            print("  row %d %s: %r" % (c["row"], c["where"], c["rows"]))
    print("->", os.path.relpath(path, projconfig.ROOT))


if __name__ == "__main__":
    main()
