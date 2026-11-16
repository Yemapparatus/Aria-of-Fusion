"""The departure's scene, sprite by sprite (the lead's sixth play report, 2026-11-16: "The cutscene video shows the
station crashing when I prefered the beginning when the ship pulls out"). Builds the mode's image as samus-mode does
(DEFINE=NAME adds a define) and dumps the ending scene's sprite table (Fusion IWRAM gNonGameplayRam.cutscene.oam,
0x24 bytes each) at a few frames of its sub-stage 1, with a picture each. Output: build/samus-mode-departure/.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as M  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(C.projconfig.ROOT, "build", "samus-mode-departure")
AT = [int(v) for v in os.environ.get("AT", "1,100,160,200,260,300").split(",")]


def main():
    os.makedirs(OUT, exist_ok=True)
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma="aria:castle-corridor-00-00",
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    d = os.environ.get("DEFINE")
    if d:
        opts["defines"] = {d: 1}
    img, _ = C.build_variant("samus-mode-departure" + ("-" + d if d else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], **opts)
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=90)
    p = AP.Play(t, [])
    rows = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, [], "New as SAMUS")
        M.release(t)
        x0 = t.read(M.X, 16)
        t.keys("LEFT")
        t.run(25)
        t.keys("none")
        t.run(50)
        for _ in range(200):
            x = t.read(M.X, 16)
            if abs(x - x0) <= 4:
                break
            t.keys("RIGHT" if x < x0 else "LEFT")
            t.run(1)
        t.keys("none")
        sub1 = 0
        for i in range(900):
            t.run(1)
            fm = t.read(C.F_MODE, 16)
            if fm == 9 and t.read(M.SUBMODE, 16) == 1 and t.read(M.STAGE, 16) == 2 and t.read(M.SUBSTAGE, 8) == 1:
                sub1 += 1
                if sub1 in AT:
                    blk = bytes(t.mem(M.CS_OAM, 20 * 0x24))
                    rows[sub1] = [blk[k * 0x24:(k + 1) * 0x24].hex() for k in range(20) if any(blk[k * 0x24:(k + 1) * 0x24])]
                    t.shot(os.path.join(OUT, "sub1-%d.png" % sub1))
            if fm not in (1, 9) and sub1:
                rows["handover_at_sub1"] = sub1
                break
    finally:
        t.close()
    json.dump(rows, open(os.path.join(OUT, "rows.json"), "w"), indent=1)
    for k, v in rows.items():
        print(k, v if not isinstance(v, list) else "\n  " + "\n  ".join(v))


if __name__ == "__main__":
    main()
