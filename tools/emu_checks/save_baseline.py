"""Save layer, start-up proofs: what the kernel's save layer changes in each engine's start-up, against vanilla.

The baseline checks (baseline.py) and the hand-over checks (handover.py) run on images built with --no-save-layer,
so they keep proving the relocation, the boot selector and the hand-over frame for frame against vanilla. These
checks prove the same images WITH the save layer, and name every difference.

save-baseline   The no-hook image with the save layer, blank (0xFF) save chip, as the runner always starts.
                Fusion (no key): its start-up must reach its first main-loop pass no later than vanilla's (measured:
                4 frames earlier, because the F1 firewall formats only Fusion's rows instead of erasing all 32 KiB);
                at the same value of Fusion's frame counter as vanilla's frame 600, EWRAM, IWRAM, VRAM, palette and
                OAM must equal vanilla's except stack residue and Fusion's EWRAM mirror of the save chip (0x02038000 +
                chip offset) at chip offsets outside Fusion's rows: that mirror holds the kernel directory's backup
                copy, which a vanilla chip does not have. Then START must reach the file select (mode 7).
                Aria (SELECT held 30 frames, as aria-boot): title and input unlock must come no later than vanilla's
                (measured: 6 frames earlier, the A4 format writes 4,616 bytes instead of wiping 32 KiB), and at the
                same distance after unlock RAM must equal vanilla's (moved ROM pointers, stack residue) except the
                two cells gReadSramFast / gVerifySramFast (0x030052D4 / 0x030052D8), which must hold exactly the
                kernel's ksram_aria_read / ksram_aria_verify (patches A2 / A3). VRAM, palette, OAM identical.
save-handover   The test hooks of handover-roundtrip, five hand-overs (Aria, Fusion, Aria, Fusion, Aria) WITH the
                save layer: every target reaches its frame-counter checkpoint, and arrivals that find the same chip
                state are byte-identical (Fusion #4 = #2; Aria #5 = #3; Fusion's sound-mixing phase tolerated as in
                handover-roundtrip, and stack words that differ only by which address of Fusion's IWRAM sound code
                they hold). Aria #1 is the first Aria start-up on the chip and formats Aria's rows; its
                difference from #3 is recorded. The same chain runs on the --no-save-layer image, and each target's
                start-up length (hand-over to first main-loop pass) is recorded for both.
Emulator only (mGBA 0.10.5, HLE BIOS, through the runner).
"""
import os

from . import _common as C
from . import handover as H

COUNTER_AT_600 = 578        # Fusion's gFrameCounter16Bit at frame 600 of a vanilla power-on (handover-a2f)
GREAD, GVERIFY = 0x030052D4, 0x030052D8
FUSION_SRAM_MIRROR = 0x02038000


def mirror_ignores():
    """EWRAM ranges of Fusion's save-chip mirror at chip offsets that are not Fusion's (kernel, Aria, unused)."""
    S = C.savelayout.load()
    return [(FUSION_SRAM_MIRROR + r["start"], FUSION_SRAM_MIRROR + r["end"]) for r in S.rows
            if r["owner"] != "fusion"]


def fusion_run(rom, outdir):
    os.makedirs(outdir, exist_ok=True)
    r = C.Runner(rom, aos=False)
    f = {}
    try:
        tr = H.Trace(r, os.path.join(outdir, "trace.bin"))
        met, fr = r.until(1200, C.F_FRAME16, 16, ">=", COUNTER_AT_600)
        f["counter_reached"], f["checkpoint_frame"] = met, fr
        f["mode"] = r.read(C.F_MODE, 16)
        r.checkpoint(outdir, "title")
        t = tr.read()
        f["first_main_loop_frame"] = H.first_frame(t, lambda s: s["fctr"] >= 1)
        f["fail"] = r.fail
        if rom != C.rom("fusion"):
            met = False
            for _ in range(10):
                r.press("START", 4, 10)
                met, fr = r.until(50, C.F_MODE, 16, "==", C.F_FILESELECT_OR_INTRO)
                if met:
                    break
            f["start_reaches_mode7"] = met
    finally:
        f["report"] = r.close().get("result")
    return f


def save_baseline():
    out = C.out_dir("save-baseline")
    img, info = C.build_variant("base", units="none")
    res = {"save_layer": info["save_layer"]}
    v = fusion_run(C.rom("fusion"), os.path.join(out, "fusion-vanilla"))
    s = fusion_run(img, os.path.join(out, "fusion-save"))
    res["fusion"] = {"vanilla": v, "save": s}
    res["fusion"]["startup_frames_saved"] = (None if None in (v["first_main_loop_frame"], s["first_main_loop_frame"])
                                             else v["first_main_loop_frame"] - s["first_main_loop_frame"])
    res["fusion"]["diff_vs_vanilla"] = C.diff_checkpoint(os.path.join(out, "fusion-vanilla"),
                                                         os.path.join(out, "fusion-save"), "title", 0,
                                                         ignore=[C.STACK_RESIDUE] + mirror_ignores())
    from . import baseline as B
    av = B.aria_title(C.rom("aria"), os.path.join(out, "aria-vanilla"))
    asv = B.aria_title(img, os.path.join(out, "aria-save"))
    res["aria"] = {"vanilla": av, "save": asv}
    L = C.layout.load()
    res["aria"]["diff_vs_vanilla"] = C.diff_checkpoint(os.path.join(out, "aria-vanilla"), os.path.join(out, "aria-save"),
                                                       "title", L.aria_delta,
                                                       ignore=[C.STACK_RESIDUE, (GREAD, GVERIFY + 4)])
    with open(os.path.join(out, "aria-save", "title-iwram.bin"), "rb") as f:
        iw = f.read()
    cells = [int.from_bytes(iw[a - 0x03000000:a - 0x03000000 + 4], "little") for a in (GREAD, GVERIFY)]
    ks = info["kernel_symbols"]
    want = [int(ks["ksram_aria_read"], 16), int(ks["ksram_aria_verify"], 16)]
    res["aria"]["sram_cells"] = ["0x%08X" % c for c in cells]
    res["aria"]["sram_cells_expected"] = ["0x%08X" % c for c in want]
    res["aria"]["title_frames_saved"] = (None if None in (av.get("title_frame"), asv.get("title_frame"))
                                         else av["title_frame"] - asv["title_frame"])
    fz, ar = res["fusion"], res["aria"]
    ok = (info["save_layer"] and s["counter_reached"] and v["counter_reached"] and s["mode"] == C.F_TITLE
          and s.get("start_reaches_mode7") and not s["fail"]
          and fz["startup_frames_saved"] is not None and fz["startup_frames_saved"] >= 0
          and C.diff_clean(fz["diff_vs_vanilla"])
          and asv.get("title_state_reached") and asv.get("input_unlocked") and not asv.get("fail")
          and ar["title_frames_saved"] is not None and ar["title_frames_saved"] >= 0
          and asv["unlock_frame"] - asv["title_frame"] == av["unlock_frame"] - av["title_frame"]
          and C.diff_clean(ar["diff_vs_vanilla"]) and cells == want)
    return ok, res


