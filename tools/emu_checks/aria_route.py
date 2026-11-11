"""aria-route (moved from tools/test_emu.py).

The relocation gate image build/aria/aria-reloc-gate.gba (poisoned old window) is driven along the feasibility
study's scripted route (title, file select, new game, Soma in control, pause menu, room 0 of sectors 1-10) next to
vanilla Aria. Every step must land on the same frame, all 10 rooms must be entered, and both checkpoints must show
0 divergent and 0 poison words and identical video memory.
"""
import os

from . import _common as C

GATE = os.path.join(C.projconfig.BUILD, "aria", "aria-reloc-gate.gba")
A_SECTOR_TABLE = 0x08001990  # vanilla address of the sector table pointer (translated with layout.py)


def drive(rom, outdir, sector_table):
    """The feasibility study's scripted route (tools/spikes/combined-rom/drive.py), condition-driven only."""
    os.makedirs(outdir, exist_ok=True)
    r = C.Runner(rom, aos=True)
    steps, err = {}, None

    def mark(name):
        steps[name] = {"frame": r.frame(), "gs": r.read(C.A_GS, 8), "menu": r.read(C.A_MENU, 8)}

    def in_control():
        return (r.read(C.A_GS, 8) == 4 and r.read(C.A_MENU, 8) == 1 and r.read(C.A_LOCK, 8) == 0
                and r.read(C.A_PUPD) != 0 and r.read(C.A_HP, 16) > 0)

    try:
        if not r.until(3000, C.A_GS, 8, "==", 1)[0]:
            raise RuntimeError("title never reached")
        r.until(3000, C.A_LOCK, 8, "==", 0)
        r.cmd("run 120")
        mark("title")
        for _ in range(40):
            if r.read(C.A_GS, 8) == 2 or r.fail:
                break
            r.press("A", 4, 30)
        if r.read(C.A_GS, 8) != 2:
            raise RuntimeError("file select never reached")
        mark("file_select")
        r.press("A", 4, 40)
        r.press("A", 4, 40)
        for _ in range(6):
            r.press("START", 4, 40)
            if r.until(300, C.A_GS, 8, "==", 4)[0] or r.fail:
                break
            r.press("A", 4, 40)
        if r.read(C.A_GS, 8) != 4:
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
            r.press("B", 4, 30) if r.read(C.A_MENU, 8) == 6 else r.press("A", 2, 10)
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
            r.cmd("write 0x%X 8 0" % (C.A_MENU + 1))
            r.cmd("write 0x%X 8 8" % C.A_MENU)
            ok, fr = r.until(600, C.A_ROOM, 32, "==", rp)
            r.run(150)
            rooms.append({"sector": s, "entered": ok, "frame": fr})
        steps["tour_rooms"] = rooms
        r.checkpoint(outdir, "tour")
        mark("tour")
    except (RuntimeError, C.RunnerError) as e:
        err = str(e)
    fail = r.fail
    rep = r.close()
    return {"steps": steps, "error": err, "fail": fail, "result": rep.get("result"), "frames": rep.get("frames")}


def aria_route_check():
    out = C.out_dir("aria-route")
    C.need(GATE, "make aria-reloc")
    L = C.layout.load()
    res = {"vanilla": drive(C.rom("aria"), os.path.join(out, "vanilla"), A_SECTOR_TABLE),
           "gate": drive(GATE, os.path.join(out, "gate"), L.to_combined("aria", A_SECTOR_TABLE))}
    res["diff"] = {cp: C.diff_checkpoint(os.path.join(out, "vanilla"), os.path.join(out, "gate"), cp, L.aria_delta)
                   for cp in ("control", "tour")}
    v, g = res["vanilla"], res["gate"]
    rooms = g["steps"].get("tour_rooms", [])
    ok = (not v["error"] and not g["error"] and not v["fail"] and not g["fail"] and v["steps"] == g["steps"]
          and len(rooms) == 10 and all(x["entered"] for x in rooms)
          and all(C.diff_clean(d) for d in res["diff"].values()))
    return ok, res


CHECKS = {"aria-route": aria_route_check}
