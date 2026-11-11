"""Baseline checks: with no hook unit applied, the image boots exactly like v0 (moved from tools/test_emu.py).

fusion-boot  The variant built with --units none, no keys, must behave exactly like vanilla Fusion: at frame 600
             (title screen) EWRAM, IWRAM, VRAM, palette and OAM are compared byte for byte with a vanilla Fusion run
             (leftover words in the stack area, emu.STACK_RESIDUE, are counted but tolerated), then START must take it
             to the file-select/intro game mode (gMainGameMode 0x03000BDE == 7).
aria-boot    The same variant with SELECT held at power-on must start Aria and reach its title screen (game state
             0x02000010 == 1, input unlocked) on the same frame as vanilla Aria given the same input, with RAM equal
             to vanilla's except for correctly moved ROM pointers and stack residue, and identical VRAM, palette, OAM.
             (Vanilla Aria is given the same 30 frames of SELECT: Aria itself treats a key held that long as a skip
             of its title intro, so a no-key vanilla run would unlock input later, at frame 791 instead of 431.)
Both use the image built with --no-save-layer (2026-11-11, kernel save layer stage): the save layer changes what the
start-up writes to the save chip, and so Fusion's EWRAM mirror of it and both games' start-up time; the frame-exact
proof stays on the image without it, and save-baseline proves the save-layer image against vanilla with every
difference named. The kernel's Fusion L+R gate is applied in this variant too (the kernel unit is always applied); with no arrival
pending it takes the vanilla path, which these checks confirm.
"""
import os

from . import _common as C


def base_image():
    """The no-hook image WITHOUT the kernel's save layer: these two checks prove the relocation and the boot selector
    exactly as before the save layer existed. The save layer's start-up is proved by save-baseline (save_baseline.py)."""
    return C.build_variant("base-nosave", units="none", save_layer=False)[0]


def fusion_boot():
    out = C.out_dir("fusion-boot")
    img = base_image()
    res = {}
    for tag, rom in (("vanilla", C.rom("fusion")), ("combined", img)):
        d = os.path.join(out, tag)
        os.makedirs(d, exist_ok=True)
        r = C.Runner(rom, aos=False)
        try:
            r.run(600)
            res[tag + "_mode_at_600"] = r.read(C.F_MODE, 16)
            r.checkpoint(d, "title")
            if tag == "combined":
                # The title ignores START while it fades in, so press up to 10 times, 60 frames apart.
                met = False
                for _ in range(10):
                    r.press("START", 4, 10)
                    met, fr = r.until(50, C.F_MODE, 16, "==", C.F_FILESELECT_OR_INTRO)
                    if met:
                        break
                res["start_reaches_mode7"], res["mode7_frame"] = met, fr
                r.run(120)
                r.shot(os.path.join(d, "after-start.png"))
            res[tag + "_fail"] = r.fail
        finally:
            res[tag + "_report"] = r.close().get("result")
    res["diff_vs_vanilla"] = C.diff_checkpoint(os.path.join(out, "vanilla"), os.path.join(out, "combined"),
                                               "title", 0, ignore=[C.STACK_RESIDUE])
    ok = (res["combined_mode_at_600"] == C.F_TITLE and res.get("start_reaches_mode7")
          and not res["combined_fail"] and C.diff_clean(res["diff_vs_vanilla"]))
    return ok, res


def aria_title(rom, outdir, aos=True):
    """Hold SELECT from power-on for 30 frames, then wait for Aria's title with input unlocked. Returns facts."""
    os.makedirs(outdir, exist_ok=True)
    r = C.Runner(rom, aos=aos)
    f = {}
    try:
        r.keys("SELECT")
        r.run(30)
        r.keys("0x0")
        met, fr = r.until(3000, C.A_GS, 8, "==", 1)
        f["title_state_reached"], f["title_frame"] = met, fr
        if met:
            met2, fr2 = r.until(3000, C.A_LOCK, 8, "==", 0)
            f["input_unlocked"], f["unlock_frame"] = met2, fr2
            r.run(120)
            r.checkpoint(outdir, "title")
        f["fail"] = r.fail
    finally:
        f["report"] = r.close().get("result")
    return f


def aria_boot():
    out = C.out_dir("aria-boot")
    img = base_image()
    L = C.layout.load()
    res = {"vanilla": aria_title(C.rom("aria"), os.path.join(out, "vanilla")),
           "combined": aria_title(img, os.path.join(out, "combined"))}
    res["diff_vs_vanilla"] = C.diff_checkpoint(os.path.join(out, "vanilla"), os.path.join(out, "combined"),
                                               "title", L.aria_delta, ignore=[C.STACK_RESIDUE])
    v, c = res["vanilla"], res["combined"]
    ok = (c.get("title_state_reached") and c.get("input_unlocked") and not c.get("fail")
          and c.get("title_frame") == v.get("title_frame") and c.get("unlock_frame") == v.get("unlock_frame")
          and C.diff_clean(res["diff_vs_vanilla"]))
    return ok, res


CHECKS = {"fusion-boot": fusion_boot, "aria-boot": aria_boot}
