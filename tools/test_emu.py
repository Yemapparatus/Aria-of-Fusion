#!/usr/bin/env python3
"""Emulator checks for the combined image and the Aria relocation (headless runner, one run at a time).

    python3 tools/test_emu.py [fusion-boot] [aria-boot] [aria-route]     (default: all three)

Each check starts the runner a few times; every runner session is killed after 60 s of wall time.
Screenshots, dumps and a summary.json per check go to build/test/<check>/.

fusion-boot  build/combined.gba with no keys must behave exactly like vanilla Fusion: at frame 600 (title screen)
             EWRAM, IWRAM, VRAM, palette and OAM are compared byte for byte with a vanilla Fusion run (leftover
             words in the stack area, emu.STACK_RESIDUE, are counted but tolerated), then START must take it to the
             file-select/intro game mode (gMainGameMode 0x03000BDE == 7).
aria-boot    build/combined.gba with SELECT held at power-on must start Aria and reach its title screen (game state
             0x02000010 == 1, input unlocked) on the same frame as vanilla Aria given the same input, with RAM equal
             to vanilla's except for correctly moved ROM pointers and stack residue, and identical VRAM, palette, OAM.
             (Vanilla Aria is given the same 30 frames of SELECT: Aria itself treats a key held that long as a skip
             of its title intro, so a no-key vanilla run would unlock input later, at frame 791 instead of 431.)
aria-route   The relocation gate image build/aria/aria-reloc-gate.gba (poisoned old window) is driven along the
             feasibility study's scripted route (title, file select, new game, Soma in control, pause menu, room 0
             of sectors 1-10) next to vanilla Aria. Every step must land on the same frame, all 10 rooms must be
             entered, and both checkpoints must show 0 divergent and 0 poison words and identical video memory.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import verify_roms  # noqa: E402

COMBINED = os.path.join(projconfig.BUILD, "combined.gba")
GATE = os.path.join(projconfig.BUILD, "aria", "aria-reloc-gate.gba")
OUT = os.path.join(projconfig.BUILD, "test")

# Fusion (mf decomp): gMainGameMode s16 at 0x03000BDE; 0 = title, 7 = file select or intro.
F_MODE, F_TITLE, F_FILESELECT_OR_INTRO = 0x03000BDE, 0, 7
# Aria (DS EMULATOR-TESTS / feasibility study): game state, input lock, menu state, room, HP, player update ptr.
A_GS, A_LOCK, A_MENU, A_ROOM, A_HP, A_PUPD = 0x02000010, 0x0200001B, 0x02000064, 0x02000088, 0x0201327A, 0x020004E4
A_SECTOR_TABLE = 0x08001990  # vanilla address of the sector table pointer (translated with layout.py)


def need(path, hint):
    if not os.path.isfile(path):
        raise SystemExit("missing %s: run `%s` first" % (os.path.relpath(path, projconfig.ROOT), hint))


def fusion_boot():
    """Combined image, no keys: identical to vanilla Fusion at frame 600, then START reaches mode 7."""
    out = os.path.join(OUT, "fusion-boot")
    need(COMBINED, "make combined")
    cfg = projconfig.load()
    vanilla = projconfig.path(cfg, "FUSION_ROM")
    res = {}
    for tag, rom in (("vanilla", vanilla), ("combined", COMBINED)):
        d = os.path.join(out, tag)
        os.makedirs(d, exist_ok=True)
        r = emu.Runner(rom, aos=False)
        try:
            r.run(600)
            res[tag + "_mode_at_600"] = r.read(F_MODE, 16)
            r.checkpoint(d, "title")
            if tag == "combined":
                # The title ignores START while it fades in, so press up to 10 times, 60 frames apart.
                met = False
                for _ in range(10):
                    r.press("START", 4, 10)
                    met, fr = r.until(50, F_MODE, 16, "==", F_FILESELECT_OR_INTRO)
                    if met:
                        break
                res["start_reaches_mode7"], res["mode7_frame"] = met, fr
                r.run(120)
                r.shot(os.path.join(d, "after-start.png"))
            res[tag + "_fail"] = r.fail
        finally:
            res[tag + "_report"] = r.close().get("result")
    res["diff_vs_vanilla"] = emu.diff_checkpoint(os.path.join(out, "vanilla"), os.path.join(out, "combined"),
                                                 "title", 0, ignore=[emu.STACK_RESIDUE])
    ok = (res["combined_mode_at_600"] == F_TITLE and res.get("start_reaches_mode7")
          and not res["combined_fail"] and emu.diff_clean(res["diff_vs_vanilla"]))
    return ok, res


def aria_title(rom, outdir, aos=True):
    """Hold SELECT from power-on for 30 frames, then wait for Aria's title with input unlocked. Returns facts."""
    os.makedirs(outdir, exist_ok=True)
    r = emu.Runner(rom, aos=aos)
    f = {}
    try:
        r.keys("SELECT")
        r.run(30)
        r.keys("0x0")
        met, fr = r.until(3000, A_GS, 8, "==", 1)
        f["title_state_reached"], f["title_frame"] = met, fr
        if met:
            met2, fr2 = r.until(3000, A_LOCK, 8, "==", 0)
            f["input_unlocked"], f["unlock_frame"] = met2, fr2
            r.run(120)
            r.checkpoint(outdir, "title")
        f["fail"] = r.fail
    finally:
        f["report"] = r.close().get("result")
    return f


