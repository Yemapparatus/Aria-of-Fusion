"""Save layer: every store to the save chip lands in its writer's rows (traced, on the real patched image).

save-ownership  The save-chip tracer (tools/sram_trace.py) records every store to the chip with the PC of the store
                instruction. A store passes when its PC is one of the save layer's four store instructions
                (kernel, Fusion firewall, Aria x2; combined.json kernel_symbols), it is a byte store, and its chip
                offset lies in a row (layout.json save.rows) owned by that writer. A store from any other PC (a
                vanilla store loop, a RAM copy, DMA) is a violation. At the end of each session the kernel rows must
                hold exactly what the kernel's own traced stores left there, and no chip byte may have changed
                without a traced store. Every load of the chip must come from code running in RAM (a hardware rule:
                both games' libraries and the kernel read the chip only from RAM copies of their read loops).
                Sessions (one tracer each, the chip given at power-on):
                  linked-00 / linked-ff / linked-pattern   the demo image (power-on into fusion/s1-west-tube, both
                      hook units) over a chip of 0x00, of 0xFF and of a pattern without 0x00 or 0xFF: cold boot,
                      then three round trips over the linked pair (Samus LEFT into the tube -> Soma in 03-23 ->
                      RIGHT through its door -> Samus in the tube room): six crossings.
                  handover-pattern   the test-hook image (units none, fusion-to-aria + aria-to-fusion) over a
                      pattern: Fusion's normal boot and four hand-overs into normal boots (both games' title paths).
                At the end of each linked session (Samus in play) Fusion's EWRAM mirror of file C's slots must equal
                the chip there (F3: file C is not validated, so not blanked in EWRAM), and every word of Fusion's own
                rows on the chip must equal that mirror (F1 dropped nothing Fusion meant to store).
                Each session must also show all three writers at work (the first Aria start-up formats Aria's rows,
                Fusion's start-up formats its rows, the kernel writes the directory on the first cold boot).
                The directory must end valid with file 0 active and exactly the live flags the image's hook units
                set by design (LIVE_BIT_OF_UNIT); the hand-over session (no hook unit) leaves it as the cold boot did.
Emulator only (mGBA 0.10.5 with its HLE BIOS).
"""
import os

from . import _common as C

import sram_trace as T  # noqa: E402

F_AREA, F_ROOM = 0x0300002C, 0x0300002D
CYCLES = 3


FUSION_SRAM_MIRROR = 0x02038000
FILE_C = (0x4A00, 0x6E00)          # Fusion file C main and backup: Aria's and the kernel's rows in this layout


def file_c_mirror_matches(t, chip):
    """F3: Fusion validates files A and B only, so its EWRAM mirror of file C's slots keeps what its start-up read
    from the chip. Without F3, a file C whose two copies fail Fusion's checks (always, here) is filled with 0xFF in
    EWRAM (its SRAM writes are dropped by the F1 firewall, so only EWRAM shows it)."""
    for o in range(FILE_C[0], FILE_C[1], 4):
        if t.read(FUSION_SRAM_MIRROR + o) != int.from_bytes(chip[o:o + 4], "little"):
            return False
    return True


def fusion_rows_mirror_mismatches(t, chip, S):
    """F1 must drop nothing Fusion means to store: Fusion writes its rows from its EWRAM mirror of the chip, so with
    Fusion in play every word of Fusion's rows on the chip equals the mirror. Returns the chip offsets that differ
    (a firewall range table narrower than Fusion's rows shows here; the ownership rules alone cannot see it).
    One exception by Fusion's own design: a file whose main copy failed the boot-time validation while its backup
    passed (status 1, byte 1 of the file's 20-byte info at 0x03000B94) has its main copy repaired from the backup in
    EWRAM only (0x0807FB84). Since the Fusion track's live copies (m1-fusion-track.md section 14) that is the normal
    state of an adventure file with a live copy and no save-station save yet, so that file's main slot is skipped."""
    bad = []
    repaired = [(0x0200 + 0x2400 * f, 0x1400 + 0x2400 * f) for f in (0, 1) if t.read(0x03000B95 + 20 * f, 8) == 1]
    for lo, hi in S.ranges("fusion"):
        for o in range(lo, hi, 4):
            if any(a <= o < b for a, b in repaired):
                continue
            if t.read(FUSION_SRAM_MIRROR + o) != int.from_bytes(chip[o:o + 4], "little"):
                bad.append("0x%04X" % o)
    return bad


