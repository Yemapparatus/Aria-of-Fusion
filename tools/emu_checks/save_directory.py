"""Save layer: the kernel directory and the save API, driven from both engines (test unit save-probe).

save-directory  One tracer session on an image with the save-probe test unit (src/kernel/testhooks/save-probe):
                each engine calls the save API at its frame counter 60 and hands over to the other's normal boot
                at 120. The chip starts filled with a pattern (foreign data, no 0x00 or 0xFF byte).
                1. Cold boot over the foreign chip: before any engine code has run its probe, both directory copies
                   hold a valid, empty record (sequence 1, active file 0, no live copy), and no other row changed.
                2. Fusion #1 finds file 0 with nothing live, makes file 1 active, marks Fusion's live copy; a
                   request for file 2 is refused; the record on the chip says the same.
                3. Aria #1 (after a hand-over) reads active file 1 and Fusion's flag set, Aria's clear; marks Aria's.
                4. The check then corrupts the primary copy on the chip (one byte, as a torn write would).
                   Fusion #2 still reads the state from the backup copy (state bits: primary invalid), and its next
                   write repairs the primary (both copies valid and identical again).
                5. A power cycle (cold boot through the kernel, D3): the directory is reset to active file 0 with
                   every live copy invalid and a higher sequence number; Fusion #3 reads exactly that.
                6. A power cut at any store must leave a valid directory: the session's stores are replayed over the
                   starting chip one at a time (with step 4's corruption at its place), and from the first moment a
                   valid copy exists, after every store at least one copy is valid. Step 4 is the case that needs the
                   kernel's write order (the invalid copy first): written the other way round, both copies are
                   invalid while the valid one is being rewritten.
                7. Every store of the whole session passes the ownership rules, and every load of the chip comes
                   from code in RAM (sram_trace.classify).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C

import sram_trace as T  # noqa: E402  (tools/ is on sys.path through _common)

PROBE = 0x03007FE0
A_FRAME = C.A_FRAME
# What the cold-boot rule leaves in a record besides seq, active and live (record format 2): file 0 a new adventure.
NEW_FILE_0 = {"flags": [1, 0], "committed": [0, 0], "saves": [0, 0], "pending": 0,
              # and since the shared block (docs/design/m3-hero-kernel.md): a fresh live block for file 0 with the
              # image's default hero (Samus: hero nibble 1), nothing committed
              "heroes": 1, "shared_live": [1, 0], "shared_committed": [0, 0]}


def fresh_block_ok(S, chip, hero=0):
    """File 0's live shared block is a fresh one: valid, `hero` active, written by the kernel, no record valid."""
    b = S.unpack_shared(chip[S.sb_live[0]:S.sb_live[0] + S.sb_used])
    return bool(b and b["active"] == hero and b["writer"] == 0xFF and b["flags"] == 0 and b["seq"] == 0)


def probe(t):
    return [t.read(PROBE + i, 8) for i in range(16)]


def wait_engine(t, engine, value, maxf=900):
    if engine == "fusion":
        return t.until(maxf, C.F_FRAME16, 16, "==", value)
    return t.until(maxf, A_FRAME, 32, "==", value)


def torn_write_gaps(events, chip0, S, corruptions):
    """Replay every traced store over chip0 (applying each (event index, offset, xor) corruption before that event)
    and return the indices of directory stores after which no copy is valid, once a valid copy has existed."""
    chip = bytearray(chip0)
    rows = (range(S.dir_primary, S.dir_primary + S.dir_size), range(S.dir_backup, S.dir_backup + S.dir_size))
    seen, gaps = S.parse_directory(chip)[0] is not None, []
    for i, e in enumerate(events):
        for at, off, x in corruptions:
            if at == i:
                chip[off] ^= x
        if e["width"] != 8:
            continue
        chip[e["offset"]] = e["value"]
        if any(e["offset"] in r for r in rows):
            ok = S.parse_directory(chip)[0] is not None
            if ok:
                seen = True
            elif seen:
                gaps.append(i)
    return gaps