def handover_chain(img, out, tag):
    """Five hand-overs F->A->F->A->F->A through the test hooks; checkpoints c1..c5 (A, F, A, F, A) under out/tag."""
    count = H.TRIGGER - 10
    chain = (("aria", H.ARIA), ("fusion", H.FUSION), ("aria", H.ARIA), ("fusion", H.FUSION), ("aria", H.ARIA))
    d = os.path.join(out, tag)
    os.makedirs(d, exist_ok=True)
    res = {"handovers": [], "checkpoints": {}}
    r = C.Runner(img, aos=False)
    try:
        tr = H.Trace(r, os.path.join(d, "trace.bin"))
        for i, (eng, target) in enumerate(chain, 1):
            hf = H.wait_handover(r, target, 600)
            res["handovers"].append({"to": "0x%04X" % target, "frame": hf})
            if hf is None:
                break
            res["checkpoints"]["%d-%s" % (i, eng)] = H.engine_checkpoint(r, eng, count, os.path.join(d, "c%d" % i))
        t = tr.read()
        starts = []
        for h, (eng, _) in zip(res["handovers"], chain):
            if h["frame"] is None:
                continue
            # The target's start-up ends at its first main-loop pass: its frame counter, which its RAM clear set to
            # 0, reads 1 (the counter word holds the other engine's RAM until that clear, so wait for a 0 first).
            ctr = "actr" if eng == "aria" else "fctr"
            z = H.first_frame(t, lambda s_, c=ctr: s_[c] == 0, h["frame"] - 1)
            first = None if z is None else H.first_frame(t, lambda s_, c=ctr: s_[c] >= 1, z)
            starts.append(None if first is None else first - (h["frame"] - 1))
        res["startup_frames_after_handover"] = starts
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    return res


def save_handover():
    out = C.out_dir("save-handover")
    img, info = C.build_variant("roundtrip", units="none", test_hooks="fusion-to-aria,aria-to-fusion")
    ref, _ = C.build_variant("roundtrip-nosave", units="none", test_hooks="fusion-to-aria,aria-to-fusion",
                             save_layer=False)
    res = {"save_layer": info["save_layer"], "with_save_layer": handover_chain(img, out, "save"),
           "without_save_layer": handover_chain(ref, out, "nosave")}
    cp = lambda n: os.path.join(out, "save", n)  # noqa: E731
    # Arrivals that find the same chip state must be identical: Fusion #4 = #2, Aria #5 = #3. Aria #1 is the first
    # Aria start-up on this chip (it formats Aria's rows, A4); #1 against #3 is recorded, not asserted.
    # Stack words that differ only by the address in Fusion's IWRAM sound code they hold (since the FIFOs' latches are
    # emptied at a hand-over, 2026-11-28: H.sound_code_residue) are counted with the sound phase.
    res["sound_code_residue_4_vs_2"] = ["0x%08X" % a for a, _ in H.sound_code_residue(cp("c2"), cp("c4"))]
    res["diff_fusion_4_vs_2"] = C.diff_checkpoint(cp("c2"), cp("c4"), "cp", 0,
                                                  ignore=H.FUSION_SOUND_PHASE + H.sound_code_residue(cp("c2"), cp("c4")))
    res["diff_aria_5_vs_3"] = C.diff_checkpoint(cp("c3"), cp("c5"), "cp", 0)
    res["diff_aria_3_vs_1_recorded"] = C.diff_checkpoint(cp("c1"), cp("c3"), "cp", 0)
    w = res["with_save_layer"]
    c, hs = w["checkpoints"], w["handovers"]
    ok = (info["save_layer"] and len(hs) == 5 and all(h["frame"] is not None for h in hs) and not w["fail"]
          and len(c) == 5 and all(x["counter_reached"] for x in c.values())
          and C.diff_clean(res["diff_fusion_4_vs_2"]) and C.diff_clean(res["diff_aria_5_vs_3"])
          and c["4-fusion"]["io"] == c["2-fusion"]["io"] and c["5-aria"]["io"] == c["3-aria"]["io"]
          and None not in w["startup_frames_after_handover"])
    return ok, res


CHECKS = {"save-baseline": save_baseline, "save-handover": save_handover}