def aria_boot():
    """Combined image with SELECT held: Aria's title, matching vanilla Aria given the same input."""
    out = os.path.join(OUT, "aria-boot")
    need(COMBINED, "make combined")
    L = layout.load()
    vanilla = projconfig.path(projconfig.load(), "ARIA_ROM")
    res = {"vanilla": aria_title(vanilla, os.path.join(out, "vanilla")),
           "combined": aria_title(COMBINED, os.path.join(out, "combined"))}
    res["diff_vs_vanilla"] = emu.diff_checkpoint(os.path.join(out, "vanilla"), os.path.join(out, "combined"),
                                                 "title", L.aria_delta, ignore=[emu.STACK_RESIDUE])
    v, c = res["vanilla"], res["combined"]
    ok = (c.get("title_state_reached") and c.get("input_unlocked") and not c.get("fail")
          and c.get("title_frame") == v.get("title_frame") and c.get("unlock_frame") == v.get("unlock_frame")
          and emu.diff_clean(res["diff_vs_vanilla"]))
    return ok, res


def aria_route(rom, outdir, sector_table):
    """The feasibility study's scripted route (tools/spikes/combined-rom/drive.py), condition-driven only."""
    os.makedirs(outdir, exist_ok=True)
    r = emu.Runner(rom, aos=True)
    steps, err = {}, None

    def mark(name):
        steps[name] = {"frame": r.frame(), "gs": r.read(A_GS, 8), "menu": r.read(A_MENU, 8)}

    def in_control():
        return (r.read(A_GS, 8) == 4 and r.read(A_MENU, 8) == 1 and r.read(A_LOCK, 8) == 0
                and r.read(A_PUPD) != 0 and r.read(A_HP, 16) > 0)

    try:
        if not r.until(3000, A_GS, 8, "==", 1)[0]:
            raise RuntimeError("title never reached")
        r.until(3000, A_LOCK, 8, "==", 0)
        r.cmd("run 120")
        mark("title")
        for _ in range(40):
            if r.read(A_GS, 8) == 2 or r.fail:
                break
            r.press("A", 4, 30)
        if r.read(A_GS, 8) != 2:
            raise RuntimeError("file select never reached")
        mark("file_select")
        r.press("A", 4, 40)
        r.press("A", 4, 40)
        for _ in range(6):
            r.press("START", 4, 40)
            if r.until(300, A_GS, 8, "==", 4)[0] or r.fail:
                break
            r.press("A", 4, 40)
        if r.read(A_GS, 8) != 4:
            raise RuntimeError("in-game never reached")
        mark("in_game")
        spent = 0
        while not r.fail:
            if in_control():
                r.cmd("run 60")
                if in_control():
                    break
                continue
            if spent > 12000:
                raise RuntimeError("never controllable")
            r.press("B", 4, 30) if r.read(A_MENU, 8) == 6 else r.press("A", 2, 10)
            spent += 12
        r.checkpoint(outdir, "control")
        mark("control")
        r.press("START", 4, 90)
        r.shot(os.path.join(outdir, "pause.png"))
        r.press("B", 4, 60)
        mark("after_pause")
        sect_tab = r.read(sector_table)
        rooms = []
        for s in range(1, 11):
            if r.fail:
                break
            rp = r.read(r.read(sect_tab + s * 4))
            # Teleport (DS EMULATOR-TESTS.md): room, camera, screen position, sub-state 0, then menu state 8.
            r.cmd("write 0x020003F8 32 %d" % rp)
            r.cmd("write 0x020003FC 32 0")
            r.cmd("write 0x02000400 32 %d" % (120 | (100 << 16)))
            r.cmd("write 0x%X 8 0" % (A_MENU + 1))
            r.cmd("write 0x%X 8 8" % A_MENU)
            ok, fr = r.until(600, A_ROOM, 32, "==", rp)
            r.run(150)
            rooms.append({"sector": s, "entered": ok, "frame": fr})
        steps["tour_rooms"] = rooms
        r.checkpoint(outdir, "tour")
        mark("tour")
    except (RuntimeError, emu.RunnerError) as e:
        err = str(e)
    fail = r.fail
    rep = r.close()
    return {"steps": steps, "error": err, "fail": fail, "result": rep.get("result"), "frames": rep.get("frames")}