def save_directory():
    out = C.out_dir("save-directory")
    img, info = C.build_variant("save-probe", units="none", test_hooks="save-probe")
    S = C.savelayout.load()
    W = T.writers(info)
    chip0 = T.pattern(7)
    res, problems = {"save_layer": info["save_layer"]}, []
    steps = {}

    def dirs(chip):
        best, p, b = S.parse_directory(chip)
        return {"chosen": best, "primary": p, "backup": b}

    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.sram_load(chip0)
        t.cmd("reset")
        t.clear_trace()
        # 1. cold boot over a foreign chip: look before Fusion's start-up is done (frame 2: the kernel has run; since
        #    the shared block, the cold boot also writes and seals file 0's fresh block and ends in frame 2, not 1)
        t.run(2)
        c1 = t.sram()
        steps["1_cold_boot_foreign"] = d = dirs(c1)
        changed = [o for o in range(0x8000) if c1[o] != chip0[o]]
        d["changed_outside_directory"] = sum(1 for o in changed if not (
            S.dir_primary <= o < S.dir_primary + S.dir_size or S.dir_backup <= o < S.dir_backup + S.dir_size
            or S.sb_live[0] <= o < S.sb_live[0] + S.sb_used))
        d["fresh_shared_block"] = fresh_block_ok(S, c1)
        want_empty = dict(NEW_FILE_0, seq=1, active=0, live=[0, 0])
        if not (d["primary"] == want_empty and d["backup"] == want_empty and d["changed_outside_directory"] == 0
                and d["fresh_shared_block"]):
            problems.append("1: a foreign chip did not come up as a valid empty directory and a fresh shared block "
                            "(or other rows changed)")
        # 2. Fusion #1
        wait_engine(t, "fusion", 61)
        p = probe(t)
        steps["2_fusion_1"] = {"probe": p, "dir": dirs(t.sram())}
        if p[15] != 0xF1 or p[0:7] != [0, 0, 0, 1, 1, 1, 0] or p[7] != 7 or p[8] != 7:
            problems.append("2: Fusion #1 probe %r, expected [0,0,0,1,1,1,0] and state 7 before and after" % p[:9])
        if steps["2_fusion_1"]["dir"]["chosen"] != dict(NEW_FILE_0, seq=3, active=1, live=[0, 1]):
            problems.append("2: chip record after Fusion #1 is %r" % steps["2_fusion_1"]["dir"]["chosen"])
        # 3. Aria #1
        wait_engine(t, "aria", 61)
        p = probe(t)
        steps["3_aria_1"] = {"probe": p, "dir": dirs(t.sram())}
        if p[15] != 0xA1 or p[0:5] != [1, 1, 0, 1, 0] or p[7] != 7 or p[8] != 7:
            problems.append("3: Aria #1 probe %r, expected [1,1,0,1,0] and state 7" % p[:9])
        if steps["3_aria_1"]["dir"]["chosen"] != dict(NEW_FILE_0, seq=4, active=1, live=[0, 3]):
            problems.append("3: chip record after Aria #1 is %r" % steps["3_aria_1"]["dir"]["chosen"])
        # 4. corrupt the primary copy (one byte of the sequence number), then Fusion #2
        a = S.chip_base + S.dir_primary + 8
        n_before = t.save_trace(os.path.join(out, "trace-to-step4.csv"))   # events so far: where the corruption goes
        os.remove(os.path.join(out, "trace-to-step4.csv"))
        t.write(a, 8, t.read(a, 8) ^ 0x40)
        steps["4_corrupted"] = dirs(t.sram())
        if steps["4_corrupted"]["primary"] is not None:
            problems.append("4: the corrupted primary copy still parses")
        wait_engine(t, "fusion", 61)
        p = probe(t)
        c4 = t.sram()
        steps["4_fusion_2"] = {"probe": p, "dir": dirs(c4)}
        if p[15] != 0xF1 or p[0:3] != [1, 1, 1] or p[7] != 2 or p[8] != 7:
            problems.append("4: Fusion #2 probe %r, expected [1,1,1,...], state 2 before (backup only), 7 after"
                            % p[:9])
        d4 = steps["4_fusion_2"]["dir"]
        if not (d4["primary"] and d4["primary"] == d4["backup"] and d4["chosen"]["live"] == [0, 3]):
            problems.append("4: the primary copy was not repaired: %r" % d4)
        # 5. power cycle: the cold-boot rule
        t.cmd("reset")
        t.run(2)
        steps["5_cold_boot"] = d = dirs(t.sram())
        if not (d["primary"] and d["primary"] == d["backup"] and d["chosen"]["active"] == 0
                and d["chosen"]["live"] == [0, 0] and d["chosen"]["seq"] == d4["chosen"]["seq"] + 1
                and d["chosen"]["shared_live"] == [1, 0] and fresh_block_ok(S, t.sram())):
            problems.append("5: the cold boot did not reset the directory to file 0 with nothing live: %r" % d)
        wait_engine(t, "fusion", 61)
        p = probe(t)
        steps["5_fusion_3"] = {"probe": p}
        if p[0:3] != [0, 0, 0]:
            problems.append("5: Fusion #3 found %r, expected [0,0,0]" % p[:3])
        trace = os.path.join(out, "trace.csv")
        t.save_trace(trace)
        reads = t.reads()
        final = t.sram()
    finally:
        t.close()
    events = T.read_trace(trace)
    gaps = torn_write_gaps(events, chip0, S, [(n_before, S.dir_primary + 8, 0x40)])
    res["torn_write_gaps"] = {"count": len(gaps), "first_events": gaps[:8]}
    if gaps:
        problems.append("6: %d directory stores leave no valid copy (a power cut there loses the directory)"
                        % len(gaps))
    own = T.classify(events, W, S, reads=reads)
    res["ownership"] = own
    if not own["ok"]:
        problems.append("7: ownership violations: %r, loads from ROM: %r"
                        % (own["first_violations"][:3], own.get("loads_from_rom", [])[:3]))
    if own["by_writer"].get("kernel", {}).get("stores", 0) == 0:
        problems.append("7: no kernel store traced")
    res["steps"] = steps
    res["final_directory"] = dirs(final)
    res["problems"] = problems
    with open(os.path.join(out, "steps.json"), "w") as f:
        json.dump(steps, f, indent=1)
    return not problems and info["save_layer"], res


CHECKS = {"save-directory": save_directory}