def cross_linked(t):
    """Three round trips over the lead's linked pair. Returns a list of what each leg reached."""
    legs = []
    t.run(60)
    for _ in range(CYCLES):
        t.keys("LEFT")
        a, _ = t.until(400, C.A_GS, 8, "==", 4)
        b, fr = t.until(200, C.A_MENU, 8, "==", 1)
        legs.append({"to": "aria", "frame": fr, "ok": bool(a and b), "room": "0x%08X" % t.read(C.A_ROOM)})
        t.run(20)
        t.keys("RIGHT")
        a, fr = t.until(400, C.F_MODE, 16, "==", 1)
        t.run(60)
        legs.append({"to": "fusion", "frame": fr, "ok": bool(a) and t.read(F_ROOM, 8) == 49,
                     "area_room": [t.read(F_AREA, 8), t.read(F_ROOM, 8)]})
    t.keys("none")
    return legs


def handover_chain(t):
    legs = []
    for target in (0x8000, 0x0000, 0x8000, 0x0000):
        met, fr = t.until(600, 0x03007FF4, 8, "==", C.token_check(target))
        legs.append({"to": "0x%04X" % target, "frame": fr, "ok": met})
        t.run(30)
    t.run(150)
    return legs


# Live flags an engine's exit hook sets on file 0 (bit 1 << engine) once it writes its live copy (stages 2-3 of
# "progress survives a crossing"): the Aria unit marks Aria's copy on every crossing out of Aria
# (docs/design/m1-aria-track.md section 11), so after a linked session its flag is set. Engines not listed (or whose
# unit is not in the image) must leave their flag clear, as the cold boot made it.
# The Fusion unit marks Fusion's copy on every crossing out of Fusion (docs/design/m1-fusion-track.md section 14).
LIVE_BIT_OF_UNIT = {"aria": 2, "fusion": 1}


def expected_directory(info):
    units = info.get("hook_units") or []
    return {"active": 0, "live": [sum(b for u, b in LIVE_BIT_OF_UNIT.items() if u in units), 0],
            "seq": 1 if not any(u in units for u in LIVE_BIT_OF_UNIT) else "any"}


def directory_as_expected(d, exp):
    return (d["active"] == exp["active"] and d["live"] == exp["live"]
            and (exp["seq"] == "any" or d["seq"] == exp["seq"]))


def session(img, info, chip, drive, out, tag, ends_in_fusion=False):
    S = C.savelayout.load()
    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.sram_load(chip)
        t.cmd("reset")
        t.clear_trace()
        legs = drive(t)
        path = os.path.join(out, tag + ".csv")
        t.save_trace(path)
        reads = t.reads()
        after = t.sram()
        mirror = file_c_mirror_matches(t, after) if ends_in_fusion else None
        own_rows = fusion_rows_mirror_mismatches(t, after, S) if ends_in_fusion else None
        t.shot(os.path.join(out, tag + "-end.png"))
    finally:
        t.close()
    with open(os.path.join(out, tag + "-after.sav"), "wb") as f:
        f.write(after)
    rep = T.classify(path, T.writers(info), S, chip, after, reads)
    rep["legs"] = legs
    rep["fusion_file_c_mirror_matches_chip"] = mirror
    rep["fusion_rows_differing_from_fusion_mirror"] = None if own_rows is None else own_rows[:16]
    rep["directory_after"] = S.parse_directory(after)[0]
    rep["all_writers_seen"] = all(rep["by_writer"].get(w, {}).get("stores") for w in ("kernel", "fusion", "aria"))
    rep["directory_expected"] = expected_directory(info)
    rep["pass"] = bool(rep["ok"] and rep["all_writers_seen"] and all(x["ok"] for x in legs)
                       and directory_as_expected(rep["directory_after"], rep["directory_expected"])
                       and mirror is not False and not own_rows)
    os.remove(path) if rep["pass"] else None   # keep the trace of a failing session only (they are large)
    return rep


def save_ownership(check="save-ownership", base=None):
    """base: the Fusion base of both images (None = the default, vanilla; m1-mars-base.md runs it on mars)."""
    out = C.out_dir(check)
    sfx, opts = C.base_suffix(base), C.base_opts(base)
    demo, dinfo = C.build_variant("save-demo" + sfx, units="all", cold_boot_arrival="fusion:s1-west-tube", **opts)
    hook, hinfo = C.build_variant("save-hooks" + sfx, units="none", test_hooks="fusion-to-aria,aria-to-fusion",
                                  **opts)
    res = {}
    for tag, chip in (("linked-00", bytes(T.SRAM_SIZE)), ("linked-ff", b"\xff" * T.SRAM_SIZE),
                      ("linked-pattern", T.pattern(11))):
        res[tag] = session(demo, dinfo, chip, cross_linked, out, tag, ends_in_fusion=True)
    res["handover-pattern"] = session(hook, hinfo, T.pattern(12), handover_chain, out, "handover-pattern")
    ok = dinfo["save_layer"] and hinfo["save_layer"] and all(v["pass"] for v in res.values())
    return ok, res


CHECKS = {"save-ownership": save_ownership}