def aria_route_check():
    out = os.path.join(OUT, "aria-route")
    need(GATE, "make aria-reloc")
    L = layout.load()
    vanilla = projconfig.path(projconfig.load(), "ARIA_ROM")
    res = {"vanilla": aria_route(vanilla, os.path.join(out, "vanilla"), A_SECTOR_TABLE),
           "gate": aria_route(GATE, os.path.join(out, "gate"), L.to_combined("aria", A_SECTOR_TABLE))}
    res["diff"] = {cp: emu.diff_checkpoint(os.path.join(out, "vanilla"), os.path.join(out, "gate"), cp, L.aria_delta)
                   for cp in ("control", "tour")}
    v, g = res["vanilla"], res["gate"]
    rooms = g["steps"].get("tour_rooms", [])
    ok = (not v["error"] and not g["error"] and not v["fail"] and not g["fail"] and v["steps"] == g["steps"]
          and len(rooms) == 10 and all(x["entered"] for x in rooms)
          and all(emu.diff_clean(d) for d in res["diff"].values()))
    return ok, res


CHECKS = {"fusion-boot": fusion_boot, "aria-boot": aria_boot, "aria-route": aria_route_check}


def main(argv):
    names = argv or list(CHECKS)
    for n in names:
        if n not in CHECKS:
            raise SystemExit("unknown check %r (choose from %s)" % (n, ", ".join(CHECKS)))
    projconfig.require(projconfig.load(), "GBA_RUNNER")
    for game in ("fusion", "aria"):
        verify_roms.verified_rom(game)
    failed = []
    for n in names:
        # Start from an empty output dir: a run that dies before a checkpoint must not be diffed against
        # dumps left over from an earlier run (that would report a clean diff for a run that never got there).
        shutil.rmtree(os.path.join(OUT, n), ignore_errors=True)
        try:
            ok, res = CHECKS[n]()
        except emu.RunnerError as e:
            ok, res = False, {"error": str(e)}
        os.makedirs(os.path.join(OUT, n), exist_ok=True)
        with open(os.path.join(OUT, n, "summary.json"), "w") as f:
            json.dump(res, f, indent=1)
        print("%s %s  (details: build/test/%s/summary.json)" % ("PASS" if ok else "FAIL", n, n))
        if not ok:
            failed.append(n)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
